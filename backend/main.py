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
from pydantic import BaseModel

from . import agent, agentboxd_client

app = FastAPI(title="Advocate")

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
    # Fail to start if the inbox can't be established — a backend without a
    # working inbox is not Advocate.
    inbox = agentboxd_client.get_or_create_inbox()
    agent.set_inbox(inbox["id"])
    threading.Thread(target=_poll_loop, daemon=True).start()


class GoalRequest(BaseModel):
    description: str
    patient_context: str = ""


@app.post("/api/goals")
def create_goal(req: GoalRequest):
    try:
        drafts = agent.process_goal(req.description, req.patient_context)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"drafts": [d.model_dump() for d in drafts]}


@app.get("/api/drafts")
def list_drafts():
    # Returns ALL drafts; the frontend filters by status for each section.
    return {"drafts": [d.model_dump() for d in agent.get_all_drafts()]}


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
    if draft_id not in agent._drafts:
        raise HTTPException(status_code=404, detail="Draft not found")
    del agent._drafts[draft_id]
    return {"deleted": draft_id}


@app.get("/api/inbox")
def list_inbox():
    return {"messages": [m.model_dump() for m in agent.get_all_inbound()]}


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
    """HMAC-SHA256 verification over the RAW body bytes (constant-time).

    ⚠️ Verify the exact header name + algorithm against Agentboxd docs.
    Skipped in dev when WEBHOOK_SECRET is not set.
    """
    secret = os.getenv("WEBHOOK_SECRET", "")
    if not secret:
        return True
    sig = (
        request.headers.get("X-Agentboxd-Signature")
        or request.headers.get("X-Webhook-Signature")
        or ""
    )
    if sig.startswith("sha256="):
        sig = sig[len("sha256="):]
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


@app.post("/webhooks/agentboxd")
async def webhook(request: Request):
    """Agentboxd pushes inbound events here (Phase 3).

    Always returns 200 (except a bad signature) so Agentboxd doesn't retry.
    Only message.enriched is routed — it fires after AI scoring, with labels.
    """
    raw_body = await request.body()  # raw bytes BEFORE any JSON parsing

    if not _verify_signature(request, raw_body):
        print("Webhook signature verification failed — possible spoofed request")
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = json.loads(raw_body) if raw_body else {}
    event = payload.get("event")

    if event == "message.enriched":
        processed = agent.handle_enriched_message(payload)
        return {"status": "processed", "id": processed.id if processed else None}
    if event == "message.received":
        print("Message received, awaiting enrichment")
    elif event == "message.released":
        msg = payload.get("data", {}).get("message", {})
        print(f"Message released from hold: {msg.get('id')}")
    else:
        print(f"Unhandled event type: {event}")
    return {"event": event, "status": "acknowledged"}
