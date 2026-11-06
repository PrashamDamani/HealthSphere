"""
HealthSphere 2.0 - User Models
User accounts, sessions, profiles, and login history.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Boolean, ForeignKey, Index, UniqueConstraint, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin, UserRole

if TYPE_CHECKING:
    from app.models.family import FamilyMember, FamilyPermission
    from app.models.medical import MedicalHistory, Allergy
    from app.models.medication import Medication, MedicationAdherence, Prescription
    from app.models.document import Document
    from app.models.symptom import SymptomAssessment
    from app.models.wellness import WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog
    from app.models.appointment import Appointment, Doctor
    from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent
    from app.models.notification import Notification, NotificationPreference
    from app.models.audit import AuditLog, ConsentRecord


class User(Base, TimestampMixin, SoftDeleteMixin):
    """User account model."""
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_is_deleted", "is_deleted"),
        CheckConstraint("length(email) > 0", name="ck_users_email_not_empty"),
        CheckConstraint("length(name) > 0", name="ck_users_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        String(20),
        default=UserRole.PATIENT,
        nullable=False,
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Relationships
    profile: Mapped[Optional["UserProfile"]] = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    sessions: Mapped[List["UserSession"]] = relationship(
        "UserSession",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    login_history: Mapped[List["LoginHistory"]] = relationship(
        "LoginHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    family_members: Mapped[List["FamilyMember"]] = relationship(
        "FamilyMember",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    granted_permissions: Mapped[List["FamilyPermission"]] = relationship(
        "FamilyPermission",
        foreign_keys="FamilyPermission.granted_to_user_id",
        back_populates="granted_to_user",
        cascade="all, delete-orphan",
    )
    granted_by_permissions: Mapped[List["FamilyPermission"]] = relationship(
        "FamilyPermission",
        foreign_keys="FamilyPermission.granted_by_user_id",
        back_populates="granted_by_user",
    )
    medications: Mapped[List["Medication"]] = relationship(
        "Medication",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    medication_adherence: Mapped[List["MedicationAdherence"]] = relationship(
        "MedicationAdherence",
        back_populates="user",
        foreign_keys="MedicationAdherence.user_id",
        cascade="all, delete-orphan",
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="uploaded_by_user",
        foreign_keys="Document.uploaded_by_user_id",
        cascade="all, delete-orphan",
    )
    symptom_assessments: Mapped[List["SymptomAssessment"]] = relationship(
        "SymptomAssessment",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    wellness_logs: Mapped[List["WellnessLog"]] = relationship(
        "WellnessLog",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    vaccinations: Mapped[List["Vaccination"]] = relationship(
        "Vaccination",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    appointments: Mapped[List["Appointment"]] = relationship(
        "Appointment",
        back_populates="user",
        foreign_keys="Appointment.user_id",
        cascade="all, delete-orphan",
    )
    doctors: Mapped[List["Doctor"]] = relationship(
        "Doctor",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    emergency_contacts: Mapped[List["EmergencyContact"]] = relationship(
        "EmergencyContact",
        back_populates="user",
        foreign_keys="EmergencyContact.user_id",
        cascade="all, delete-orphan",
    )
    emergency_medical_ids: Mapped[List["EmergencyMedicalId"]] = relationship(
        "EmergencyMedicalId",
        back_populates="user",
        foreign_keys="EmergencyMedicalId.user_id",
        cascade="all, delete-orphan",
    )
    emergency_events_triggered: Mapped[List["EmergencyEvent"]] = relationship(
        "EmergencyEvent",
        foreign_keys="EmergencyEvent.triggered_by_user_id",
        back_populates="triggered_by_user",
    )
    emergency_events_resolved: Mapped[List["EmergencyEvent"]] = relationship(
        "EmergencyEvent",
        foreign_keys="EmergencyEvent.resolved_by_user_id",
        back_populates="resolved_by_user",
    )
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification",
        back_populates="user",
        foreign_keys="Notification.user_id",
        cascade="all, delete-orphan",
    )
    notification_preferences: Mapped[Optional["NotificationPreference"]] = relationship(
        "NotificationPreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="user",
        foreign_keys="AuditLog.user_id",
        cascade="all, delete-orphan",
    )
    consent_records: Mapped[List["ConsentRecord"]] = relationship(
        "ConsentRecord",
        back_populates="user",
        foreign_keys="ConsentRecord.user_id",
        cascade="all, delete-orphan",
    )
    consent_records_revoked: Mapped[List["ConsentRecord"]] = relationship(
        "ConsentRecord",
        foreign_keys="ConsentRecord.revoked_by_user_id",
        back_populates="revoked_by_user",
    )
    verified_emergency_ids: Mapped[List["EmergencyMedicalId"]] = relationship(
        "EmergencyMedicalId",
        foreign_keys="EmergencyMedicalId.blood_group_verified_by_user_id",
        back_populates="verified_by_user",
    )
    reviewed_emergency_ids: Mapped[List["EmergencyMedicalId"]] = relationship(
        "EmergencyMedicalId",
        foreign_keys="EmergencyMedicalId.reviewed_by_user_id",
        back_populates="reviewed_by_user",
    )
    vital_signs: Mapped[List["VitalSignsLog"]] = relationship(
        "VitalSignsLog",
        back_populates="user",
        foreign_keys="VitalSignsLog.user_id",
        cascade="all, delete-orphan",
    )
    screenings: Mapped[List["PreventiveScreening"]] = relationship(
        "PreventiveScreening",
        back_populates="user",
        foreign_keys="PreventiveScreening.user_id",
        cascade="all, delete-orphan",
    )
    prescriptions: Mapped[List["Prescription"]] = relationship(
        "Prescription",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserSession(Base, TimestampMixin):
    """User session model for JWT token tracking."""
    __tablename__ = "user_sessions"
    __table_args__ = (
        Index("ix_user_sessions_user_id", "user_id"),
        Index("ix_user_sessions_token_hash", "token_hash", unique=True),
        Index("ix_user_sessions_expires_at", "expires_at"),
        Index("ix_user_sessions_is_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    refresh_token_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    refresh_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="sessions")

    @classmethod
    def hash_token(cls, token: str) -> str:
        """Hash a token for storage."""
        import hashlib
        return hashlib.sha256(token.encode()).hexdigest()


class UserProfile(Base, TimestampMixin):
    """Extended user profile information."""
    __tablename__ = "user_profiles"
    __table_args__ = (
        Index("ix_user_profiles_user_id", "user_id", unique=True),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    date_of_birth: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sex: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # male, female, other
    height_cm: Mapped[Optional[float]] = mapped_column(nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(nullable=True)
    blood_group: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # A+, B-, etc.
    emergency_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="profile")


class LoginHistory(Base, TimestampMixin):
    """Login attempt history for security auditing."""
    __tablename__ = "login_history"
    __table_args__ = (
        Index("ix_login_history_user_id", "user_id"),
        Index("ix_login_history_created_at", "created_at"),
        Index("ix_login_history_success", "success"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", back_populates="login_history")