"""
HealthSphere 2.0 - Audit Models
Audit logging and consent management.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Boolean, ForeignKey, Enum, Index, CheckConstraint, UniqueConstraint, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base, SQLiteCompatibleJSONB
from app.models import TimestampMixin, ConsentType

if TYPE_CHECKING:
    from app.models.user import User


class AuditLog(Base, TimestampMixin):
    """Comprehensive audit log for security and compliance."""
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_user_id", "user_id"),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_resource_type", "resource_type"),
        Index("ix_audit_logs_resource_id", "resource_id"),
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_ip_address", "ip_address"),
        Index("ix_audit_logs_success", "success"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)  # create, read, update, delete, login, logout, export, etc.
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)  # medication, document, appointment, family_member, etc.
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resource_owner_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # user who owns the resource
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(SQLiteCompatibleJSONB, nullable=True)  # additional context
    request_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # for tracing
    session_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")

    @classmethod
    def create_log(
        cls,
        user_id: Optional[int],
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        resource_owner_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        details: Optional[dict] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> "AuditLog":
        """Factory method to create audit log entries."""
        return cls(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_owner_id=resource_owner_id,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
            details=details,
            request_id=request_id,
            session_id=session_id,
        )


class ConsentRecord(Base, TimestampMixin):
    """User consent records for data processing (DPDP/GDPR compliance)."""
    __tablename__ = "consent_records"
    __table_args__ = (
        Index("ix_consent_records_user_id", "user_id"),
        Index("ix_consent_records_consent_type", "consent_type"),
        Index("ix_consent_records_granted", "granted"),
        Index("ix_consent_records_revoked_at", "revoked_at"),
        UniqueConstraint("user_id", "consent_type", "version", name="uq_consent_unique"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    consent_type: Mapped[ConsentType] = mapped_column(
        Enum(ConsentType, native_enum=False),
        nullable=False,
    )
    version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    granted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consent_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # what user agreed to
    method: Mapped[str] = mapped_column(String(50), default="explicit", nullable=False)  # explicit, implicit, opt_out
    jurisdiction: Mapped[str] = mapped_column(String(10), default="IN", nullable=False)  # IN for India (DPDP)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="consent_records", foreign_keys=[user_id])
    revoked_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[revoked_by_user_id])

    def grant(self, ip_address: str = None, user_agent: str = None, consent_text: str = None) -> None:
        """Grant consent."""
        self.granted = True
        self.granted_at = datetime.now(timezone.utc)
        self.revoked_at = None
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.consent_text = consent_text

    def revoke(self, revoked_by_user_id: int, ip_address: str = None) -> None:
        """Revoke consent."""
        self.granted = False
        self.revoked_at = datetime.now(timezone.utc)
        self.revoked_by_user_id = revoked_by_user_id
        self.ip_address = ip_address

    @property
    def is_active(self) -> bool:
        """Check if consent is currently active."""
        return self.granted and self.revoked_at is None


class DataExportRequest(Base, TimestampMixin):
    """User data export requests (right to portability)."""
    __tablename__ = "data_export_requests"
    __table_args__ = (
        Index("ix_data_export_requests_user_id", "user_id"),
        Index("ix_data_export_requests_status", "status"),
        Index("ix_data_export_requests_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    format: Mapped[str] = mapped_column(String(20), default="json", nullable=False)  # json, csv
    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )  # pending, processing, completed, failed, expired
    requested_data_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    downloaded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User")


class DataDeletionRequest(Base, TimestampMixin):
    """User data deletion requests (right to erasure)."""
    __tablename__ = "data_deletion_requests"
    __table_args__ = (
        Index("ix_data_deletion_requests_user_id", "user_id"),
        Index("ix_data_deletion_requests_status", "status"),
        Index("ix_data_deletion_requests_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    scope: Mapped[str] = mapped_column(
        String(30),
        default="all",
        nullable=False,
    )  # all, account_only, specific_data
    specific_data_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )  # pending, processing, completed, failed, cancelled
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    verified_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[verified_by_user_id])