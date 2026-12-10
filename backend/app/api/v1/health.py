"""Health and readiness probe endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.schemas.inquiry import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])
public_router = APIRouter(tags=["health"])


def _utc_iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Lightweight liveness check used by Docker, Caddy, and cloud orchestrators."""
    return HealthResponse(
        status="ok",
        service="taikisha-iot-api",
        timestamp=_utc_iso_now(),
    )


@public_router.get("/health")
async def public_health_check() -> dict[str, str]:
    """Minimal liveness response used by the public deployment contract."""
    return {"status": "ok"}


@router.get("/ready", response_model=ReadyResponse)
async def readiness_check(request: Request) -> JSONResponse:
    """Verify configuration loaded and SMTP readiness when live email mode is active."""
    settings: Settings = request.app.state.settings
    is_ready = settings.smtp_ready
    payload = ReadyResponse(
        status="ready" if is_ready else "not_ready",
        service="taikisha-iot-api",
        email_mode=settings.email_mode,
        timestamp=_utc_iso_now(),
    )
    return JSONResponse(
        status_code=200 if is_ready else 503,
        content=payload.model_dump(),
    )
