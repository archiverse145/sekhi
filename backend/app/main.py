"""FastAPI entrypoint for Sekhi: Voice-First FSSAI Navigator."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import certificate, documents, fssai, translate, voice
from app.schemas import HealthResponse


settings = get_settings()

app = FastAPI(
    title="Sekhi FSSAI Voice Navigator API",
    version="1.0.0",
    description="Deterministic FSSAI eligibility, 4-status Decision Pack, Hinglish speech parsing, and Sarvam AI TTS/STT.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(fssai.router)
app.include_router(documents.router)
app.include_router(voice.router)
app.include_router(translate.router)
app.include_router(certificate.router)


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """Report backend status and whether SARVAM_API_KEY is configured."""
    current = get_settings()
    return HealthResponse(status="ok", sarvam_configured=current.has_sarvam_key)
