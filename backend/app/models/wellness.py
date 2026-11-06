"""
HealthSphere 2.0 - Wellness Models
Wellness logs, vaccinations, and preventive health tracking.
"""
from datetime import datetime, timezone, date
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Index, func, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class WellnessLog(Base, TimestampMixin, SoftDeleteMixin):
    """Daily wellness and health metric logs."""
    __tablename__ = "wellness_logs"
    __table_args__ = (
        Index("ix_wellness_logs_family_member_id", "family_member_id"),
        Index("ix_wellness_logs_user_id", "user_id"),
        Index("ix_wellness_logs_log_date", "log_date"),
        Index("ix_wellness_logs_is_deleted", "is_deleted"),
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
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    log_type: Mapped[str] = mapped_column(String(30), default="custom", nullable=False)
    value_numeric: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    value_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(), nullable=False,
    )
    sleep_hours: Mapped[Optional[float]] = mapped_column(Numeric(4, 2), nullable=True)
    water_liters: Mapped[Optional[float]] = mapped_column(Numeric(4, 2), nullable=True)
    exercise_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    exercise_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    exercise_intensity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    sleep_quality: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), nullable=True)
    height_cm: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), nullable=True)
    bmi: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    stress_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1-10
    diet_quality: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 0-100
    mood: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # very_bad, bad, neutral, good, very_good
    energy_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1-10
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    health_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 0-100 computed score

    @property
    def value(self) -> Optional[float]:
        return self.value_numeric

    @property
    def mood_level(self) -> Optional[str]:
        return self.mood

    @property
    def sleep_duration_hours(self) -> Optional[float]:
        return self.sleep_hours

    @property
    def exercise_duration_minutes(self) -> Optional[int]:
        return self.exercise_minutes

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="wellness_logs")
    user: Mapped["User"] = relationship("User", back_populates="wellness_logs")


class Vaccination(Base, TimestampMixin, SoftDeleteMixin):
    """Vaccination records and schedules."""
    __tablename__ = "vaccinations"
    __table_args__ = (
        Index("ix_vaccinations_family_member_id", "family_member_id"),
        Index("ix_vaccinations_user_id", "user_id"),
        Index("ix_vaccinations_vaccine_name", "vaccine_name"),
        Index("ix_vaccinations_next_due_date", "next_due_date"),
        Index("ix_vaccinations_is_deleted", "is_deleted"),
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
    vaccine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="due", nullable=False)
    vaccine_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # routine, travel, seasonal, catch_up
    dose_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_doses: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    administered_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    next_due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    batch_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    route: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # intramuscular, subcutaneous, oral, nasal
    site: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # left_arm, right_arm, left_thigh, etc.
    lot_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    adverse_reaction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_due: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reminder_days_before: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    @property
    def administered_at(self) -> Optional[datetime]:
        return datetime.combine(self.administered_date, datetime.min.time(), tzinfo=timezone.utc) if self.administered_date else None

    @property
    def next_due_at(self) -> Optional[datetime]:
        return datetime.combine(self.next_due_date, datetime.min.time(), tzinfo=timezone.utc) if self.next_due_date else None

    @property
    def administered_by(self) -> Optional[str]:
        return self.provider

    @property
    def reaction(self) -> Optional[str]:
        return self.adverse_reaction

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="vaccinations")
    user: Mapped["User"] = relationship("User", back_populates="vaccinations")


class PreventiveScreening(Base, TimestampMixin, SoftDeleteMixin):
    """Preventive health screenings and checkups."""
    __tablename__ = "preventive_screenings"
    __table_args__ = (
        Index("ix_preventive_screenings_family_member_id", "family_member_id"),
        Index("ix_preventive_screenings_screening_type", "screening_type"),
        Index("ix_preventive_screenings_next_due_date", "next_due_date"),
        Index("ix_preventive_screenings_is_deleted", "is_deleted"),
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
    screening_type: Mapped[str] = mapped_column(String(100), nullable=False)  # blood_pressure, cholesterol, diabetes, cancer, vision, dental, etc.
    screening_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="due", nullable=False)
    last_performed_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    next_due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    frequency_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recommended_age_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recommended_age_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # normal, abnormal, borderline, pending
    result_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_due: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reminder_days_before: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    clinical_guideline_reference: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)  # e.g., "USPSTF Grade A", "CDC Schedule"

    @property
    def last_screened_at(self) -> Optional[datetime]:
        return datetime.combine(self.last_performed_date, datetime.min.time(), tzinfo=timezone.utc) if self.last_performed_date else None

    @property
    def next_due_at(self) -> Optional[datetime]:
        return datetime.combine(self.next_due_date, datetime.min.time(), tzinfo=timezone.utc) if self.next_due_date else None

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="screenings")
    user: Mapped["User"] = relationship("User", back_populates="screenings", foreign_keys="PreventiveScreening.user_id")


class VitalSignsLog(Base, TimestampMixin, SoftDeleteMixin):
    """Blood pressure, blood glucose, and other vital signs logging."""
    __tablename__ = "vital_signs_logs"
    __table_args__ = (
        Index("ix_vital_signs_logs_family_member_id", "family_member_id"),
        Index("ix_vital_signs_logs_user_id", "user_id"),
        Index("ix_vital_signs_logs_logged_at", "logged_at"),
        Index("ix_vital_signs_logs_type", "measurement_type"),
        Index("ix_vital_signs_logs_is_deleted", "is_deleted"),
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
    measurement_type: Mapped[str] = mapped_column(String(50), nullable=False)  # blood_pressure, blood_glucose, heart_rate, temperature, spo2, weight
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    # Blood pressure
    systolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    diastolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # Blood glucose
    glucose_mg_dl: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    glucose_context: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)  # fasting, postprandial, random, hba1c
    # Heart rate
    heart_rate_bpm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # Temperature
    temperature_c: Mapped[Optional[float]] = mapped_column(Numeric(4, 1), nullable=True)
    # SpO2
    spo2_percent: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # Weight
    weight_kg: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), nullable=True)
    # Generic fields for extensibility
    value_numeric: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    value_text: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    device: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # device used for measurement

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="vital_signs")
    user: Mapped["User"] = relationship("User", back_populates="vital_signs")

    # Properties to match VitalSignsLogResponse schema field names
    @property
    def vital_type(self) -> str:
        """Alias for measurement_type to match schema."""
        return self.measurement_type

    @property
    def value(self) -> Optional[float]:
        """Alias for value_numeric to match schema."""
        return self.value_numeric

    @property
    def measured_at(self) -> datetime:
        """Alias for logged_at to match the API schema."""
        return self.logged_at

    # is_deleted and deleted_at are provided by SoftDeleteMixin
    # created_at and updated_at are provided by TimestampMixin