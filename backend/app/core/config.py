from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ARTHOS_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    google_redirect_uri: str | None = None
    sarvam_api_key: SecretStr | None = Field(None, validation_alias="SARVAM_API_KEY")
    gemini_api_key: SecretStr | None = Field(None, validation_alias="GEMINI_API_KEY")
    gemini_model: str | None = Field(None, validation_alias="GEMINI_MODEL")
    app_name: str = "ArthOS API"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    database_url: str = "sqlite:///./data/arthos.db"
    demo_login_secret: SecretStr | None = None
    cors_origins: list[str] = [
        "http://localhost:4173",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("database_url")
    @classmethod
    def require_sqlite(cls, value: str) -> str:
        if not value.startswith("sqlite:"):
            raise ValueError("Phase 2.1 supports SQLite database URLs only.")
        return value

    @field_validator("demo_login_secret")
    @classmethod
    def require_long_demo_login_secret(
        cls,
        value: SecretStr | None,
    ) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < 32:
            raise ValueError("Demo login secret must be at least 32 characters.")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings(_env_file=BACKEND_ROOT / ".env")
