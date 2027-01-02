"""Pydantic request and response schemas for Udyam Voice Guide API."""

from typing import Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check payload indicating Sarvam API readiness."""

    status: str = "ok"
    sarvam_configured: bool


class TTSRequest(BaseModel):
    """Text-to-speech synthesis request."""

    text: str = Field(..., min_length=1, max_length=2500)
    language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    speaker: str | None = None
    pace: float = Field(default=1.0, ge=0.5, le=2.0)


class TTSResponse(BaseModel):
    """Text-to-speech response with base64 audio."""

    audio_base64: str
    mime_type: str = "audio/wav"
    language_code: str


class STTResponse(BaseModel):
    """Speech-to-text transcription and optional screen intent match."""

    transcript: str
    english_text: str
    language_code: str | None = None
    matched_option: str | None = None
    matched_label: str | None = None
    confidence: Literal["high", "medium", "none"] = "none"
    audio_retained: bool = False
    privacy_note: str = "Raw voice audio discarded immediately after transcription."


class TranslateRequest(BaseModel):
    """Batch text translation request for real-time Indian language UI."""

    texts: dict[str, str] = Field(..., min_length=1)
    source_language_code: str = Field(default="en-IN")
    target_language_code: str = Field(..., min_length=2, max_length=16)


class TranslateResponse(BaseModel):
    """Batch text translation response."""

    target_language_code: str
    translations: dict[str, str]


class CertificateParseResponse(BaseModel):
    """Extracted (unverified) fields from an uploaded Udyam PDF or image."""

    extracted: bool
    udyam_number: str = ""
    business_name: str = ""
    category: str = ""
    activity: str = ""
    message: str
    verification_label: str = "Not verified with government"
