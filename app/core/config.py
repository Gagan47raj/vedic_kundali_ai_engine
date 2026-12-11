"""Application settings loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration.

    Values are read from environment variables first, then from the .env file.
    Environment variables take precedence over .env values.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Vedic Kundali API"
    app_version: str = "0.1.0"

    mongodb_uri: str = Field(..., description="MongoDB connection URI.")
    mongodb_db_name: str = Field(
        default="vedic_kundali",
        description="MongoDB database name.",
    )

    ephemeris_path: str = Field(
        default=str(Path(__file__).resolve().parent.parent.parent / "ephe"),
        description="Directory containing Swiss Ephemeris .se1 data files.",
    )

    # JWT configuration
    jwt_secret_key: str = Field(
        default="dev-secret-change-in-production",
        description="JWT signing secret. MUST be overridden in production.",
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # Environment: "development" or "production"
    environment: str = Field(
        default="development",
        description="Environment name. In production, X-User-ID fallback is disabled.",
    )


@lru_cache
def get_settings() -> Settings:
    """Return the cached Settings instance. Reads .env once per process."""
    return Settings()
