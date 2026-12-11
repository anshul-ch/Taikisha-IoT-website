"""Strict Pydantic v2 schemas for inquiry submission and health endpoints."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import sanitize_message_text, strip_crlf

InterestArea = Literal[
    "i-TIPS",
    "i-Vision",
    "i-Assist",
    "XR",
    "Physical AI",
    "General Inquiry",
]

_PHONE_ALLOWED_RE = re.compile(r"^[0-9+\-\s]{1,25}$")


class InquiryRequest(BaseModel):
    """Validated executive inquiry payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    full_name: str = Field(
        ..., min_length=2, max_length=100, validation_alias=AliasChoices("full_name", "name")
    )
    company: str = Field(
        ..., min_length=2, max_length=120, validation_alias=AliasChoices("company", "organization")
    )
    work_email: EmailStr = Field(
        ..., validation_alias=AliasChoices("work_email", "email")
    )
    phone: str | None = Field(default=None, max_length=25)
    interest_area: InterestArea = Field(
        ...,
        validation_alias=AliasChoices("interest_area", "interest", "topic", "product_interest"),
    )
    message: str = Field(..., min_length=10, max_length=1500)
    # Invisible honeypot field; legitimate visitors leave this blank
    website_url: str | None = Field(
        default=None,
        max_length=256,
        validation_alias=AliasChoices("website_url", "website", "honeypot"),
    )

    @field_validator("full_name", "company", mode="before")
    @classmethod
    def _clean_single_line(cls, value: object) -> object:
        if isinstance(value, str):
            return strip_crlf(value)
        return value

    @field_validator("work_email", mode="before")
    @classmethod
    def _clean_email(cls, value: object) -> object:
        if isinstance(value, str):
            return strip_crlf(value)
        return value

    @field_validator("phone", mode="before")
    @classmethod
    def _validate_phone(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("Phone number must be a string.")
        cleaned = strip_crlf(value)
        if not cleaned:
            return None
        if len(cleaned) > 25 or not _PHONE_ALLOWED_RE.match(cleaned):
            raise ValueError(
                "Phone number may contain only digits, '+', '-', and spaces (max 25 characters)."
            )
        return cleaned

    @field_validator("message", mode="before")
    @classmethod
    def _clean_message(cls, value: object) -> object:
        if isinstance(value, str):
            return sanitize_message_text(value)
        return value

    @field_validator("website_url", mode="before")
    @classmethod
    def _clean_honeypot(cls, value: object) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value.strip() or None
        return str(value)


class InquiryResponse(BaseModel):
    """Structured API acknowledgement returned after inquiry processing."""

    status: Literal["accepted"] = "accepted"
    reference_id: str
    request_id: str
    email_mode: Literal["live", "dry_run"]
    message: str


class HealthResponse(BaseModel):
    """Liveness response payload."""

    status: Literal["ok"] = "ok"
    service: str = "taikisha-iot-api"
    timestamp: str


class ReadyResponse(BaseModel):
    """Readiness response payload."""

    status: Literal["ready", "not_ready"]
    service: str = "taikisha-iot-api"
    email_mode: Literal["live", "dry_run"]
    timestamp: str
