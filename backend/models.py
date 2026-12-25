"""Pydantic data models + the shared MessageStatus enum.

State lives in agent.py collections and is snapshotted to data/state.json
when persistence is enabled. Each model is a clean row shape, so moving to
SQLite later changes only the storage layer.
"""
from enum import Enum

from pydantic import BaseModel, Field


class MessageStatus(str, Enum):
    """Shared across DraftEmail and InboundMessage."""

    PENDING_APPROVAL = "pending_approval"  # draft awaiting caregiver approval
    SENT = "sent"  # outbound sent, OR inbound reply processed normally
    BLOCKED = "blocked"  # inbound blocked by the security layer
    NEEDS_HUMAN = "needs_human"  # inbound flagged ai:needs-human
    URGENT = "urgent"  # inbound triggered the urgency escalation rule


class Goal(BaseModel):
    id: str
    description: str
    patient_context: str = ""
    goal_type: str = "auto"
    created_at: str  # ISO 8601, UTC


class DraftEmail(BaseModel):
    id: str
    goal_id: str
    to: str
    subject: str
    body: str
    summary: str  # one-sentence plain-English description for the caregiver
    status: MessageStatus = MessageStatus.PENDING_APPROVAL
    kind: str = "email"  # email | follow_up | appeal | nudge
    source_draft_id: str | None = None
    sent_at: str | None = None
    # Explainability + automated review (helper for the caregiver, not a guarantee).
    specialist: str = ""  # playbook used, e.g. "Insurance & prior authorization"
    goal_type: str = "auto"
    reasoning: list[str] = Field(default_factory=list)  # short "why this draft" bullets
    review_risk: str = "low"  # low | medium | high — from deterministic checks
    review_checks: list[dict] = Field(default_factory=list)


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
    labels: list[str] = Field(default_factory=list)  # Agentboxd security labels
    review_risk: str = "low"  # low | medium | high — attention level for the caregiver
    # Bilingual summary. "en" unless the caregiver picked Spanish.
    summary_language: str = "en"  # en | es
    summary_original: str | None = None  # English summary kept when translated


class ActivityEvent(BaseModel):
    id: str
    kind: str  # goal | draft | edit | approval | nudge | appeal | reply | urgent | blocked | security | task | profile | contact | decode
    title: str
    detail: str = ""
    created_at: str = ""
    prev_hash: str = ""
    hash: str = ""


class Task(BaseModel):
    id: str
    title: str
    detail: str = ""
    source_message_id: str | None = None
    done: bool = False
    created_at: str = ""
    completed_at: str | None = None


class CareProfile(BaseModel):
    patient_name: str = ""
    plan: str = ""
    doctor: str = ""
    pharmacy: str = ""
    medications: list[str] = Field(default_factory=list)
    notes: str = ""
    language: str = "en"  # summary language: en | es
    updated_at: str = ""


class Contact(BaseModel):
    id: str
    name: str
    role: str = "other"  # pharmacy | insurer | doctor | billing | other
    address: str
    phone: str = ""
    created_at: str = ""
