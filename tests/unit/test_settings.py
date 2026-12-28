
import pytest
from pydantic import ValidationError

from backend.app.config.settings import Settings


def test_default_settings():
    settings = Settings(_env_file=None)

    assert settings.app_env == "development"
    assert settings.debug is True
    assert settings.log_level == "INFO"
    assert settings.api_v1_prefix == "/api/v1"


def test_log_level_normalization():
    settings = Settings(_env_file=None, log_level="debug")

    assert settings.log_level == "DEBUG"


def test_invalid_environment():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="invalid")


def test_production_disables_debug():
    settings = Settings(
        _env_file=None,
        app_env="production",
        debug=True,
    )

    assert settings.debug is False
