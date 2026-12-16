"""Validated application settings sourced from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration; secrets must be supplied through the environment."""

    model_config = SettingsConfigDict(
        env_prefix="ARCHITECTMIND_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = Field(default="INFO", pattern=r"^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    bearer_token: SecretStr | None = Field(default=None, min_length=24)
    allowed_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*"]
    )
    allowed_origins: list[str] = Field(default_factory=list)
    requests_per_minute: int = Field(default=60, ge=1, le=10000)
    max_request_bytes: int = Field(default=1_000_000, ge=1024, le=4_194_304)
    ip_requests_per_minute: int = Field(default=600, ge=1, le=100000)
    trusted_client_ip_header: Literal["x-forwarded-for", "cf-connecting-ip"] | None = None
    redis_url: str | None = None
    rate_limit_hmac_key: SecretStr | None = Field(default=None, min_length=32)
    research_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    openai_model: str | None = None
    oauth_issuer_url: AnyHttpUrl | None = None
    oauth_resource_server_url: AnyHttpUrl | None = None
    oauth_introspection_url: AnyHttpUrl | None = None
    oauth_client_id: str | None = None
    oauth_client_secret: SecretStr | None = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached settings object for application startup."""

    return Settings()
