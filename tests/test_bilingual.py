"""Tests for bilingual reply summaries and the language gate.

The gate: non-English mail is auto-summarized only when Agentboxd clearly
scored it. Without clear scoring evidence, a person reads it.
The language: the caregiver can pick Spanish summaries; text only.
"""
import os

os.environ.setdefault("LLM_PROVIDER", "demo")
os.environ.setdefault("AGENTBOXD_API_KEY", "")
os.environ.setdefault("WEBHOOK_SECRET", "")
os.environ.setdefault("DEMO_TOOLS", "1")
os.environ.setdefault("STATE_FILE", "off")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import bilingual, language_map  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_state(client):
    client.post("/api/demo/reset")
    yield


def hook(client, mid, labels=None, text="Hello", extra=None):
    from tests.test_advocate import envelope

    r = client.post("/webhooks/agentboxd", json=envelope(mid, labels, text, extra))
    assert r.status_code == 200
    return r.json()


def inbox_by_mid(client):
    msgs = client.get("/api/inbox").json()["messages"]
    return {m["agentboxd_message_id"]: m for m in msgs}


SPANISH_BODY = "La farmacia recibió la solicitud y está procesando la autorización previa."
SCORED = {"ai": {"enriched_at": "2026-12-23T00:00:00Z"}}


def test_language_map_is_a_fixed_map_not_a_translator():
    assert language_map.to_spanish("The pharmacy received your request.") == (
        "el farmacia recibido su solicitud."
    )
    # Unmapped words stay as they are. This is not a real translation.
    assert "metformin" in language_map.to_spanish("The metformin refill.")
    assert language_map.to_spanish(None) == ""

    assert language_map.looks_like_spanish("Hello, please confirm the appointment.") is False
    assert language_map.looks_like_spanish(SPANISH_BODY) is True
    assert language_map.language_of(SPANISH_BODY) == "es"
    assert language_map.language_of("We received your request.") == "en"


def test_non_english_reply_without_clear_score_is_held_for_a_human(client):
    hook(client, "es-hold", [], SPANISH_BODY)

    msg = inbox_by_mid(client)["es-hold"]
    assert msg["status"] == "needs_human"
    assert msg["blocked_reason"] == "language:unscored"
    # The caregiver sees the original, not an auto-translation.
    assert msg["raw_body"] == SPANISH_BODY
    assert "Agentboxd checks language scores on English only" in msg["plain_summary"]
    assert msg["summary_language"] == "es"

    # No follow-up draft and no auto task from held mail.
    assert client.get("/api/drafts").json()["drafts"] == []
    assert client.get("/api/tasks").json()["tasks"] == []
    titles = [e["title"] for e in client.get("/api/activity").json()["events"]]
    assert "Non-English reply held for human review" in titles


def test_clearly_scored_spanish_reply_is_processed(client):
    hook(client, "es-ok", [], SPANISH_BODY, SCORED)

    msg = inbox_by_mid(client)["es-ok"]
    assert msg["status"] == "sent"
    assert msg["blocked_reason"] is None
    assert msg["plain_summary"]
    # Profile language is still English, so the summary stays English.
    assert msg["summary_language"] == "en"
    assert msg["summary_original"] is None


def test_spanish_profile_translates_the_summary_and_keeps_the_original(client):
    r = client.put("/api/profile", json={"language": "es"})
    assert r.status_code == 200
    assert r.json()["language"] == "es"

    hook(client, "es-profile", [], SPANISH_BODY, SCORED)

    msg = inbox_by_mid(client)["es-profile"]
    assert msg["status"] == "sent"
    assert msg["summary_language"] == "es"
    assert msg["summary_original"]
    assert msg["plain_summary"] != msg["summary_original"]
    assert "farmacia" in msg["plain_summary"]

    # Urgent alerts never use the word map. They stay verbatim.
    urgent = hook(client, "es-urgent", ["ai:urgent"], SPANISH_BODY, SCORED)
    assert urgent["status"] == "processed"
    u = inbox_by_mid(client)["es-urgent"]
    assert u["status"] == "urgent"
    assert u["raw_body"] == SPANISH_BODY
    assert "may require immediate medical attention" in u["plain_summary"]


def test_urgent_spanish_mail_escalates_before_the_language_gate(client):
    hook(client, "es-urgent-unscored", ["ai:urgent"], SPANISH_BODY)

    msg = inbox_by_mid(client)["es-urgent-unscored"]
    assert msg["status"] == "urgent"
    assert msg["blocked_reason"] is None
    assert msg["raw_body"] == SPANISH_BODY


def test_profile_language_validation_and_config(client):
    assert client.put("/api/profile", json={"language": "fr"}).status_code == 400
    assert client.put("/api/profile", json={"language": "es"}).status_code == 200
    assert client.get("/api/profile").json()["language"] == "es"

    # Reset returns the default.
    client.post("/api/demo/reset")
    assert client.get("/api/profile").json()["language"] == "en"

    cfg = client.get("/api/config").json()
    assert "bilingual_gate" in cfg["features"]
    assert bilingual.HOLD_REASON == "language:unscored"
    assert bilingual.normalize_language("") == "en"
