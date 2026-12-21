"""Pure helpers for the care record: profile context and weekly digest."""
from datetime import datetime, timedelta, timezone

# Conservative, clearly labelled estimates used in the weekly digest.
# These are NOT measured outcomes and the UI says so.
ESTIMATE_MINUTES = {
    "emails_approved": 15,
    "replies_translated": 8,
    "threats_blocked": 5,
    "appeals_drafted": 30,
    "denials_decoded": 10,
    "tasks_added": 3,
}
ESTIMATE_BASIS = (
    "15 min per approved email, 8 min per translated reply, 5 min per blocked "
    "message, 30 min per appeal draft, 10 min per denial decoded, 3 min per task added."
)
ESTIMATE_NOTE = "Rough estimate, not a measured outcome."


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


def _parse_iso(value) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _format_minutes(minutes: int) -> str:
    if minutes <= 0:
        return "0 min"
    if minutes < 60:
        return f"{minutes} min"
    hours, rest = divmod(minutes, 60)
    if rest == 0:
        return f"about {hours} hr"
    return f"about {hours} hr {rest} min"


def _plural(count: int, singular: str, plural: str | None = None) -> str:
    return singular if count == 1 else (plural or singular + "s")


def build_weekly_summary(drafts, messages, tasks, events) -> dict:
    """Plain-language status digest built only from current app state.

    The activity block counts hash-chained events from the last 7 days, so the
    caregiver sees what Advocate actually did. The time figure is an explicit,
    conservative estimate with its basis printed next to it.
    """
    now_dt = datetime.now(timezone.utc)
    now = now_dt.isoformat()
    cutoff = now_dt - timedelta(days=7)
    recent_events = []
    for event in events:
        stamp = _parse_iso(getattr(event, "created_at", ""))
        if stamp is not None and stamp >= cutoff:
            recent_events.append(event)

    def count_events(kind: str, title_prefix: str | None = None) -> int:
        total = 0
        for event in recent_events:
            if getattr(event, "kind", "") != kind:
                continue
            if title_prefix and not str(getattr(event, "title", "")).startswith(title_prefix):
                continue
            total += 1
        return total

    activity = {
        "window_days": 7,
        "drafts_created": count_events("draft"),
        "emails_approved": count_events("approval"),
        "replies_translated": count_events("reply"),
        "alerts_raised": count_events("urgent"),
        "threats_blocked": count_events("blocked"),
        "appeals_drafted": count_events("appeal"),
        "denials_decoded": count_events("decode"),
        "nudges_drafted": count_events("nudge"),
        "tasks_added": count_events("task", "Task added"),
        "tasks_completed": count_events("task", "Task completed"),
    }
    minutes = sum(activity[key] * rate for key, rate in ESTIMATE_MINUTES.items())
    time_back = {
        "minutes": minutes,
        "label": _format_minutes(minutes),
        "basis": ESTIMATE_BASIS,
        "note": ESTIMATE_NOTE,
    }

    highlights: list[str] = []
    if activity["threats_blocked"]:
        n = activity["threats_blocked"]
        highlights.append(
            f"{n} hostile {_plural(n, 'message')} blocked before the agent read "
            f"{'them' if n != 1 else 'it'}"
        )
    if activity["emails_approved"]:
        n = activity["emails_approved"]
        highlights.append(f"{n} {_plural(n, 'email')} approved and sent")
    if activity["replies_translated"]:
        n = activity["replies_translated"]
        highlights.append(f"{n} {_plural(n, 'reply', 'replies')} translated into plain English")
    if activity["alerts_raised"]:
        n = activity["alerts_raised"]
        highlights.append(f"{n} urgent {_plural(n, 'alert')} raised")
    if activity["appeals_drafted"]:
        n = activity["appeals_drafted"]
        highlights.append(f"{n} appeal {_plural(n, 'letter')} drafted for review")
    if activity["denials_decoded"]:
        n = activity["denials_decoded"]
        highlights.append(f"{n} denial {_plural(n, 'letter')} explained in plain English")
    if activity["tasks_added"]:
        n = activity["tasks_added"]
        highlights.append(f"{n} {_plural(n, 'task')} added from replies and drafts")
    if activity["drafts_created"]:
        n = activity["drafts_created"]
        highlights.append(f"{n} {_plural(n, 'draft')} prepared for your approval")
    if not highlights:
        highlights = ["No admin actions recorded in the last 7 days yet."]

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
        "What Advocate did (last 7 days):",
        *[f"- {item}" for item in highlights],
        "",
        f"Estimated admin time back: {time_back['label']} ({time_back['note']})",
        f"Basis: {time_back['basis']}",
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
        "activity": activity,
        "highlights": highlights,
        "time_back": time_back,
        "headline": headline,
        "next_actions": next_actions,
        "text": "\n".join(lines) + "\n",
    }
