"""A small, honest helper for Spanish summary text.

This is NOT a translator. It is a fixed word map for a demo and for
tests, so the bilingual path can be shown without keys. Words that are
not in the map stay in English. The screen always labels the result as
a fixed mapping, not a translation.

Only summary text passes through here. The security gate, the approval
step, and the urgent escalation are never touched.
"""
import re

SPANISH_WORDS = {
    "the": "el",
    "and": "y",
    "to": "a",
    "of": "de",
    "your": "su",
    "is": "es",
    "are": "son",
    "for": "para",
    "this": "este",
    "that": "ese",
    "request": "solicitud",
    "received": "recibido",
    "pharmacy": "farmacia",
    "refill": "recarga",
    "information": "información",
    "form": "formulario",
    "confirm": "confirmar",
    "status": "estado",
    "need": "necesita",
    "needs": "necesita",
    "missing": "falta",
    "complete": "completar",
    "processing": "procesando",
    "within": "dentro de",
    "days": "días",
    "day": "día",
    "business": "hábiles",
    "please": "por favor",
    "thank": "gracias",
    "you": "usted",
    "we": "nosotros",
    "they": "ellos",
    "will": "van a",
    "can": "puede",
    "could": "podría",
    "has": "tiene",
    "have": "tienen",
    "their": "su",
    "them": "ellos",
    "us": "nosotros",
    "message": "mensaje",
    "office": "oficina",
    "doctor": "médico",
    "patient": "paciente",
    "letter": "carta",
    "denied": "denegado",
    "decision": "decisión",
    "send": "enviar",
    "sent": "enviado",
    "waiting": "esperando",
    "one": "un",
    "all": "todo",
    "answer": "respuesta",
    "question": "pregunta",
    "call": "llamar",
    "number": "número",
}

# Phrases mapped before single words, so "prior authorization" stays one term.
PHRASES = (
    ("prior authorization", "autorización previa"),
    ("prior auth", "autorización previa"),
    ("prior authorisation", "autorización previa"),
)

_ENGLISH_LETTERS = re.compile(r"[A-Za-z]+")
_SPANISH_MARKERS = {
    "el", "la", "los", "las", "de", "del", "que", "para", "una", "su", "sus",
    "esta", "está", "son", "es", "recibió", "solicitud", "necesitamos",
    "gracias", "hola", "farmacia", "recarga", "formulario", "médico",
}
_ACCENTS = re.compile(r"[áéíóúüñ¿¡]", re.I)


def to_spanish(text: str | None) -> str:
    """Map English words to Spanish with a fixed table.

    Not a translator. Unmapped words stay as they are.
    """
    if not text:
        return ""
    out = str(text)
    for phrase, spanish in PHRASES:
        out = re.sub(re.escape(phrase), spanish, out, flags=re.I)
    return _ENGLISH_LETTERS.sub(
        lambda m: SPANISH_WORDS.get(m.group(0).lower(), m.group(0)), out
    )


def looks_like_spanish(text: str | None) -> bool:
    """Cheap language hint: accents, or several common Spanish words.

    This is not a language ID. It only decides whether the gate should
    look closer before auto-processing a reply.
    """
    if not text:
        return False
    raw = str(text)
    if _ACCENTS.search(raw):
        return True
    tokens = [t.lower() for t in _ENGLISH_LETTERS.findall(raw)]
    hits = sum(1 for t in tokens if t in _SPANISH_MARKERS)
    return hits >= 2


def language_of(text: str | None) -> str:
    """Return 'es' when the text looks Spanish, else 'en'."""
    return "es" if looks_like_spanish(text) else "en"
