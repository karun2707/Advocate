"""Bilingual reply summaries, behind the security gate.

Two separate things live here:

1. The caregiver picks a summary language: English or Spanish. This changes
   the summary text only. Sending, approval, and urgent escalation do not
   change.
2. A non-English reply is auto-summarized only when Agentboxd clearly
   scored it. The Agentboxd docs say language scoring is checked on English,
   so other languages get scores that deserve less trust. If clear scoring
   evidence is missing, the message is held for a human. Do not guess.

The Spanish text comes from `language_map`, a fixed word map. It is not a
translator, and the note printed next to it says so.
"""
from . import language_map

LANGUAGES = (
    {"code": "en", "label": "English"},
    {"code": "es", "label": "Spanish (Español)"},
)
DEFAULT_LANGUAGE = "en"
_SUPPORTED = {item["code"] for item in LANGUAGES}

HOLD_REASON = "language:unscored"

HOLD_NOTE = (
    "Advocate flagged this message for human review. It may be in Spanish "
    "or another language. Agentboxd checks language scores on English only, "
    "so Advocate did not auto-translate it. Please read the original."
)

NOTE_ES = "Spanish summary from a fixed word map, not a translator."
NOTE_EN = "English summary."


def normalize_language(value) -> str:
    """Return a supported language code, or raise ValueError."""
    code = str(value or "").strip().lower()
    if not code:
        return DEFAULT_LANGUAGE
    if code not in _SUPPORTED:
        raise ValueError("Unknown language. Use 'en' or 'es'.")
    return code


def language_label(code: str) -> str:
    for item in LANGUAGES:
        if item["code"] == code:
            return item["label"]
    return "English"


def was_clearly_screened(raw_message: dict) -> bool:
    """True when Agentboxd shows clear scoring evidence for this message.

    - `ai.enriched_at` is set: the scoring pass finished.
    - screening state is "released": a person cleared the message.
    """
    raw = raw_message if isinstance(raw_message, dict) else {}
    screening = raw.get("screening")
    if isinstance(screening, dict):
        if str(screening.get("state") or "").lower() == "released":
            return True
    ai = raw.get("ai")
    return isinstance(ai, dict) and bool(ai.get("enriched_at"))


def inbound_language(raw_message: dict) -> str:
    """Best-effort language of an inbound message: 'en' or 'es'."""
    raw = raw_message if isinstance(raw_message, dict) else {}
    text_parts = []
    for key in ("extracted_text", "text", "body"):
        val = raw.get(key)
        if val:
            text_parts.append(str(val))
            break
    if raw.get("subject"):
        text_parts.append(str(raw["subject"]))
    return language_map.language_of(" ".join(text_parts))


def language_gate(raw_message: dict) -> dict:
    """Decide whether this reply may be auto-summarized, and in what language.

    English mail follows the normal path. Non-English mail needs clear
    scoring evidence. Without it, hold for a human.
    """
    lang = inbound_language(raw_message)
    if lang == "en":
        return {"action": "allow", "inbound_language": "en", "hold_reason": None}
    if was_clearly_screened(raw_message):
        return {"action": "allow", "inbound_language": lang, "hold_reason": None}
    return {
        "action": "hold",
        "inbound_language": lang,
        "hold_reason": HOLD_REASON,
    }


def hold_note() -> str:
    """The plain-language message a held non-English reply gets."""
    return HOLD_NOTE


def render_summary(text: str | None, language: str = DEFAULT_LANGUAGE) -> tuple[str, str, str | None]:
    """Return (summary, language, original_english_summary_or_None).

    When the caregiver reads Spanish, the English summary is kept so they
    can compare. The Spanish text is a fixed word map, not a translator.
    """
    original = str(text or "")
    lang = normalize_language(language)
    if lang == "es" and original:
        return language_map.to_spanish(original), "es", original
    return original, "en", None


def summary_note(language: str) -> str:
    """Short on-screen note that travels with a summary.
    """
    return NOTE_ES if normalize_language(language) == "es" else NOTE_EN
