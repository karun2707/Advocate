"""Pure helpers for the care record: profile context and weekly digest."""
from datetime import datetime, timezone


def format_profile_context(profile) -> str:
    """Turn a CareProfile into one compact context line for LLM prompts."""
    parts: list[str] = []
    if profile.patient_name:
        parts.append(f"Patient: {profile.patient_name}")
    if profile.plan:
        parts.append(f"Plan: {profile.plan}")
    if profile.doctor:
        parts.append(f"Doctor: {profile.doctor}")
    if profile.pharmacy:
        parts.append(f"Pharmacy: {profile.pharmacy}")
    if profile.medications:
        parts.append("Medications: " + ", ".join(profile.medications))
    if profile.notes:
        parts.append(f"Notes: {profile.notes}")
    return " · ".join(parts)


def build_weekly_summary(drafts, messages, tasks, events) -> dict:
    """Plain-language status digest built only from current app state."""
    now = datetime.now(timezone.utc).isoformat()
    pending = [d for d in drafts if d.status.value == "pending_approval"]
    sent = [d for d in drafts if d.status.value == "sent"]
    replies = [m for m in messages if m.status.value in ("sent", "needs_human")]
    urgent = [m for m in messages if m.status.value == "urgent"]
    blocked = [m for m in messages if m.status.value == "blocked"]
    open_tasks = [t for t in tasks if not t.done]
    done_tasks = [t for t in tasks if t.done]

    next_actions: list[str] = []
    if urgent:
        next_actions.append("Review the urgent alert: " + (urgent[-1].next_step or "contact the doctor."))
    next_actions += [t.title for t in open_tasks]
    next_actions += [f"Review and approve: {d.summary}" for d in pending]
    next_actions = next_actions[:6]

    counts = {
        "pending": len(pending),
        "sent": len(sent),
        "replies": len(replies),
        "urgent": len(urgent),
        "blocked": len(blocked),
        "open_tasks": len(open_tasks),
        "done_tasks": len(done_tasks),
        "events": len(events),
    }
    if urgent:
        headline = f"There is {len(urgent)} urgent alert that needs your attention now."
    elif pending or open_tasks:
        bits = []
        if pending:
            bits.append(f"{len(pending)} draft{'s' if len(pending) != 1 else ''} to approve")
        if open_tasks:
            bits.append(f"{len(open_tasks)} open task{'s' if len(open_tasks) != 1 else ''}")
        headline = "You have " + " and ".join(bits) + "."
    else:
        headline = "Nothing needs you right now. Advocate is watching the inbox."

    lines = [
        "ADVOCATE — WEEKLY SUMMARY",
        f"Generated: {now}",
        "",
        headline,
        "",
        "Counts:",
        f"- Pending approval: {counts['pending']}",
        f"- Sent: {counts['sent']}",
        f"- Replies: {counts['replies']} (urgent: {counts['urgent']})",
        f"- Blocked: {counts['blocked']}",
        f"- Tasks: {counts['open_tasks']} open, {counts['done_tasks']} done",
        "",
        "Next actions:",
    ]
    if next_actions:
        lines += [f"- {a}" for a in next_actions]
    else:
        lines.append("None.")
    return {
        "generated_at": now,
        "counts": counts,
        "headline": headline,
        "next_actions": next_actions,
        "text": "\n".join(lines) + "\n",
    }
