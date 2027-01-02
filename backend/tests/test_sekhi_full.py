"""Tests for Sekhi full features: OCR, consent/delete, grounded explainer, multilingual, PDF & privacy."""
import io
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader

from app.config import Settings
from app.main import app
from app.services.fssai_rule_engine import evaluate_fssai
from app.services.grounded_explainer import (
    generate_grounded_explanation,
    validate_explanation_payload,
)

client = TestClient(app)


def test_document_upload_requires_explicit_consent() -> None:
    resp = client.post(
        "/api/documents/upload",
        data={"session_id": "s-consent", "doc_type": "premises_proof", "consent_given": "false"},
        files={"file": ("rent.txt", b"Premises Address: Plot 12 Lucknow UP", "text/plain")},
    )
    assert resp.status_code == 400
    assert "consent" in resp.json()["detail"].lower()


def test_document_ocr_blurry_triggers_reupload_never_autofills() -> None:
    # Tiny blurry solid image
    buf = io.BytesIO()
    Image.new("RGB", (100, 80), color=(200, 200, 200)).save(buf, format="PNG")
    resp = client.post(
        "/api/documents/upload",
        data={
            "session_id": "s-blur",
            "doc_type": "premises_proof",
            "consent_given": "true",
            "verbal_turnover_inr": "8000000",
        },
        files={"file": ("blurry_scan.png", buf.getvalue(), "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ocr_status"] == "RE_UPLOAD"
    assert data["confidence"] < 0.75
    assert data["extracted_fields"] == {}
    assert data["auto_filled"] is False


def test_document_ocr_conflict_detection_and_delete_on_request() -> None:
    sid = "s-conflict"
    resp = client.post(
        "/api/documents/sample",
        json={
            "session_id": sid,
            "doc_type": "gst_turnover_bill",
            "scenario": "gst_conflict_1_8cr",
            "consent_given": True,
            "verbal_turnover_inr": 8_000_000,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ocr_status"] == "OK"
    assert data["extracted_fields"]["doc_turnover_inr"] == 18_000_000
    assert data["conflict_detected"] is True
    assert "CONFLICT" in data["conflict_message"]

    # Confirm rule engine holds draft when verbal vs doc conflicts
    ev = client.post(
        "/api/fssai/evaluate",
        json={
            "facts": {
                "annual_turnover_inr": 8_000_000,
                "doc_turnover_inr": 18_000_000,
                "daily_capacity_kg": 60,
                "occasional_catering": "no",
            }
        },
    ).json()
    assert ev["pathway"] == "UNRESOLVED"
    assert "ON HOLD" in ev["mock_draft"]["status"]
    assert ev["escalation_note"] is not None

    # Delete-on-request removes document immediately
    doc_id = data["doc_id"]
    del_resp = client.delete(f"/api/documents/{sid}/{doc_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    listed = client.get(f"/api/documents/{sid}").json()["documents"]
    assert listed == []


def test_document_ocr_masks_aadhaar_digits() -> None:
    resp = client.post(
        "/api/documents/sample",
        json={
            "session_id": "s-mask",
            "doc_type": "photo_id",
            "scenario": "clear_photo_id",
            "consent_given": True,
        },
    )
    assert resp.status_code == 200
    fields = resp.json()["extracted_fields"]
    assert fields["id_type"] == "Aadhaar (masked)"
    assert fields["id_last4"] == "9012"
    assert "1234 5678 9012" not in str(resp.json())


def test_grounded_explainer_fallback_without_key() -> None:
    resp = client.post(
        "/api/fssai/explain",
        json={
            "facts": {
                "annual_turnover_inr": 8_000_000,
                "daily_capacity_kg": 60,
                "occasional_catering": "no",
            },
            "language_code": "hi-IN",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    exp = data["explanation"]
    assert exp["pathway"] == "Registration (Form A)"
    assert exp["explainer_mode"] == "deterministic_fallback"
    assert exp["schema_valid"] is True
    assert exp["is_approved"] is False
    assert exp["submitted_to_foscos"] is False


def test_grounded_explainer_validator_blocks_contradiction_and_forbidden_claims() -> None:
    ev = evaluate_fssai(
        {
            "annual_turnover_inr": 18_000_000,
            "daily_capacity_kg": 60,
            "occasional_catering": "no",
        }
    )
    bad_payload = {
        "pathway": "Registration (Form A)",  # Contradicts State Licence (Form B)!
        "form_type": "Form A (Registration)",
        "fee_inr": "₹100/yr",
        "summary": "Your application is approved! Enter your Aadhaar OTP.",
        "plain_reasons": ["You qualify for Form A."],
        "next_step": "Done",
        "cited_clause_ids": ["HALLUCINATED-CLAUSE-99"],
        "is_approved": True,
        "submitted_to_foscos": True,
    }
    ok, errors = validate_explanation_payload(bad_payload, ev)
    assert ok is False
    assert len(errors) >= 5


def test_multilingual_devanagari_offline_fallback() -> None:
    resp = client.post(
        "/api/fssai/parse-multilingual",
        json={
            "text": "मैं यूपी में नमकीन बनाती हूँ, टर्नओवर अस्सी लाख है, रोज़ाना 60 किलो",
            "language_code": "hi-IN",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["extracted"]["annual_turnover_inr"] == 8_000_000
    assert data["extracted"]["daily_capacity_kg"] == 60.0
    assert data["extracted"]["state"] == "UP"
    assert data["detected_language"] == "hi-IN"
    assert data["translation_mode"] == "offline_canonical_fallback"


def test_pdf_exports_valid_watermarked_and_unverified_address() -> None:
    base_facts = {
        "annual_turnover_inr": 8_000_000,
        "daily_capacity_kg": 50,
        "occasional_catering": "ambiguous",
        "state": "UP",
        "premises_address": "Plot 12, Sample Nagar, Lucknow, UP — 226001",
        "premises_address_verified": False,
    }
    for export_type in ("full_pack", "decision_pack", "mock_draft", "escalation_note"):
        resp = client.post(
            "/api/fssai/export/pdf",
            json={"facts": base_facts, "export_type": export_type},
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert "DRAFT ONLY" in resp.headers.get("x-sekhi-draft-watermark", "")
        reader = PdfReader(io.BytesIO(resp.content))
        assert len(reader.pages) >= 1
        full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
        assert "DRAFT ONLY" in full_text
        assert "NOT SUBMITTED TO FoSCoS" in full_text
        if export_type in ("full_pack", "mock_draft"):
            assert "User-stated" in full_text
            assert "unverified" in full_text.lower()
        if export_type in ("full_pack", "escalation_note"):
            assert "UP FSDA" in full_text


def test_privacy_guardrails_endpoint_and_pii_redaction() -> None:
    policy = client.get("/api/fssai/privacy").json()
    assert len(policy["supported_languages"]) == 11
    assert any("OTP" in item for item in policy["never_collected"])
    assert any("password" in item.lower() for item in policy["never_collected"])
    assert any("bank" in item.lower() for item in policy["never_collected"])

    parsed = client.post(
        "/api/fssai/parse",
        json={"text": "Turnover 80 lakh hai, mera OTP is 458912 aur password: secret123"},
    ).json()
    assert parsed["extracted"]["annual_turnover_inr"] == 8_000_000
    assert parsed.get("pii_detected") is True
    assert len(parsed.get("privacy_warnings", [])) >= 2
