"""Request audit middleware assigning X-Request-ID via contextvars and emitting structured logs."""

from __future__ import annotations

import logging
import re
import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.security import extract_client_ip
from app.logging_config import (
    client_ip_ctx,
    duration_ms_ctx,
    log_event,
    method_ctx,
    path_ctx,
    request_id_ctx,
    status_code_ctx,
)

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_QUIET_HEALTH_PATHS = {"/api/health", "/api/v1/health"}


class RequestLoggerMiddleware:
    """Pure ASGI middleware attaching X-Request-ID, populating contextvars, and logging latency."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = scope.get("headers", [])
        incoming_id = None
        for key, value in headers:
            if key.lower() == b"x-request-id":
                decoded = value.decode("latin-1", errors="ignore").strip()
                if _SAFE_REQUEST_ID_RE.match(decoded):
                    incoming_id = decoded
                break

        request_id = incoming_id or str(uuid.uuid4())
        scope.setdefault("state", {})["request_id"] = request_id

        client_ip = extract_client_ip(headers, scope.get("client"))
        scope["state"]["client_ip"] = client_ip

        method = scope.get("method", "GET")
        path = scope.get("path", "/")
        start = time.perf_counter()
        status_code = 500

        req_tok = request_id_ctx.set(request_id)
        meth_tok = method_ctx.set(method)
        path_tok = path_ctx.set(path)
        ip_tok = client_ip_ctx.set(client_ip)
        status_tok = status_code_ctx.set(None)
        dur_tok = duration_ms_ctx.set(None)

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message.get("status", 500))
                raw_headers = list(message.get("headers", []))
                has_header = any(k.lower() == b"x-request-id" for k, _ in raw_headers)
                if not has_header:
                    raw_headers.append((b"x-request-id", request_id.encode("ascii")))
                message["headers"] = raw_headers
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            status_code_ctx.set(status_code)
            duration_ms_ctx.set(duration_ms)
            log_level = (
                logging.ERROR
                if status_code >= 500
                else logging.WARNING
                if status_code >= 400
                else logging.DEBUG
                if path in _QUIET_HEALTH_PATHS
                else logging.INFO
            )
            log_event(
                log_level,
                "HTTP request completed",
                event_type="http_request",
                request_id=request_id,
                method=method,
                path=path,
                client_ip=client_ip,
                status_code=status_code,
                duration_ms=duration_ms,
            )
            request_id_ctx.reset(req_tok)
            method_ctx.reset(meth_tok)
            path_ctx.reset(path_tok)
            client_ip_ctx.reset(ip_tok)
            status_code_ctx.reset(status_tok)
            duration_ms_ctx.reset(dur_tok)
