"""Goal templates and request-type guidance shared by the API and prompts."""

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


def templates() -> list[dict]:
    return [dict(t) for t in GOAL_TEMPLATES]


def hint_for(goal_type: str | None) -> str:
    return GOAL_TYPE_HINTS.get((goal_type or "auto").strip().lower(), GOAL_TYPE_HINTS["auto"])
