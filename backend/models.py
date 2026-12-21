"""Pydantic data models + the shared MessageStatus enum.

Storage is in-memory (module-level dicts in agent.py) for the hackathon.
Each model maps directly to a table later — Pydantic already defines the
schema, so swapping to SQLite post-demo changes only the storage layer.
"""
from enum import Enum

from pydantic import BaseModel


class MessageStatus(str, Enum):
    """Shared across DraftEmail and InboundMessage.

    The frontend uses `status` to decide which dashboard section renders a
    card, so one consistent enum keeps that routing a simple switch.
    """

    PENDING_APPROVAL = "pending_approval"  # draft awaiting caregiver approval
    SENT = "sent"  # outbound sent, OR inbound reply processed normally
    BLOCKED = "blocked"  # inbound blocked by the security layer
    NEEDS_HUMAN = "needs_human"  # inbound flagged ai:needs-human
    URGENT = "urgent"  # inbound triggered the urgency escalation rule


class Goal(BaseModel):
    id: str
    description: str
    patient_context: str = ""
    created_at: str  # ISO 8601, UTC


class DraftEmail(BaseModel):
    id: str
    goal_id: str
    to: str
    subject: str
    body: str
    summary: str  # one-sentence plain-English description for the caregiver
    status: MessageStatus = MessageStatus.PENDING_APPROVAL


class InboundMessage(BaseModel):
    id: str
    agentboxd_message_id: str  # Agentboxd's ID — dedup + mark_read
    from_address: str
    subject: str
    plain_summary: str | None = None  # null if blocked / not yet processed
    action_needed: bool | None = None
    next_step: str | None = None  # one short plain-English step for the caregiver
    blocked_reason: str | None = None  # "ai:injection-risk" / "ai:phishing"
    status: MessageStatus
    raw_body: str | None = None  # only for URGENT / NEEDS_HUMAN (original text)
    created_at: str = ""  # ISO 8601 UTC — lets the frontend sort newest-first


class ActivityEvent(BaseModel):
    id: str
    kind: str  # goal | draft | approval | reply | urgent | blocked | security
    title: str
    detail: str = ""
    created_at: str = ""
