"""Structured JSON logging to stdout and rotating logs/backend.log."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

LOGGER_NAME = "taikisha.iot.api"

_RESERVED_RECORD_KEYS = {
    "name",
    "msg",
    "args",
    "levelname",
    "levelno",
    "pathname",
    "filename",
    "module",
    "exc_info",
    "exc_text",
    "stack_info",
    "lineno",
    "funcName",
    "created",
    "msecs",
    "relativeCreated",
    "thread",
    "threadName",
    "processName",
    "process",
    "taskName",
    "message",
}

_SENSITIVE_FIELD_SUBSTRINGS = ("password", "secret", "token", "authorization", "cookie")


def redact_email_domain(email: str | None) -> str:
    """Extract only the domain portion of an email address for PII-safe audit logs."""
    if not email or "@" not in email:
        return "unknown"
    domain = email.rsplit("@", 1)[-1].strip().lower()
    return domain or "unknown"


class JsonFormatter(logging.Formatter):
    """Formats LogRecords as compact single-line JSON objects without leaking secrets."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for key, value in record.__dict__.items():
            if key in _RESERVED_RECORD_KEYS or key.startswith("_"):
                continue
            lowered = key.lower()
            if any(token in lowered for token in _SENSITIVE_FIELD_SUBSTRINGS):
                payload[key] = "[REDACTED]"
            else:
                payload[key] = value

        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__

        return json.dumps(payload, ensure_ascii=True, default=str)


def setup_logging(log_level: str, log_file: Path) -> logging.Logger:
    """Configure structured JSON logging on stdout + rotating file handler."""
    logger = logging.getLogger(LOGGER_NAME)
    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    # Clear existing handlers cleanly so repeated app factory calls do not duplicate logs
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        try:
            handler.close()
        except OSError:
            pass

    formatter = JsonFormatter()

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            filename=str(log_file),
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning(
            "Unable to initialize rotating log file handler; continuing with stdout only",
            extra={"event_type": "log_file_init_failed", "error_type": type(exc).__name__},
        )

    return logger


def get_logger() -> logging.Logger:
    """Return the shared application structured logger."""
    return logging.getLogger(LOGGER_NAME)


def log_event(level: int, message: str, **fields: Any) -> None:
    """Emit a structured JSON event with explicit contextual fields."""
    get_logger().log(level, message, extra=fields)
