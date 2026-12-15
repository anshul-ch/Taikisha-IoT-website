"""Application settings loaded safely via Pydantic BaseSettings."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent


def _parse_csv_or_json(raw: str) -> list[str]:
    text = raw.strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass
    return [item.strip() for item in text.split(",") if item.strip()]


class Settings(BaseSettings):
    """Typed runtime configuration with safe local defaults."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    # Runtime & Logging
    app_env: Literal["development", "production"] = "development"
    app_log_level: str = "INFO"
    port: int = Field(default=8000, ge=1, le=65535)
    log_file_path: str = "logs/backend-app.log"

    # Security
    cors_origins: str = Field(
        default=(
            "https://localhost:5180,https://127.0.0.1:5180,"
            "https://localhost,https://127.0.0.1,"
            "https://localhost:8443,https://127.0.0.1:8443,"
            "https://anshul-ch.github.io,https://iot.taikishaindia.com"
        ),
        validation_alias=AliasChoices("ALLOWED_ORIGINS", "CORS_ORIGINS"),
    )
    trusted_hosts: str = Field(
        default="localhost,127.0.0.1,testserver,backend,iot.taikishaindia.com",
        validation_alias=AliasChoices("ALLOWED_HOSTS", "TRUSTED_HOSTS"),
    )
    rate_limit_max_requests: int = Field(default=5, ge=1, le=1000)
    rate_limit_window_seconds: int = Field(default=900, ge=1, le=86400)
    max_inquiry_body_bytes: int = Field(default=16384, ge=1024, le=1048576)

    # Async SMTP Email
    smtp_host: str = "smtp.office365.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_use_tls: bool = True
    smtp_username: str = Field(
        default="", validation_alias=AliasChoices("SMTP_USER", "SMTP_USERNAME")
    )
    smtp_password: str = ""
    smtp_from_email: str = Field(
        default="noreply@taikishaindia.com",
        validation_alias=AliasChoices("SMTP_FROM", "SMTP_FROM_EMAIL"),
    )
    smtp_from_name: str = "Taikisha India IoT"
    inquiry_recipient_email: str = Field(
        default="contact@taikishaindia.com",
        validation_alias=AliasChoices("CONTACT_RECIPIENT", "INQUIRY_RECIPIENT_EMAIL"),
    )
    email_dry_run: bool = True

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin for origin in _parse_csv_or_json(self.cors_origins) if origin != "*"]

    @property
    def trusted_hosts_list(self) -> list[str]:
        return _parse_csv_or_json(self.trusted_hosts)

    @property
    def email_mode(self) -> Literal["live", "dry_run"]:
        return "dry_run" if self.email_dry_run else "live"

    @property
    def smtp_ready(self) -> bool:
        if self.email_dry_run:
            return True
        return bool(
            self.smtp_host.strip()
            and self.smtp_username.strip()
            and self.smtp_password.strip()
            and self.smtp_from_email.strip()
            and self.inquiry_recipient_email.strip()
        )

    @property
    def resolved_log_file(self) -> Path:
        path = Path(self.log_file_path)
        if path.is_absolute():
            return path
        return BACKEND_ROOT / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
