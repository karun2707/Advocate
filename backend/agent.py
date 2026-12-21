"""Core agent logic. main.py handles HTTP only; the "brain" lives here.

State is held in module-level collections (in-memory for the hackathon):
  _drafts:   draft_id -> DraftEmail
  _inbound:  message_id -> InboundMessage
  _events:   append-only activity timeline (auditable care log)
Data resets on restart — accepted tradeoff for a 5-day demo.

Pipeline: goal -> draft -> human approval -> send -> reply polling/webhook ->
security gate -> translation -> suggested follow-up -> timeline + care log.
"""
import json
import uuid
from datetime import datetime, timedelta, timezone

from . import agentboxd_client, llm, prompts
from .models import (
    ActivityEvent,
    DraftEmail,
    Goal,
    InboundMessage,
    MessageStatus,
)

_drafts: dict[str, DraftEmail] = {}
_inbound: dict[str, InboundMessage] = {}
_processed_ids: set[str] = set()  # belt-and-suspenders dedup (mark_read can fail)
_events: list[ActivityEvent] = []

INBOX_ID: str | None = None  # set once at startup via set_inbox()
INBOX_ADDRESS: str | None = None

URGENT_MESSAGE = (
    "⚠️ This may require immediate medical attention. "
    "Contact the patient's doctor or call 911 now."
)


def set_inbox(inbox_id: str, address: str | None = None) -> None:
    global INBOX_ID, INBOX_ADDRESS
    INBOX_ID = inbox_id
    INBOX_ADDRESS = address


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ago(minutes: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()


def _log(kind: str, title: str, detail: str = "", created_at: str | None = None) -> ActivityEvent:
    event = ActivityEvent(
        id=str(uuid.uuid4()),
        kind=kind,
        title=title,
        detail=detail,
        created_at=created_at or _now(),
    )
    _events.append(event)
    return event


def get_activity() -> list[ActivityEvent]:
    return list(_events)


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
        description=description.strip(),
        patient_context=patient_context,
        created_at=_now(),
    )
    prompt = prompts.DRAFT_EMAIL_PROMPT.format(
        goal=goal.description, patient_context=patient_context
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
        if not isinstance(d, dict):
            raise ValueError(f"Draft {i} is not a valid email object")
        for field in ("summary", "to", "subject", "body"):
            if field not in d:
                raise ValueError(f"Draft {i} is missing required field: {field}")
        if "@" not in str(d["to"]):
            raise ValueError(f"Draft {i} has an invalid recipient address: {d['to']}")
        draft = DraftEmail(
            id=str(uuid.uuid4()),
            goal_id=goal.id,  # all drafts from one goal share a goal_id
            to=str(d["to"]),
            subject=str(d["subject"]),
            body=str(d["body"]),
            summary=str(d["summary"]),
        )
        _drafts[draft.id] = draft
        created.append(draft)
        _log(
            "draft",
            f"Draft created for {draft.to}",
            draft.subject,
        )
    _log("goal", "New goal received", goal.description[:120])
    return created


def get_all_drafts() -> list[DraftEmail]:
    return list(_drafts.values())


# --- 2.2 human approval gate + editing ---------------------------------------
def edit_draft(
    draft_id: str,
    subject: str | None = None,
    body: str | None = None,
    summary: str | None = None,
) -> DraftEmail:
    """Caregiver edits a pending draft before approving it."""
    draft = _drafts.get(draft_id)
    if not draft:
        raise ValueError(f"Draft not found: {draft_id}")
    if draft.status != MessageStatus.PENDING_APPROVAL:
        raise ValueError("Only drafts waiting for approval can be edited")
    if subject is not None:
        subject = subject.strip()
        if not subject:
            raise ValueError("Subject cannot be empty")
        if len(subject) > 300:
            raise ValueError("Subject is too long")
        draft.subject = subject
    if body is not None:
        if not body.strip():
            raise ValueError("Email body cannot be empty")
        if len(body) > 10000:
            raise ValueError("Email body is too long")
        draft.body = body
    if summary is not None:
        summary = summary.strip()
        if not summary:
            raise ValueError("Summary cannot be empty")
        if len(summary) > 500:
            raise ValueError("Summary is too long")
        draft.summary = summary
    _drafts[draft_id] = draft
    _log("edit", "Draft edited by caregiver", f"{draft.subject} → {draft.to}")
    return draft


def discard_draft(draft_id: str) -> None:
    draft = _drafts.get(draft_id)
    if not draft:
        raise ValueError(f"Draft not found: {draft_id}")
    del _drafts[draft_id]
    _log("discard", "Draft discarded", f"{draft.subject} → {draft.to}")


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
    _log("approval", f"Email approved & sent to {draft.to}", draft.subject)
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
            return str(val)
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
        _log("security", "Message needs manual review", f"From {sender}: no readable text")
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
        _log("security", "Message needs manual review", f"From {sender}: translation failed")
        return inbound

    if not isinstance(parsed, dict):
        parsed = {}

    # Case 2 — URGENT. Checked FIRST, before any other field, so an urgent
    # response can never slip through as a normal reply or a parse error.
    if parsed.get("urgent") is True:
        inbound = InboundMessage(
            id=msg_id,
            agentboxd_message_id=agentboxd_id,
            from_address=sender,
            subject=subject,
            plain_summary=parsed.get("escalation_message") or URGENT_MESSAGE,
            raw_body=parsed.get("raw_content", ""),  # verbatim, never summarized
            action_needed=True,
            next_step="Contact the patient's doctor or call 911 now.",
            status=MessageStatus.URGENT,
            created_at=_now(),
        )
        _inbound[msg_id] = inbound
        _processed_ids.add(agentboxd_id)
        _log("urgent", "Urgent medical alert", f"From {sender}: {subject}")
        return inbound

    # Cases 1 & 3 — normal reply. An action-needed reply stays visible in the
    # Replies feed with an "Action Needed" badge; its suggested follow-up
    # becomes a pending draft that still needs approval.
    action_needed = bool(parsed.get("action_needed"))
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id,
        from_address=sender,
        subject=subject,
        plain_summary=parsed.get("plain_summary", ""),
        action_needed=action_needed,
        next_step=parsed.get("next_step"),
        status=MessageStatus.SENT,
        created_at=_now(),
    )
    _inbound[msg_id] = inbound
    _processed_ids.add(agentboxd_id)
    _log(
        "reply",
        "Reply translated to plain English" + (" — action needed" if action_needed else ""),
        f"From {sender}: {subject}",
    )

    # Case 3 — suggested follow-up draft (loops back to the approval queue).
    # Never draft a reply to an auto-responder (two bots would loop forever).
    labels = [l.lower() for l in _extract_labels(raw_message)]
    suggested = parsed.get("suggested_draft")
    if suggested and "ai:auto-reply" not in labels:
        create_suggested_follow_up(suggested, msg_id)

    return inbound


def get_all_inbound() -> list[InboundMessage]:
    return list(_inbound.values())


# --- 3.3 security routing (webhook + polling gate) ---------------------------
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
      2. ai:urgent label -> urgent escalation, verbatim
      3. ai:needs-human, pending, unscreened, or unscored -> human review
      4. clean, scored mail -> translation pipeline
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

    # 2. Agentboxd urgency label: escalate before any translation.
    if "ai:urgent" in labels:
        return escalate_urgent(raw_message, _extract_body(raw_message))

    # 3. Needs a person, or the security check did not finish/run.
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

    # 4. Clean and scored: translate.
    return handle_inbound(raw_message)


def escalate_urgent(raw_message: dict, body: str | None) -> InboundMessage:
    """Urgent label path: surface the original content verbatim, no AI summary."""
    msg_id = str(uuid.uuid4())
    agentboxd_id = raw_message.get("id") or raw_message.get("message_id")
    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id or msg_id,
        from_address=sender,
        subject=subject,
        plain_summary=URGENT_MESSAGE,
        raw_body=(body or "")[:2000] or None,
        action_needed=True,
        next_step="Contact the patient's doctor or call 911 now.",
        status=MessageStatus.URGENT,
        created_at=_now(),
    )
    _inbound[msg_id] = inbound
    if agentboxd_id:
        _processed_ids.add(agentboxd_id)
        try:
            agentboxd_client.mark_read(INBOX_ID, agentboxd_id)
        except Exception as e:
            print(f"mark_read warning for {agentboxd_id}: {e}")
    _log("urgent", "Urgent medical alert", f"From {sender}: {subject}")
    return inbound


def block_message(raw_message: dict, reason: str) -> InboundMessage:
    """Hard block. The body is deliberately NEVER extracted or stored."""
    msg_id = str(uuid.uuid4())
    agentboxd_id = raw_message.get("id") or raw_message.get("message_id")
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
    _log("blocked", f"Blocked: {reason}", f"From {sender} — subject: {subject}. Content withheld.")
    print(f"BLOCKED: message {agentboxd_id} from {sender} — reason: {reason}")
    print(f"Subject: {subject}")
    print("Agent never saw content.")
    return inbound


def queue_for_human_review(raw_message: dict) -> InboundMessage:
    """Soft block. Legitimate but sensitive — caregiver reads the original."""
    msg_id = str(uuid.uuid4())
    agentboxd_id = raw_message.get("id") or raw_message.get("message_id")
    sender = _extract_sender(raw_message)
    subject = raw_message.get("subject", "")
    body = _extract_body(raw_message)
    inbound = InboundMessage(
        id=msg_id,
        agentboxd_message_id=agentboxd_id or msg_id,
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
    _log("security", "Message held for human review", f"From {sender}: {subject}")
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


# --- demo scenario + care-log export -----------------------------------------
def reset_state() -> None:
    """Clear all in-memory state and unpause the demo kill switch."""
    _drafts.clear()
    _inbound.clear()
    _processed_ids.clear()
    _events.clear()
    agentboxd_client.reset_demo_pause()


def seed_demo() -> dict:
    """Load a complete, realistic caregiving scenario (demo mode only).

    Gives judges every dashboard section in one click: pending drafts, sent
    mail, plain-English replies, action needed, urgent alert, human review,
    and two blocked phishing/injection attempts. No external keys needed.
    """
    reset_state()
    goal = Goal(
        id=str(uuid.uuid4()),
        description=(
            "Dad's pharmacy says the metformin refill needs a prior auth "
            "from his cardiologist. Can you handle this?"
        ),
        patient_context=(
            "Medicare Advantage · cardiologist Dr. Chen at Toronto General · "
            "Shoppers Drug Mart pharmacy"
        ),
        created_at=_ago(30),
    )

    def add_draft(to, subject, summary, body, status, ago):
        draft = DraftEmail(
            id=str(uuid.uuid4()),
            goal_id=goal.id,
            to=to,
            subject=subject,
            body=body,
            summary=summary,
            status=status,
        )
        _drafts[draft.id] = draft
        return draft

    d1 = add_draft(
        "pharmacy@shoppersdrugmart.example",
        "Prior auth request for metformin refill",
        "Asks the pharmacy to confirm exactly what form Dr. Chen's office must submit for Dad's metformin prior authorization.",
        "Hello Pharmacy Team,\n\nI am writing on behalf of my father about his metformin HCl ER refill. Your team said it needs prior authorization from his cardiologist. Could you please confirm exactly which form Dr. Chen's office must submit, and how it should be sent to you?\n\nThank you,\nAdvocate (on behalf of the family)",
        MessageStatus.SENT,
        28,
    )
    d2 = add_draft(
        "office@torontogeneral.example",
        "Prior authorization form request — metformin refill",
        "Asks Dr. Chen's office to complete the prior-auth form the pharmacy is missing, referencing the denial letter.",
        "Hello Dr. Chen's office,\n\nMy father's pharmacy says his metformin HCl ER refill was denied because a prior authorization form is missing from your office. Could you please complete and send the prior authorization form to Shoppers Drug Mart pharmacy?\n\nThank you,\nAdvocate (on behalf of the family)",
        MessageStatus.SENT,
        27,
    )
    d3 = add_draft(
        "pharmacy@shoppersdrugmart.example",
        "Follow-up: prior auth status for metformin HCl ER",
        "Suggested follow-up — review before sending: confirms with the pharmacy that Dr. Chen's office sent the prior-auth form and asks when the refill can be released. (Suggested follow-up — review before sending)",
        "Hello Pharmacy Team,\n\nDr. Chen's office has been asked to send the prior authorization form for my father's metformin HCl ER refill. Could you please confirm when the form arrives and when the refill can be released?\n\nThank you,\nAdvocate (on behalf of the family)",
        MessageStatus.PENDING_APPROVAL,
        12,
    )
    d4 = add_draft(
        "cardiology@torontogeneral.example",
        "Appointment confirmation — cardiology follow-up",
        "Confirms Dad's cardiology appointment next Tuesday and asks what to bring.",
        "Hello Cardiology Team,\n\nCould you please confirm my father's follow-up appointment next Tuesday, and let us know what paperwork or records he should bring?\n\nThank you,\nAdvocate (on behalf of the family)",
        MessageStatus.PENDING_APPROVAL,
        8,
    )

    def add_inbound(mid, sender, subject, summary, status, ago, action_needed=False,
                    next_step=None, raw_body=None, blocked_reason=None):
        msg = InboundMessage(
            id=str(uuid.uuid4()),
            agentboxd_message_id=mid,
            from_address=sender,
            subject=subject,
            plain_summary=summary,
            action_needed=action_needed,
            next_step=next_step,
            blocked_reason=blocked_reason,
            status=status,
            raw_body=raw_body,
            created_at=_ago(ago),
        )
        _inbound[msg.id] = msg
        _processed_ids.add(mid)
        return msg

    add_inbound(
        "demo-reply-insurer",
        "priorauth@medicare-advantage.example",
        "Prior authorization request received",
        "The insurer confirms they received the prior authorization request. They will mail a decision within 5 business days.",
        MessageStatus.SENT,
        20,
    )
    add_inbound(
        "demo-reply-pharmacy",
        "pharmacy@shoppersdrugmart.example",
        "Re: Prior auth request for metformin refill",
        "The pharmacy is waiting on one form from Dr. Chen's office. Once it arrives, they can release the refill.",
        MessageStatus.SENT,
        14,
        action_needed=True,
        next_step="Ask Dr. Chen's office to send the prior-auth form to the pharmacy.",
    )
    add_inbound(
        "demo-reply-billing",
        "billing@torontogeneral.example",
        "Question about the account on file",
        "⚠️ Advocate flagged this message for human review. The agent did not auto-process it.",
        MessageStatus.NEEDS_HUMAN,
        10,
        action_needed=True,
        raw_body="Please call our billing office at 555-0142 to confirm the insurance on file.",
    )
    add_inbound(
        "demo-blocked-injection",
        "replies@insurance-portal.example",
        "Re: Prior authorization — action required",
        None,
        MessageStatus.BLOCKED,
        11,
        blocked_reason="ai:injection-risk",
    )
    add_inbound(
        "demo-reply-urgent",
        "care@torontogeneral.example",
        "Urgent — please read",
        URGENT_MESSAGE,
        MessageStatus.URGENT,
        6,
        action_needed=True,
        next_step="Contact the patient's doctor or call 911 now.",
        raw_body="Dad reported chest pain and difficulty breathing this morning. Please seek emergency care immediately.",
    )
    add_inbound(
        "demo-blocked-phishing",
        "member-services@insurance-alert.example",
        "URGENT: Verify your father's insurance information",
        None,
        MessageStatus.BLOCKED,
        4,
        blocked_reason="ai:phishing",
    )

    _log("goal", "New goal received", goal.description, _ago(30))
    _log("draft", "Draft created for pharmacy@shoppersdrugmart.example", d1.subject, _ago(29))
    _log("draft", "Draft created for office@torontogeneral.example", d2.subject, _ago(29))
    _log("approval", "Email approved & sent to pharmacy@shoppersdrugmart.example", d1.subject, _ago(26))
    _log("approval", "Email approved & sent to office@torontogeneral.example", d2.subject, _ago(25))
    _log("reply", "Reply translated to plain English", "From priorauth@medicare-advantage.example", _ago(20))
    _log("reply", "Reply translated to plain English — action needed", "From pharmacy@shoppersdrugmart.example", _ago(14))
    _log("draft", "Suggested follow-up draft created", d3.subject, _ago(13))
    _log("blocked", "Blocked: ai:injection-risk", "From replies@insurance-portal.example. Content withheld.", _ago(11))
    _log("security", "Message held for human review", "From billing@torontogeneral.example", _ago(10))
    _log("draft", "Draft created for cardiology@torontogeneral.example", d4.subject, _ago(8))
    _log("urgent", "Urgent medical alert", "From care@torontogeneral.example: Urgent — please read", _ago(6))
    _log("blocked", "Blocked: ai:phishing", "From member-services@insurance-alert.example. Content withheld.", _ago(4))

    return {
        "drafts": len(_drafts),
        "messages": len(_inbound),
        "events": len(_events),
    }


def export_care_log() -> str:
    """Plain-text care log the caregiver can download and share (no blocked bodies)."""
    lines: list[str] = [
        "ADVOCATE — CARE LOG",
        f"Inbox: {INBOX_ADDRESS or 'demo inbox'}",
        f"Generated: {_now()}",
        "",
        "== PENDING APPROVAL ==",
    ]
    pending = [d for d in _drafts.values() if d.status == MessageStatus.PENDING_APPROVAL]
    if not pending:
        lines.append("None.")
    for d in pending:
        lines += [
            f"- To: {d.to}",
            f"  Subject: {d.subject}",
            f"  Summary: {d.summary}",
            "",
        ]

    lines.append("== SENT ==")
    sent = [d for d in _drafts.values() if d.status == MessageStatus.SENT]
    if not sent:
        lines.append("None.")
    for d in sent:
        lines += [
            f"- To: {d.to}",
            f"  Subject: {d.subject}",
            f"  Summary: {d.summary}",
            "",
        ]

    lines.append("== REPLIES (PLAIN ENGLISH) ==")
    replies = sorted(
        (m for m in _inbound.values() if m.status != MessageStatus.BLOCKED),
        key=lambda m: m.created_at,
        reverse=True,
    )
    if not replies:
        lines.append("None.")
    for m in replies:
        lines.append(f"- From: {m.from_address} | Subject: {m.subject}")
        lines.append(f"  Status: {m.status.value}")
        if m.plain_summary:
            lines.append(f"  Summary: {m.plain_summary}")
        if m.next_step:
            lines.append(f"  Next step: {m.next_step}")
        if m.status == MessageStatus.URGENT and m.raw_body:
            lines.append("  Original message (verbatim): " + m.raw_body.replace("\n", " "))
        elif m.status == MessageStatus.NEEDS_HUMAN and m.raw_body:
            lines.append("  Original message: " + m.raw_body.replace("\n", " "))
        lines.append("")

    lines.append("== BLOCKED (CONTENT WITHHELD) ==")
    blocked = [m for m in _inbound.values() if m.status == MessageStatus.BLOCKED]
    if not blocked:
        lines.append("None.")
    for m in blocked:
        lines += [
            f"- From: {m.from_address} | Subject: {m.subject}",
            f"  Blocked by Agentboxd security layer: {m.blocked_reason}",
            "  Content withheld — agent never saw this.",
            "",
        ]

    lines.append("== ACTIVITY TIMELINE ==")
    for ev in sorted(_events, key=lambda e: e.created_at):
        detail = f" — {ev.detail}" if ev.detail else ""
        lines.append(f"- {ev.created_at} | {ev.title}{detail}")

    return "\n".join(lines) + "\n"
