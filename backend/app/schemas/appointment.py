"""
HealthSphere 2.0 - Appointment Schemas
Pydantic models for doctor and appointment API requests and responses.
"""
from datetime import date, datetime, time
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr, model_validator
from enum import Enum


class AppointmentStatus(str, Enum):
    """Appointment status."""
    REQUESTED = "requested"
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class AppointmentType(str, Enum):
    """Appointment types."""
    CONSULTATION = "consultation"
    FOLLOW_UP = "follow_up"
    EMERGENCY = "emergency"
    ROUTINE_CHECKUP = "routine_checkup"
    SPECIALIST = "specialist"
    LAB_WORK = "lab_work"
    IMAGING = "imaging"
    VACCINATION = "vaccination"
    PROCEDURE = "procedure"
    THERAPY = "therapy"
    OTHER = "other"


class DoctorBase(BaseModel):
    """Base doctor schema."""
    name: str = Field(..., min_length=1, max_length=200)
    specialty: str = Field(..., min_length=1, max_length=100)
    sub_specialty: Optional[str] = Field(None, max_length=100)
    clinic_name: Optional[str] = Field(None, max_length=200)
    clinic_address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=500)
    license_number: Optional[str] = Field(None, max_length=50)
    npi_number: Optional[str] = Field(None, max_length=20)
    accepting_patients: bool = True
    telehealth_available: bool = False
    languages: List[str] = Field(default=[], max_length=20)
    notes: Optional[str] = None
    rating: Optional[float] = Field(None, ge=0, le=5)
    is_preferred: bool = False


class DoctorCreate(DoctorBase):
    """Create doctor request."""
    pass


class DoctorUpdate(BaseModel):
    """Update doctor request."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    specialty: Optional[str] = Field(None, min_length=1, max_length=100)
    sub_specialty: Optional[str] = Field(None, max_length=100)
    clinic_name: Optional[str] = Field(None, max_length=200)
    clinic_address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=500)
    license_number: Optional[str] = Field(None, max_length=50)
    npi_number: Optional[str] = Field(None, max_length=20)
    accepting_patients: Optional[bool] = None
    telehealth_available: Optional[bool] = None
    languages: Optional[List[str]] = Field(None, max_length=20)
    notes: Optional[str] = None
    rating: Optional[float] = Field(None, ge=0, le=5)
    is_preferred: Optional[bool] = None
    is_active: Optional[bool] = None


class DoctorResponse(DoctorBase):
    """Doctor response."""
    id: int
    user_id: int
    is_active: bool
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AppointmentBase(BaseModel):
    """Base appointment schema."""
    family_member_id: int
    doctor_id: Optional[int] = None
    appointment_type: str = Field(default="in_person", max_length=50)  # in_person, telehealth, phone
    scheduled_at: datetime
    duration_minutes: int = Field(default=30, ge=5, le=480)
    reason: Optional[str] = Field(None, max_length=500)
    symptoms: Optional[str] = None
    notes: Optional[str] = None
    doctor_notes: Optional[str] = None
    follow_up_required: bool = False
    follow_up_date: Optional[datetime] = None
    follow_up_notes: Optional[str] = None
    reminder_enabled: bool = True
    reminder_hours_before: int = Field(default=24, ge=0, le=720)


class AppointmentCreate(AppointmentBase):
    """Create appointment request."""
    pass


class AppointmentUpdate(BaseModel):
    """Update appointment request."""
    doctor_id: Optional[int] = None
    appointment_type: Optional[str] = Field(None, max_length=50)
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=5, le=480)
    reason: Optional[str] = Field(None, max_length=500)
    symptoms: Optional[str] = None
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = None
    doctor_notes: Optional[str] = None
    follow_up_required: Optional[bool] = None
    follow_up_date: Optional[datetime] = None
    follow_up_notes: Optional[str] = None
    reminder_enabled: Optional[bool] = None
    reminder_hours_before: Optional[int] = Field(None, ge=0, le=720)
    cancellation_reason: Optional[str] = None


class AppointmentResponse(BaseModel):
    """Appointment response."""
    id: int
    user_id: int
    family_member_id: int
    doctor_id: Optional[int]
    appointment_type: str
    appointment_date: datetime
    duration_minutes: int
    status: AppointmentStatus
    reason: Optional[str]
    symptoms: Optional[str]
    notes: Optional[str]
    doctor_notes: Optional[str]
    follow_up_required: bool
    follow_up_date: Optional[datetime]
    follow_up_notes: Optional[str]
    reminder_enabled: bool
    reminder_hours_before: int
    confirmed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    checked_in_at: Optional[datetime] = None
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AppointmentWithDoctorResponse(AppointmentResponse):
    """Appointment with doctor details response."""
    doctor: DoctorResponse


class AppointmentPrescriptionBase(BaseModel):
    """Base appointment prescription schema."""
    appointment_id: int
    medication_name: str = Field(..., min_length=1, max_length=200)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration: str = Field(..., min_length=1, max_length=100)
    instructions: Optional[str] = None
    quantity: Optional[int] = Field(None, ge=0)
    refills: Optional[int] = Field(None, ge=0)


class AppointmentPrescriptionCreate(AppointmentPrescriptionBase):
    """Create appointment prescription request."""
    pass


class AppointmentPrescriptionResponse(AppointmentPrescriptionBase):
    """Appointment prescription response."""
    id: int
    prescribed_by_user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AppointmentWithPrescriptionsResponse(AppointmentResponse):
    """Appointment with prescriptions response."""
    doctor: Optional[DoctorResponse] = None
    prescriptions: List[AppointmentPrescriptionResponse] = []


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None


class DoctorAvailabilityBase(BaseModel):
    """Base doctor availability schema."""
    day_of_week: int = Field(..., ge=0, le=6)  # 0=Monday, 6=Sunday
    start_time: time
    end_time: time
    duration_minutes: int = Field(default=30, ge=5, le=480)
    slot_interval_minutes: int = Field(default=30, ge=5, le=120)
    appointment_type: str = Field(default="in_person", max_length=50)
    is_active: bool = True
    effective_from: Optional[date] = None
    effective_until: Optional[date] = None

    @model_validator(mode="after")
    def validate_availability_window(self):
        if self.end_time <= self.start_time:
            raise ValueError("Availability end time must be later than start time")
        if self.effective_from and self.effective_until and self.effective_until < self.effective_from:
            raise ValueError("Availability end date cannot be before start date")
        return self


class DoctorAvailabilityCreate(DoctorAvailabilityBase):
    """Create doctor availability request."""
    pass


class DoctorAvailabilityUpdate(BaseModel):
    """Update doctor availability request."""
    day_of_week: Optional[int] = Field(None, ge=0, le=6)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    duration_minutes: Optional[int] = Field(None, ge=5, le=480)
    slot_interval_minutes: Optional[int] = Field(None, ge=5, le=120)
    appointment_type: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    effective_from: Optional[date] = None
    effective_until: Optional[date] = None


class DoctorAvailabilityResponse(DoctorAvailabilityBase):
    """Doctor availability response."""
    id: int
    doctor_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DoctorAvailabilityExceptionBase(BaseModel):
    """Base doctor availability exception schema."""
    exception_date: date
    exception_type: str = Field(..., max_length=20)  # unavailable, different_hours
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    reason: Optional[str] = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_exception(self):
        if self.exception_type not in {"unavailable", "different_hours"}:
            raise ValueError("Exception type must be unavailable or different_hours")
        if self.exception_type == "different_hours":
            if self.start_time is None or self.end_time is None:
                raise ValueError("Different-hours exceptions require a start and end time")
            if self.end_time <= self.start_time:
                raise ValueError("Exception end time must be later than start time")
        return self


class DoctorAvailabilityExceptionCreate(DoctorAvailabilityExceptionBase):
    """Create doctor availability exception request."""
    availability_id: Optional[int] = None


class DoctorAvailabilityExceptionUpdate(BaseModel):
    """Update doctor availability exception request."""
    exception_date: Optional[datetime] = None
    exception_type: Optional[str] = Field(None, max_length=20)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    reason: Optional[str] = None
    is_active: Optional[bool] = None


class DoctorAvailabilityExceptionResponse(DoctorAvailabilityExceptionBase):
    """Doctor availability exception response."""
    id: int
    doctor_id: int
    availability_id: Optional[int]
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DoctorAvailabilityQuery(BaseModel):
    """Query parameters for doctor availability."""
    date: Optional[datetime] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    appointment_type: Optional[str] = None


class TimeSlot(BaseModel):
    """Available time slot."""
    start: datetime
    end: datetime
    available: bool = True


class AppointmentStatisticsResponse(BaseModel):
    """Appointment statistics response."""
    total: int
    by_status: dict
    by_type: dict
    by_doctor: dict
    upcoming_30_days: int
    completed: int
    no_shows: int