"""Environment configuration loaded from .env."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    sarvam_api_key: str = ""
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_translate_model: str = "sarvam-translate:v1"
    sarvam_llm_model: str = "sarvam-105b-conversations"
    sarvam_ocr_model: str = "sarvam-document-intelligence:v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    request_timeout_seconds: float = 25.0

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def has_sarvam_key(self) -> bool:
        """Return True when a non-placeholder Sarvam API key is configured."""
        key = self.sarvam_api_key.strip()
        return bool(key) and key != "your_sarvam_api_key_here"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
