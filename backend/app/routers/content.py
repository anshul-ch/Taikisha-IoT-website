"""Read-only authoritative content endpoint served from server-side catalog."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.data.catalog import get_authoritative_catalog

router = APIRouter(tags=["content"])


@router.get("/content")
async def read_site_content() -> JSONResponse:
    """Return authoritative Taikisha India IoT catalog with safe public caching headers."""
    return JSONResponse(
        content=get_authoritative_catalog(),
        headers={"Cache-Control": "public, max-age=300"},
    )
