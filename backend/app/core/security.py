"""Security helpers: proxy-aware client IP, sliding-window rate limiter, body guard, sanitizers."""

from __future__ import annotations

import html
import ipaddress
import math
import re
import threading
import time
from collections import deque
from typing import Iterable
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import Settings

_CRLF_RE = re.compile(r"[\r\n]+")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def strip_crlf(value: str) -> str:
    """Remove CR/LF and non-printable control characters to prevent header injection."""
    cleaned = _CRLF_RE.sub(" ", value)
    cleaned = _CONTROL_RE.sub("", cleaned)
    return cleaned.strip()


def sanitize_message_text(value: str) -> str:
    """Normalize line endings and strip null/control bytes while preserving user newlines."""
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    return _CONTROL_RE.sub("", normalized).strip()


def escape_html(value: str) -> str:
    """HTML-escape user-supplied text before rendering into email templates."""
    return html.escape(value, quote=True)


def _normalize_ip(candidate: str | None) -> str | None:
    if not candidate:
        return None
    raw = candidate.strip()
    if not raw:
        return None
    # Strip optional IPv6 brackets or port suffix for IPv4
    if raw.startswith("[") and "]" in raw:
        raw = raw[1 : raw.index("]")]
    elif raw.count(":") == 1 and "." in raw:
        raw = raw.split(":", 1)[0]
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


_TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("fc00::/7"),
)


def _is_trusted_proxy_peer(peer_host: str | None) -> bool:
    """Trust proxy forwarding headers only when immediate peer is Caddy/Docker/local proxy."""
    if not peer_host:
        return False
    lowered = peer_host.strip().lower()
    if lowered in {"testclient", "localhost"}:
        return True
    normalized = _normalize_ip(lowered)
    if not normalized:
        return False
    try:
        addr = ipaddress.ip_address(normalized)
        return any(addr in net for net in _TRUSTED_PROXY_NETWORKS)
    except ValueError:
        return False


def extract_client_ip(headers: Iterable[tuple[bytes, bytes]], client: tuple[str, int] | None) -> str:
    """Extract client IP, honoring X-Forwarded-For / X-Real-IP only behind trusted proxy peers."""
    peer_host = client[0] if client and client[0] else None

    if _is_trusted_proxy_peer(peer_host):
        header_map: dict[bytes, bytes] = {}
        for key, val in headers:
            header_map[key.lower()] = val

        xff = header_map.get(b"x-forwarded-for")
        if xff:
            for part in xff.decode("latin-1", errors="ignore").split(","):
                ip = _normalize_ip(part)
                if ip:
                    return ip

        x_real_ip = header_map.get(b"x-real-ip")
        if x_real_ip:
            ip = _normalize_ip(x_real_ip.decode("latin-1", errors="ignore"))
            if ip:
                return ip

    if peer_host:
        return _normalize_ip(peer_host) or peer_host

    return "unknown"


def _normalize_origin(raw: str | None) -> str | None:
    if not raw:
        return None
    parsed = urlparse(raw.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def is_allowed_origin_or_referer(
    headers: Iterable[tuple[bytes, bytes]],
    allowed_origins: list[str],
) -> bool:
    """Verify Origin or Referer matches an explicit allowed origin (blocks cross-site posts)."""
    allowed = {norm for item in allowed_origins if (norm := _normalize_origin(item))}
    if not allowed:
        return False

    header_map: dict[bytes, bytes] = {}
    for key, val in headers:
        header_map[key.lower()] = val

    origin = _normalize_origin(header_map.get(b"origin", b"").decode("latin-1", errors="ignore"))
    if origin:
        return origin in allowed

    referer = _normalize_origin(header_map.get(b"referer", b"").decode("latin-1", errors="ignore"))
    if referer:
        return referer in allowed

    return False


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window IP rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def configure(self, max_requests: int, window_seconds: int) -> None:
        with self._lock:
            self.max_requests = max_requests
            self.window_seconds = window_seconds

    def check_and_record(self, key: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                oldest = bucket[0]
                retry_after = max(1, math.ceil((oldest + self.window_seconds) - now))
                return False, retry_after

            bucket.append(now)

            # Prevent unbounded memory growth from stale keys
            if len(self._buckets) > 10000:
                stale_keys = [k for k, v in self._buckets.items() if not v or v[-1] <= cutoff]
                for stale in stale_keys:
                    del self._buckets[stale]

            return True, 0

    def reset(self) -> None:
        """Clear all rate-limit buckets (used in automated tests)."""
        with self._lock:
            self._buckets.clear()


inquiry_rate_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=900)


class _PayloadTooLargeError(Exception):
    """Internal sentinel raised when streamed request body exceeds byte limit."""


class BodySizeLimitMiddleware:
    """Pure ASGI middleware enforcing a strict request body byte limit (413)."""

    def __init__(self, app: ASGIApp, max_body_bytes: int = 16384) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET").upper()
        if method not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return

        # Fast-path check on Content-Length header
        for key, value in scope.get("headers", []):
            if key.lower() == b"content-length":
                try:
                    content_length = int(value.decode("ascii"))
                except ValueError:
                    break
                if content_length > self.max_body_bytes:
                    await self._send_413(scope, receive, send)
                    return

        received_bytes = 0

        async def guarded_receive() -> Message:
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request":
                body = message.get("body", b"")
                received_bytes += len(body)
                if received_bytes > self.max_body_bytes:
                    raise _PayloadTooLargeError()
            return message

        try:
            await self.app(scope, guarded_receive, send)
        except _PayloadTooLargeError:
            await self._send_413(scope, receive, send)

    async def _send_413(self, scope: Scope, receive: Receive, send: Send) -> None:
        request_id = scope.get("state", {}).get("request_id", "")
        response = JSONResponse(
            status_code=413,
            content={
                "detail": f"Request body exceeds maximum allowed size of {self.max_body_bytes} bytes.",
                "request_id": request_id,
            },
        )
        await response(scope, receive, send)


def configure_security_middleware(app: FastAPI, settings: Settings) -> None:
    """Attach body-size guard, CORS, and TrustedHost middleware to FastAPI."""
    inquiry_rate_limiter.configure(
        max_requests=settings.rate_limit_max_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )

    # Order matters (LIFO): BodySizeLimit runs inside CORS & TrustedHost
    app.add_middleware(
        BodySizeLimitMiddleware,
        max_body_bytes=settings.max_inquiry_body_bytes,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )

    trusted_hosts = settings.trusted_hosts_list or ["localhost", "127.0.0.1", "testserver"]
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=trusted_hosts,
    )
