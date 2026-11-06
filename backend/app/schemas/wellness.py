"""
HealthSphere 2.0 - Wellness Schemas
Pydantic models for wellness logs, vaccinations, screenings, and vital signs API requests and responses.
"""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class WellnessLogType(str, Enum):
    """Wellness log types."""
    MOOD = "mood"
    SLEEP = "sleep"
    EXERCISE = "exercise"
    NUTRITION = "nutrition"
    STRESS = "stress"
    WATER_INTAKE = "water_intake"
    HYDRATION = "hydration"  # Legacy API alias for water intake.
    WEIGHT = "weight"
    CUSTOM = "custom"


class MoodLevel(str, Enum):
    """Mood levels."""
    VERY_LOW = "very_low"
    LOW = "low"
    NEUTRAL = "neutral"
    GOOD = "good"
    VERY_GOOD = "very_good"


class SleepQuality(str, Enum):
    """Sleep quality levels."""
    POOR = "poor"
    FAIR = "fair"
    GOOD = "good"
    EXCELLENT = "excellent"


class ExerciseType(str, Enum):
    """Exercise types."""
    CARDIO = "cardio"
    STRENGTH = "strength"
    FLEXIBILITY = "flexibility"
    BALANCE = "balance"
    SPORTS = "sports"
    YOGA = "yoga"
    WALKING = "walking"
    RUNNING = "running"
    CYCLING = "cycling"
    SWIMMING = "swimming"
    OTHER = "other"


class VaccineStatus(str, Enum):
    """Vaccination status."""
    DUE = "due"
    UP_TO_DATE = "up_to_date"
    OVERDUE = "overdue"
    EXEMPT = "exempt"
    UNKNOWN = "unknown"


class ScreeningStatus(str, Enum):
    """Preventive screening status."""
    DUE = "due"
    COMPLETED = "completed"
    OVERDUE = "overdue"
    NOT_APPLICABLE = "not_applicable"
    DECLINED = "declined"


class VitalSignType(str, Enum):
    """Vital sign types."""
    BLOOD_PRESSURE_SYSTOLIC = "blood_pressure_systolic"
    BLOOD_PRESSURE_DIASTOLIC = "blood_pressure_diastolic"
    HEART_RATE = "heart_rate"
    TEMPERATURE = "temperature"
    RESPIRATORY_RATE = "respiratory_rate"
    OXYGEN_SATURATION = "oxygen_saturation"
    BLOOD_GLUCOSE = "blood_glucose"
    WEIGHT = "weight"
    HEIGHT = "height"
    BMI = "bmi"


class WellnessLogBase(BaseModel):
    """Base wellness log schema."""
    family_member_id: int
    log_type: WellnessLogType
    value: Optional[float] = None
    value_text: Optional[str] = None
    unit: Optional[str] = Field(None, max_length=20)
    mood_level: Optional[MoodLevel] = None
    sleep_quality: Optional[SleepQuality] = None
    sleep_duration_hours: Optional[float] = Field(None, ge=0, le=24)
    exercise_type: Optional[ExerciseType] = None
    exercise_duration_minutes: Optional[int] = Field(None, ge=0)
    exercise_intensity: Optional[str] = Field(None, max_length=20)
    stress_level: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    logged_at: datetime = Field(default_factory=datetime.utcnow)


class WellnessLogCreate(WellnessLogBase):
    """Create wellness log request."""
    pass


class WellnessLogUpdate(BaseModel):
    """Update wellness log request."""
    value: Optional[float] = None
    value_text: Optional[str] = None
    unit: Optional[str] = Field(None, max_length=20)
    mood_level: Optional[MoodLevel] = None
    sleep_quality: Optional[SleepQuality] = None
    sleep_duration_hours: Optional[float] = Field(None, ge=0, le=24)
    exercise_type: Optional[ExerciseType] = None
    exercise_duration_minutes: Optional[int] = Field(None, ge=0)
    exercise_intensity: Optional[str] = Field(None, max_length=20)
    stress_level: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    logged_at: Optional[datetime] = None


class WellnessLogResponse(WellnessLogBase):
    """Wellness log response."""
    id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VaccinationBase(BaseModel):
    """Base vaccination schema."""
    family_member_id: int
    vaccine_name: str = Field(..., min_length=1, max_length=200)
    vaccine_type: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=100)
    lot_number: Optional[str] = Field(None, max_length=50)
    dose_number: int = Field(default=1, ge=1)
    total_doses: int = Field(default=1, ge=1)
    administered_at: Optional[datetime] = None
    next_due_at: Optional[datetime] = None
    administered_by: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=200)
    status: VaccineStatus = VaccineStatus.DUE
    notes: Optional[str] = None
    reaction: Optional[str] = None


class VaccinationCreate(VaccinationBase):
    """Create vaccination request."""
    pass


class VaccinationUpdate(BaseModel):
    """Update vaccination request."""
    vaccine_name: Optional[str] = Field(None, min_length=1, max_length=200)
    vaccine_type: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=100)
    lot_number: Optional[str] = Field(None, max_length=50)
    dose_number: Optional[int] = Field(None, ge=1)
    total_doses: Optional[int] = Field(None, ge=1)
    administered_at: Optional[datetime] = None
    next_due_at: Optional[datetime] = None
    administered_by: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=200)
    status: Optional[VaccineStatus] = None
    notes: Optional[str] = None
    reaction: Optional[str] = None


class VaccinationResponse(VaccinationBase):
    """Vaccination response."""
    id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PreventiveScreeningBase(BaseModel):
    """Base preventive screening schema."""
    family_member_id: int
    screening_name: str = Field(..., min_length=1, max_length=200)
    screening_type: str = Field(..., min_length=1, max_length=100)
    recommended_age_start: Optional[int] = Field(None, ge=0)
    recommended_age_end: Optional[int] = Field(None, ge=0)
    frequency_months: Optional[int] = Field(None, gt=0)
    last_screened_at: Optional[datetime] = None
    next_due_at: Optional[datetime] = None
    status: ScreeningStatus = ScreeningStatus.DUE
    result: Optional[str] = None
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class PreventiveScreeningCreate(PreventiveScreeningBase):
    """Create preventive screening request."""
    pass


class PreventiveScreeningUpdate(BaseModel):
    """Update preventive screening request."""
    screening_name: Optional[str] = Field(None, min_length=1, max_length=200)
    screening_type: Optional[str] = Field(None, min_length=1, max_length=100)
    recommended_age_start: Optional[int] = Field(None, ge=0)
    recommended_age_end: Optional[int] = Field(None, ge=0)
    frequency_months: Optional[int] = Field(None, gt=0)
    last_screened_at: Optional[datetime] = None
    next_due_at: Optional[datetime] = None
    status: Optional[ScreeningStatus] = None
    result: Optional[str] = None
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class PreventiveScreeningResponse(PreventiveScreeningBase):
    """Preventive screening response."""
    id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VitalSignsLogBase(BaseModel):
    """Base vital signs log schema."""
    family_member_id: int
    vital_type: VitalSignType
    value: float
    unit: str = Field(..., min_length=1, max_length=20)
    measured_at: datetime = Field(default_factory=datetime.utcnow)
    position: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None


class VitalSignsLogCreate(VitalSignsLogBase):
    """Create vital signs log request."""
    pass


class VitalSignsLogUpdate(BaseModel):
    """Update vital signs log request."""
    value: Optional[float] = None
    unit: Optional[str] = Field(None, min_length=1, max_length=20)
    measured_at: Optional[datetime] = None
    position: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None


class VitalSignsLogResponse(VitalSignsLogBase):
    """Vital signs log response."""
    id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None