"""FastAPI application factory, lifespan, middleware wiring, and global error handlers."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.v1 import health, inquiries
from app.core.config import Settings, get_settings
from app.core.security import configure_security_middleware
from app.logging_config import configure_logging, get_logger, log_event
from app.middleware.request_logger import RequestLoggerMiddleware
from app.routers import content


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Create and configure the Taikisha India IoT FastAPI application."""
    settings = custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configure_logging(
            settings.app_log_level,
            settings.resolved_log_file,
            app_env=settings.app_env,
        )
        log_event(
            logging.INFO,
            "Taikisha India IoT API starting",
            event_type="app_startup",
            app_env=settings.app_env,
            email_mode=settings.email_mode,
            port=settings.port,
        )
        yield
        log_event(
            logging.INFO,
            "Taikisha India IoT API shutting down",
            event_type="app_shutdown",
        )

    application = FastAPI(
        title="Taikisha India — IoT Department API",
        version="1.0.0",
        docs_url=None if settings.is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/openapi.json",
        lifespan=lifespan,
    )
    application.state.settings = settings

    # Attach security middleware first, then RequestLogger outermost (LIFO)
    configure_security_middleware(application, settings)
    application.add_middleware(RequestLoggerMiddleware)

    # Register API routes
    application.include_router(health.public_router, prefix="/api")
    application.include_router(health.router, prefix="/api/v1")
    application.include_router(content.router, prefix="/api")
    application.include_router(content.router, prefix="/api/v1")
    application.include_router(inquiries.router, prefix="/api/v1")
    application.include_router(inquiries.contact_router, prefix="/api")

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        fields: list[str] = []
        sanitized_errors: list[dict[str, str]] = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            field_name = loc or "payload"
            fields.append(field_name)
            sanitized_errors.append(
                {
                    "field": field_name,
                    "message": str(err.get("msg", "Invalid input")),
                }
            )

        log_event(
            logging.WARNING,
            "Inquiry payload validation failed",
            event_type="inquiry_validation_failed",
            request_id=request_id,
            path=request.url.path,
            invalid_fields=fields,
        )
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Please review the highlighted fields and try again.",
                "errors": sanitized_errors,
                "request_id": request_id,
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        get_logger().exception(
            "Unhandled server exception",
            extra={
                "event_type": "unhandled_exception",
                "request_id": request_id,
                "path": request.url.path,
                "error_type": type(exc).__name__,
            },
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return application


app = create_app()
