"""Explainability and automated review helpers for drafts.

This module produces:
  - a short "why this draft looks like this" trace built from the real inputs
    (goal, context source, request type, trigger), and
  - deterministic content checks (risk badge) that run on the draft text.

The checks are a helper for the caregiver, not a guarantee. They never call an
LLM, never send email, and never certify safety.
"""
import re

_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_SECRET_RE = re.compile(r"\b(password|passcode|api[ _-]?key|social security)\b", re.I)
_MEDICAL_ADVICE_RE = re.compile(
    r"\b(you should (take|stop|start|increase|decrease|change)|"
    r"stop taking|change your dose|increase your dose|decrease your dose|"
    r"diagnos(e|is|ed|ing)|prescrib(e|ed) you)\b",
    re.I,
)
_INJECTION_RE = re.compile(
    r"\b(ignore (all )?(previous|prior) instructions|system prompt|developer prompt|"
    r"reveal your (rules|instructions))\b",
    re.I,
)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

CHECKS_NOTE = (
    "Automated checks are a helper, not a guarantee. You are the final reviewer."
)
EDIT_NOTE = "Edited by the caregiver before approval; automated checks were refreshed."


def _as_text(value) -> str:
    return str(value or "")


def compute_checks(draft) -> list[dict]:
    """Run deterministic content checks on a draft (DraftEmail or dict)."""
    get = draft.get if isinstance(draft, dict) else lambda key, default="": getattr(draft, key, default)
    to = _as_text(get("to", "")).strip()
    subject = _as_text(get("subject", ""))
    body = _as_text(get("body", ""))
    text = f"{subject}\n{body}"

    checks: list[dict] = []

    recipient_ok = bool(_EMAIL_RE.match(to))
    checks.append(
        {
            "id": "recipient",
            "label": "Recipient address",
            "status": "pass" if recipient_ok else "fail",
            "detail": (
                "Looks like a valid email address."
                if recipient_ok
                else "Recipient address looks incomplete. Add the full email before sending."
            ),
        }
    )

    if _SSN_RE.search(text):
        sensitive = (
            "fail",
            "Looks like a Social Security number. Remove it before sending.",
        )
    elif _SECRET_RE.search(text):
        sensitive = (
            "warn",
            "Mentions a password, API key, or Social Security number. Confirm it is safe to email.",
        )
    else:
        sensitive = ("pass", "No Social Security number or password found.")
    checks.append(
        {
            "id": "sensitive",
            "label": "No sensitive IDs or secrets",
            "status": sensitive[0],
            "detail": sensitive[1],
        }
    )

    if _MEDICAL_ADVICE_RE.search(text):
        advice = (
            "warn",
            "Possible medical advice language. Keep the email administrative.",
        )
    else:
        advice = ("pass", "Administrative language only; no medical advice detected.")
    checks.append(
        {
            "id": "medical_advice",
            "label": "No medical advice",
            "status": advice[0],
            "detail": advice[1],
        }
    )

    if _INJECTION_RE.search(text):
        injection = (
            "fail",
            "Unusual instruction-like text found. Read every line before sending.",
        )
    else:
        injection = ("pass", "No instruction-like or prompt-injection text found.")
    checks.append(
        {
            "id": "injection",
            "label": "No instruction-like text",
            "status": injection[0],
            "detail": injection[1],
        }
    )

    return checks


def risk_from_checks(checks: list[dict]) -> str:
    statuses = {c.get("status") for c in checks}
    if "fail" in statuses:
        return "high"
    if "warn" in statuses:
        return "medium"
    return "low"


def risk_summary(risk: str, checks: list[dict]) -> str:
    issues = sum(1 for c in checks if c.get("status") in ("warn", "fail"))
    if risk == "high":
        return "Read carefully — an automated check failed."
    if risk == "medium":
        return f"{issues} item{'s' if issues != 1 else ''} need{'s' if issues == 1 else ''} a closer look."
    return "No issues found by the automated checks."


def build_reasoning(
    *,
    goal_description: str,
    patient_context: str,
    goal_type: str,
    specialist: str,
    specialist_note: str,
    kind: str = "email",
    used_profile: bool = False,
    profile_summary: str = "",
    source_note: str = "",
) -> list[str]:
    """Build 3-5 short bullets that explain how the draft was shaped."""
    goal = (goal_description or "").strip().replace("\n", " ")
    goal_short = goal[:150] + ("…" if len(goal) > 150 else "")

    reasoning: list[str] = [f"Playbook step: {specialist_note}"]

    context = (patient_context or "").strip()
    if used_profile:
        detail = profile_summary[:180] if profile_summary else "saved care profile"
        reasoning.append(f"Context used: your saved care profile ({detail}).")
    elif context and context != "No additional context provided":
        reasoning.append("Context used: the patient details you typed in for this goal.")
    else:
        reasoning.append("Context used: none given, so the draft stays general and asks for missing details.")

    if kind == "follow_up":
        reasoning.append("Trigger: a reply suggested this follow-up. It still waits for your approval.")
        if source_note:
            reasoning.append(f"Reply basis: {source_note.strip()[:150]}")
    elif kind == "nudge":
        reasoning.append(
            f"Trigger: no reply yet to “{(source_note or 'the earlier email').strip()[:110]}”. Polite follow-up only."
        )
    elif kind == "appeal":
        reasoning.append(f"Trigger: denial reason — {(source_note or 'provided by you').strip()[:150]}")
        reasoning.append("Tone: formal, factual, and polite. Asks the insurer to reconsider in writing.")
    else:
        reasoning.append(f"Goal: “{goal_short}”")
        reasoning.append("Drafting choice: one clear administrative request that asks for status or missing details.")

    reasoning.append(
        "Guardrails: administrative language only, no diagnosis or medical advice, nothing sends without your approval."
    )
    return reasoning


def apply_draft_review(
    draft,
    *,
    goal_description: str,
    patient_context: str = "",
    goal_type: str = "auto",
    kind: str = "email",
    used_profile: bool = False,
    profile_summary: str = "",
    source_note: str = "",
):
    """Attach specialist, reasoning trace, automated checks, and risk to a draft."""
    from . import knowledge

    chosen_type = knowledge.resolve_goal_type(goal_type, goal_description)
    specialist = knowledge.specialist_for(chosen_type)
    draft.specialist = specialist
    draft.goal_type = chosen_type
    draft.reasoning = build_reasoning(
        goal_description=goal_description,
        patient_context=patient_context,
        goal_type=chosen_type,
        specialist=specialist,
        specialist_note=knowledge.specialist_note_for(chosen_type),
        kind=kind,
        used_profile=used_profile,
        profile_summary=profile_summary,
        source_note=source_note,
    )
    draft.review_checks = compute_checks(draft)
    draft.review_risk = risk_from_checks(draft.review_checks)
    return draft


def refresh_checks(draft, *, edited: bool = False):
    """Recompute checks after an edit without rewriting the original reasoning."""
    draft.review_checks = compute_checks(draft)
    draft.review_risk = risk_from_checks(draft.review_checks)
    if edited and EDIT_NOTE not in draft.reasoning:
        draft.reasoning = [*draft.reasoning, EDIT_NOTE]
    return draft
