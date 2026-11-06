"""
HealthSphere 2.0 - Medication Schemas
Pydantic models for medication, schedules, and adherence API requests and responses.
"""
from datetime import datetime, time
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, field_validator, field_serializer
from enum import Enum


class MedicationStatus(str, Enum):
    """Medication status."""
    ACTIVE = "active"
    DISCONTINUED = "discontinued"
    COMPLETED = "completed"
    ON_HOLD = "on_hold"


class MedicationRoute(str, Enum):
    """Medication administration routes."""
    ORAL = "oral"
    TOPICAL = "topical"
    INJECTION = "injection"
    INHALATION = "inhalation"
    SUBLINGUAL = "sublingual"
    RECTAL = "rectal"
    TRANSDERMAL = "transdermal"
    OTHER = "other"


class AdherenceStatus(str, Enum):
    """Medication adherence status."""
    TAKEN = "taken"
    MISSED = "missed"
    SKIPPED = "skipped"


# Test-compatible medication schemas
class MedicationBase(BaseModel):
    """Base medication schema (test-compatible)."""
    name: str = Field(..., min_length=1, max_length=200)
    generic_name: Optional[str] = Field(None, max_length=200)
    pharmacy: Optional[str] = Field(None, max_length=100)
    prescription_number: Optional[str] = Field(None, max_length=50)
    # dosage is handled as computed field in response
    frequency: str = Field(..., min_length=1, max_length=100)  # e.g., "daily", "twice_daily"
    route: str = "oral"  # oral, topical, injection, etc.
    start_date: datetime = Field(default_factory=datetime.utcnow)
    end_date: Optional[datetime] = None
    # Map test field 'prescribing_provider' to model field 'prescribing_doctor'
    prescribing_doctor: Optional[str] = Field(None, max_length=100, validation_alias='prescribing_provider')
    indication: Optional[str] = None
    instructions: Optional[str] = None
    status: str = "active"
    is_active: bool = True
    refill_reminder_enabled: bool = True
    quantity: Optional[int] = Field(None, ge=0)
    refills_remaining: Optional[int] = Field(None, ge=0)

    model_config = ConfigDict(populate_by_name=True)


class MedicationCreate(MedicationBase):
    """Create medication request."""
    dosage: str = Field(..., min_length=1, max_length=50)  # e.g., "10mg", "500mg"
    family_member_id: Optional[int] = None  # Optional - defaults to user's primary member


class MedicationUpdate(BaseModel):
    """Update medication request."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    generic_name: Optional[str] = Field(None, max_length=200)
    pharmacy: Optional[str] = Field(None, max_length=100)
    prescription_number: Optional[str] = Field(None, max_length=50)
    dosage: Optional[str] = Field(None, min_length=1, max_length=50)
    frequency: Optional[str] = Field(None, min_length=1, max_length=100)
    route: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    prescribing_doctor: Optional[str] = Field(None, max_length=100, validation_alias='prescribing_provider')
    indication: Optional[str] = None
    instructions: Optional[str] = None
    status: Optional[str] = None
    refill_reminder_enabled: Optional[bool] = None
    quantity: Optional[int] = Field(None, ge=0)
    refills_remaining: Optional[int] = Field(None, ge=0)
    discontinuation_reason: Optional[str] = None
    is_active: Optional[bool] = None

    model_config = ConfigDict(populate_by_name=True)


class MedicationResponse(MedicationBase):
    """Medication response."""
    id: int
    user_id: int
    family_member_id: int
    dosage: float  # Raw dosage from model
    dosage_unit: str  # Raw dosage_unit from model
    discontinued_date: Optional[datetime]
    discontinuation_reason: Optional[str]
    is_active: bool
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    @field_serializer('dosage')
    def serialize_dosage(self, dosage: float) -> str:
        """Serialize dosage as formatted string like '10mg'."""
        if dosage == int(dosage):
            return f"{int(dosage)}{self.dosage_unit}"
        return f"{dosage}{self.dosage_unit}"


class MedicationListResponse(BaseModel):
    """Paginated medication list response."""
    items: List[MedicationResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Medication Schedule schemas
class MedicationScheduleBase(BaseModel):
    """Base medication schedule schema."""
    medication_id: Optional[int] = None
    time_of_day: time
    days_of_week: List[int] = Field(default=[0, 1, 2, 3, 4, 5, 6], min_length=1, max_length=7)
    reminder_enabled: bool = True
    reminder_minutes_before: int = Field(default=0, ge=0, le=60)
    dosage_override: Optional[str] = None
    notes: Optional[str] = None


class MedicationScheduleCreate(MedicationScheduleBase):
    """Create medication schedule request."""
    pass


class MedicationScheduleUpdate(BaseModel):
    """Update medication schedule request."""
    time_of_day: Optional[time] = None
    days_of_week: Optional[List[int]] = Field(None, min_length=1, max_length=7)
    reminder_enabled: Optional[bool] = None
    reminder_minutes_before: Optional[int] = Field(None, ge=0, le=60)
    dosage_override: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationScheduleResponse(MedicationScheduleBase):
    """Medication schedule response."""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    @field_serializer('time_of_day')
    def serialize_time_of_day(self, time_of_day: time) -> str:
        """Serialize time as HH:MM format."""
        return time_of_day.strftime("%H:%M")


class MedicationScheduleListResponse(BaseModel):
    """Paginated medication schedule list response."""
    items: List[MedicationScheduleResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Medication Adherence schemas
class MedicationAdherenceBase(BaseModel):
    """Base medication adherence schema."""
    medication_id: Optional[int] = None
    schedule_id: Optional[int] = None
    scheduled_time: Optional[datetime] = None
    status: str  # taken, missed, skipped
    notes: Optional[str] = None


class MedicationAdherenceCreate(MedicationAdherenceBase):
    """Create medication adherence request."""
    actual_time: Optional[datetime] = Field(None, validation_alias='taken_at')
    recorded_by_user_id: Optional[int] = None


class MedicationAdherenceUpdate(BaseModel):
    """Update medication adherence request."""
    status: Optional[str] = None
    actual_time: Optional[datetime] = None
    notes: Optional[str] = None


class MedicationAdherenceResponse(MedicationAdherenceBase):
    """Medication adherence response."""
    id: int
    user_id: int
    actual_time: Optional[datetime]
    recorded_by_user_id: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class MedicationAdherenceListResponse(BaseModel):
    """Paginated medication adherence list response."""
    items: List[MedicationAdherenceResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Adherence Stats
class AdherenceStatsResponse(BaseModel):
    """Adherence statistics response."""
    adherence_rate: float
    total_scheduled: int
    taken: int
    missed: int
    skipped: int
    period_start: datetime
    period_end: datetime


# Prescription schemas (test-compatible)
class PrescriptionBase(BaseModel):
    """Base prescription schema."""
    medication_name: str = Field(..., min_length=1, max_length=200)
    dosage: str = Field(..., min_length=1, max_length=50)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration_days: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    refills: int = Field(default=0, ge=0)
    prescribing_provider: str = Field(..., min_length=1, max_length=100)
    pharmacy: Optional[str] = Field(None, max_length=100)
    instructions: Optional[str] = None


class PrescriptionCreate(PrescriptionBase):
    """Create prescription request."""
    family_member_id: Optional[int] = None


class PrescriptionUpdate(BaseModel):
    """Update prescription request."""
    medication_name: Optional[str] = Field(None, min_length=1, max_length=200)
    dosage: Optional[str] = Field(None, min_length=1, max_length=50)
    frequency: Optional[str] = Field(None, min_length=1, max_length=100)
    duration_days: Optional[int] = Field(None, gt=0)
    quantity: Optional[int] = Field(None, gt=0)
    refills: Optional[int] = Field(None, ge=0)
    prescribing_provider: Optional[str] = Field(None, min_length=1, max_length=100)
    pharmacy: Optional[str] = Field(None, max_length=100)
    instructions: Optional[str] = None
    status: Optional[str] = None
    refills_remaining: Optional[int] = Field(None, ge=0)


class PrescriptionResponse(PrescriptionBase):
    """Prescription response."""
    id: int
    user_id: int
    family_member_id: int
    status: str
    refills_remaining: int = 0
    prescribed_date: datetime
    is_active: bool
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PrescriptionListResponse(BaseModel):
    """Paginated prescription list response."""
    items: List[PrescriptionResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Combined responses
class MedicationWithSchedulesResponse(MedicationResponse):
    """Medication with schedules response."""
    schedules: List[MedicationScheduleResponse] = []


class MedicationAdherenceSummary(BaseModel):
    """Medication adherence summary."""
    medication_id: int
    medication_name: str
    total_scheduled: int
    taken: int
    missed: int
    skipped: int
    adherence_rate: float
    period_start: datetime
    period_end: datetime


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None