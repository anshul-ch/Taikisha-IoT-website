"""Async SMTP/TLS email dispatch service for Taikisha India IoT inquiries."""

from __future__ import annotations

import html
import logging
import secrets
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr
from urllib.parse import quote

import aiosmtplib

from app.core.config import Settings
from app.core.logging import log_event, redact_email_domain
from app.core.security import strip_crlf
from app.schemas.inquiry import InquiryRequest

SMTP_TIMEOUT_SECONDS = 10.0

# Fixed UTC+05:30 offset guarantees reliable IST formatting across Windows, Linux, and slim Docker images
IST_TZ = timezone(timedelta(hours=5, minutes=30), name="IST")

# Category accent tokens for structured Interest pills (light, crisp, email-client safe)
_INTEREST_BADGE_STYLES: dict[str, tuple[str, str, str]] = {
    "i-TIPS": ("#EBF4FC", "#1D5FA0", "#BFDBFE"),
    "i-Vision": ("#EEF2FF", "#4338CA", "#C7D2FE"),
    "i-Assist": ("#F0FDFA", "#0F766E", "#99F6E4"),
    "XR": ("#E0F2FE", "#0369A1", "#BAE6FD"),
    "Physical AI": ("#FFFBEB", "#B45309", "#FDE68A"),
    "General Inquiry": ("#F1F5F9", "#334155", "#CBD5E1"),
}


class EmailDeliveryError(Exception):
    """Raised when live SMTP email delivery fails."""


def generate_reference_id() -> str:
    """Generate a human-readable corporate inquiry reference ID (e.g. TKS-2026-8F4A)."""
    year = datetime.now(IST_TZ).year
    suffix = secrets.token_hex(2).upper()
    return f"TKS-{year}-{suffix}"


def _format_ist_timestamp(dt: datetime | None = None) -> str:
    """Return a clean human-readable IST timestamp (e.g. '10 Dec 2026, 01:15 PM IST')."""
    current = (dt or datetime.now(IST_TZ)).astimezone(IST_TZ)
    return current.strftime("%d %b %Y, %I:%M %p IST")


def _esc(value: str) -> str:
    """Strictly escape user-supplied strings before HTML interpolation."""
    return html.escape(value, quote=True)


def _build_team_alert_email(
    inquiry: InquiryRequest,
    reference_id: str,
    request_id: str,
    settings: Settings,
) -> EmailMessage:
    msg = EmailMessage()
    sender_name = strip_crlf(settings.smtp_from_name)
    sender_email = strip_crlf(settings.smtp_from_email)
    recipient = strip_crlf(settings.inquiry_recipient_email)
    reply_email = strip_crlf(str(inquiry.work_email))
    submitted_ist = _format_ist_timestamp()

    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = recipient
    msg["Reply-To"] = reply_email
    msg["Subject"] = f"[{reference_id}] Taikisha India IoT Inquiry — {inquiry.interest_area} ({inquiry.company})"

    phone_display = inquiry.phone or "Not provided"
    plain_body = (
        f"Taikisha India — IoT Department Inquiry\n"
        f"{'=' * 48}\n"
        f"Reference ID : {reference_id}\n"
        f"Submitted    : {submitted_ist}\n"
        f"Interest     : {inquiry.interest_area}\n\n"
        f"Sender Name  : {inquiry.full_name}\n"
        f"Email        : {reply_email}\n"
        f"Organization : {inquiry.company}\n"
        f"Phone        : {phone_display}\n\n"
        f"Message:\n"
        f"{'-' * 48}\n"
        f"{inquiry.message}\n"
        f"{'-' * 48}\n\n"
        f"Submitted via the Taikisha India IoT Showcase website.\n"
        f"Trace ID: {request_id}\n"
    )
    msg.set_content(plain_body)

    # Strictly escape all user-supplied and dynamic values before injecting into HTML
    safe_ref = _esc(reference_id)
    safe_trace = _esc(request_id or "N/A")
    safe_time = _esc(submitted_ist)
    safe_name = _esc(inquiry.full_name)
    safe_company = _esc(inquiry.company)
    safe_email = _esc(reply_email)
    safe_phone = _esc(phone_display)
    safe_area = _esc(inquiry.interest_area)
    safe_message = _esc(inquiry.message).replace("\n", "<br>")

    reply_subject = quote(f"Re: [{reference_id}] Taikisha India IoT Inquiry — {inquiry.interest_area}")
    safe_mailto = _esc(f"mailto:{reply_email}?subject={reply_subject}")

    badge_bg, badge_fg, badge_border = _INTEREST_BADGE_STYLES.get(
        inquiry.interest_area,
        ("#EBF4FC", "#1D5FA0", "#BFDBFE"),
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>Taikisha India — IoT Department Inquiry</title>
</head>
<body style="margin:0;padding:0;background-color:#F4F7FB;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0F172A;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F4F7FB;width:100%;margin:0;padding:0;">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <!--[if mso]>
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" align="center">
        <tr><td>
        <![endif]-->
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;margin:0 auto;background-color:#FFFFFF;border:1px solid #DCE4EE;border-radius:14px;overflow:hidden;border-collapse:separate;">
          <!-- Branded Header Bar (#2678C5) -->
          <tr>
            <td style="background-color:#2678C5;padding:24px 28px;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="vertical-align:middle;">
                    <p style="margin:0 0 4px 0;font-size:11px;line-height:1.4;letter-spacing:0.12em;text-transform:uppercase;color:#DCEFFE;font-weight:700;">
                      Taikisha Engineering India Pvt. Ltd.
                    </p>
                    <h1 style="margin:0;font-size:20px;line-height:1.25;font-weight:700;color:#FFFFFF;">
                      Taikisha India — IoT Department Inquiry
                    </h1>
                  </td>
                  <td align="right" style="vertical-align:top;padding-left:12px;">
                    <span style="display:inline-block;background-color:#1D62A3;border:1px solid #5AA2E0;border-radius:999px;padding:5px 11px;font-family:Consolas,'Courier New',monospace;font-size:11px;font-weight:700;color:#FFFFFF;white-space:nowrap;">
                      {safe_ref}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Interest Pill & Timestamp Banner -->
          <tr>
            <td style="padding:20px 28px 16px 28px;border-bottom:1px solid #EEF3F9;background-color:#FAFBFD;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="vertical-align:middle;">
                    <span style="display:inline-block;font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#64748B;margin-right:8px;">
                      Interest:
                    </span>
                    <span style="display:inline-block;background-color:{badge_bg};color:{badge_fg};border:1px solid {badge_border};border-radius:999px;padding:4px 12px;font-size:12px;font-weight:700;line-height:1.3;">
                      {safe_area}
                    </span>
                  </td>
                  <td align="right" style="vertical-align:middle;font-size:12px;color:#64748B;white-space:nowrap;padding-left:10px;">
                    {safe_time}
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Structured Sender Metadata Grid -->
          <tr>
            <td style="padding:22px 28px 8px 28px;">
              <p style="margin:0 0 12px 0;font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#64748B;">
                Sender Details
              </p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;border-spacing:0 8px;">
                <tr>
                  <td width="50%" style="padding:12px 14px;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;vertical-align:top;">
                    <div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#64748B;margin-bottom:4px;">
                      Sender Name
                    </div>
                    <div style="font-size:14px;font-weight:600;color:#0F172A;line-height:1.4;">
                      {safe_name}
                    </div>
                  </td>
                  <td width="10" style="font-size:0;line-height:0;">&nbsp;</td>
                  <td width="50%" style="padding:12px 14px;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;vertical-align:top;">
                    <div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#64748B;margin-bottom:4px;">
                      Company / Organization
                    </div>
                    <div style="font-size:14px;font-weight:600;color:#0F172A;line-height:1.4;">
                      {safe_company}
                    </div>
                  </td>
                </tr>
                <tr>
                  <td width="50%" style="padding:12px 14px;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;vertical-align:top;">
                    <div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#64748B;margin-bottom:4px;">
                      Work Email
                    </div>
                    <div style="font-size:13.5px;font-weight:600;line-height:1.4;word-break:break-all;">
                      <a href="mailto:{safe_email}" style="color:#2678C5;text-decoration:none;">{safe_email}</a>
                    </div>
                  </td>
                  <td width="10" style="font-size:0;line-height:0;">&nbsp;</td>
                  <td width="50%" style="padding:12px 14px;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;vertical-align:top;">
                    <div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#64748B;margin-bottom:4px;">
                      Phone
                    </div>
                    <div style="font-size:14px;font-weight:600;color:#0F172A;line-height:1.4;">
                      {safe_phone}
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Formatted Inquiry Message Block -->
          <tr>
            <td style="padding:10px 28px 24px 28px;">
              <p style="margin:0 0 8px 0;font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#64748B;">
                Message
              </p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F4F7FB;border:1px solid #E2E8F0;border-left:4px solid #2678C5;border-radius:10px;">
                <tr>
                  <td style="padding:16px 18px;font-size:14px;line-height:1.65;color:#1E293B;">
                    {safe_message}
                  </td>
                </tr>
              </table>

              <!-- Quick Reply Action -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-top:20px;">
                <tr>
                  <td style="background-color:#2678C5;border-radius:8px;">
                    <a href="{safe_mailto}" style="display:inline-block;padding:11px 20px;font-size:13px;font-weight:600;color:#FFFFFF;text-decoration:none;">
                      Reply to {safe_name} &rarr;
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Subtle Website Footer -->
          <tr>
            <td style="padding:16px 28px;background-color:#EEF3F9;border-top:1px solid #DCE4EE;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="font-size:11.5px;line-height:1.5;color:#64748B;">
                    Submitted via the <strong style="color:#334155;">Taikisha India IoT Showcase</strong> website &middot; Submitted {safe_time}
                  </td>
                </tr>
                <tr>
                  <td style="padding-top:4px;font-family:Consolas,'Courier New',monospace;font-size:10.5px;color:#94A3B8;">
                    Reference: {safe_ref} &middot; Trace ID: {safe_trace}
                  </td>
                </tr>
              </table>
            </td>
          </tr>
        </table>
        <!--[if mso]>
        </td></tr>
        </table>
        <![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>"""
    msg.add_alternative(html_body, subtype="html")
    return msg


def _build_visitor_confirmation_email(
    inquiry: InquiryRequest,
    reference_id: str,
    settings: Settings,
) -> EmailMessage:
    msg = EmailMessage()
    sender_name = strip_crlf(settings.smtp_from_name)
    sender_email = strip_crlf(settings.smtp_from_email)
    submitted_ist = _format_ist_timestamp()

    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = strip_crlf(str(inquiry.work_email))
    msg["Subject"] = f"Thank you for contacting Taikisha India IoT [{reference_id}]"

    plain_body = (
        f"Dear {inquiry.full_name},\n\n"
        f"Thank you for reaching out to Taikisha Engineering India Pvt. Ltd. regarding "
        f"{inquiry.interest_area}.\n\n"
        f"Reference ID : {reference_id}\n"
        f"Submitted    : {submitted_ist}\n\n"
        f"Our IoT engineering team has received your message and will follow up shortly.\n\n"
        f"Warm regards,\n"
        f"Taikisha India — IoT Department\n"
        f"{settings.inquiry_recipient_email}\n"
    )
    msg.set_content(plain_body)

    safe_name = _esc(inquiry.full_name)
    safe_area = _esc(inquiry.interest_area)
    safe_ref = _esc(reference_id)
    safe_time = _esc(submitted_ist)
    safe_team_email = _esc(settings.inquiry_recipient_email)

    html_body = f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Taikisha India — Inquiry Confirmation</title>
</head>
<body style="margin:0;padding:0;background-color:#F4F7FB;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0F172A;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F4F7FB;width:100%;">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <!--[if mso]>
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" align="center">
        <tr><td>
        <![endif]-->
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;margin:0 auto;background-color:#FFFFFF;border:1px solid #DCE4EE;border-radius:14px;overflow:hidden;border-collapse:separate;">
          <tr>
            <td style="background-color:#2678C5;padding:22px 28px;">
              <p style="margin:0 0 4px 0;font-size:11px;letter-spacing:0.12em;text-transform:uppercase;color:#DCEFFE;font-weight:700;">
                Taikisha Engineering India Pvt. Ltd.
              </p>
              <h1 style="margin:0;font-size:19px;font-weight:700;color:#FFFFFF;">
                We have received your inquiry
              </h1>
            </td>
          </tr>
          <tr>
            <td style="padding:26px 28px;">
              <p style="margin:0 0 14px 0;font-size:14px;line-height:1.6;color:#1E293B;">
                Dear {safe_name},
              </p>
              <p style="margin:0 0 18px 0;font-size:14px;line-height:1.65;color:#334155;">
                Thank you for contacting Taikisha India regarding <strong style="color:#0F172A;">{safe_area}</strong>.
                Our IoT engineering team has received your inquiry and will respond promptly.
              </p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#EBF4FC;border:1px solid #BFDBFE;border-radius:10px;margin-bottom:20px;">
                <tr>
                  <td style="padding:14px 18px;font-size:13.5px;color:#0F172A;">
                    <strong>Reference ID:</strong>
                    <span style="font-family:Consolas,'Courier New',monospace;font-weight:700;color:#1D5FA0;">{safe_ref}</span>
                    <div style="margin-top:4px;font-size:12px;color:#475569;">Submitted: {safe_time}</div>
                  </td>
                </tr>
              </table>
              <p style="margin:0;font-size:13px;line-height:1.6;color:#475569;">
                Best regards,<br>
                <strong style="color:#0F172A;">Taikisha India — IoT Department</strong><br>
                <a href="mailto:{safe_team_email}" style="color:#2678C5;text-decoration:none;">{safe_team_email}</a>
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:14px 28px;background-color:#EEF3F9;border-top:1px solid #DCE4EE;font-size:11.5px;color:#64748B;">
              Sent automatically by the Taikisha India IoT Showcase website.
            </td>
          </tr>
        </table>
        <!--[if mso]>
        </td></tr>
        </table>
        <![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>"""
    msg.add_alternative(html_body, subtype="html")
    return msg


async def _send_smtp_message(message: EmailMessage, settings: Settings) -> None:
    """Send a single EmailMessage using aiosmtplib with mutually exclusive TLS/STARTTLS flags."""
    if settings.smtp_use_tls:
        use_tls = settings.smtp_port == 465
        start_tls = not use_tls
    else:
        use_tls = False
        start_tls = False

    send_kwargs: dict[str, object] = {
        "hostname": settings.smtp_host,
        "port": settings.smtp_port,
        "timeout": SMTP_TIMEOUT_SECONDS,
        "use_tls": use_tls,
        "start_tls": start_tls,
    }
    if settings.smtp_username:
        send_kwargs["username"] = settings.smtp_username
    if settings.smtp_password:
        send_kwargs["password"] = settings.smtp_password

    await aiosmtplib.send(message, **send_kwargs)


async def dispatch_inquiry_emails(
    inquiry: InquiryRequest,
    reference_id: str,
    request_id: str,
    settings: Settings,
) -> None:
    """Send internal team alert + visitor confirmation (or safely dry-run log)."""
    team_email = _build_team_alert_email(inquiry, reference_id, request_id, settings)
    visitor_email = _build_visitor_confirmation_email(inquiry, reference_id, settings)
    email_domain = redact_email_domain(str(inquiry.work_email))
    recipient_domain = redact_email_domain(settings.inquiry_recipient_email)

    if settings.email_dry_run:
        log_event(
            logging.INFO,
            "Inquiry email dispatch simulated in dry-run mode",
            event_type="email_sent",
            email_mode="dry_run",
            request_id=request_id,
            reference_id=reference_id,
            interest_area=inquiry.interest_area,
            email_domain=email_domain,
            recipient_domain=recipient_domain,
            subject=str(team_email["Subject"]),
        )
        return

    if not settings.smtp_ready:
        log_event(
            logging.ERROR,
            "SMTP credentials incomplete while EMAIL_DRY_RUN=false",
            event_type="email_failed",
            email_mode="live",
            request_id=request_id,
            reference_id=reference_id,
            interest_area=inquiry.interest_area,
            email_domain=email_domain,
            error_type="SMTPConfigurationError",
        )
        raise EmailDeliveryError("Email service is temporarily unavailable.")

    try:
        await _send_smtp_message(team_email, settings)
        await _send_smtp_message(visitor_email, settings)
    except Exception as exc:
        log_event(
            logging.ERROR,
            "Async SMTP dispatch failed",
            event_type="email_failed",
            email_mode="live",
            request_id=request_id,
            reference_id=reference_id,
            interest_area=inquiry.interest_area,
            email_domain=email_domain,
            error_type=type(exc).__name__,
        )
        raise EmailDeliveryError("Unable to dispatch inquiry email at this time.") from exc

    log_event(
        logging.INFO,
        "Inquiry emails dispatched successfully via SMTP",
        event_type="email_sent",
        email_mode="live",
        request_id=request_id,
        reference_id=reference_id,
        interest_area=inquiry.interest_area,
        email_domain=email_domain,
        recipient_domain=recipient_domain,
    )
