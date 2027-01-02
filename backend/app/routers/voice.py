"""Voice endpoints: Sarvam TTS and STT with screen intent matching."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.config import Settings, get_settings
from app.schemas import STTResponse, TTSRequest, TTSResponse
from app.services.llm_intent import understand
from app.services.sarvam_client import (
    SarvamAPIError,
    SarvamClient,
    SarvamNotConfiguredError,
)


router = APIRouter(prefix="/api/voice", tags=["voice"])


def _client(settings: Settings = Depends(get_settings)) -> SarvamClient:
    return SarvamClient(settings)


@router.post("/tts", response_model=TTSResponse)
async def synthesize_speech(
    body: TTSRequest,
    client: SarvamClient = Depends(_client),
) -> TTSResponse:
    """Convert text to speech using Sarvam Bulbul TTS."""
    try:
        result = await client.text_to_speech(
            text=body.text,
            language_code=body.language_code,
            speaker=body.speaker,
            pace=body.pace,
        )
        return TTSResponse(**result)
    except SarvamNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/stt", response_model=STTResponse)
async def transcribe_speech(
    audio: UploadFile = File(...),
    language_code: str = Form(default="auto"),
    screen: str = Form(default="screen2"),
    client: SarvamClient = Depends(_client),
) -> STTResponse:
    """Transcribe spoken audio via Sarvam Saaras STT and match screen intent."""
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording.")

    try:
        stt_result = await client.speech_to_text(
            audio_bytes=audio_bytes,
            filename=audio.filename or "recording.webm",
            content_type=audio.content_type or "audio/webm",
            language_code=language_code,
            mode="transcribe",
        )
        transcript = stt_result["transcript"]
        detected_lang = stt_result.get("language_code") or language_code

        english_text = transcript
        if transcript and detected_lang and detected_lang not in ("en-IN", "en", "auto"):
            try:
                english_text = await client.translate_text(
                    transcript, detected_lang, "en-IN"
                )
            except SarvamAPIError:
                english_text = transcript
        match = await understand(client, screen, transcript, english_text)

        return STTResponse(
            transcript=transcript,
            english_text=english_text,
            language_code=detected_lang,
            matched_option=match.option,
            matched_label=match.label,
            confidence=match.confidence,
            audio_retained=False,
            privacy_note="Raw voice audio discarded immediately after transcription.",
        )
    except SarvamNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc
    finally:
        # Privacy invariant: discard raw audio immediately after transcription
        del audio_bytes
