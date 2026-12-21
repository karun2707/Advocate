"""API tests for the extended feature set (templates, appeals, denial decoder,
tasks, care profile, contacts, nudges, audit chain, weekly summary, persistence).

Run:  python -m pytest -q
"""
import json
import os

os.environ["LLM_PROVIDER"] = "demo"
os.environ["AGENTBOXD_API_KEY"] = ""
os.environ["WEBHOOK_SECRET"] = ""
os.environ["DEMO_TOOLS"] = "1"
os.environ["STATE_FILE"] = "off"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import agent, audit, storage  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_state(client):
    client.post("/api/demo/reset")
    yield


def drafts(client):
    return client.get("/api/drafts").json()["drafts"]


def test_health_and_config_include_new_metadata(client):
    health = client.get("/health").json()
    assert health["status"] == "ok"
    assert health["version"]
    assert "uptime_seconds" in health
    assert "counts" in health and "open_tasks" in health["counts"]

    cfg = client.get("/api/config").json()
    assert "audit_chain" in cfg["features"]
    assert "appeals" in cfg["features"]


def test_goal_templates_and_types(client):
    r = client.get("/api/goals/templates")
    assert r.status_code == 200
    templates = r.json()["templates"]
    assert len(templates) >= 5
    assert {t["goal_type"] for t in templates} >= {"prior_auth", "refill", "appointment", "records", "appeal"}

    r = client.post(
        "/api/goals",
        json={"description": "Chase Dad's refill", "patient_context": "", "goal_type": "refill"},
    )
    assert r.status_code == 200
    assert len(r.json()["drafts"]) == 1

    r = client.post(
        "/api/goals",
        json={"description": "Something", "goal_type": "not-a-type"},
    )
    assert r.status_code == 400


def test_appeal_letter_creation_and_validation(client):
    r = client.post(
        "/api/appeals",
        json={
            "service": "Metformin HCl ER",
            "denial_reason": "Not medically necessary without prior authorization",
            "insurer": "Medicare Advantage",
            "reference": "PA-12345",
            "deadline": "January 15",
        },
    )
    assert r.status_code == 200
    draft = r.json()
    assert draft["kind"] == "appeal"
    assert draft["status"] == "pending_approval"
    assert "@" in draft["to"]
    assert "Appeal" in draft["subject"] or "appeal" in draft["subject"]
    assert "PA-12345" in draft["body"]

    assert client.post("/api/appeals", json={"service": "", "denial_reason": "x"}).status_code == 400
    assert client.post("/api/appeals", json={"service": "X", "denial_reason": ""}).status_code == 400
    kinds = {e["kind"] for e in client.get("/api/activity").json()["events"]}
    assert "appeal" in kinds


def test_denial_decoder(client):
    letter = (
        "Dear Member, your request for Metformin HCl ER was denied because it is not "
        "medically necessary without prior authorization. You may appeal within 60 days."
    )
    r = client.post("/api/denials/explain", json={"text": letter})
    assert r.status_code == 200
    result = r.json()
    assert result["plain_summary"]
    assert any(t["term"] == "Medically necessary" for t in result["terms"])
    assert any(t["term"] == "Prior authorization" for t in result["terms"])
    assert len(result["next_steps"]) >= 2
    assert isinstance(result["appeal_likely"], bool)

    assert client.post("/api/denials/explain", json={"text": ""}).status_code == 400
    assert client.post("/api/denials/explain", json={"text": "short"}).status_code == 400
    assert client.post("/api/denials/explain", json={"text": "x" * 5001}).status_code == 400


def test_tasks_autocreate_and_crud(client):
    from tests.test_advocate import envelope

    payload = envelope("task-action", text="Your request was denied because missing information is required.")
    r = client.post("/webhooks/agentboxd", json=payload)
    assert r.status_code == 200 and r.json()["status"] == "processed"

    tasks = client.get("/api/tasks").json()["tasks"]
    assert len(tasks) == 1
    task = tasks[0]
    assert task["done"] is False
    assert "provider" in task["title"].lower() or task["title"]

    r = client.patch(f"/api/tasks/{task['id']}", json={"done": True})
    assert r.status_code == 200
    assert r.json()["done"] is True and r.json()["completed_at"]

    r = client.post("/api/tasks", json={"title": "Call cardiology office"})
    assert r.status_code == 200
    new_id = r.json()["id"]
    assert client.post("/api/tasks", json={"title": "   "}).status_code == 400
    assert client.delete(f"/api/tasks/{new_id}").status_code == 200
    assert client.delete(f"/api/tasks/{new_id}").status_code == 404
    assert client.patch("/api/tasks/missing", json={"done": True}).status_code == 404


def test_care_profile_get_update_and_validation(client):
    r = client.put(
        "/api/profile",
        json={
            "patient_name": "Robert",
            "plan": "Medicare Advantage",
            "doctor": "Dr. Chen",
            "pharmacy": "Shoppers Drug Mart",
            "medications": "Metformin, Atorvastatin",
            "notes": "Lives alone.",
        },
    )
    assert r.status_code == 200
    profile = r.json()
    assert profile["patient_name"] == "Robert"
    assert profile["medications"] == ["Metformin", "Atorvastatin"]
    assert profile["updated_at"]

    got = client.get("/api/profile").json()
    assert got["plan"] == "Medicare Advantage"
    assert client.put("/api/profile", json={"patient_name": "x" * 101}).status_code == 400
    assert client.put("/api/profile", json={"notes": "x" * 1001}).status_code == 400


def test_contacts_crud_and_validation(client):
    r = client.post(
        "/api/contacts",
        json={"name": "Dr. Chen's office", "role": "doctor", "address": "Office@TorontoGeneral.example", "phone": "555-0100"},
    )
    assert r.status_code == 200
    contact = r.json()
    assert contact["address"] == "office@torontogeneral.example"
    assert contact["role"] == "doctor"

    assert client.post("/api/contacts", json={"name": "Dup", "address": "office@torontogeneral.example"}).status_code == 400
    assert client.post("/api/contacts", json={"name": "Bad", "address": "not-an-email"}).status_code == 400
    assert client.post("/api/contacts", json={"name": "", "address": "a@b.example"}).status_code == 400
    assert len(client.get("/api/contacts").json()["contacts"]) == 1
    assert client.delete(f"/api/contacts/{contact['id']}").status_code == 200
    assert client.delete("/api/contacts/missing").status_code == 404


def test_nudge_sent_draft(client):
    r = client.post("/api/goals", json={"description": "Confirm appointment"})
    did = r.json()["drafts"][0]["id"]
    # pending drafts cannot be nudged
    assert client.post(f"/api/drafts/{did}/nudge").status_code == 400
    assert client.post(f"/api/drafts/{did}/approve").status_code == 200
    sent = [d for d in drafts(client) if d["id"] == did][0]
    assert sent["sent_at"]

    r = client.post(f"/api/drafts/{did}/nudge")
    assert r.status_code == 200
    nudge = r.json()
    assert nudge["kind"] == "nudge"
    assert nudge["source_draft_id"] == did
    assert nudge["status"] == "pending_approval"
    assert nudge["subject"].lower().startswith("re:")
    # a second nudge waits until the first is approved or discarded
    assert client.post(f"/api/drafts/{did}/nudge").status_code == 400
    assert client.post("/api/drafts/missing/nudge").status_code == 404


def test_audit_chain_is_valid_and_detects_tampering(client):
    client.post("/api/goals", json={"description": "One"})
    client.post("/api/tasks", json={"title": "A task"})
    verify = client.get("/api/activity/verify").json()
    assert verify["valid"] is True
    assert verify["count"] >= 2
    events = client.get("/api/activity").json()["events"]
    assert all(len(e["hash"]) == 64 for e in events)
    assert events[0]["prev_hash"] == audit.GENESIS
    assert events[1]["prev_hash"] == events[0]["hash"]

    original = agent._events[0].title
    agent._events[0].title = "TAMPERED"
    assert client.get("/api/activity/verify").json()["valid"] is False
    agent._events[0].title = original
    assert client.get("/api/activity/verify").json()["valid"] is True


def test_weekly_summary_matches_state(client):
    client.post("/api/demo/seed")
    r = client.get("/api/summary")
    assert r.status_code == 200
    summary = r.json()
    assert summary["counts"]["pending"] == 2
    assert summary["counts"]["sent"] == 2
    assert summary["counts"]["open_tasks"] == 2
    assert summary["counts"]["blocked"] == 2
    assert summary["counts"]["urgent"] == 1
    assert len(summary["next_actions"]) >= 1
    assert "ADVOCATE — WEEKLY SUMMARY" in summary["text"]
    assert "Next actions:" in summary["text"]


def test_state_persistence_roundtrip(client, tmp_path, monkeypatch):
    state_file = tmp_path / "state.json"
    monkeypatch.setenv("STATE_FILE", str(state_file))
    client.post("/api/demo/seed")
    assert state_file.exists()
    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert len(saved["drafts"]) == 4
    assert len(saved["tasks"]) == 3
    assert saved["profile"]["patient_name"] == "Robert (Dad)"

    # wipe memory, then restore from the snapshot
    agent._drafts.clear()
    agent._inbound.clear()
    agent._events.clear()
    agent._tasks.clear()
    agent._contacts.clear()
    assert agent.restore_state() is True
    assert len(agent._drafts) == 4
    assert len(agent._tasks) == 3
    assert agent.get_profile().patient_name == "Robert (Dad)"
    assert agent.verify_activity()["valid"] is True

    # STATE_FILE=off disables persistence cleanly
    monkeypatch.setenv("STATE_FILE", "off")
    assert storage.state_path() is None
    assert storage.save_state({"x": 1}) is False
