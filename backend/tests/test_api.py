"""Comprehensive pytest suite for Taikisha India IoT FastAPI backend."""

from __future__ import annotations

import json
import re
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import inquiry_rate_limiter
from app.main import create_app


@pytest.fixture(autouse=True)
def reset_rate_limiter_between_tests() -> None:
    """Ensure rate-limiter state is isolated for every test case."""
    inquiry_rate_limiter.reset()
    yield
    inquiry_rate_limiter.reset()


@pytest.fixture()
def log_path(tmp_path: Path) -> Path:
    return tmp_path / "logs" / "backend.log"


@pytest.fixture()
def client(log_path: Path) -> TestClient:
    settings = Settings(
        app_env="development",
        app_log_level="INFO",
        log_file_path=str(log_path),
        trusted_hosts="localhost,127.0.0.1,testserver",
        cors_origins="http://localhost:5173,https://anshul-ch.github.io",
        rate_limit_max_requests=5,
        rate_limit_window_seconds=3600,
        max_inquiry_body_bytes=16384,
        email_dry_run=True,
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as test_client:
        yield test_client


def _valid_inquiry(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "full_name": "Kenji Takahashi",
        "company": "Nippon Precision Manufacturing",
        "work_email": "k.takahashi@nippon-mfg.example",
        "phone": "+91 98100 12345",
        "interest_area": "i-TIPS",
        "message": (
            "We would like to schedule an executive briefing on i-TIPS SCADA "
            "deployment for our Pune paint shop line."
        ),
        "website_url": "",
    }
    payload.update(overrides)
    return payload


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert "x-request-id" in resp.headers
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "taikisha-iot-api"
    assert "timestamp" in data


def test_public_health_endpoint_matches_deployment_contract(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_ready_endpoint_dry_run(client: TestClient) -> None:
    resp = client.get("/api/v1/ready")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ready"
    assert data["email_mode"] == "dry_run"


def test_ready_endpoint_returns_503_when_live_smtp_unconfigured(tmp_path: Path) -> None:
    settings = Settings(
        app_env="production",
        log_file_path=str(tmp_path / "logs" / "backend.log"),
        trusted_hosts="localhost,127.0.0.1,testserver",
        email_dry_run=False,
        smtp_username="",
        smtp_password="",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as live_client:
        resp = live_client.get("/api/v1/ready")
        assert resp.status_code == 503
        data = resp.json()
        assert data["status"] == "not_ready"
        assert data["email_mode"] == "live"


def test_valid_inquiry_and_structured_json_logging(client: TestClient, log_path: Path) -> None:
    resp = client.post("/api/v1/inquiries", json=_valid_inquiry())
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "accepted"
    assert re.match(r"^TKS-\d{4}-[0-9A-F]{4}$", body["reference_id"])
    assert body["request_id"] == resp.headers["x-request-id"]
    assert body["email_mode"] == "dry_run"

    # Verify structured JSON audit log written to rotating file without raw email PII
    assert log_path.exists()
    raw_lines = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    entries = [json.loads(line) for line in raw_lines]

    events = {entry.get("event_type") for entry in entries}
    assert "inquiry_received" in events
    assert "email_sent" in events
    assert "http_request" in events

    received_entry = next(e for e in entries if e.get("event_type") == "inquiry_received")
    assert received_entry["reference_id"] == body["reference_id"]
    assert received_entry["interest_area"] == "i-TIPS"
    assert received_entry["email_domain"] == "nippon-mfg.example"

    full_log_text = log_path.read_text(encoding="utf-8")
    assert "k.takahashi@nippon-mfg.example" not in full_log_text


def test_public_contact_route_accepts_contact_field_names(client: TestClient) -> None:
    resp = client.post(
        "/api/contact",
        json={
            "name": "Kenji Takahashi",
            "company": "Nippon Precision Manufacturing",
            "email": "k.takahashi@nippon-mfg.example",
            "phone": "+91 98100 12345",
            "topic": "i-TIPS",
            "message": "Please arrange a short briefing on the i-TIPS plant suite.",
            "honeypot": "",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"
    assert resp.json()["email_mode"] == "dry_run"


def test_public_contact_route_accepts_interest_and_website_fields(client: TestClient) -> None:
    resp = client.post(
        "/api/contact",
        json={
            "name": "Aarav Sharma",
            "company": "Apex Automotive India",
            "email": "a.sharma@apex-auto.example",
            "interest": "Physical AI",
            "message": "Interested in reviewing the Physical AI conveyor cell prototype and XR twin.",
            "website": "",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "accepted"
    assert body["email_mode"] == "dry_run"
    assert re.match(r"^TKS-\d{4}-[0-9A-F]{4}$", body["reference_id"])


@pytest.mark.parametrize(
    "bad_override",
    [
        {"work_email": "not-an-email"},
        {"full_name": "A"},
        {"message": "Too short"},
        {"interest_area": "Unsupported-Product"},
        {"phone": "invalid!phone#number"},
    ],
)
def test_invalid_inquiry_returns_422(
    client: TestClient,
    bad_override: dict[str, object],
) -> None:
    resp = client.post("/api/v1/inquiries", json=_valid_inquiry(**bad_override))
    assert resp.status_code == 422
    data = resp.json()
    assert "errors" in data
    assert "request_id" in data


def test_oversized_payload_returns_413(client: TestClient) -> None:
    huge_payload = _valid_inquiry(message="A" * 20000)
    resp = client.post("/api/v1/inquiries", json=huge_payload)
    assert resp.status_code == 413
    assert "request_id" in resp.json()


def test_honeypot_submission_blocked_and_no_email_sent(
    client: TestClient,
    log_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_dispatch = AsyncMock()
    monkeypatch.setattr("app.api.v1.inquiries.dispatch_inquiry_emails", mock_dispatch)

    resp = client.post(
        "/api/v1/inquiries",
        json=_valid_inquiry(website_url="https://spam-bot.example"),
    )
    assert resp.status_code == 200
    mock_dispatch.assert_not_awaited()

    entries = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any(e.get("event_type") == "inquiry_honeypot_blocked" for e in entries)


def test_rate_limiting_returns_429_with_retry_after(client: TestClient) -> None:
    headers_ip_a = {"X-Forwarded-For": "203.0.113.42"}
    for _ in range(5):
        resp = client.post("/api/v1/inquiries", json=_valid_inquiry(), headers=headers_ip_a)
        assert resp.status_code == 200

    blocked = client.post("/api/v1/inquiries", json=_valid_inquiry(), headers=headers_ip_a)
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers
    assert int(blocked.headers["retry-after"]) >= 1

    # A distinct client IP behind the proxy must still be allowed
    other_ip = client.post(
        "/api/v1/inquiries",
        json=_valid_inquiry(),
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert other_ip.status_code == 200


def test_html_email_template_escaping_metadata_and_ist_timestamp() -> None:
    from app.schemas.inquiry import InquiryRequest
    from app.services.email_service import _build_team_alert_email

    settings = Settings(
        inquiry_recipient_email="anshulch.1606@gmail.com",
        smtp_from_email="noreply@taikishaindia.com",
        email_dry_run=True,
    )
    inquiry = InquiryRequest(
        name='<script>alert("xss")</script> & Co',
        company='Taikisha "Test" <Plant>',
        email="sender@example.com",
        phone="+91 98100 12345",
        interest="i-Vision",
        message='Line 1 with <b>HTML</b> & "quotes"\nLine 2 with <img src=x onerror=alert(1)>',
        website="",
    )

    msg = _build_team_alert_email(
        inquiry=inquiry,
        reference_id="TKS-2026-ABCD",
        request_id="req-trace-1234",
        settings=settings,
    )
    assert msg["To"] == "anshulch.1606@gmail.com"
    assert msg["Reply-To"] == "sender@example.com"

    plain_part = msg.get_body(preferencelist=("plain",))
    html_part = msg.get_body(preferencelist=("html",))
    assert plain_part is not None
    assert html_part is not None

    plain_text = plain_part.get_content()
    html_text = html_part.get_content()

    assert "Taikisha India — IoT Department Inquiry" in plain_text
    assert "IST" in plain_text
    assert "i-Vision" in plain_text

    # Responsive branded light layout & IST timestamp checks
    assert "#F4F7FB" in html_text
    assert "#2678C5" in html_text
    assert "max-width:600px" in html_text
    assert "Taikisha India — IoT Department Inquiry" in html_text
    assert "Taikisha India IoT Showcase" in html_text
    assert "IST" in html_text
    assert "i-Vision" in html_text

    # Strict HTML injection prevention checks
    assert "<script>" not in html_text
    assert "<img src=x" not in html_text
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt; &amp; Co" in html_text
    assert "Taikisha &quot;Test&quot; &lt;Plant&gt;" in html_text
    assert "&lt;b&gt;HTML&lt;/b&gt; &amp; &quot;quotes&quot;<br>Line 2" in html_text


def test_live_smtp_dispatch_targets_configured_recipient(
    log_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent_messages = []

    async def fake_send(message, **kwargs):  # type: ignore[no-untyped-def]
        sent_messages.append((message, kwargs))

    monkeypatch.setattr("app.services.email_service.aiosmtplib.send", fake_send)

    settings = Settings(
        app_env="development",
        log_file_path=str(log_path),
        trusted_hosts="localhost,127.0.0.1,testserver",
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_use_tls=True,
        smtp_username="mailer@example.com",
        smtp_password="app-password-placeholder",
        smtp_from_email="mailer@example.com",
        inquiry_recipient_email="anshulch.1606@gmail.com",
        email_dry_run=False,
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as live_client:
        resp = live_client.post(
            "/api/contact",
            json={
                "name": "Priya Nair",
                "company": "Bharat Motors Ltd",
                "email": "priya@bharat-motors.example",
                "phone": "+91 98200 11223",
                "interest": "i-TIPS",
                "message": "Please share an architecture walkthrough for i-TIPS SCADA.",
                "website": "",
            },
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["email_mode"] == "live"
    assert len(sent_messages) == 2
    team_msg, team_kwargs = sent_messages[0]
    visitor_msg, _ = sent_messages[1]
    assert team_msg["To"] == "anshulch.1606@gmail.com"
    assert visitor_msg["To"] == "priya@bharat-motors.example"
    assert team_kwargs["hostname"] == "smtp.gmail.com"
    assert team_kwargs["port"] == 587
    assert team_kwargs["start_tls"] is True
    assert team_kwargs["use_tls"] is False


def test_content_api_returns_authoritative_catalog_with_cache_header(client: TestClient) -> None:
    resp = client.get("/api/content")
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "public, max-age=300"
    assert "x-request-id" in resp.headers

    data = resp.json()
    assert [p["id"] for p in data["products"]] == ["i-tips", "i-vision", "i-assist"]
    assert [r["id"] for r in data["research"]] == ["xr", "physical-ai"]
    assert len(data["architecture"]["modules"]) == 5
    assert len(data["architecture"]["hardware"]) == 3

    # Verify Gurugram HQ only and zero Pune references
    raw_text = json.dumps(data)
    assert "Gurugram HQ" in raw_text
    assert "Pune" not in raw_text


def test_production_disables_docs_and_blocks_cross_site_contact(log_path: Path) -> None:
    settings = Settings(
        app_env="production",
        log_file_path=str(log_path),
        cors_origins="https://iot.taikishaindia.com,*",
        trusted_hosts="testserver,iot.taikishaindia.com",
        email_dry_run=True,
    )
    assert "*" not in settings.cors_origins_list

    app = create_app(custom_settings=settings)
    with TestClient(app) as prod_client:
        assert prod_client.get("/api/docs").status_code == 404
        assert prod_client.get("/api/openapi.json").status_code == 404
        assert prod_client.get("/redoc").status_code == 404

        # Cross-site / missing origin rejected with 403
        blocked = prod_client.post(
            "/api/contact",
            json=_valid_inquiry(),
            headers={"Origin": "https://evil-site.example"},
        )
        assert blocked.status_code == 403

        # Allowed origin succeeds cleanly
        allowed = prod_client.post(
            "/api/contact",
            json=_valid_inquiry(),
            headers={"Origin": "https://iot.taikishaindia.com"},
        )
        assert allowed.status_code == 200


def test_untrusted_public_peer_cannot_spoof_x_forwarded_for() -> None:
    from app.core.security import extract_client_ip

    spoofed = extract_client_ip(
        headers=[(b"x-forwarded-for", b"1.2.3.4")],
        client=("198.51.100.77", 54321),
    )
    assert spoofed == "198.51.100.77"

    trusted_proxy = extract_client_ip(
        headers=[(b"x-forwarded-for", b"203.0.113.55")],
        client=("172.18.0.2", 54321),
    )
    assert trusted_proxy == "203.0.113.55"


def test_global_exception_handler_hides_internal_details(log_path: Path) -> None:
    settings = Settings(
        app_env="production",
        log_file_path=str(log_path),
        trusted_hosts="testserver",
        email_dry_run=True,
    )
    app = create_app(custom_settings=settings)

    @app.get("/api/test-boom")
    async def boom() -> None:
        raise RuntimeError("sensitive internal db string password=supersecret")

    with TestClient(app, raise_server_exceptions=False) as err_client:
        resp = err_client.get("/api/test-boom")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Internal server error"}

    # Verify log redacts secret and includes standard fields
    lines = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert lines
    assert any(
        entry.get("path") == "/api/test-boom"
        and entry.get("status_code") == 500
        and "request_id" in entry
        and "duration_ms" in entry
        and "client_ip" in entry
        for entry in lines
    )
    assert "supersecret" not in log_path.read_text(encoding="utf-8")
