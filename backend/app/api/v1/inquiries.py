"""Executive inquiry submission endpoint with rate limiting, honeypot, and async SMTP."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.core.logging import log_event, redact_email_domain
from app.core.security import (
    extract_client_ip,
    inquiry_rate_limiter,
    is_allowed_origin_or_referer,
)
from app.schemas.inquiry import InquiryRequest, InquiryResponse
from app.services.email_service import (
    EmailDeliveryError,
    dispatch_inquiry_emails,
    generate_reference_id,
)

router = APIRouter(tags=["inquiries"])
contact_router = APIRouter(tags=["contact"])


@router.post("/inquiries", response_model=InquiryResponse)
async def submit_inquiry(payload: InquiryRequest, request: Request) -> InquiryResponse | JSONResponse:
    """Validate, rate-limit, screen for bots, log safely, and dispatch executive inquiry emails."""
    settings: Settings = request.app.state.settings
    request_id: str = getattr(request.state, "request_id", "")
    client_ip: str = getattr(
        request.state,
        "client_ip",
        extract_client_ip(request.scope.get("headers", []), request.scope.get("client")),
    )
    email_domain = redact_email_domain(str(payload.work_email))

    # In production, verify Origin / Referer against explicit allowed origins to block CSRF form posts
    if settings.is_production and not is_allowed_origin_or_referer(
        request.scope.get("headers", []),
        settings.cors_origins_list,
    ):
        log_event(
            logging.WARNING,
            "Rejected cross-site contact submission (Origin/Referer mismatch)",
            event_type="inquiry_origin_rejected",
            request_id=request_id,
            client_ip=client_ip,
        )
        return JSONResponse(
            status_code=403,
            content={"detail": "Cross-site request rejected."},
        )

    allowed, retry_after = inquiry_rate_limiter.check_and_record(client_ip)
    if not allowed:
        log_event(
            logging.WARNING,
            "Inquiry rate limit exceeded",
            event_type="inquiry_rate_limited",
            request_id=request_id,
            client_ip=client_ip,
            interest_area=payload.interest_area,
            email_domain=email_domain,
            retry_after=retry_after,
        )
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry_after)},
            content={
                "detail": "Too many inquiry submissions from this network. Please try again later.",
                "retry_after_seconds": retry_after,
                "request_id": request_id,
            },
        )

    reference_id = generate_reference_id()

    if payload.website_url:
        log_event(
            logging.WARNING,
            "Honeypot field populated; silently suppressing automated submission",
            event_type="inquiry_honeypot_blocked",
            request_id=request_id,
            reference_id=reference_id,
            client_ip=client_ip,
            interest_area=payload.interest_area,
            email_domain=email_domain,
        )
        return InquiryResponse(
            status="accepted",
            reference_id=reference_id,
            request_id=request_id,
            email_mode=settings.email_mode,
            message="Thank you. Your inquiry has been received.",
        )

    log_event(
        logging.INFO,
        "Executive inquiry received",
        event_type="inquiry_received",
        request_id=request_id,
        reference_id=reference_id,
        client_ip=client_ip,
        interest_area=payload.interest_area,
        email_domain=email_domain,
    )

    try:
        await dispatch_inquiry_emails(
            inquiry=payload,
            reference_id=reference_id,
            request_id=request_id,
            settings=settings,
        )
    except EmailDeliveryError:
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    "Your inquiry could not be emailed at this moment. "
                    "Please contact contact@taikishaindia.com directly."
                ),
                "reference_id": reference_id,
                "request_id": request_id,
            },
        )

    return InquiryResponse(
        status="accepted",
        reference_id=reference_id,
        request_id=request_id,
        email_mode=settings.email_mode,
        message=(
            "Thank you for contacting Taikisha India. "
            f"Your inquiry is logged under reference {reference_id}."
        ),
    )


contact_router.add_api_route(
    "/contact",
    submit_inquiry,
    methods=["POST"],
    response_model=InquiryResponse,
    name="submit_contact",
)
