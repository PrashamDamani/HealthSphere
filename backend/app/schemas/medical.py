"""
HealthSphere 2.0 - Medical Schemas
Pydantic models for medical history and allergies API requests and responses.
"""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class ConditionStatus(str, Enum):
    """Medical condition status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    CHRONIC = "chronic"
    IN_REMISSION = "in_remission"


class AllergySeverity(str, Enum):
    """Allergy severity levels."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    LIFE_THREATENING = "life_threatening"


class AllergyType(str, Enum):
    """Allergy types."""
    DRUG = "drug"
    FOOD = "food"
    ENVIRONMENTAL = "environmental"
    LATEX = "latex"
    INSECT = "insect"
    OTHER = "other"


# Condition schemas (test-compatible)
class ConditionBase(BaseModel):
    """Base condition schema."""
    name: str = Field(..., min_length=1, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    diagnosed_date: Optional[date] = None
    status: str = "active"
    notes: Optional[str] = None


class ConditionCreate(ConditionBase):
    """Create condition request."""
    family_member_id: int


class ConditionUpdate(BaseModel):
    """Update condition request."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    diagnosed_date: Optional[date] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class ConditionResponse(ConditionBase):
    """Condition response."""
    id: int
    family_member_id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    # Map model's 'condition' field to schema's 'name' field
    name: str = Field(..., validation_alias='condition')

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ConditionListResponse(BaseModel):
    """Paginated condition list response."""
    items: List[ConditionResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# MedicalHistory schemas (legacy - for backward compatibility)
class MedicalHistoryBase(BaseModel):
    """Base medical history schema."""
    family_member_id: int
    condition_name: str = Field(..., min_length=1, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    status: ConditionStatus = ConditionStatus.ACTIVE
    diagnosed_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    diagnosing_doctor: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    is_hereditary: bool = False


class MedicalHistoryCreate(MedicalHistoryBase):
    """Create medical history request."""
    pass


class MedicalHistoryUpdate(BaseModel):
    """Update medical history request."""
    condition_name: Optional[str] = Field(None, min_length=1, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    status: Optional[ConditionStatus] = None
    diagnosed_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    diagnosing_doctor: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    is_hereditary: Optional[bool] = None
    is_active: Optional[bool] = None


class MedicalHistoryResponse(MedicalHistoryBase):
    """Medical history response."""
    id: int
    user_id: int
    is_active: bool
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Allergy schemas (test-compatible)
class AllergyBase(BaseModel):
    """Base allergy schema."""
    allergen: str = Field(..., min_length=1, max_length=200)
    allergy_type: str = "other"
    severity: str = "moderate"
    reaction: Optional[str] = None
    onset_date: Optional[date] = None
    diagnosed_by: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    is_active: bool = True


class AllergyCreate(AllergyBase):
    """Create allergy request."""
    family_member_id: int


class AllergyUpdate(BaseModel):
    """Update allergy request."""
    allergen: Optional[str] = Field(None, min_length=1, max_length=200)
    allergy_type: Optional[str] = None
    severity: Optional[str] = None
    reaction: Optional[str] = None
    onset_date: Optional[date] = None
    diagnosed_by: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class AllergyResponse(AllergyBase):
    """Allergy response."""
    id: int
    family_member_id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AllergyListResponse(BaseModel):
    """Paginated allergy list response."""
    items: List[AllergyResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Immunization schemas
class ImmunizationBase(BaseModel):
    """Base immunization schema."""
    vaccine_name: str = Field(..., min_length=1, max_length=200)
    date_administered: Optional[date] = None
    dose_number: Optional[int] = None
    lot_number: Optional[str] = Field(None, max_length=100)
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class ImmunizationCreate(ImmunizationBase):
    """Create immunization request."""
    family_member_id: int


class ImmunizationUpdate(BaseModel):
    """Update immunization request."""
    vaccine_name: Optional[str] = Field(None, min_length=1, max_length=200)
    date_administered: Optional[date] = None
    dose_number: Optional[int] = None
    lot_number: Optional[str] = Field(None, max_length=100)
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class ImmunizationResponse(ImmunizationBase):
    """Immunization response."""
    id: int
    family_member_id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ImmunizationListResponse(BaseModel):
    """Paginated immunization list response."""
    items: List[ImmunizationResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Procedure schemas
class ProcedureBase(BaseModel):
    """Base procedure schema."""
    name: str = Field(..., min_length=1, max_length=200)
    date_performed: Optional[date] = None
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class ProcedureCreate(ProcedureBase):
    """Create procedure request."""
    family_member_id: int


class ProcedureUpdate(BaseModel):
    """Update procedure request."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    date_performed: Optional[date] = None
    provider: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class ProcedureResponse(ProcedureBase):
    """Procedure response."""
    id: int
    family_member_id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProcedureListResponse(BaseModel):
    """Paginated procedure list response."""
    items: List[ProcedureResponse] = []
    total: int = 0
    page: int = 1
    per_page: int = 20


# Medical History Summary
class MedicalHistorySummaryResponse(BaseModel):
    """Medical history summary response."""
    conditions: List[ConditionResponse] = []
    allergies: List[AllergyResponse] = []
    immunizations: List[ImmunizationResponse] = []
    procedures: List[ProcedureResponse] = []


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None