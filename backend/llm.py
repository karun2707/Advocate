"""Provider-agnostic LLM wrapper.

The entire application calls exactly one function: chat(system, messages).
Nothing else knows or cares which LLM is behind it. Swap provider by changing
the LLM_PROVIDER env var and restarting — no code change.

Error philosophy: this wrapper does NOT catch LLM errors. They propagate to
agent.py / main.py. The only error raised here is ValueError for an unknown
LLM_PROVIDER (a configuration error, not a runtime error).
"""
import os

# Read once at module load. Changing it requires a restart (intentional).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "claude").lower()


def chat(system: str, messages: list[dict]) -> str:
    """Return the LLM's reply as a plain string.

    messages: list of {"role": "user"|"assistant", "content": str}.
    The reply is expected to be JSON, but this wrapper does not parse it.
    """
    provider = LLM_PROVIDER
    if provider == "claude":
        raw = _claude(system, messages)
    elif provider == "gemini":
        raw = _gemini(system, messages)
    elif provider == "ollama":
        raw = _ollama(system, messages)
    elif provider == "demo":
        raw = _demo(messages)
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER: {provider!r}. Use 'claude', 'gemini', 'ollama', or 'demo'."
        )
    return _strip_json_fences(raw)


def _strip_json_fences(text: str) -> str:
    """Remove ```json ... ``` fences some models add around JSON."""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        if t.endswith("```"):
            t = t[:-3]
        t = t.strip()
    return t


def _claude(system: str, messages: list[dict]) -> str:
    from anthropic import Anthropic

    client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    resp = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", "claude-opus-4-5"),
        max_tokens=2048,
        system=system,
        messages=messages,  # Claude accepts this format natively
    )
    return resp.content[0].text


def _gemini(system: str, messages: list[dict]) -> str:
    import google.generativeai as genai

    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
    model = genai.GenerativeModel("gemini-2.5-flash", system_instruction=system)

    # Gemini uses "model" where Claude uses "assistant" — translate internally.
    history = []
    for m in messages[:-1]:
        role = "user" if m["role"] == "user" else "model"
        history.append({"role": role, "parts": [m["content"]]})

    chat_session = model.start_chat(history=history)
    response = chat_session.send_message(messages[-1]["content"])
    return response.text


def _ollama(system: str, messages: list[dict]) -> str:
    import httpx

    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "medgemma2:4b")
    payload = {
        "model": model,
        # Ollama accepts the system role inside the messages array.
        "messages": [{"role": "system", "content": system}] + messages,
        "stream": False,  # critical: True would return a stream, not one JSON object
    }
    # 60s timeout: MedGemma E4B on CPU can take 30–50s per response.
    r = httpx.post(f"{base_url}/api/chat", json=payload, timeout=60)
    r.raise_for_status()
    return r.json()["message"]["content"]


# --- demo provider (LLM_PROVIDER=demo) --------------------------------------
# Canned but content-aware responses so the full flow (draft → approve →
# translate → urgency → action-needed) is exercisable without API keys.
import json as _json
import re as _re

_URGENCY_KEYWORDS = (
    "chest pain", "difficulty breathing", "can't breathe", "cannot breathe",
    "adverse reaction", "severe", "emergency", "911", "unconscious",
    "overdose", "swelling of the face", "bleeding", "seizure",
)
_ACTION_KEYWORDS = (
    "denied", "denial", "additional information", "missing", "not on file",
    "requires", "appeal", "failed", "could not process",
)


def _demo(messages: list[dict]) -> str:
    text = messages[-1]["content"] if messages else ""

    # --- draft path ---
    if "Draft ONE administrative email" in text:
        m = _re.search(r"Caregiver goal: (.*)", text)
        goal = (m.group(1).strip() if m else "the caregiver's request")[:90]
        return _json.dumps({
            "summary": f"Requests prior authorization status from the pharmacy ({goal}).",
            "to": "pharmacy@shoppers.example.com",
            "subject": "Prior Authorization Request — Metformin 500mg",
            "body": (
                "Hello Pharmacy Team,\n\n"
                "I'm writing on behalf of my father regarding his metformin 500mg refill, "
                "which your pharmacy indicated requires prior authorization from his "
                "cardiologist. Could you please confirm the current status of the PA "
                "request, and let us know if anything further is needed from our side?\n\n"
                "Thank you,\nAdvocate (on behalf of the family)"
            ),
        })

    # --- translation path ---
    if "Translate this inbound email reply" in text:
        bm = _re.search(r"Body:\n(.*?)\n\nRespond with ONLY", text, _re.S)
        body = bm.group(1).strip() if bm else text
        low = body.lower()

        for kw in _URGENCY_KEYWORDS:
            if kw in low:
                return _json.dumps({
                    "urgent": True,
                    "escalation_message": "⚠️ This may require immediate medical attention. Contact the patient's doctor or call 911 now.",
                    "raw_content": body[:400],
                })

        for kw in _ACTION_KEYWORDS:
            if kw in low:
                return _json.dumps({
                    "plain_summary": (
                        "The sender needs something from us before they can proceed: "
                        "they say part of the request is incomplete. No medical advice "
                        "is given here — this is an administrative next step only."
                    ),
                    "action_needed": True,
                    "next_step": "Contact the provider's office to send the missing information.",
                    "suggested_draft": "Follow up with the provider's office to resubmit the prior authorization with the missing information.",
                })

        return _json.dumps({
            "plain_summary": (
                "The pharmacy confirmed they received the prior authorization request "
                "and are processing it with the insurer. Expect a response within "
                "2-3 business days; no action needed right now."
            ),
            "action_needed": False,
            "next_step": None,
            "suggested_draft": None,
        })

    return _json.dumps({"error": "demo provider received an unknown prompt shape"})
