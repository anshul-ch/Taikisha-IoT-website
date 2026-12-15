"""Standardized Python logging configuration via dictConfig, contextvars, and secret/PII redaction."""

from __future__ import annotations

import contextvars
import json
import logging
import logging.config
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOGGER_NAME = "taikisha.iot.api"
SERVICE_NAME = "taikisha-iot-backend"

# Per-request contextvars populated by RequestLoggerMiddleware so every log record carries request metadata
request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
method_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("method", default="-")
path_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("path", default="-")
status_code_ctx: contextvars.ContextVar[int | None] = contextvars.ContextVar(
    "status_code", default=None
)
duration_ms_ctx: contextvars.ContextVar[float | None] = contextvars.ContextVar(
    "duration_ms", default=None
)
client_ip_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("client_ip", default="-")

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
    "request_id",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "client_ip",
}

_SENSITIVE_FIELD_SUBSTRINGS = (
    "password",
    "secret",
    "token",
    "authorization",
    "cookie",
    "email_body",
    "html_body",
    "text_body",
    "raw_body",
    "smtp_password",
)

_SECRET_INLINE_RE = re.compile(
    r"(?i)(smtp_password|password|secret|authorization|bearer)\s*[:=]\s*\S+"
)


def redact_email_domain(email: str | None) -> str:
    """Extract only the domain portion of an email address for PII-safe audit logs."""
    if not email or "@" not in email:
        return "unknown"
    domain = email.rsplit("@", 1)[-1].strip().lower()
    return domain or "unknown"


def _sanitize_message(text: str) -> str:
    return _SECRET_INLINE_RE.sub(r"\1=[REDACTED]", text)


class RequestContextFilter(logging.Filter):
    """Injects contextvars fields onto every LogRecord (including uvicorn.* and app.*)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_ctx.get()
        if not hasattr(record, "method"):
            record.method = method_ctx.get()
        if not hasattr(record, "path"):
            record.path = path_ctx.get()
        if not hasattr(record, "status_code"):
            record.status_code = status_code_ctx.get()
        if not hasattr(record, "duration_ms"):
            record.duration_ms = duration_ms_ctx.get()
        if not hasattr(record, "client_ip"):
            record.client_ip = client_ip_ctx.get()
        return True


class StandardJsonFormatter(logging.Formatter):
    """Production single-line NDJSON formatter (RFC 3339 UTC, service/env metadata, secret redaction)."""

    def __init__(self, *, service: str = SERVICE_NAME, app_env: str = "development") -> None:
        super().__init__()
        self.service = service
        self.app_env = app_env

    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds")
        payload: dict[str, Any] = {
            "timestamp": ts.replace("+00:00", "Z"),
            "level": record.levelname,
            "service": self.service,
            "env": self.app_env,
            "logger": record.name,
            "request_id": getattr(record, "request_id", request_id_ctx.get()),
            "method": getattr(record, "method", method_ctx.get()),
            "path": getattr(record, "path", path_ctx.get()),
            "status_code": getattr(record, "status_code", status_code_ctx.get()),
            "duration_ms": getattr(record, "duration_ms", duration_ms_ctx.get()),
            "client_ip": getattr(record, "client_ip", client_ip_ctx.get()),
            "message": _sanitize_message(record.getMessage()),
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
            payload["traceback"] = _sanitize_message(self.formatException(record.exc_info))

        return json.dumps(payload, ensure_ascii=True, default=str)


class StructuredDevFormatter(logging.Formatter):
    """Clean, readable structured development formatter carrying all standard fields."""

    def format(self, record: logging.LogRecord) -> str:
        ts = (
            datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
        )
        req_id = getattr(record, "request_id", request_id_ctx.get())
        method = getattr(record, "method", method_ctx.get())
        path = getattr(record, "path", path_ctx.get())
        status = getattr(record, "status_code", status_code_ctx.get())
        duration = getattr(record, "duration_ms", duration_ms_ctx.get())
        client_ip = getattr(record, "client_ip", client_ip_ctx.get())
        msg = _sanitize_message(record.getMessage())

        extras: list[str] = []
        for key, value in record.__dict__.items():
            if key in _RESERVED_RECORD_KEYS or key.startswith("_"):
                continue
            lowered = key.lower()
            safe_val = "[REDACTED]" if any(t in lowered for t in _SENSITIVE_FIELD_SUBSTRINGS) else value
            extras.append(f"{key}={safe_val}")

        if record.exc_info and record.exc_info[0] is not None:
            extras.append(f"exception_type={record.exc_info[0].__name__}")

        suffix = f" | {' '.join(extras)}" if extras else ""
        status_str = "-" if status is None else str(status)
        dur_str = "-" if duration is None else f"{duration}ms"
        return (
            f"{ts} | {record.levelname:<7} | {record.name} | req={req_id} "
            f"| {method} {path} status={status_str} dur={dur_str} ip={client_ip} "
            f"| {msg}{suffix}"
        )


def configure_logging(
    log_level: str = "INFO",
    log_file: Path | None = None,
    app_env: str = "development",
) -> logging.Logger:
    """Configure unified stdout + rotating NDJSON app.log & error.log via dictConfig."""
    level_name = log_level.upper()
    if level_name not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        level_name = "INFO"

    use_json = app_env.lower() == "production"
    stdout_formatter = "json" if use_json else "dev"

    handlers: dict[str, Any] = {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "level": level_name,
            "formatter": stdout_formatter,
            "filters": ["request_context"],
        }
    }
    active_handler_names = ["stdout"]

    if log_file is not None:
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            error_log_file = log_file.with_name("backend-errors.log")
            handlers["rotating_file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": str(log_file),
                "maxBytes": 10 * 1024 * 1024,  # 10 MB
                "backupCount": 5,
                "encoding": "utf-8",
                "level": level_name,
                "formatter": "json",
                "filters": ["request_context"],
            }
            handlers["error_file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": str(error_log_file),
                "maxBytes": 10 * 1024 * 1024,  # 10 MB
                "backupCount": 5,
                "encoding": "utf-8",
                "level": "WARNING",
                "formatter": "json",
                "filters": ["request_context"],
            }
            active_handler_names.extend(["rotating_file", "error_file"])
        except OSError:
            pass

    dict_config: dict[str, Any] = {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "request_context": {
                "()": "app.logging_config.RequestContextFilter",
            }
        },
        "formatters": {
            "json": {
                "()": "app.logging_config.StandardJsonFormatter",
                "service": SERVICE_NAME,
                "app_env": app_env,
            },
            "dev": {
                "()": "app.logging_config.StructuredDevFormatter",
            },
        },
        "handlers": handlers,
        "loggers": {
            LOGGER_NAME: {
                "handlers": active_handler_names,
                "level": level_name,
                "propagate": False,
            },
            "app": {
                "handlers": active_handler_names,
                "level": level_name,
                "propagate": False,
            },
            "uvicorn": {
                "handlers": active_handler_names,
                "level": level_name,
                "propagate": False,
            },
            "uvicorn.error": {
                "handlers": active_handler_names,
                "level": level_name,
                "propagate": False,
            },
            # Silenced below WARNING to avoid duplicate request lines alongside RequestLoggerMiddleware
            "uvicorn.access": {
                "handlers": active_handler_names,
                "level": "WARNING",
                "propagate": False,
            },
        },
        "root": {
            "handlers": active_handler_names,
            "level": level_name,
        },
    }

    logging.config.dictConfig(dict_config)
    return logging.getLogger(LOGGER_NAME)


def get_logger(name: str = LOGGER_NAME) -> logging.Logger:
    """Return a structured application logger."""
    return logging.getLogger(name)


def log_event(level: int, message: str, **fields: Any) -> None:
    """Emit a structured log record with explicit contextual fields."""
    get_logger().log(level, message, extra=fields)
