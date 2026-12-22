"""Real-time Indian language translation endpoints via Sarvam Translate."""

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.schemas import TranslateRequest, TranslateResponse
from app.services.sarvam_client import (
    SUPPORTED_LANGUAGES,
    SarvamAPIError,
    SarvamClient,
    SarvamNotConfiguredError,
)


router = APIRouter(prefix="/api/translate", tags=["translate"])


def _client(settings: Settings = Depends(get_settings)) -> SarvamClient:
    return SarvamClient(settings)


@router.get("/languages")
async def list_languages() -> dict[str, dict[str, str]]:
    """List supported Indian language codes."""
    return {"languages": SUPPORTED_LANGUAGES}


@router.post("", response_model=TranslateResponse)
async def translate_batch(
    body: TranslateRequest,
    client: SarvamClient = Depends(_client),
) -> TranslateResponse:
    """Translate UI text entries into the requested Indian language."""
    try:
        translated = await client.translate_batch(
            texts=body.texts,
            source_language_code=body.source_language_code,
            target_language_code=body.target_language_code,
        )
        return TranslateResponse(
            target_language_code=body.target_language_code,
            translations=translated,
        )
    except SarvamNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc
