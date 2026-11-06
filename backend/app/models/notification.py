"""
HealthSphere 2.0 - Notification Models
Notifications and delivery preferences.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Boolean, ForeignKey, Enum, Index, CheckConstraint, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base, SQLiteCompatibleJSONB
from app.models import TimestampMixin, NotificationType, DeliveryStatus

if TYPE_CHECKING:
    from app.models.user import User


class Notification(Base, TimestampMixin):
    """System notifications for users."""
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id", "user_id"),
        Index("ix_notifications_type", "type"),
        Index("ix_notifications_delivery_status", "delivery_status"),
        Index("ix_notifications_created_at", "created_at"),
        Index("ix_notifications_read_at", "read_at"),
        CheckConstraint("delivery_status IN ('pending', 'sent', 'delivered', 'failed', 'read')", name="ck_notifications_delivery_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reference_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reference_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # medication, appointment, document, etc.
    delivery_status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, native_enum=False),
        default=DeliveryStatus.PENDING,
        nullable=False,
    )
    delivery_channel: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)  # email, push, in_app, sms
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    extra_data: Mapped[Optional[dict]] = mapped_column(SQLiteCompatibleJSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")

    def mark_sent(self, channel: str = None) -> None:
        """Mark notification as sent."""
        self.delivery_status = DeliveryStatus.SENT
        self.sent_at = datetime.now(timezone.utc)
        if channel:
            self.delivery_channel = channel

    def mark_delivered(self) -> None:
        """Mark notification as delivered."""
        self.delivery_status = DeliveryStatus.DELIVERED
        self.delivered_at = datetime.now(timezone.utc)

    def mark_read(self) -> None:
        """Mark notification as read."""
        self.delivery_status = DeliveryStatus.READ
        self.read_at = datetime.now(timezone.utc)

    def mark_failed(self, reason: str) -> None:
        """Mark notification as failed."""
        self.delivery_status = DeliveryStatus.FAILED
        self.failed_at = datetime.now(timezone.utc)
        self.failure_reason = reason
        self.retry_count += 1


class NotificationPreference(Base, TimestampMixin):
    """User notification delivery preferences."""
    __tablename__ = "notification_preferences"
    __table_args__ = (
        Index("ix_notification_preferences_user_id", "user_id", unique=True),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # Channel preferences
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    push_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Category preferences
    medication_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    missed_medication_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    appointment_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    follow_up_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    document_processing_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    family_care_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    account_security_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    emergency_sos_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    health_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    wellness_reminders: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    vaccination_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    screening_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Timing preferences
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)  # HH:MM
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)  # HH:MM
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    # Frequency
    digest_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    digest_frequency: Mapped[str] = mapped_column(String(20), default="daily", nullable=False)  # daily, weekly
    digest_time: Mapped[str] = mapped_column(String(5), default="08:00", nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notification_preferences")


class NotificationTemplate(Base, TimestampMixin):
    """Notification templates for consistent messaging."""
    __tablename__ = "notification_templates"
    __table_args__ = (
        Index("ix_notification_templates_type", "type", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False),
        unique=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    subject_template: Mapped[str] = mapped_column(Text, nullable=False)
    body_template: Mapped[str] = mapped_column(Text, nullable=False)
    push_title_template: Mapped[str] = mapped_column(String(200), nullable=False)
    push_body_template: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)  # available template variables
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)