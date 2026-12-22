"""Backend tests for health, intent matching, certificate parser, and Sarvam routes."""

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.intent_matcher import match_intent


client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "sarvam_configured" in data


def test_screen2_intent_matching() -> None:
    assert match_intent("screen2", "I already have Udyam").option == "A"
    assert match_intent("screen2", "I have UAM registration").option == "B"
    assert match_intent("screen2", "No registration yet").option == "C"
    assert match_intent("screen2", "I am not sure").option == "D"
    assert match_intent("screen2", "मुझे पता नहीं है").option == "D"
    assert match_intent("screen2", "मेरा कोई पंजीकरण नहीं है").option == "C"


def test_screen2d_intent_matching() -> None:
    assert match_intent("screen2d", "Udyam").option == "udyam"
    assert match_intent("screen2d", "UAM").option == "uam"
    assert match_intent("screen2d", "EM-II").option == "em2"
    assert match_intent("screen2d", "another certificate").option == "other"
    assert match_intent("screen2d", "none").option == "none"


def test_screen3_intent_matching() -> None:
    assert match_intent("screen3", "Micro enterprise").option == "micro"
    assert match_intent("screen3", "Small business").option == "small"
    assert match_intent("screen3", "Medium").option == "medium"
    assert match_intent("screen3", "सूक्ष्म उद्यम").option == "micro"


def test_certificate_parse_invalid_file_falls_back_gracefully() -> None:
    resp = client.post(
        "/api/certificate/parse",
        files={"file": ("broken.png", b"not-an-image", "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["extracted"] is False
    assert data["verification_label"] == "Not verified with government"


def test_tts_and_translate_use_sarvam_client() -> None:
    with patch(
        "app.services.sarvam_client.SarvamClient.text_to_speech",
        new=AsyncMock(
            return_value={
                "audio_base64": "UklGRg==",
                "mime_type": "audio/wav",
                "language_code": "hi-IN",
            }
        ),
    ):
        resp = client.post(
            "/api/voice/tts",
            json={"text": "नमस्ते", "language_code": "hi-IN"},
        )
        assert resp.status_code == 200
        assert resp.json()["audio_base64"] == "UklGRg=="

    with patch(
        "app.services.sarvam_client.SarvamClient.translate_batch",
        new=AsyncMock(return_value={"title": "एमएसएमई क्या है?"}),
    ):
        resp = client.post(
            "/api/translate",
            json={"texts": {"title": "What is an MSME?"}, "target_language_code": "hi-IN"},
        )
        assert resp.status_code == 200
        assert resp.json()["translations"]["title"] == "एमएसएमई क्या है?"
