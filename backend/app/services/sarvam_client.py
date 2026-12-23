"""Async client for Sarvam AI TTS, STT, and Translation REST APIs."""

import asyncio
from typing import Any
import httpx

from app.config import Settings


class SarvamNotConfiguredError(RuntimeError):
    """Raised when SARVAM_API_KEY is missing or still a placeholder."""


class SarvamAPIError(RuntimeError):
    """Raised when Sarvam AI returns an HTTP or payload error."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


# Simple in-memory translation cache: (source, target, text) -> translated text
_TRANSLATION_CACHE: dict[tuple[str, str, str], str] = {}

SUPPORTED_LANGUAGES: dict[str, str] = {
    "en-IN": "English",
    "hi-IN": "Hindi",
    "bn-IN": "Bengali",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "pa-IN": "Punjabi",
    "od-IN": "Odia",
}


class SarvamClient:
    """Wrapper around Sarvam AI REST endpoints with caching and clean errors."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _require_key(self) -> str:
        if not self._settings.has_sarvam_key:
            raise SarvamNotConfiguredError(
                "Sarvam API key is not configured. Add SARVAM_API_KEY to backend/.env."
            )
        return self._settings.sarvam_api_key.strip()

    def _headers(self, json_body: bool = True) -> dict[str, str]:
        headers = {"api-subscription-key": self._require_key()}
        if json_body:
            headers["Content-Type"] = "application/json"
        return headers

    @staticmethod
    def _extract_error(response: httpx.Response) -> str:
        try:
            payload = response.json()
            if isinstance(payload, dict):
                detail = payload.get("message") or payload.get("error") or payload.get("detail")
                if detail:
                    return str(detail)
        except ValueError:
            pass
        return response.text[:300] or f"Sarvam API error ({response.status_code})"

    async def text_to_speech(
        self,
        text: str,
        language_code: str = "en-IN",
        speaker: str | None = None,
        pace: float = 1.0,
    ) -> dict[str, str]:
        """Convert text into base64 WAV audio via Sarvam Bulbul TTS."""
        url = f"{self._settings.sarvam_base_url.rstrip('/')}/text-to-speech"
        # Sarvam TTS enforces <= 2500 characters per call
        safe_text = text.strip()[:2500]
        payload: dict[str, Any] = {
            "text": safe_text,
            "language_code": language_code,
            "model": self._settings.sarvam_tts_model,
            "speaker": speaker or self._settings.sarvam_tts_speaker,
            "pace": pace,
            "output_audio_codec": "wav",
        }

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=self._headers(json_body=True))

        if response.status_code >= 400:
            raise SarvamAPIError(response.status_code, self._extract_error(response))

        data = response.json()
        audios = data.get("audios") or []
        if not audios:
            raise SarvamAPIError(502, "Sarvam TTS returned no audio data.")

        return {
            "audio_base64": audios[0],
            "mime_type": "audio/wav",
            "language_code": language_code,
        }

    async def speech_to_text(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        language_code: str | None = None,
        mode: str = "transcribe",
    ) -> dict[str, Any]:
        """Transcribe uploaded audio via Sarvam Saaras STT."""
        url = f"{self._settings.sarvam_base_url.rstrip('/')}/speech-to-text"
        form_data: dict[str, str] = {
            "model": self._settings.sarvam_stt_model,
            "mode": mode,
        }
        if language_code and language_code != "auto":
            form_data["language_code"] = language_code

        files = {
            "file": (filename or "recording.webm", audio_bytes, (content_type or "audio/webm").split(";")[0])
        }

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(
                url,
                headers=self._headers(json_body=False),
                data=form_data,
                files=files,
            )

        if response.status_code >= 400:
            raise SarvamAPIError(response.status_code, self._extract_error(response))

        data = response.json()
        return {
            "transcript": (data.get("transcript") or "").strip(),
            "language_code": data.get("language_code") or language_code,
        }

    async def translate_text(
        self,
        text: str,
        source_language_code: str,
        target_language_code: str,
    ) -> str:
        """Translate a single string with in-memory caching."""
        clean = text.strip()
        if not clean or source_language_code == target_language_code:
            return text

        cache_key = (source_language_code, target_language_code, clean)
        if cache_key in _TRANSLATION_CACHE:
            return _TRANSLATION_CACHE[cache_key]

        url = f"{self._settings.sarvam_base_url.rstrip('/')}/translate"
        payload = {
            "input": clean[:2000],
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "model": self._settings.sarvam_translate_model,
            "mode": "formal",
        }

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=self._headers(json_body=True))

        if response.status_code >= 400:
            raise SarvamAPIError(response.status_code, self._extract_error(response))

        data = response.json()
        translated = (data.get("translated_text") or "").strip() or text
        _TRANSLATION_CACHE[cache_key] = translated
        return translated

    async def translate_batch(
        self,
        texts: dict[str, str],
        source_language_code: str,
        target_language_code: str,
    ) -> dict[str, str]:
        """Translate a dictionary of UI keys concurrently with bounded parallelism."""
        if source_language_code == target_language_code:
            return dict(texts)

        semaphore = asyncio.Semaphore(6)

        async def _translate_entry(key: str, value: str) -> tuple[str, str]:
            async with semaphore:
                translated = await self.translate_text(
                    value, source_language_code, target_language_code
                )
                return key, translated

        pairs = await asyncio.gather(
            *(_translate_entry(k, v) for k, v in texts.items())
        )
        return dict(pairs)
