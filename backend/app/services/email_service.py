"""
HealthSphere 2.0 - Email Service
SMTP-based email service for verification, password reset, and notifications.
"""
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional, List, Dict, Any
from pathlib import Path
import structlog
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


class EmailService:
    """Email service for sending transactional and notification emails."""

    def __init__(self):
        self.enabled = bool(settings.SMTP_HOST and settings.SMTP_USERNAME and settings.SMTP_PASSWORD)
        self._template_env = None

        if self.enabled:
            self._init_templates()

    def _init_templates(self):
        """Initialize Jinja2 template environment."""
        template_dir = Path(__file__).parent.parent / "templates" / "email"
        template_dir.mkdir(parents=True, exist_ok=True)
        self._template_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml']),
        )
        self._create_default_templates()

    def _create_default_templates(self):
        """Create default email templates if they don't exist."""
        templates = {
            "verification.html": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Verification</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="color: white; margin: 0; font-size: 28px;">HealthSphere</h1>
        <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0;">Healthcare Management Platform</p>
    </div>
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #eee;">
        <h2 style="color: #333; margin-top: 0;">Verify Your Email Address</h2>
        <p>Hi {{ user_name }},</p>
        <p>Thank you for registering with HealthSphere. Please verify your email address by clicking the button below:</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ verification_url }}" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 14px 28px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Verify Email Address</a>
        </div>
        <p>Or copy and paste this link into your browser:</p>
        <p style="word-break: break-all; color: #667eea;">{{ verification_url }}</p>
        <p>This link will expire in {{ expire_hours }} hours.</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #999; font-size: 12px;">If you didn't create an account with HealthSphere, please ignore this email.</p>
    </div>
</body>
</html>
            """,
            "password_reset.html": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Password Reset</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="color: white; margin: 0; font-size: 28px;">HealthSphere</h1>
        <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0;">Healthcare Management Platform</p>
    </div>
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #eee;">
        <h2 style="color: #333; margin-top: 0;">Reset Your Password</h2>
        <p>Hi {{ user_name }},</p>
        <p>You requested a password reset for your HealthSphere account. Click the button below to create a new password:</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ reset_url }}" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 14px 28px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Reset Password</a>
        </div>
        <p>Or copy and paste this link into your browser:</p>
        <p style="word-break: break-all; color: #667eea;">{{ reset_url }}</p>
        <p>This link will expire in {{ expire_hours }} hours.</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #999; font-size: 12px;">If you didn't request a password reset, please ignore this email or contact support if you're concerned about your account security.</p>
    </div>
</body>
</html>
            """,
            "notification.html": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="color: white; margin: 0; font-size: 28px;">HealthSphere</h1>
        <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0;">Healthcare Management Platform</p>
    </div>
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #eee;">
        <h2 style="color: #333; margin-top: 0;">{{ title }}</h2>
        <p>Hi {{ user_name }},</p>
        <p>{{ message }}</p>
        {% if action_url %}
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ action_url }}" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 14px 28px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">{{ action_text }}</a>
        </div>
        {% endif %}
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #999; font-size: 12px;">You're receiving this because you have notifications enabled for {{ notification_type }}. <a href="{{ settings_url }}">Manage preferences</a>.</p>
    </div>
</body>
</html>
            """,
            "emergency_alert.html": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Emergency Alert</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #dc3545; padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="color: white; margin: 0; font-size: 28px;">🚨 EMERGENCY ALERT</h1>
        <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0;">HealthSphere - Immediate Attention Required</p>
    </div>
    <div style="background: #fff3f3; padding: 30px; border-radius: 0 0 10px 10px; border: 2px solid #dc3545;">
        <h2 style="color: #dc3545; margin-top: 0;">Emergency SOS Triggered</h2>
        <p><strong>{{ patient_name }}</strong> has triggered an emergency SOS.</p>
        <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #dc3545;">
            <p><strong>Time:</strong> {{ timestamp }}</p>
            <p><strong>Location:</strong> {{ location }}</p>
            {% if coordinates %}
            <p><strong>Coordinates:</strong> {{ coordinates }}</p>
            {% endif %}
            {% if message %}
            <p><strong>Message:</strong> {{ message }}</p>
            {% endif %}
        </div>
        <p>Please check on {{ patient_name }} immediately and contact emergency services if needed.</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ emergency_contact_url }}" style="background: #dc3545; color: white; padding: 14px 28px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">View Emergency Details</a>
        </div>
    </div>
</body>
</html>
            """,
        }

        for filename, content in templates.items():
            filepath = Path(__file__).parent.parent / "templates" / "email" / filename
            if not filepath.exists():
                filepath.write_text(content.strip())

    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Send an email via SMTP."""
        if not self.enabled:
            logger.warning("Email service not configured, skipping email", to=to_email, subject=subject)
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = to_email

            # Add text version
            if text_content:
                msg.attach(MIMEText(text_content, "plain"))
            else:
                # Create simple text version from HTML
                import re
                text = re.sub('<[^<]+?>', '', html_content)
                msg.attach(MIMEText(text, "plain"))

            # Add HTML version
            msg.attach(MIMEText(html_content, "html"))

            # Add attachments
            if attachments:
                for attachment in attachments:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(attachment["content"])
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f'attachment; filename="{attachment["filename"]}"'
                    )
                    msg.attach(part)

            # Send via SMTP
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._send_smtp, msg, to_email)

            logger.info("Email sent successfully", to=to_email, subject=subject)
            return True

        except Exception as e:
            logger.error("Failed to send email", to=to_email, subject=subject, error=str(e), exc_info=True)
            return False

    def _send_smtp(self, msg: MIMEMultipart, to_email: str):
        """Send email via SMTP (blocking call)."""
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)

    async def send_verification_email(self, to_email: str, user_name: str, verification_token: str) -> bool:
        """Send email verification link."""
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"

        template = self._template_env.get_template("verification.html")
        html_content = template.render(
            user_name=user_name,
            verification_url=verification_url,
            expire_hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS,
        )

        return await self.send_email(
            to_email=to_email,
            subject="Verify Your HealthSphere Account",
            html_content=html_content,
        )

    async def send_password_reset_email(self, to_email: str, user_name: str, reset_token: str) -> bool:
        """Send password reset link."""
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"

        template = self._template_env.get_template("password_reset.html")
        html_content = template.render(
            user_name=user_name,
            reset_url=reset_url,
            expire_hours=settings.PASSWORD_RESET_EXPIRE_HOURS,
        )

        return await self.send_email(
            to_email=to_email,
            subject="Reset Your HealthSphere Password",
            html_content=html_content,
        )

    async def send_notification_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        user_name: str = "User",
        action_url: Optional[str] = None,
        action_text: str = "View Details",
        notification_type: str = "notification",
    ) -> bool:
        """Send a general notification email."""
        template = self._template_env.get_template("notification.html")
        html_content = template.render(
            title=subject,
            user_name=user_name,
            message=body,
            action_url=action_url,
            action_text=action_text,
            notification_type=notification_type,
            settings_url=f"{settings.FRONTEND_URL}/settings/notifications",
        )

        return await self.send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
        )

    async def send_emergency_alert_email(
        self,
        to_email: str,
        patient_name: str,
        timestamp: str,
        location: str,
        coordinates: Optional[str] = None,
        message: Optional[str] = None,
        emergency_contact_url: Optional[str] = None,
    ) -> bool:
        """Send emergency SOS alert email."""
        template = self._template_env.get_template("emergency_alert.html")
        html_content = template.render(
            patient_name=patient_name,
            timestamp=timestamp,
            location=location,
            coordinates=coordinates,
            message=message,
            emergency_contact_url=emergency_contact_url or f"{settings.FRONTEND_URL}/emergency",
        )

        return await self.send_email(
            to_email=to_email,
            subject="🚨 EMERGENCY ALERT - SOS Triggered",
            html_content=html_content,
        )

    async def send_bulk_emails(
        self,
        recipients: List[Dict[str, Any]],
        subject: str,
        template_name: str,
        context_base: Dict[str, Any] = None,
    ) -> Dict[str, int]:
        """Send bulk emails with personalized content."""
        context_base = context_base or {}
        results = {"sent": 0, "failed": 0}

        template = self._template_env.get_template(template_name)

        for recipient in recipients:
            context = {**context_base, **recipient.get("context", {})}
            html_content = template.render(**context)

            success = await self.send_email(
                to_email=recipient["email"],
                subject=subject,
                html_content=html_content,
            )

            if success:
                results["sent"] += 1
            else:
                results["failed"] += 1

        return results


# Global email service instance
email_service = EmailService()