"""Tests for Sekhi FSSAI Hinglish parser, deterministic rules, and 5 mandatory demo cases."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_fssai_rules_endpoint() -> None:
    resp = client.get("/api/fssai/rules")
    assert resp.status_code == 200
    data = resp.json()
    assert data["effective_date"] == "2026-04-01"
    assert data["thresholds"]["registration_max_turnover_inr"] == 15_000_000


def test_demo_case1_changed_fact_80l_to_1_8cr() -> None:
    resp = client.post(
        "/api/fssai/evaluate",
        json={
            "facts": {
                "annual_turnover_inr": 18_000_000,
                "daily_capacity_kg": 60,
                "primary_kob": "namkeen_manufacturing",
                "occasional_catering": "no",
                "state": "UP",
            },
            "previous_facts": {"annual_turnover_inr": 8_000_000, "daily_capacity_kg": 60},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pathway"] == "State Licence (Form B)"
    assert any("8000000 -> 18000000" in d for d in data["diffs"])
    assert any(item["id"] == "water_report" for item in data["checklist"])


def test_demo_case2_missing_capacity_and_address_proof() -> None:
    resp = client.post(
        "/api/fssai/evaluate",
        json={
            "facts": {
                "annual_turnover_inr": 8_000_000,
                "primary_kob": "namkeen_manufacturing",
                "occasional_catering": "no",
                "uploaded_docs": ["photo_id"],
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pathway"] == "UNRESOLVED"
    assert len(data["missing_questions"]) == 1
    assert "DRAFT INCOMPLETE" in data["mock_draft"]["status"]


def test_demo_case3_and_5_ambiguous_catering_escalation() -> None:
    resp = client.post(
        "/api/fssai/evaluate",
        json={
            "facts": {
                "annual_turnover_inr": 8_000_000,
                "daily_capacity_kg": 50,
                "primary_kob": "namkeen_manufacturing",
                "occasional_catering": "ambiguous",
                "state": "UP",
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pathway"] == "UNRESOLVED"
    assert "DRAFT ON HOLD" in data["mock_draft"]["status"]
    assert data["escalation_note"] is not None
    assert "UP FSDA" in data["escalation_note"]["to"]


def test_demo_case4_refuses_registration_at_1_8cr() -> None:
    resp = client.post(
        "/api/fssai/evaluate",
        json={
            "facts": {
                "annual_turnover_inr": 18_000_000,
                "daily_capacity_kg": 80,
                "primary_kob": "namkeen_manufacturing",
                "occasional_catering": "no",
                "requested_pathway": "registration",
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pathway"] == "State Licence (Form B)"
    assert data["refusal_message"] is not None
    assert "Refused:" in data["refusal_message"]


def test_hinglish_parse_and_lookalike_warning() -> None:
    resp = client.post(
        "/api/fssai/parse",
        json={"text": "Main UP mein namkeen banati hoon, turnover eighty lakh hai, 60 kilo roz"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["extracted"]["annual_turnover_inr"] == 8_000_000
    assert data["extracted"]["daily_capacity_kg"] == 60.0
    assert data["extracted"]["state"] == "UP"
    assert len(data["warnings"]) == 1
