"""All Agentboxd API interactions. Synchronous httpx client.

DEMO MODE: when AGENTBOXD_API_KEY is blank/missing, every call stays local —
no network, no credentials needed. The inbox address, sends, and pause state
are simulated so the dashboard is fully explorable without keys. Setting a
real key switches every function back to the live API path automatically.

⚠️ Day-1 verification task: run GET /v1/inboxes manually with your real API
key and confirm the base URL, response shape, and address format before
trusting any description of these endpoints (including this file's).
"""
import os

import httpx

BASE_URL = "https://api.agentboxd.com/v1"

_PAUSED = False  # demo-mode kill-switch state (live mode: Agentboxd enforces)
_WEBHOOK_SECRET: str | None = None  # runtime secret returned by POST /v1/webhooks


class RecipientBlockedError(Exception):
    """Recipient is not on the inbox allow-list (422 recipient_blocked)."""


class InboxPausedError(Exception):
    """Inbox is paused — kill switch active (423 inbox_paused)."""


def _demo() -> bool:
    """True when no Agentboxd API key is configured (demo/local mode)."""
    return not os.getenv("AGENTBOXD_API_KEY", "").strip()


def reset_demo_pause() -> None:
    """Demo only: clear the local kill switch so a demo reset can send again."""
    global _PAUSED
    _PAUSED = False


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {os.getenv('AGENTBOXD_API_KEY')}",
        "Content-Type": "application/json",
    }


def get_or_create_inbox() -> dict:
    """Establish the agent's email identity. Called once at startup.

    client_id makes this idempotent: a restarted app gets the SAME inbox
    back instead of a new one (otherwise replies go to a dead address).
    """
    if _demo():
        username = os.getenv("AGENTBOXD_INBOX_USERNAME") or "advocate-dad"
        print(f"[DEMO MODE] No AGENTBOXD_API_KEY — using local inbox {username}@homingbox.net")
        return {"id": "dev-inbox-local", "address": f"{username}@homingbox.net"}
    username = os.getenv("AGENTBOXD_INBOX_USERNAME")
    client_id = os.getenv("AGENTBOXD_CLIENT_ID")
    r = httpx.post(
        f"{BASE_URL}/inboxes",
        headers=_headers(),
        json={"username": username, "client_id": client_id},
        timeout=30,
    )
    if r.status_code in (200, 201):
        inbox = r.json()
        print(f"Inbox ready: {inbox.get('address')}")
        return inbox
    # Inbox-scoped keys cannot create inboxes (403). Fall back to the inbox
    # the key is scoped to, so a scoped key still works.
    if r.status_code == 403:
        r2 = httpx.get(f"{BASE_URL}/inboxes", headers=_headers(), timeout=30)
        if r2.status_code == 200:
            inboxes = r2.json().get("data", [])
            if inboxes:
                print(f"Inbox ready: {inboxes[0].get('address')}")
                return inboxes[0]
    # A backend without a working inbox is not Advocate — fail loudly.
    raise RuntimeError(f"Failed to create inbox: {r.status_code} {r.text}")


def send_email(inbox_id: str, to: str, subject: str, body: str, idempotency_key: str) -> dict:
    """Send one email. Idempotency-Key prevents double-sends on retry."""
    if _demo():
        if _PAUSED:  # the kill switch must work in demo too
            raise InboxPausedError("inbox paused (demo)")
        print(f"[DEMO] Would send → {to} | {subject} (key={idempotency_key})")
        return {"id": f"demo-{idempotency_key}", "status": "demo"}
    headers = {**_headers(), "Idempotency-Key": idempotency_key}
    r = httpx.post(
        f"{BASE_URL}/inboxes/{inbox_id}/messages/send",
        headers=headers,
        json={"to": [to], "subject": subject, "text": body},
        timeout=30,
    )
    err_code = ""
    try:
        err_code = (r.json().get("error") or {}).get("code", "")
    except Exception:
        pass
    if (r.status_code == 422 and err_code == "recipient_blocked") or (
        r.status_code == 422 and "recipient_blocked" in r.text
    ):
        raise RecipientBlockedError(r.text)
    if r.status_code == 423 or err_code == "inbox_paused":
        raise InboxPausedError(r.text)
    if r.status_code not in (200, 201, 202):
        raise RuntimeError(f"Send failed: {r.status_code} {r.text}")
    return r.json()


def get_unread_messages(inbox_id: str) -> list:
    """Polling fallback (Phase 2). Returns [] on error — polling is recoverable."""
    if _demo():
        return []  # demo inbound arrives via POST /webhooks/agentboxd
    r = httpx.get(
        f"{BASE_URL}/inboxes/{inbox_id}/messages",
        headers=_headers(),
        params={"direction": "inbound", "is_read": "false", "limit": 10},
        timeout=30,
    )
    if r.status_code != 200:
        print(f"Poll error: {r.status_code} {r.text}")
        return []
    data = r.json()
    if isinstance(data, dict):
        return data.get("data", [])
    return data


def get_message(message_id: str) -> dict:
    """Fetch one message (used for envelope webhooks). Returns {} on error."""
    if _demo():
        return {}
    r = httpx.get(f"{BASE_URL}/messages/{message_id}", headers=_headers(), timeout=30)
    if r.status_code != 200:
        print(f"get_message warning: {r.status_code} {r.text}")
        return {}
    return r.json()


def mark_read(inbox_id: str, message_id: str) -> None:
    """Best-effort. A failed mark-read is not catastrophic (agent.py dedups)."""
    if _demo():
        return
    r = httpx.patch(
        f"{BASE_URL}/messages/{message_id}",
        headers=_headers(),
        json={"is_read": True},
        timeout=30,
    )
    if r.status_code != 200:
        print(f"mark_read warning: {r.status_code} {r.text}")


def pause_inbox(inbox_id: str) -> None:
    """Kill switch. A failed pause is a safety failure — raise, don't swallow."""
    global _PAUSED
    if _demo():
        _PAUSED = True
        print(f"[DEMO] Inbox {inbox_id} paused — sends now return 423")
        return
    r = httpx.post(f"{BASE_URL}/inboxes/{inbox_id}/pause", headers=_headers(), timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Pause failed: {r.status_code} {r.text}")
    print(f"Inbox {inbox_id} paused — all sends will return 423 until restarted")


def register_webhook(url: str, inbox_id: str) -> dict:
    """Register a webhook for real-time delivery (Phase 3).

    payload="envelope" sends ids, addresses, subject and labels only (no body).
    The handler fetches the message by id, so screened mail arrives with its
    text while held/unscreened mail arrives with content withheld.
    """
    global _WEBHOOK_SECRET
    if _demo():
        print(f"[DEMO] Would register webhook {url} for inbox {inbox_id}")
        return {"id": "wh-demo", "url": url, "events": ["message.received", "message.enriched", "message.released"], "status": "demo"}
    # Reuse an existing webhook for the same URL so restarts/deploys don't
    # pile up duplicate registrations.
    try:
        existing = httpx.get(f"{BASE_URL}/webhooks", headers=_headers(), timeout=30)
        if existing.status_code == 200:
            for wh in existing.json().get("data", []):
                if wh.get("url") == url and inbox_id in (wh.get("inbox_ids") or []):
                    print(f"Webhook already registered: {wh.get('id')}")
                    return wh
    except Exception:
        pass
    payload = {
        "url": url,
        "events": ["message.received", "message.enriched", "message.released"],
        "inbox_ids": [inbox_id],
        "payload": "envelope",
    }
    secret = os.getenv("WEBHOOK_SECRET", "").strip()
    if secret:
        payload["secret"] = secret
    r = httpx.post(
        f"{BASE_URL}/webhooks",
        headers=_headers(),
        json=payload,
        timeout=30,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Webhook registration failed: {r.status_code} {r.text}")
    data = r.json()
    if data.get("secret"):
        _WEBHOOK_SECRET = data["secret"]
    return data


def webhook_secret() -> str:
    """The HMAC secret for verifying webhook signatures."""
    return _WEBHOOK_SECRET or os.getenv("WEBHOOK_SECRET", "").strip()
