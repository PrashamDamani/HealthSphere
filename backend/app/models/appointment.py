"""
HealthSphere 2.0 - Appointment Models
Doctor profiles and appointment management.
"""
from datetime import datetime, time, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Enum, Index, CheckConstraint, func, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin, AppointmentStatus

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class Doctor(Base, TimestampMixin, SoftDeleteMixin):
    """Healthcare provider profiles."""
    __tablename__ = "doctors"
    __table_args__ = (
        Index("ix_doctors_user_id", "user_id"),
        Index("ix_doctors_specialty", "specialty"),
        Index("ix_doctors_is_deleted", "is_deleted"),
        CheckConstraint("length(name) > 0", name="ck_doctors_name_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    specialty: Mapped[str] = mapped_column(String(100), nullable=False)
    sub_specialty: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    clinic_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    clinic_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    license_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    npi_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    accepting_patients: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    telehealth_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    languages: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rating: Mapped[Optional[float]] = mapped_column(nullable=True)
    is_preferred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="doctors")
    appointments: Mapped[List["Appointment"]] = relationship(
        "Appointment",
        back_populates="doctor",
    )
    availability_schedule: Mapped[List["DoctorAvailability"]] = relationship(
        "DoctorAvailability",
        back_populates="doctor",
        cascade="all, delete-orphan",
    )
    availability_exceptions: Mapped[List["DoctorAvailabilityException"]] = relationship(
        "DoctorAvailabilityException",
        back_populates="doctor",
        cascade="all, delete-orphan",
    )


class Appointment(Base, TimestampMixin, SoftDeleteMixin):
    """Appointment requests and scheduling."""
    __tablename__ = "appointments"
    __table_args__ = (
        Index("ix_appointments_family_member_id", "family_member_id"),
        Index("ix_appointments_user_id", "user_id"),
        Index("ix_appointments_doctor_id", "doctor_id"),
        Index("ix_appointments_appointment_date", "appointment_date"),
        Index("ix_appointments_status", "status"),
        Index("ix_appointments_is_deleted", "is_deleted"),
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
    doctor_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("doctors.id", ondelete="SET NULL"),
        nullable=True,
    )
    appointment_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus, native_enum=False),
        default=AppointmentStatus.REQUESTED,
        nullable=False,
    )
    appointment_type: Mapped[str] = mapped_column(
        String(50),
        default="in_person",
        nullable=False,
    )  # in_person, telehealth, phone
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    symptoms: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    doctor_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    follow_up_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    follow_up_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    follow_up_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reminder_hours_before: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="appointments")
    user: Mapped["User"] = relationship("User", back_populates="appointments")
    doctor: Mapped[Optional["Doctor"]] = relationship("Doctor", back_populates="appointments")
    prescriptions: Mapped[List["AppointmentPrescription"]] = relationship(
        "AppointmentPrescription",
        back_populates="appointment",
        cascade="all, delete-orphan",
    )


class AppointmentPrescription(Base, TimestampMixin):
    """Prescriptions issued during appointments."""
    __tablename__ = "appointment_prescriptions"
    __table_args__ = (
        Index("ix_appointment_prescriptions_appointment_id", "appointment_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    appointment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("appointments.id", ondelete="CASCADE"),
        nullable=False,
    )
    medication_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    duration_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    refills: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    prescribed_by_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    prescribed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    appointment: Mapped["Appointment"] = relationship("Appointment", back_populates="prescriptions")


class DoctorAvailability(Base, TimestampMixin, SoftDeleteMixin):
    """Doctor recurring availability schedule."""
    __tablename__ = "doctor_availability"
    __table_args__ = (
        Index("ix_doctor_availability_doctor_id", "doctor_id"),
        Index("ix_doctor_availability_day_of_week", "day_of_week"),
        Index("ix_doctor_availability_is_deleted", "is_deleted"),
        CheckConstraint("duration_minutes > 0", name="ck_doctor_availability_duration_positive"),
        CheckConstraint("slot_interval_minutes > 0", name="ck_doctor_availability_slot_interval_positive"),
        CheckConstraint("day_of_week >= 0 AND day_of_week <= 6", name="ck_doctor_availability_day_of_week_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False,
    )
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time: Mapped[time] = mapped_column(nullable=False)
    end_time: Mapped[time] = mapped_column(nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    slot_interval_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    appointment_type: Mapped[str] = mapped_column(String(50), default="in_person", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_from: Mapped[Optional[Date]] = mapped_column(Date, nullable=True)
    effective_until: Mapped[Optional[Date]] = mapped_column(Date, nullable=True)

    # Relationships
    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="availability_schedule")
    exceptions: Mapped[List["DoctorAvailabilityException"]] = relationship(
        "DoctorAvailabilityException",
        back_populates="availability",
        cascade="all, delete-orphan",
    )


class DoctorAvailabilityException(Base, TimestampMixin, SoftDeleteMixin):
    """Doctor availability exceptions (holidays, breaks, one-off changes)."""
    __tablename__ = "doctor_availability_exceptions"
    __table_args__ = (
        Index("ix_doctor_availability_exceptions_doctor_id", "doctor_id"),
        Index("ix_doctor_availability_exceptions_date", "exception_date"),
        Index("ix_doctor_availability_exceptions_is_deleted", "is_deleted"),
        UniqueConstraint("doctor_id", "exception_date", "exception_type", name="uq_doctor_availability_exception"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False,
    )
    availability_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("doctor_availability.id", ondelete="SET NULL"),
        nullable=True,
    )
    exception_date: Mapped[Date] = mapped_column(Date, nullable=False)
    exception_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )  # unavailable, different_hours
    start_time: Mapped[Optional[time]] = mapped_column(nullable=True)
    end_time: Mapped[Optional[time]] = mapped_column(nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="availability_exceptions")
    availability: Mapped[Optional["DoctorAvailability"]] = relationship(
        "DoctorAvailability",
        back_populates="exceptions",
    )