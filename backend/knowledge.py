"""Goal templates, request-type guidance, and specialist playbooks."""

GOAL_TEMPLATES = [
    {
        "id": "prior_auth",
        "label": "Prior authorization",
        "description": "Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?",
        "patient_context": "Medicare Advantage · cardiologist Dr. Chen at Toronto General · Shoppers Drug Mart pharmacy",
        "goal_type": "prior_auth",
    },
    {
        "id": "refill",
        "label": "Refill chase",
        "description": "Check why Dad's atorvastatin refill is delayed and ask the pharmacy what they need to release it.",
        "patient_context": "Shoppers Drug Mart pharmacy · Medicare Advantage",
        "goal_type": "refill",
    },
    {
        "id": "appointment",
        "label": "Appointment confirmation",
        "description": "Confirm Dad's cardiology appointment next Tuesday and ask what records to bring.",
        "patient_context": "Dr. Chen at Toronto General",
        "goal_type": "appointment",
    },
    {
        "id": "records",
        "label": "Records release",
        "description": "Request a copy of Dad's recent lab records to share with his new doctor.",
        "patient_context": "Toronto General Hospital · Dr. Chen",
        "goal_type": "records",
    },
    {
        "id": "appeal",
        "label": "Appeal a denial",
        "description": "Write a formal appeal for the denied metformin coverage and ask the insurer to reconsider.",
        "patient_context": "Medicare Advantage · denial letter received",
        "goal_type": "appeal",
    },
]

GOAL_TYPE_HINTS = {
    "auto": "Choose the most appropriate administrative request type from the goal.",
    "prior_auth": "Focus on a prior authorization request or status check. Name the medication or service and ask what is missing.",
    "refill": "Focus on a prescription refill delay. Ask what the pharmacy needs to release the refill.",
    "appointment": "Focus on confirming an appointment and asking what the patient should bring.",
    "records": "Focus on a medical records release request. Name the records and where they should be sent.",
    "appeal": "Focus on appealing a coverage denial. Reference the denial reason and ask for reconsideration.",
}


SPECIALIST_LABELS = {
    "auto": "General care admin",
    "prior_auth": "Insurance & prior authorization",
    "refill": "Pharmacy & refills",
    "appointment": "Scheduling & appointments",
    "records": "Records & releases",
    "appeal": "Insurance appeals",
}

SPECIALIST_NOTES = {
    "auto": "Names one clear administrative request and asks for the next step.",
    "prior_auth": "Names the medicine or service and asks what is missing for the prior authorization.",
    "refill": "Asks the pharmacy what it needs before it can release the refill.",
    "appointment": "Asks the office to confirm the visit and list what to bring.",
    "records": "Names the records and asks where to send them.",
    "appeal": "References the denial reason and asks the insurer to reconsider in writing.",
}


def templates() -> list[dict]:
    return [dict(t) for t in GOAL_TEMPLATES]


def hint_for(goal_type: str | None) -> str:
    return GOAL_TYPE_HINTS.get((goal_type or "auto").strip().lower(), GOAL_TYPE_HINTS["auto"])


def specialist_for(goal_type: str | None) -> str:
    return SPECIALIST_LABELS.get((goal_type or "auto").strip().lower(), SPECIALIST_LABELS["auto"])


def specialist_note_for(goal_type: str | None) -> str:
    return SPECIALIST_NOTES.get((goal_type or "auto").strip().lower(), SPECIALIST_NOTES["auto"])


def resolve_goal_type(goal_type: str | None, description: str = "") -> str:
    """Pick a playbook when the request type is 'auto'. Never changes an explicit type."""
    chosen = (goal_type or "auto").strip().lower()
    if chosen != "auto" and chosen in GOAL_TYPE_HINTS:
        return chosen
    low = (description or "").lower()
    if "appeal" in low:
        return "appeal"
    if any(k in low for k in ("prior auth", "prior-auth", "authorization", "pre-auth", "preauth")):
        return "prior_auth"
    if any(k in low for k in ("refill", "prescription", "pharmacy", "medication")):
        return "refill"
    if any(k in low for k in ("appointment", "schedule", "reschedule", "visit")):
        return "appointment"
    if any(k in low for k in ("records", "lab result", "chart", "release")):
        return "records"
    return "auto"
