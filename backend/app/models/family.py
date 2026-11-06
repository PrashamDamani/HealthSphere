"""
HealthSphere 2.0 - Family Models
Family members, permissions, and caretaker relationships.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Enum, Index, UniqueConstraint, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin, PermissionType, UserRole

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.medical import MedicalHistory, Allergy
    from app.models.medication import Medication, Prescription
    from app.models.document import Document, LabReport
    from app.models.symptom import SymptomAssessment
    from app.models.wellness import WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog
    from app.models.appointment import Appointment
    from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent


class FamilyMember(Base, TimestampMixin, SoftDeleteMixin):
    """Family member profiles managed by a user."""
    __tablename__ = "family_members"
    __table_args__ = (
        Index("ix_family_members_user_id", "user_id"),
        Index("ix_family_members_is_deleted", "is_deleted"),
        CheckConstraint("length(name) > 0", name="ck_family_members_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    family_relationship: Mapped[str] = mapped_column(String(50), nullable=False)  # spouse, child, parent, sibling, other
    date_of_birth: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    blood_group: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    height_cm: Mapped[Optional[float]] = mapped_column(nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(nullable=True)
    medical_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_primary_patient: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    avatar_color: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="family_members")
    permissions: Mapped[List["FamilyPermission"]] = relationship(
        "FamilyPermission",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    medical_history: Mapped[List["MedicalHistory"]] = relationship(
        "MedicalHistory",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    allergies: Mapped[List["Allergy"]] = relationship(
        "Allergy",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    medications: Mapped[List["Medication"]] = relationship(
        "Medication",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    lab_reports: Mapped[List["LabReport"]] = relationship(
        "LabReport",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    symptom_assessments: Mapped[List["SymptomAssessment"]] = relationship(
        "SymptomAssessment",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    wellness_logs: Mapped[List["WellnessLog"]] = relationship(
        "WellnessLog",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    vaccinations: Mapped[List["Vaccination"]] = relationship(
        "Vaccination",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    immunizations: Mapped[List["Immunization"]] = relationship(
        "Immunization",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    procedures: Mapped[List["Procedure"]] = relationship(
        "Procedure",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    appointments: Mapped[List["Appointment"]] = relationship(
        "Appointment",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    emergency_contacts: Mapped[List["EmergencyContact"]] = relationship(
        "EmergencyContact",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    emergency_medical_ids: Mapped[List["EmergencyMedicalId"]] = relationship(
        "EmergencyMedicalId",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    emergency_events: Mapped[List["EmergencyEvent"]] = relationship(
        "EmergencyEvent",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    screenings: Mapped[List["PreventiveScreening"]] = relationship(
        "PreventiveScreening",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    vital_signs: Mapped[List["VitalSignsLog"]] = relationship(
        "VitalSignsLog",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )
    prescriptions: Mapped[List["Prescription"]] = relationship(
        "Prescription",
        back_populates="family_member",
        cascade="all, delete-orphan",
    )


class FamilyPermission(Base, TimestampMixin):
    """Permissions granted to users for accessing family member data."""
    __tablename__ = "family_permissions"
    __table_args__ = (
        Index("ix_family_permissions_family_member_id", "family_member_id"),
        Index("ix_family_permissions_granted_to_user_id", "granted_to_user_id"),
        Index("ix_family_permissions_granted_by_user_id", "granted_by_user_id"),
        Index("ix_family_permissions_revoked_at", "revoked_at"),
        UniqueConstraint(
            "family_member_id",
            "granted_to_user_id",
            "permission_type",
            name="uq_family_permission_unique",
        ),
        CheckConstraint(
            "revoked_at IS NULL OR revoked_at > granted_at",
            name="ck_family_permission_revoked_after_granted",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    granted_to_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    granted_by_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    permission_type: Mapped[PermissionType] = mapped_column(
        Enum(PermissionType, native_enum=False),
        nullable=False,
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="permissions")
    granted_to_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[granted_to_user_id],
        back_populates="granted_permissions",
    )
    granted_by_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[granted_by_user_id],
        back_populates="granted_by_permissions",
    )
    revoked_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[revoked_by_user_id],
    )

    @property
    def is_active(self) -> bool:
        """Check if permission is currently active."""
        return self.revoked_at is None

    def revoke(self, revoked_by_user_id: int) -> None:
        """Revoke this permission."""
        self.revoked_at = datetime.now(timezone.utc)
        self.revoked_by_user_id = revoked_by_user_id