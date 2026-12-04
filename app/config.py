"""Application settings for KairoX.

All settings are overridable via environment variables so the service can run
fully offline (no external API keys) out of the box, which is what it does on
a free-tier deployment, while still supporting real transcription backends
when they're configured.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KAIROX_", extra="ignore")

    # When true (the default), transcription is produced deterministically
    # from video metadata instead of calling a real speech-to-text model.
    # This keeps the service fully functional with zero external
    # dependencies / API keys, which matters for a free hosting tier.
    fake_mode: bool = True

    database_url: str = "sqlite+aiosqlite:///./kairox.db"

    app_name: str = "KairoX"


settings = Settings()
