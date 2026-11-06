"""
HealthSphere 2.0 - Medication Models
Medications, schedules, and adherence tracking.
"""
from datetime import datetime, timezone, time
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Time, Boolean, ForeignKey, Enum, Index, CheckConstraint, UniqueConstraint, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base, SQLiteCompatibleArray
from app.models import TimestampMixin, SoftDeleteMixin, MedicationStatus, MedicationRoute, AdherenceStatus

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class Medication(Base, TimestampMixin, SoftDeleteMixin):
    """Medication records for family members."""
    __tablename__ = "medications"
    __table_args__ = (
        Index("ix_medications_family_member_id", "family_member_id"),
        Index("ix_medications_user_id", "user_id"),
        Index("ix_medications_status", "status"),
        Index("ix_medications_is_deleted", "is_deleted"),
        CheckConstraint("length(name) > 0", name="ck_medications_name_not_empty"),
        CheckConstraint("dosage > 0", name="ck_medications_dosage_positive"),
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
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    generic_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    dosage: Mapped[float] = mapped_column(nullable=False)
    dosage_unit: Mapped[str] = mapped_column(String(20), nullable=False)  # mg, ml, mcg, units, etc.
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)  # daily, twice_daily, every_8_hours, etc.
    route: Mapped[MedicationRoute] = mapped_column(
        Enum(MedicationRoute, native_enum=False),
        default=MedicationRoute.ORAL,
        nullable=False,
    )
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    food_instruction: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # before_food, after_food, with_food, empty_stomach
    prescribing_doctor: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    indication: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prescription_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    prescription_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    pharmacy: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[MedicationStatus] = mapped_column(
        Enum(MedicationStatus, native_enum=False),
        default=MedicationStatus.ACTIVE,
        nullable=False,
    )
    refill_reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    refill_days_before: Mapped[int] = mapped_column(Integer, default=7, nullable=False)
    quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    refills_remaining: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    discontinued_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    discontinuation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    @property
    def dosage_formatted(self) -> str:
        """Return formatted dosage string like '10mg'."""
        # Clean up float formatting (e.g., 10.0 -> 10)
        if self.dosage == int(self.dosage):
            return f"{int(self.dosage)}{self.dosage_unit}"
        return f"{self.dosage}{self.dosage_unit}"

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="medications")
    user: Mapped["User"] = relationship("User", back_populates="medications")
    schedules: Mapped[List["MedicationSchedule"]] = relationship(
        "MedicationSchedule",
        back_populates="medication",
        cascade="all, delete-orphan",
    )
    adherence_records: Mapped[List["MedicationAdherence"]] = relationship(
        "MedicationAdherence",
        back_populates="medication",
        cascade="all, delete-orphan",
    )


class MedicationSchedule(Base, TimestampMixin):
    """Medication dosing schedules."""
    __tablename__ = "medication_schedules"
    __table_args__ = (
        Index("ix_medication_schedules_medication_id", "medication_id"),
        Index("ix_medication_schedules_time_of_day", "time_of_day"),
        CheckConstraint("time_of_day IS NOT NULL", name="ck_medication_schedules_time_required"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    medication_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("medications.id", ondelete="CASCADE"),
        nullable=False,
    )
    time_of_day: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    days_of_week: Mapped[List[int]] = mapped_column(
        SQLiteCompatibleArray(item_type=Integer),
        default=[0, 1, 2, 3, 4, 5, 6],  # 0=Monday, 6=Sunday
        nullable=False,
    )
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reminder_minutes_before: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dosage_override: Mapped[Optional[float]] = mapped_column(nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    medication: Mapped["Medication"] = relationship("Medication", back_populates="schedules")
    adherence_records: Mapped[List["MedicationAdherence"]] = relationship(
        "MedicationAdherence",
        back_populates="schedule",
        cascade="all, delete-orphan",
    )

    def is_due_on(self, target_date: datetime) -> bool:
        """Check if this schedule is due on a given date."""
        weekday = target_date.weekday()  # 0=Monday
        return weekday in self.days_of_week


class MedicationAdherence(Base, TimestampMixin):
    """Medication adherence tracking (taken/missed/skipped)."""
    __tablename__ = "medication_adherence"
    __table_args__ = (
        Index("ix_medication_adherence_medication_id", "medication_id"),
        Index("ix_medication_adherence_schedule_id", "schedule_id"),
        Index("ix_medication_adherence_user_id", "user_id"),
        Index("ix_medication_adherence_scheduled_time", "scheduled_time"),
        Index("ix_medication_adherence_status", "status"),
        UniqueConstraint("schedule_id", "scheduled_time", name="uq_adherence_schedule_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    medication_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("medications.id", ondelete="CASCADE"),
        nullable=False,
    )
    schedule_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("medication_schedules.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    scheduled_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    actual_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[AdherenceStatus] = mapped_column(
        Enum(AdherenceStatus, native_enum=False),
        nullable=False,
    )
    dosage_taken: Mapped[Optional[float]] = mapped_column(nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recorded_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    medication: Mapped["Medication"] = relationship("Medication", back_populates="adherence_records")
    schedule: Mapped[Optional["MedicationSchedule"]] = relationship("MedicationSchedule", back_populates="adherence_records")
    user: Mapped["User"] = relationship("User", back_populates="medication_adherence", foreign_keys=[user_id])
    recorded_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[recorded_by_user_id])


class Prescription(Base, TimestampMixin, SoftDeleteMixin):
    """Prescription records for family members."""
    __tablename__ = "prescriptions"
    __table_args__ = (
        Index("ix_prescriptions_family_member_id", "family_member_id"),
        Index("ix_prescriptions_user_id", "user_id"),
        Index("ix_prescriptions_status", "status"),
        Index("ix_prescriptions_is_deleted", "is_deleted"),
        CheckConstraint("length(medication_name) > 0", name="ck_prescriptions_name_not_empty"),
        CheckConstraint("quantity > 0", name="ck_prescriptions_quantity_positive"),
        CheckConstraint("duration_days > 0", name="ck_prescriptions_duration_positive"),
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
    medication_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., "500mg"
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)  # daily, three_times_daily, etc.
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    refills: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    refills_remaining: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prescribing_provider: Mapped[str] = mapped_column(String(100), nullable=False)
    pharmacy: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # active, completed, cancelled
    prescribed_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="prescriptions")
    user: Mapped["User"] = relationship("User", back_populates="prescriptions")