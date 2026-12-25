"""Advocate FastAPI app.

Responsibility boundary: this file configures the app, defines HTTP
endpoints, and delegates ALL logic to agent.py / agentboxd_client.py.
No agent logic, LLM calls, or Agentboxd calls live here.

Run:  uvicorn backend.main:app --host 0.0.0.0 --port 8000
"""
import hashlib
import hmac
import json
import threading
import time
from pathlib import Path

from dotenv import load_dotenv

# Load the single root-level .env BEFORE any other import reads the environment.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agent, agentboxd_client

APP_VERSION = "1.3.0"
_STARTED_AT: float | None = None

app = FastAPI(title="Advocate", version=APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],  # not "*"
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)


def _poll_loop():
    """Phase 2 reply polling (Option A): background thread, every 5 seconds.

    Runs on the backend so it's one Agentboxd call per 5s regardless of how
    many browser tabs are open. The loop body never crashes the thread.
    """
    while True:
        try:
            agent.poll_new_messages()
        except Exception as e:
            print(f"Poll loop error: {e}")
        time.sleep(5)


@app.on_event("startup")
def startup():
    global _STARTED_AT
    _STARTED_AT = time.time()
    # Fail to start if the inbox can't be established — a backend without a
    # working inbox is not Advocate.
    inbox = agentboxd_client.get_or_create_inbox()
    agent.set_inbox(inbox["id"], inbox.get("address"))
    # Load the saved care record if persistence is enabled (STATE_FILE).
    agent.restore_state()
    # Optional: auto-register the webhook when PUBLIC_URL is set (live mode).
    public_url = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
    if public_url and not agentboxd_client._demo():
        try:
            agentboxd_client.register_webhook(
                f"{public_url}/webhooks/agentboxd", inbox["id"]
            )
        except Exception as e:
            print(f"Webhook registration skipped (polling still works): {e}")
    threading.Thread(target=_poll_loop, daemon=True).start()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": APP_VERSION,
        "inbox_address": agent.INBOX_ADDRESS,
        "demo_mode": agentboxd_client._demo(),
        "uptime_seconds": round(time.time() - _STARTED_AT, 1) if _STARTED_AT else 0,
        "counts": agent.state_counts(),
    }


def _demo_tools_enabled() -> bool:
    """Demo seed/reset are available in demo mode or when DEMO_TOOLS is set."""
    return agentboxd_client._demo() or os.getenv("DEMO_TOOLS", "").lower() in (
        "1",
        "true",
        "yes",
    )


@app.get("/api/config")
def config():
    return {
        "version": APP_VERSION,
        "inbox_address": agent.INBOX_ADDRESS,
        "demo_mode": agentboxd_client._demo(),
        "demo_tools": _demo_tools_enabled(),
        "llm_provider": os.getenv("LLM_PROVIDER", "claude").lower(),
        "features": [
            "templates", "appeals", "denial_decoder", "tasks", "profile",
            "contacts", "nudges", "audit_chain", "summary", "persistence",
            "review_trace", "risk_badges", "activity_export", "digest_activity",
            "bilingual_gate",
        ],
    }


class GoalRequest(BaseModel):
    description: str
    patient_context: str = ""
    goal_type: str = "auto"


class AppealRequest(BaseModel):
    service: str
    denial_reason: str
    insurer: str = ""
    reference: str = ""
    deadline: str = ""
    patient_name: str = ""


class DenialRequest(BaseModel):
    text: str


class TaskCreateRequest(BaseModel):
    title: str
    detail: str = ""
    source_message_id: str | None = None


class TaskUpdateRequest(BaseModel):
    done: bool | None = None
    title: str | None = None


class CareProfileRequest(BaseModel):
    patient_name: str | None = None
    plan: str | None = None
    doctor: str | None = None
    pharmacy: str | None = None
    medications: list[str] | str | None = None
    notes: str | None = None
    language: str | None = None


class ContactRequest(BaseModel):
    name: str
    role: str = "other"
    address: str
    phone: str = ""


class DraftEditRequest(BaseModel):
    subject: str | None = None
    body: str | None = None
    summary: str | None = None


@app.get("/api/goals/templates")
def goal_templates():
    return {"templates": agent.get_goal_templates()}


@app.post("/api/goals")
def create_goal(req: GoalRequest):
    try:
        drafts = agent.process_goal(req.description, req.patient_context, req.goal_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"drafts": [d.model_dump() for d in drafts]}


@app.post("/api/appeals")
def create_appeal(req: AppealRequest):
    try:
        draft = agent.draft_appeal(
            service=req.service,
            denial_reason=req.denial_reason,
            insurer=req.insurer,
            reference=req.reference,
            deadline=req.deadline,
            patient_name=req.patient_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return draft.model_dump()


@app.post("/api/denials/explain")
def explain_denial(req: DenialRequest):
    try:
        return agent.explain_denial(req.text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/activity/verify")
def verify_activity():
    return agent.verify_activity()


@app.get("/api/tasks")
def list_tasks():
    return {"tasks": [t.model_dump() for t in agent.get_tasks()]}


@app.post("/api/tasks")
def create_task(req: TaskCreateRequest):
    try:
        task = agent.create_task(req.title, req.detail, req.source_message_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return task.model_dump()


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: str, req: TaskUpdateRequest):
    try:
        task = agent.update_task(task_id, done=req.done, title=req.title)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    return task.model_dump()


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: str):
    try:
        agent.delete_task(task_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": task_id}


@app.get("/api/profile")
def get_profile():
    return agent.get_profile().model_dump()


@app.put("/api/profile")
def update_profile(req: CareProfileRequest):
    try:
        profile = agent.update_profile(req.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return profile.model_dump()


@app.get("/api/contacts")
def list_contacts():
    return {"contacts": [c.model_dump() for c in agent.get_contacts()]}


@app.post("/api/contacts")
def create_contact(req: ContactRequest):
    try:
        contact = agent.add_contact(req.name, req.role, req.address, req.phone)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return contact.model_dump()


@app.delete("/api/contacts/{contact_id}")
def delete_contact(contact_id: str):
    try:
        agent.delete_contact(contact_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"deleted": contact_id}


@app.post("/api/drafts/{draft_id}/nudge")
def nudge_draft(draft_id: str):
    try:
        draft = agent.nudge_draft(draft_id)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    return draft.model_dump()


@app.get("/api/summary")
def summary():
    return agent.weekly_summary()


@app.get("/api/drafts")
def list_drafts():
    # Returns ALL drafts; the frontend filters by status for each section.
    return {"drafts": [d.model_dump() for d in agent.get_all_drafts()]}


@app.patch("/api/drafts/{draft_id}")
def edit_draft(draft_id: str, req: DraftEditRequest):
    try:
        draft = agent.edit_draft(
            draft_id, subject=req.subject, body=req.body, summary=req.summary
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return draft.model_dump()


@app.post("/api/drafts/{draft_id}/approve")
def approve_draft(draft_id: str):
    try:
        draft = agent.approve_draft(draft_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except agentboxd_client.RecipientBlockedError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except agentboxd_client.InboxPausedError as e:
        raise HTTPException(status_code=423, detail=str(e))
    return draft.model_dump()


@app.delete("/api/drafts/{draft_id}")
def delete_draft(draft_id: str):
    try:
        agent.discard_draft(draft_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {"deleted": draft_id}


@app.get("/api/inbox")
def list_inbox():
    return {"messages": [m.model_dump() for m in agent.get_all_inbound()]}


@app.get("/api/activity")
def list_activity():
    return {"events": [e.model_dump() for e in agent.get_activity()]}


@app.get("/api/activity/export")
def export_audit_log():
    """Download the structured audit record with the current chain verification."""
    return PlainTextResponse(
        json.dumps(agent.audit_export(), indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="advocate-audit-log.json"'},
    )


@app.get("/api/export")
def export_care_log():
    return PlainTextResponse(
        agent.export_care_log(),
        headers={"Content-Disposition": 'attachment; filename="advocate-care-log.txt"'},
    )


@app.post("/api/demo/seed")
def demo_seed():
    if not _demo_tools_enabled():
        raise HTTPException(status_code=403, detail="Demo tools are disabled in live mode")
    return agent.seed_demo()


@app.post("/api/demo/reset")
def demo_reset():
    if not _demo_tools_enabled():
        raise HTTPException(status_code=403, detail="Demo tools are disabled in live mode")
    agent.reset_state()
    return {"status": "reset"}


@app.post("/api/pause")
def pause():
    # A failed kill switch is a safety failure — never silently succeed.
    try:
        agentboxd_client.pause_inbox(agent.INBOX_ID)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail=(
                "Kill switch failed to activate. The inbox may still be "
                "sending. Try again or use the Agentboxd dashboard directly."
            ),
        )
    print(f"KILL SWITCH ACTIVATED — inbox {agent.INBOX_ID} paused")
    return {"status": "paused"}


def _verify_signature(request: Request, raw_body: bytes) -> bool:
    """Agentboxd webhook signature verification.

    X-Mailroom-Signature = hex(HMAC-SHA256(secret, "<timestamp>.<raw body>"))
    with X-Mailroom-Timestamp (unix seconds). Rejects timestamps >300s off.
    Skipped in dev when WEBHOOK_SECRET is not set.
    """
    secret = agentboxd_client.webhook_secret()
    if not secret:
        return True
    timestamp = request.headers.get("X-Mailroom-Timestamp", "")
    sig = request.headers.get("X-Mailroom-Signature", "")
    if not timestamp or not sig:
        return False
    try:
        if abs(time.time() - int(timestamp)) > 300:
            return False
    except ValueError:
        return False
    signed = timestamp.encode() + b"." + raw_body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


@app.post("/webhooks/agentboxd")
async def webhook(request: Request):
    """Agentboxd pushes inbound events here (Phase 3).

    Returns 200 (except a bad signature) so Agentboxd doesn't retry.
    Only message.enriched is routed — it fires after AI scoring, with labels.
    """
    raw_body = await request.body()  # raw bytes BEFORE any JSON parsing

    if not _verify_signature(request, raw_body):
        print("Webhook signature verification failed — possible spoofed request")
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = json.loads(raw_body) if raw_body else {}
    event = payload.get("type") or payload.get("event")

    if event == "message.enriched":
        # Full payload has data.message; envelope payload has data.message_id
        # only, so fetch the message (held/unscreened mail comes back with its
        # content withheld — the body never reaches the agent).
        data = payload.get("data") or {}
        if not data.get("message") and data.get("message_id"):
            msg = agentboxd_client.get_message(data["message_id"])
            if not msg:
                return {"event": event, "status": "message_unavailable"}
            msg.setdefault("from", data.get("from"))
            msg.setdefault("subject", data.get("subject"))
            if data.get("labels"):
                msg.setdefault("labels", data["labels"])
            payload = {**payload, "data": {**data, "message": msg}}
        processed = agent.handle_enriched_message(payload)
        return {"status": "processed", "id": processed.id if processed else None}
    if event == "message.received":
        print("Message received, awaiting enrichment")
    elif event == "message.released":
        data = payload.get("data", {})
        msg = data.get("message", {})
        print(f"Message released from hold: {msg.get('id') or data.get('message_id')}")
    elif event == "webhook.test":
        return {"event": event, "status": "test_ok"}
    else:
        print(f"Unhandled event type: {event}")
    return {"event": event, "status": "acknowledged"}


# Serve the built React dashboard when present (single-service deploy).
# API and webhook routes are registered above, so they take priority.
_DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _DIST_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_DIST_DIR), html=True), name="frontend")
