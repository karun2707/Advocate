"""Tamper-evident audit chain.

Each ActivityEvent stores the hash of the previous event and its own hash.
Changing any event breaks every hash after it, so GET /api/activity/verify
can prove the care record was not edited.
"""
import hashlib
import json

GENESIS = "0" * 64


def compute_hash(
    prev_hash: str,
    event_id: str,
    kind: str,
    title: str,
    detail: str,
    created_at: str,
) -> str:
    payload = json.dumps(
        [prev_hash, event_id, kind, title, detail or "", created_at or ""],
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_chain(events) -> dict:
    """Recompute the whole chain. Return validity plus the first broken index."""
    prev = GENESIS
    for index, ev in enumerate(events):
        expected = compute_hash(prev, ev.id, ev.kind, ev.title, ev.detail, ev.created_at)
        if ev.prev_hash != prev or ev.hash != expected:
            return {"valid": False, "count": len(events), "broken_at": index}
        prev = ev.hash
    return {"valid": True, "count": len(events), "broken_at": None}
