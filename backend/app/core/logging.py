"""Compatibility shim delegating structured logging to app.logging_config."""

from __future__ import annotations

import logging
from pathlib import Path

from app.logging_config import (
    LOGGER_NAME,
    StandardJsonFormatter as JsonFormatter,
    configure_logging,
    get_logger,
    log_event,
    redact_email_domain,
)


def setup_logging(
    log_level: str,
    log_file: Path,
    app_env: str = "production",
) -> logging.Logger:
    """Configure unified stdout + rotating file logging."""
    return configure_logging(log_level=log_level, log_file=log_file, app_env=app_env)


__all__ = [
    "LOGGER_NAME",
    "JsonFormatter",
    "configure_logging",
    "setup_logging",
    "get_logger",
    "log_event",
    "redact_email_domain",
]
