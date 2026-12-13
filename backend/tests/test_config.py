from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_read_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARTHOS_APP_NAME", "Test ArthOS API")
    monkeypatch.setenv("ARTHOS_ENVIRONMENT", "test")
    settings = Settings(_env_file=None)

    assert settings.app_name == "Test ArthOS API"
    assert settings.environment == "test"


def test_configuration_rejects_non_sqlite_database_urls() -> None:
    with pytest.raises(ValidationError, match="supports SQLite"):
        Settings(database_url="postgresql://localhost/arthos", _env_file=None)
