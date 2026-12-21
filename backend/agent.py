"""Core agent logic. main.py handles HTTP only; the "brain" lives here.

State is held in two module-level dicts (in-memory for the hackathon):
  _drafts:  draft_id -> DraftEmail
  _inbound: message_id -> InboundMessage
Data resets on restart — accepted tradeoff for a 5-day demo.

Phase 2: full agent loop — goal->draft, approval gate, reply polling,
translation pipeline, suggested follow-up drafts.
Phase 3 adds: security label gate in handle_inbound (stubbed below).
"""
import json
import uuid
from datetime import datetime, timezone

from . import agentboxd_client, llm, prompts
from .models import DraftEmail, Goal, InboundMessage, MessageStatus

_drafts: dict[str, DraftEmail] = {}
_inbound: dict[str, InboundMessage] = {}
_processed_ids: set[str] = set()  # belt-and-suspenders dedup (mark_read can fail)

INBOX_ID: str | None = None  # set once at startup via set_inbox()
INBOX_ADDRESS: str | None = None


def set_inbox(inbox_id: str, address: str | None = None) -> None:
    global INBOX_ID, INBOX_ADDRESS
    INBOX_ID = inbox_id
    INBOX_ADDRESS = address


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# --- 2.1 goal -> draft pipeline ----------------------------------------------
def process_goal(description: str, patient_context: str = "") -> list[DraftEmail]:
    # Input validation — before spending an LLM call.
    if not description or not description.strip():
        raise ValueError("Goal description cannot be empty")
    if len(description) > 2000:
        raise ValueError("Goal description too long — please summarize")
    if not patient_context or not patient_context.strip():
        patient_context = "No additional context provided"
    elif len(patient_context) > 1000:
        patient_context = patient_context[:1000]

    goal = Goal(
        id=str(uuid.uuid4()),
        description=description,
        patient_context=patient_context,
        created_at=_now(),
    )
    prompt = prompts.DRAFT_EMAIL_PROMPT.format(
        goal=description, patient_context=patient_context
    )
    raw = llm.chat(prompts.ADVOCATE_SYSTEM_PROMPT, [{"role": "user", "content": prompt}])

    # Case 4 — non-JSON response.
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        print(f"LLM non-JSON response (first 500 chars): {raw[:500]}")
        raise ValueError("Could not parse LLM response as JSON")

    # Case 3 — uncertainty flag. The safety valve, not an error.
    if isinstance(parsed, dict) and parsed.get("uncertain") is True:
        raise ValueError(parsed.get("question", "Advocate needs more information"))

    # Cases 1 & 2 — single draft object, or a list (pharmacy + doctor).
    drafts_data = parsed if isinstance(parsed, list) else [parsed]

    created: list[DraftEmail] = []
    for i, d in enumerate(drafts_data, start=1):
        for field in ("summary", "to", "subject", "body"):
            if field not in d:
                raise ValueError(f"Draft {i} is missing required field: {field}")
        if "@" not in d["to"]:
            raise ValueError(f"Draft {i} has an invalid recipient address: {d['to']}")
        draft = DraftEmail(
            id=str(uuid.uuid4()),
            goal_id=goal.id,  # all drafts from one goal share a goal_id
            to=d["to"],
            subject=d["subject"],
            body=d["body"],
            summary=d["summary"],
        )
        _drafts[draft.id] = draft
        created.append(draft)
    return created


def get_all_drafts() -> list[DraftEmail]:
    return list(_drafts.values())


# --- 2.2 human approval gate -------------------------------------------------
def approve_draft(draft_id: str) -> DraftEmail:
    draft = _drafts.get(draft_id)
    if not draft:
        raise ValueError(f"Draft not found: {draft_id}")
    # Handles the double-click race at the data layer.
    if draft.status != MessageStatus.PENDING_APPROVAL:
        raise ValueError(
            f"Draft {draft_id} is not in pending state — current: {draft.status.value}"
        )
    # On ANY send failure we do NOT update status — the draft stays pending,
    # so the caregiver is never uncertain about whether the email went out.
    try:
        agentboxd_client.send_email(
            INBOX_ID,
            draft.to,
            draft.subject,
            draft.body,
            idempotency_key=f"draft-{draft_id}-attempt-1",
        )
    except agentboxd_client.RecipientBlockedError:
        raise agentboxd_client.RecipientBlockedError(
            f"Recipient {draft.to} is not on the allowed recipients list. "
            "Add them in the Agentboxd dashboard under inbox allow-list settings."
        )
    except agentboxd_client.InboxPausedError:
        raise agentboxd_client.InboxPausedError(
            "Advocate is paused. Reactivate in the Agentboxd dashboard."
        )
    draft.status = MessageStatus.SENT
    _drafts[draft_id] = draft
    return draft


# --- 2.3 reply polling -------------------------------------------------------
def poll_new_messages() -> None:
    """Fetch unread messages from Agentboxd and process each one.

    Runs on the backend (one call per 5s regardless of browser tabs).
    Failures are logged, never fatal — the loop must stay alive.
    """
    try:
        raw_messages = agentboxd_client.get_unread_messages(INBOX_ID)
    except Exception as e:
        print(f"Poll error: {e}")
        return

    for raw in raw_messages:
        if not isinstance(raw, dict):
            continue
        raw_id = raw.get("id")
        try:
            route_inbound(raw)  # dedups and applies the security gate
        except Exception as e:
            print(f"handle_inbound error for {raw_id}: {e}")
            continue
        if raw_id:
            try:
                agentboxd_client.mark_read(INBOX_ID, raw_id)
            except Exception as e:
                print(f"mark_read warning for {raw_id}: {e}")


# --- field extraction helpers ------------------------------------------------
def _extract_sender(raw: dict) -> str:
    frm = raw.get("from", "")
    if isinstance(frm, dict):
        return frm.get("address") or frm.get("email") or str(frm)
    return str(frm)


def _extract_body(raw: dict) -> str | None:
    # Priority: extracted_text (new part only, no quoted history) -> text -> html.
    for key in ("extracted_text", "text", "html", "body"):
        val = raw.get(key)
        if val:
            return val
    return None


# --- 2.4 reply -> translation pipeline ---------------------------------------
def handle_inbound(raw_message: dict) -> InboundMessage | None:
    agentboxd_id = raw_message.get("id") or str(uuid.uuid4())

    # Deduplication contract — before the LLM call.
    if agentboxd_id in _processed_ids:
        return None

    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    body = _extract_body(raw_message)
    msg_id = str(uuid.uuid4())

    # No text content -> cannot translate; route to a human.
    if body is None:
        print(f"No text content in message {agentboxd_id}")
        inbound = InboundMessage(
            id=msg_id,
            agentboxd_message_id=agentboxd_id,
            from_address=sender,
            subject=subject,
            plain_summary="Could not automatically translate this reply — please review manually.",
            action_needed=True,
            status=MessageStatus.NEEDS_HUMAN,
                    created_at=_now(),
        )
        _inbound[msg_id] = inbound
        _processed_ids.add(agentboxd_id)
        return inbound

    prompt = prompts.TRANSLATE_REPLY_PROMPT.format(
        sender=sender, subject=subject, body=body
    )
    raw_llm = llm.chat(prompts.ADVOCATE_SYSTEM_PROMPT, [{"role": "user", "content": prompt}])

    # Case 4 — non-JSON: store as NEEDS_HUMAN, don't crash the poll loop.
    try:
        parsed = json.loads(raw_llm)
    except json.JSONDecodeError:
        print(f"Translation non-JSON (first 500 chars): {raw_llm[:500]}")
        inbound = InboundMessage(
            id=msg_id,
            agentboxd_message_id=agentboxd_id,
            from_address=sender,
            subject=subject,
            plain_summary="Could not automatically translate this reply — please review manually.",
            action_needed=True,
            status=MessageStatus.NEEDS_HUMAN,
                    created_at=_now(),
        )
        _inbound[msg_id] = inbound
        _processed_ids.add(agentboxd_id)
        return inbound

    # Case 2 — URGENT. Checked FIRST, before any other field, so an urgent
    # response can never slip through as a normal reply or a parse error.
    if parsed.get("urgent") is True:
        inbound = InboundMessage(
            id=msg_id,
            agentboxd_message_id=agentboxd_id,
            from_address=sender,
            subject=subject,
            plain_summary=parsed.get("escalation_message", ""),
            raw_body=parsed.get("raw_content", ""),  # verbatim, never summarized
            action_needed=True,
            status=MessageStatus.URGENT,
                    created_at=_now(),
        )
        _inbound[msg_id] = inbound
        _processed_ids.add(agentboxd_id)
        return inbound

    # Cases 1 & 3 — normal reply.
    action_needed = bool(parsed.get("action_needed"))
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id,
        from_address=sender,
        subject=subject,
        plain_summary=parsed.get("plain_summary", ""),
        action_needed=action_needed,
        status=MessageStatus.NEEDS_HUMAN if action_needed else MessageStatus.SENT,
                created_at=_now(),
        )
    _inbound[msg_id] = inbound
    _processed_ids.add(agentboxd_id)

    # Case 3 — suggested follow-up draft (loops back to the approval queue).
    # Never draft a reply to an auto-responder (two bots would loop forever).
    labels = [l.lower() for l in _extract_labels(raw_message)]
    suggested = parsed.get("suggested_draft")
    if suggested and "ai:auto-reply" not in labels:
        create_suggested_follow_up(suggested, msg_id)

    return inbound


def get_all_inbound() -> list[InboundMessage]:
    return list(_inbound.values())


# --- 3.3 security routing (webhook path) -------------------------------------
def _extract_message(payload: dict) -> dict:
    """Pull the message object out of a webhook payload.

    Handles full payloads (data.message), envelope payloads (data.message_id
    + metadata) and legacy test payloads (payload.message).
    """
    data = payload.get("data") or {}
    msg = data.get("message") or payload.get("message")
    if msg:
        return msg
    if data.get("message_id"):
        return {"id": data["message_id"], **{k: data.get(k) for k in ("from", "subject", "labels") if k in data}}
    return payload


def _extract_labels(raw: dict) -> list[str]:
    """Normalize the labels array to a list of strings.

    Labels may arrive as plain strings or as objects with a "name" field.
    """
    names = []
    for label in raw.get("labels", []) or []:
        if isinstance(label, dict):
            names.append(label.get("name", ""))
        else:
            names.append(str(label))
    return names


def handle_enriched_message(payload: dict) -> InboundMessage | None:
    """Route one enriched message by its Agentboxd security labels.

    This is the Phase 3 gate that sits BEFORE handle_inbound(). The most
    severe outcome wins. Blocked content is never passed to the LLM.
    """
    raw_message = _extract_message(payload)
    labels = _extract_labels(raw_message)
    agentboxd_id = raw_message.get("id") or raw_message.get("message_id")
    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    print(f"Enriched message received: id={agentboxd_id}, from={sender}, labels={labels}")
    return route_inbound(raw_message)


def route_inbound(raw_message: dict) -> InboundMessage | None:
    """Single security gate used by BOTH the webhook and the polling path.

    Order matters — most severe outcome first:
      1. hostile label or withheld/held mail -> block (body never read)
      2. ai:needs-human, pending, unscreened, or unscored -> human review
      3. clean, scored mail -> translation pipeline
    """
    agentboxd_id = raw_message.get("id") or raw_message.get("message_id")
    if agentboxd_id and agentboxd_id in _processed_ids:
        print(f"Duplicate delivery for {agentboxd_id} — skipping")
        return None

    labels = [str(l).lower() for l in _extract_labels(raw_message)]
    screening = raw_message.get("screening")
    screening = screening if isinstance(screening, dict) else {}
    state = str(screening.get("state") or "").lower()
    withheld = raw_message.get("withheld")

    # 1. Hostile or held mail: hard block, body never extracted.
    if "local:injection-risk" in labels:
        return block_message(raw_message, "local:injection-risk")
    if "ai:injection-risk" in labels:
        return block_message(raw_message, "ai:injection-risk")
    if "ai:phishing" in labels or "dmarc-fail" in labels:
        return block_message(raw_message, "ai:phishing")
    if withheld or state == "held":
        return block_message(raw_message, "ai:phishing")

    # 2. Needs a person, or the security check did not finish/run.
    if "ai:needs-human" in labels:
        return queue_for_human_review(raw_message)
    if state == "pending" or "unscreened" in labels:
        return queue_for_human_review(raw_message)
    # Released mail was cleared by a person — process it even if unscored.
    if state != "released":
        if screening.get("reason") in ("ai_off", "not_available"):
            return queue_for_human_review(raw_message)
        ai = raw_message.get("ai")
        if isinstance(ai, dict) and not ai.get("enriched_at"):
            return queue_for_human_review(raw_message)

    # 3. Clean and scored: translate.
    return handle_inbound(raw_message)


def block_message(raw_message: dict, reason: str) -> InboundMessage:
    """Hard block. The body is deliberately NEVER extracted or stored."""
    msg_id = str(uuid.uuid4())
    agentboxd_id = raw_message.get("id")
    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    # NOTE: body/text/html are intentionally not read here. The entire point
    # is that the content never reaches application code.
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id or msg_id,
        from_address=sender,
        subject=subject,
        plain_summary=None,
        blocked_reason=reason,
        status=MessageStatus.BLOCKED,
        raw_body=None,  # explicitly null — body never stored
        created_at=_now(),
    )
    _inbound[msg_id] = inbound
    if agentboxd_id:
        _processed_ids.add(agentboxd_id)
        try:
            agentboxd_client.mark_read(INBOX_ID, agentboxd_id)
        except Exception as e:
            print(f"mark_read warning for {agentboxd_id}: {e}")
    print(f"BLOCKED: message {agentboxd_id} from {sender} — reason: {reason}")
    print(f"Subject: {subject}")
    print("Agent never saw content.")
    return inbound


def queue_for_human_review(raw_message: dict) -> InboundMessage:
    """Soft block. Legitimate but sensitive — caregiver reads the original."""
    msg_id = str(uuid.uuid4())
    agentboxd_id = raw_message.get("id")
    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    body = _extract_body(raw_message)
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id,
        from_address=sender,
        subject=subject,
        plain_summary=(
            "⚠️ Advocate flagged this message for human review. "
            "The agent did not auto-process it."
        ),
        raw_body=body,  # caregiver reads the original (not an AI translation)
        action_needed=True,
        status=MessageStatus.NEEDS_HUMAN,
        blocked_reason=None,
                created_at=_now(),
        )
    _inbound[msg_id] = inbound
    if agentboxd_id:
        _processed_ids.add(agentboxd_id)
        try:
            agentboxd_client.mark_read(INBOX_ID, agentboxd_id)
        except Exception as e:
            print(f"mark_read warning for {agentboxd_id}: {e}")
    print(f"NEEDS HUMAN: message {agentboxd_id} from {sender} queued for review")
    return inbound


# --- 2.5 suggested follow-up draft -------------------------------------------
def create_suggested_follow_up(
    suggested_description: str, source_message_id: str
) -> list[DraftEmail]:
    print(f"Creating suggested follow-up based on message {source_message_id}")
    goal_description = (
        f"SUGGESTED FOLLOW-UP (based on a reply received):\n{suggested_description}"
    )
    try:
        drafts = process_goal(goal_description, "")
    except Exception as e:
        # A failed follow-up suggestion is not fatal — the reply is still stored
        # and the caregiver can type a new goal manually.
        print(f"Could not auto-create suggested follow-up: {e}")
        return []
    for d in drafts:
        d.summary = d.summary + " (Suggested follow-up — review before sending)"
    return drafts
