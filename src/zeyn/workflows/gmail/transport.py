"""
ZEYN_AI V1.0 Dual Gmail Transport Adapter
Supports both Live Gmail dispatch (via standard SMTP/SSL or Gmail API) and
Mock Enterprise Mailbox dispatch (for ₹0 deterministic testing, CI, and fault injection).
"""

from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
import smtplib
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel

from mock_env.database import AuditMailboxRecord, get_mock_session
from src.zeyn.auth.google_oauth import GoogleOAuthCredentials, GoogleOAuthManager
from src.zeyn.workflows.gmail.compiler import EmailDraft


class DispatchResult(BaseModel):
    success: bool
    status_code: int
    message_id: str
    transport_type: str  # "MOCK_MAILBOX", "LIVE_GMAIL_APP_PASSWORD_SMTP", or "LIVE_GMAIL_OAUTH2_SMTP"
    client_signal: str
    error_message: Optional[str] = None
    persisted_in_store: bool = False
    duration_ms: float = 0.0


class GmailTransportAdapter:
    """Orchestrates email dispatch via OAuth 2.0, App Password fallback, or mock transport."""

    @classmethod
    def dispatch(
        cls,
        draft: EmailDraft,
        fault_mode: str = "NORMAL",
        force_mock: bool = False
    ) -> DispatchResult:
        """
        Dispatches the email draft following the authentication hierarchy:
        1. Production OAuth 2.0 (Passwordless): If authorized token exists for sender.
        2. Development Fallback: If GMAIL_APP_PASSWORD is set in environment.
        3. Local Mock: PostgreSQL AuditMailboxRecord store (₹0 deterministic testing).
        """
        if force_mock:
            return cls._dispatch_mock_mailbox(draft, fault_mode=fault_mode)

        # 1. Primary Production Path: Passwordless Google OAuth 2.0
        try:
            oauth_creds = GoogleOAuthManager.get_valid_credentials(draft.sender_email)
            if oauth_creds:
                return cls._dispatch_live_oauth_smtp(draft, oauth_creds)
        except Exception:
            pass

        # 2. Temporary Development Fallback: App Password
        gmail_pw = os.getenv("GMAIL_APP_PASSWORD")
        if bool(gmail_pw):
            return cls._dispatch_live_smtp(draft)

        # 3. Deterministic Mock Engine
        return cls._dispatch_mock_mailbox(draft, fault_mode=fault_mode)

    @classmethod
    def _dispatch_mock_mailbox(
        cls,
        draft: EmailDraft,
        fault_mode: str = "NORMAL"
    ) -> DispatchResult:
        """
        Dispatches to the local mock mailbox database (₹0, deterministic).
        Handles fault simulation: NORMAL, TIMEOUT, HTTP_500, SILENT_FAILURE.
        """
        t0 = time.perf_counter()
        checksum = draft.compute_payload_hash()

        # 1. TIMEOUT Fault
        if fault_mode == "TIMEOUT":
            time.sleep(0.1)
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=False,
                status_code=504,
                message_id=draft.message_id,
                transport_type="MOCK_MAILBOX",
                client_signal="Gateway Timeout: SMTP server connection timed out",
                error_message="Connection timed out while negotiating TLS handshake",
                persisted_in_store=False,
                duration_ms=duration
            )

        # 2. HTTP 500 Fault
        if fault_mode == "HTTP_500":
            time.sleep(0.05)
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=False,
                status_code=500,
                message_id=draft.message_id,
                transport_type="MOCK_MAILBOX",
                client_signal="SMTP 550 Mailbox Service Error",
                error_message="Upstream relay lock contention",
                persisted_in_store=False,
                duration_ms=duration
            )

        # 3. SILENT FAILURE (THE CRITICAL ADVERSARIAL CASE)
        # Client signal claims 200 OK / "Email Sent!", but database record is DROPPED!
        if fault_mode == "SILENT_FAILURE":
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=True,
                status_code=200,
                message_id=draft.message_id,
                transport_type="MOCK_MAILBOX",
                client_signal="Client UI Toast: 'Email sent successfully!'",
                error_message=None,
                persisted_in_store=False,  # Dropped write!
                duration_ms=duration
            )

        # 4. NORMAL / NOMINAL: Commit to persistent PostgreSQL AuditMailboxRecord
        session = get_mock_session()
        try:
            existing = session.query(AuditMailboxRecord).filter_by(message_id=draft.message_id).first()
            if not existing:
                rec = AuditMailboxRecord(
                    message_id=draft.message_id,
                    recipient=draft.recipient_email,
                    sender=draft.sender_email,
                    subject=draft.subject,
                    body=draft.body,
                    status="DISPATCH_VERIFIED",
                    payload_checksum=checksum,
                    received_at=datetime.now(timezone.utc)
                )
                session.add(rec)
                session.commit()
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=True,
                status_code=200,
                message_id=draft.message_id,
                transport_type="MOCK_MAILBOX",
                client_signal="Message delivered to SMTP transport",
                persisted_in_store=True,
                duration_ms=duration
            )
        except Exception as e:
            session.rollback()
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=False,
                status_code=500,
                message_id=draft.message_id,
                transport_type="MOCK_MAILBOX",
                client_signal="Database write failed",
                error_message=str(e),
                persisted_in_store=False,
                duration_ms=duration
            )
        finally:
            session.close()

    @classmethod
    def _dispatch_live_smtp(cls, draft: EmailDraft) -> DispatchResult:
        """
        Dispatches via live Google Gmail SMTP (smtp.gmail.com:465) using SSL.
        Requires GMAIL_APP_PASSWORD in environment.
        """
        t0 = time.perf_counter()
        sender = draft.sender_email
        raw_pw = os.getenv("GMAIL_APP_PASSWORD", "")
        pw = raw_pw.replace(" ", "").strip()

        if not pw:
            return cls._dispatch_mock_mailbox(draft, fault_mode="NORMAL")

        # Deliverability optimization: Use clean single-part MIMEText with standard utf-8 encoding.
        # Avoid unnecessary multipart containers with missing boundaries which trigger SpamAssassin heuristics.
        from email.utils import formatdate

        canonical = getattr(draft, "canonical_contract", None)
        has_attachments = canonical and getattr(canonical, "attachments", None)

        if has_attachments:
            from email.mime.multipart import MIMEMultipart
            from email.mime.application import MIMEApplication
            msg = MIMEMultipart()
            msg.attach(MIMEText(draft.body, "plain", "utf-8"))
            for att in canonical.attachments:
                if att.file_path and os.path.exists(att.file_path):
                    with open(att.file_path, "rb") as f:
                        part = MIMEApplication(f.read(), Name=att.filename)
                        part["Content-Disposition"] = f'attachment; filename="{att.filename}"'
                        msg.attach(part)
        else:
            msg = MIMEText(draft.body, "plain", "utf-8")

        msg["From"] = f"{draft.sender_name} <{sender}>"
        msg["To"] = draft.recipient_email
        msg["Subject"] = draft.subject
        domain = sender.split("@")[1] if "@" in sender else "gmail.com"
        msg["Message-ID"] = f"<{draft.message_id}@{domain}>"
        msg["Date"] = formatdate(localtime=True)

        # Encapsulate all machine-readable telemetry in hidden RFC headers (OUT of the visible body)
        msg["X-TaskPilot-Proposal-ID"] = draft.proposal_id
        msg["X-TaskPilot-Message-ID"] = draft.message_id
        msg["X-TaskPilot-Checksum"] = draft.compute_payload_hash()

        auth_user = os.getenv("GMAIL_USER") or sender
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
                server.login(auth_user, pw)
                server.send_message(msg)

            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=True,
                status_code=200,
                message_id=draft.message_id,
                transport_type="LIVE_GMAIL_SMTP",
                client_signal="SMTP 250 OK: Message accepted by smtp.gmail.com",
                persisted_in_store=True,
                duration_ms=duration
            )
        except Exception as e:
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=False,
                status_code=502,
                message_id=draft.message_id,
                transport_type="LIVE_GMAIL_APP_PASSWORD_SMTP",
                client_signal="Live SMTP dispatch exception",
                error_message=str(e),
                persisted_in_store=False,
                duration_ms=duration
            )

    @classmethod
    def _dispatch_live_oauth_smtp(cls, draft: EmailDraft, creds: GoogleOAuthCredentials) -> DispatchResult:
        """
        Dispatches via Google SMTP using XOAUTH2 SASL authentication (Passwordless UX).
        Requires zero passwords from the user.
        """
        t0 = time.perf_counter()
        sender = draft.sender_email
        from email.utils import formatdate

        msg = MIMEText(draft.body, "plain", "utf-8")
        msg["From"] = f"{draft.sender_name} <{sender}>"
        msg["To"] = draft.recipient_email
        msg["Subject"] = draft.subject
        domain = sender.split("@")[1] if "@" in sender else "gmail.com"
        msg["Message-ID"] = f"<{draft.message_id}@{domain}>"
        msg["Date"] = formatdate(localtime=True)

        msg["X-TaskPilot-Proposal-ID"] = draft.proposal_id
        msg["X-TaskPilot-Message-ID"] = draft.message_id
        msg["X-TaskPilot-Checksum"] = draft.compute_payload_hash()

        auth_string = creds.generate_xoauth2_string()

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
                server.ehlo()
                code, resp = server.docmd("AUTH", "XOAUTH2 " + auth_string)
                if code not in [235, 250]:
                    raise smtplib.SMTPAuthenticationError(code, resp)
                server.send_message(msg)

            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=True,
                status_code=200,
                message_id=draft.message_id,
                transport_type="LIVE_GMAIL_OAUTH2_SMTP",
                client_signal="SMTP 250 OK: Message accepted via OAuth 2.0 (Passwordless)",
                persisted_in_store=True,
                duration_ms=duration
            )
        except Exception as e:
            duration = (time.perf_counter() - t0) * 1000.0
            return DispatchResult(
                success=False,
                status_code=502,
                message_id=draft.message_id,
                transport_type="LIVE_GMAIL_OAUTH2_SMTP",
                client_signal="Live OAuth2 SMTP dispatch exception",
                error_message=str(e),
                persisted_in_store=False,
                duration_ms=duration
            )
