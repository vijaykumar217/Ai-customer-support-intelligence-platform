

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration."""

    qdrant_storage_path: str = "storage/qdrant"

    app_name: str = "AI Customer Support Intelligence Platform"

    app_env: Literal["development", "testing", "production"] = "development"

    debug: bool = True

    api_v1_prefix: str = "/api/v1"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    database_url: str | None = None
    groq_api_key: str | None = None

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value):
        if isinstance(value, str):
            return value.upper()
        return value

    def model_post_init(self, __context):
        if self.app_env == "production":
            self.debug = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    jwt_secret_key: str | None = None

    jwt_access_token_expire_minutes: int = Field(
        default=30,
        gt=0,
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""
    return Settings()
