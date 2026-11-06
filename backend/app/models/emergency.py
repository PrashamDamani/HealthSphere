"""
HealthSphere 2.0 - Emergency Models
Emergency contacts, medical ID, and SOS events.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Enum, Index, CheckConstraint, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base, SQLiteCompatibleJSONB, SQLiteCompatibleArray
from app.models import TimestampMixin, SoftDeleteMixin, EmergencyEventStatus

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class EmergencyContact(Base, TimestampMixin, SoftDeleteMixin):
    """Emergency contacts for family members."""
    __tablename__ = "emergency_contacts"
    __table_args__ = (
        Index("ix_emergency_contacts_family_member_id", "family_member_id"),
        Index("ix_emergency_contacts_user_id", "user_id"),
        Index("ix_emergency_contacts_is_primary", "is_primary"),
        Index("ix_emergency_contacts_is_deleted", "is_deleted"),
        CheckConstraint("length(name) > 0", name="ck_emergency_contacts_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    contact_relationship: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_receive_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_make_decisions: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="emergency_contacts")
    user: Mapped["User"] = relationship("User", back_populates="emergency_contacts")


class EmergencyMedicalId(Base, TimestampMixin, SoftDeleteMixin):
    """Emergency medical ID card information."""
    __tablename__ = "emergency_medical_ids"
    __table_args__ = (
        Index("ix_emergency_medical_ids_family_member_id", "family_member_id"),
        Index("ix_emergency_medical_ids_user_id", "user_id"),
        Index("ix_emergency_medical_ids_is_deleted", "is_deleted"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    blood_group: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    blood_group_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    blood_group_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    blood_group_verified_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    allergies: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), default=list, nullable=False)
    medications: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), default=list, nullable=False)
    conditions: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), default=list, nullable=False)
    emergency_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    organ_donor: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    advance_directive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    physician_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    physician_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    preferred_hospital: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    insurance_provider: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    insurance_policy_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="emergency_medical_ids")
    user: Mapped["User"] = relationship("User", back_populates="emergency_medical_ids", foreign_keys=[user_id])
    verified_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[blood_group_verified_by_user_id], back_populates="verified_emergency_ids")
    reviewed_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by_user_id], back_populates="reviewed_emergency_ids")


class EmergencyEvent(Base, TimestampMixin):
    """SOS emergency events and alerts."""
    __tablename__ = "emergency_events"
    __table_args__ = (
        Index("ix_emergency_events_family_member_id", "family_member_id"),
        Index("ix_emergency_events_triggered_by_user_id", "triggered_by_user_id"),
        Index("ix_emergency_events_status", "status"),
        Index("ix_emergency_events_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    triggered_by_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    location_accuracy: Mapped[Optional[float]] = mapped_column(nullable=True)
    status: Mapped[EmergencyEventStatus] = mapped_column(
        Enum(EmergencyEventStatus, native_enum=False),
        default=EmergencyEventStatus.ACTIVE,
        nullable=False,
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notified_contacts: Mapped[List[int]] = mapped_column(SQLiteCompatibleArray(item_type=Integer), default=list, nullable=False)  # contact IDs notified
    notification_results: Mapped[Optional[dict]] = mapped_column(SQLiteCompatibleJSONB, nullable=True)  # delivery status per contact
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="emergency_events")
    triggered_by_user: Mapped["User"] = relationship("User", foreign_keys=[triggered_by_user_id], back_populates="emergency_events_triggered")
    resolved_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[resolved_by_user_id])


class EmergencyAccessLog(Base, TimestampMixin):
    """Log of emergency medical ID access (for audit)."""
    __tablename__ = "emergency_access_logs"
    __table_args__ = (
        Index("ix_emergency_access_logs_medical_id_id", "medical_id_id"),
        Index("ix_emergency_access_logs_accessed_by_user_id", "accessed_by_user_id"),
        Index("ix_emergency_access_logs_accessed_at", "accessed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    medical_id_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("emergency_medical_ids.id", ondelete="CASCADE"),
        nullable=False,
    )
    accessed_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    accessed_by_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # for non-users (paramedics, etc.)
    access_method: Mapped[str] = mapped_column(String(50), nullable=False)  # qr_code, direct_link, manual_entry
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )