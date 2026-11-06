"""
HealthSphere 2.0 - Medical Models
Medical history and allergies for family members.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Enum, Index, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.family import FamilyMember
    from app.models.document import Document


class MedicalHistory(Base, TimestampMixin, SoftDeleteMixin):
    """Medical conditions and history for family members."""
    __tablename__ = "medical_history"
    __table_args__ = (
        Index("ix_medical_history_family_member_id", "family_member_id"),
        Index("ix_medical_history_user_id", "user_id"),
        Index("ix_medical_history_status", "status"),
        Index("ix_medical_history_is_deleted", "is_deleted"),
        CheckConstraint("length(condition) > 0", name="ck_medical_history_condition_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    condition: Mapped[str] = mapped_column(String(200), nullable=False)
    icd10_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    diagnosed_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        nullable=False,
    )  # active, resolved, chronic, in_remission
    severity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # mild, moderate, severe
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_chronic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="medical_history")


class Allergy(Base, TimestampMixin, SoftDeleteMixin):
    """Allergies for family members."""
    __tablename__ = "allergies"
    __table_args__ = (
        Index("ix_allergies_family_member_id", "family_member_id"),
        Index("ix_allergies_user_id", "user_id"),
        Index("ix_allergies_severity", "severity"),
        Index("ix_allergies_is_deleted", "is_deleted"),
        CheckConstraint("length(allergen) > 0", name="ck_allergies_allergen_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    allergen: Mapped[str] = mapped_column(String(200), nullable=False)
    allergen_category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # drug, food, environmental, other
    severity: Mapped[str] = mapped_column(
        String(20),
        default="moderate",
        nullable=False,
    )  # mild, moderate, severe, life_threatening
    reaction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    onset_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    diagnosed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="allergies")


class Immunization(Base, TimestampMixin, SoftDeleteMixin):
    """Immunization records for family members."""
    __tablename__ = "immunizations"
    __table_args__ = (
        Index("ix_immunizations_family_member_id", "family_member_id"),
        Index("ix_immunizations_user_id", "user_id"),
        Index("ix_immunizations_is_deleted", "is_deleted"),
        CheckConstraint("length(vaccine_name) > 0", name="ck_immunizations_vaccine_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    vaccine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_administered: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    dose_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    lot_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="immunizations")


class Procedure(Base, TimestampMixin, SoftDeleteMixin):
    """Medical procedures for family members."""
    __tablename__ = "procedures"
    __table_args__ = (
        Index("ix_procedures_family_member_id", "family_member_id"),
        Index("ix_procedures_user_id", "user_id"),
        Index("ix_procedures_is_deleted", "is_deleted"),
        CheckConstraint("length(name) > 0", name="ck_procedures_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_performed: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="procedures")