"""Real Email and SMS notification providers (Resend, SendGrid, Amazon SES, SMTP, MSG91, Twilio).

Security invariants:
- Never log plaintext OTPs or provider secrets.
- Never return OTP values to API callers.
- If no external provider is configured, fail closed (503) rather than simulating OTP success in production.
"""

from datetime import datetime, timezone
from email.message import EmailMessage
import hashlib
import hmac
import json
import logging
import smtplib
from typing import Protocol

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger("janadhikar.notifications")


class NotificationError(Exception):
    """Raised when an external Email/SMS provider fails or is misconfigured."""

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class NotificationBackend(Protocol):
    def send_email_otp(self, to_email: str, otp: str, purpose_label: str, expires_minutes: int) -> None: ...
    def send_sms_otp(self, to_phone_e164: str, otp: str, purpose_label: str, expires_minutes: int) -> None: ...
    def send_security_alert_email(self, to_email: str, subject: str, body: str) -> None: ...
    def send_security_alert_sms(self, to_phone_e164: str, body: str) -> None: ...


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if not domain:
        return "***"
    if len(local) <= 2:
        masked_local = local[0] + "*"
    else:
        masked_local = local[0] + ("*" * min(5, len(local) - 2)) + local[-1]
    return f"{masked_local}@{domain}"


def mask_phone(phone_e164: str) -> str:
    if len(phone_e164) <= 6:
        return "***"
    prefix = phone_e164[:3]
    suffix = phone_e164[-4:]
    return f"{prefix}{'*' * max(4, len(phone_e164) - 7)}{suffix}"


def _aws_sigv4_headers(
    method: str,
    host: str,
    path: str,
    payload: bytes,
    region: str,
    service: str,
    access_key: str,
    secret_key: str,
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(payload).hexdigest()
    canonical_headers = (
        f"content-type:application/json\n"
        f"host:{host}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-date"
    canonical_request = f"{method}\n{path}\n\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = (
        f"AWS4-HMAC-SHA256\n{amz_date}\n{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )

    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    k_signing = _sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "Content-Type": "application/json",
        "X-Amz-Date": amz_date,
        "Authorization": authorization,
    }


class ProductionNotificationService:
    """Real HTTPS/SMTP notification dispatcher configured via environment variables."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def _send_email(self, to_email: str, subject: str, html_body: str, text_body: str) -> None:
        provider = (self.settings.email_provider or "disabled").lower().strip()
        from_email = self.settings.email_from_address
        from_name = self.settings.email_from_name

        if provider == "resend":
            if not self.settings.resend_api_key:
                raise NotificationError("Resend Email API key is not configured.", status_code=503)
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {self.settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": f"{from_name} <{from_email}>",
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                    "text": text_body,
                },
                timeout=12.0,
            )
            if resp.status_code >= 400:
                logger.error("Email delivery failed via Resend for %s (status=%s)", mask_email(to_email), resp.status_code)
                raise NotificationError("Unable to send verification email at this time.", status_code=502)
            return

        if provider == "sendgrid":
            if not self.settings.sendgrid_api_key:
                raise NotificationError("SendGrid API key is not configured.", status_code=503)
            resp = httpx.post(
                "https://api.sendgrid.com/v3/mail/send",
                headers={
                    "Authorization": f"Bearer {self.settings.sendgrid_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "personalizations": [{"to": [{"email": to_email}]}],
                    "from": {"email": from_email, "name": from_name},
                    "subject": subject,
                    "content": [
                        {"type": "text/plain", "value": text_body},
                        {"type": "text/html", "value": html_body},
                    ],
                },
                timeout=12.0,
            )
            if resp.status_code >= 400:
                logger.error("Email delivery failed via SendGrid for %s (status=%s)", mask_email(to_email), resp.status_code)
                raise NotificationError("Unable to send verification email at this time.", status_code=502)
            return

        if provider == "ses":
            if not (self.settings.aws_access_key_id and self.settings.aws_secret_access_key):
                raise NotificationError("Amazon SES credentials are not configured.", status_code=503)
            region = self.settings.ses_region or "ap-south-1"
            host = f"email.{region}.amazonaws.com"
            path = "/v2/email/outbound-emails"
            payload = json.dumps(
                {
                    "FromEmailAddress": f"{from_name} <{from_email}>",
                    "Destination": {"ToAddresses": [to_email]},
                    "Content": {
                        "Simple": {
                            "Subject": {"Data": subject, "Charset": "UTF-8"},
                            "Body": {
                                "Text": {"Data": text_body, "Charset": "UTF-8"},
                                "Html": {"Data": html_body, "Charset": "UTF-8"},
                            },
                        }
                    },
                }
            ).encode("utf-8")
            headers = _aws_sigv4_headers(
                "POST",
                host,
                path,
                payload,
                region,
                "ses",
                self.settings.aws_access_key_id,
                self.settings.aws_secret_access_key,
            )
            resp = httpx.post(f"https://{host}{path}", headers=headers, content=payload, timeout=12.0)
            if resp.status_code >= 400:
                logger.error("Email delivery failed via SES for %s (status=%s)", mask_email(to_email), resp.status_code)
                raise NotificationError("Unable to send verification email at this time.", status_code=502)
            return

        if provider == "smtp":
            if not self.settings.smtp_host:
                raise NotificationError("SMTP host is not configured.", status_code=503)
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = f"{from_name} <{from_email}>"
            msg["To"] = to_email
            msg.set_content(text_body)
            msg.add_alternative(html_body, subtype="html")
            try:
                with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=12) as server:
                    server.starttls()
                    if self.settings.smtp_user and self.settings.smtp_password:
                        server.login(self.settings.smtp_user, self.settings.smtp_password)
                    server.send_message(msg)
            except Exception:
                logger.error("SMTP delivery failed for %s", mask_email(to_email))
                raise NotificationError("Unable to send verification email via SMTP.", status_code=502)
            return

        raise NotificationError(
            "Email OTP provider is not configured. Configure EMAIL_PROVIDER (resend, sendgrid, ses, or smtp).",
            status_code=503,
        )

    def _send_sms(self, to_phone_e164: str, message_text: str, otp: str | None = None) -> None:
        provider = (self.settings.sms_provider or "disabled").lower().strip()

        if provider == "msg91":
            if not (self.settings.msg91_auth_key and self.settings.msg91_template_id):
                raise NotificationError("MSG91 credentials (MSG91_AUTH_KEY / MSG91_TEMPLATE_ID) are not configured.", status_code=503)
            mobile_digits = to_phone_e164.lstrip("+")
            if otp is not None:
                resp = httpx.post(
                    "https://control.msg91.com/api/v5/otp",
                    headers={"authkey": self.settings.msg91_auth_key, "Content-Type": "application/json"},
                    params={
                        "template_id": self.settings.msg91_template_id,
                        "mobile": mobile_digits,
                        "otp": otp,
                    },
                    json={"Param1": otp},
                    timeout=12.0,
                )
            else:
                resp = httpx.post(
                    "https://control.msg91.com/api/v5/flow/",
                    headers={"authkey": self.settings.msg91_auth_key, "Content-Type": "application/json"},
                    json={
                        "template_id": self.settings.msg91_template_id,
                        "sender": self.settings.msg91_sender_id,
                        "recipients": [{"mobiles": mobile_digits, "message": message_text}],
                    },
                    timeout=12.0,
                )
            if resp.status_code >= 400:
                logger.error("SMS delivery failed via MSG91 for %s (status=%s)", mask_phone(to_phone_e164), resp.status_code)
                raise NotificationError("Unable to send SMS verification code at this time.", status_code=502)
            return

        if provider == "twilio":
            if not (self.settings.twilio_account_sid and self.settings.twilio_auth_token and self.settings.twilio_from_number):
                raise NotificationError("Twilio credentials are not configured.", status_code=503)
            sid = self.settings.twilio_account_sid
            resp = httpx.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                auth=(sid, self.settings.twilio_auth_token),
                data={
                    "From": self.settings.twilio_from_number,
                    "To": to_phone_e164,
                    "Body": message_text,
                },
                timeout=12.0,
            )
            if resp.status_code >= 400:
                logger.error("SMS delivery failed via Twilio for %s (status=%s)", mask_phone(to_phone_e164), resp.status_code)
                raise NotificationError("Unable to send SMS verification code at this time.", status_code=502)
            return

        raise NotificationError(
            "SMS OTP provider is not configured. Configure SMS_PROVIDER (msg91 or twilio).",
            status_code=503,
        )

    def send_email_otp(self, to_email: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        if "Registration" in purpose_label:
            subject = "Verify Your Email Address — JanAdhikar"
            text_body = (
                "Welcome to JanAdhikar!\n\n"
                "To complete your account registration, enter the following verification code:\n\n"
                f"{otp}\n\n"
                f"This code expires in {expires_minutes} minutes.\n\n"
                "Do not share this code with anyone.\n\n"
                "If you did not request this verification, you can safely ignore this email."
            )
            html_body = (
                "<div style='font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;border:1px solid #e2e8f0;border-radius:12px;'>"
                "<h2 style='color:#10243A;margin:0 0 8px;'>Welcome to JanAdhikar!</h2>"
                "<p style='color:#334155;font-size:14px;'>To complete your account registration, enter the following verification code:</p>"
                f"<div style='font-size:28px;font-weight:700;letter-spacing:6px;color:#166534;background:#f0fdf4;padding:14px 20px;border-radius:8px;text-align:center;margin:16px 0;'>{otp}</div>"
                f"<p style='color:#475569;font-size:12px;'>This code expires in {expires_minutes} minutes. Do not share this code with anyone.</p>"
                "<p style='color:#64748B;font-size:12px;'>If you did not request this verification, you can safely ignore this email.</p>"
                "</div>"
            )
        else:
            subject = f"JanAdhikar Verification Code ({purpose_label})"
            text_body = (
                f"Your JanAdhikar one-time verification code for {purpose_label} is: {otp}\n"
                f"This code expires in {expires_minutes} minutes and can only be used once.\n"
                "Never share this code with anyone. JanAdhikar is an independent citizen platform."
            )
            html_body = (
                "<div style='font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;border:1px solid #e2e8f0;border-radius:12px;'>"
                "<h2 style='color:#10243A;margin:0 0 8px;'>JanAdhikar Security Verification</h2>"
                f"<p style='color:#334155;font-size:14px;'>Use the 6-digit code below for <strong>{purpose_label}</strong>:</p>"
                f"<div style='font-size:28px;font-weight:700;letter-spacing:6px;color:#166534;background:#f0fdf4;padding:14px 20px;border-radius:8px;text-align:center;margin:16px 0;'>{otp}</div>"
                f"<p style='color:#475569;font-size:12px;'>Valid for {expires_minutes} minutes. Single-use only. Do not share this code with anyone.</p>"
                "</div>"
            )
        self._send_email(to_email, subject, html_body, text_body)
        logger.info("Dispatched email OTP for %s to %s", purpose_label, mask_email(to_email))

    def send_sms_otp(self, to_phone_e164: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        msg = (
            f"JanAdhikar: Your OTP for {purpose_label} is {otp}. "
            f"Valid for {expires_minutes} min. Do not share with anyone."
        )
        self._send_sms(to_phone_e164, msg, otp=otp)
        logger.info("Dispatched SMS OTP for %s to %s", purpose_label, mask_phone(to_phone_e164))

    def send_security_alert_email(self, to_email: str, subject: str, body: str) -> None:
        provider = (self.settings.email_provider or "disabled").lower().strip()
        if provider == "disabled":
            return
        try:
            self._send_email(to_email, f"JanAdhikar Security Alert: {subject}", f"<p>{body}</p>", body)
        except Exception:
            logger.warning("Best-effort security alert email failed for %s", mask_email(to_email))

    def send_security_alert_sms(self, to_phone_e164: str, body: str) -> None:
        provider = (self.settings.sms_provider or "disabled").lower().strip()
        if provider == "disabled":
            return
        try:
            self._send_sms(to_phone_e164, f"JanAdhikar Security Alert: {body}", otp=None)
        except Exception:
            logger.warning("Best-effort security alert SMS failed for %s", mask_phone(to_phone_e164))


def get_notification_service() -> NotificationBackend:
    return ProductionNotificationService()


def is_email_otp_configured(notifier: NotificationBackend) -> bool:
    """Return True when real Email OTP delivery (or a test notifier) is available."""
    if isinstance(notifier, ProductionNotificationService):
        provider = (notifier.settings.email_provider or "disabled").lower().strip()
        if provider == "resend":
            return bool(notifier.settings.resend_api_key)
        if provider == "sendgrid":
            return bool(notifier.settings.sendgrid_api_key)
        if provider == "ses":
            return bool(notifier.settings.aws_access_key_id and notifier.settings.aws_secret_access_key)
        if provider == "smtp":
            return bool(notifier.settings.smtp_host)
        return False
    return True


def is_sms_otp_configured(notifier: NotificationBackend) -> bool:
    """Return True when real SMS OTP delivery (or a test notifier) is available."""
    if isinstance(notifier, ProductionNotificationService):
        provider = (notifier.settings.sms_provider or "disabled").lower().strip()
        if provider == "msg91":
            return bool(notifier.settings.msg91_auth_key and notifier.settings.msg91_template_id)
        if provider == "twilio":
            return bool(
                notifier.settings.twilio_account_sid
                and notifier.settings.twilio_auth_token
                and notifier.settings.twilio_from_number
            )
        return False
    return True
