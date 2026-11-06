"""
HealthSphere 2.0 - Symptom Schemas
Pydantic models for symptom assessment API requests and responses.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class SymptomSeverity(str, Enum):
    """Symptom assessment severity."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    EMERGENCY = "emergency"


class SymptomAssessmentCreate(BaseModel):
    """Create symptom assessment request."""
    family_member_id: int
    symptoms: List[str] = Field(..., min_length=1)
    symptom_details: Optional[Dict[str, Dict[str, Any]]] = None
    intensity: int = Field(..., ge=1, le=10)
    duration: str = Field(..., min_length=1, max_length=20)
    notes: Optional[str] = None


class SymptomAssessmentResponse(BaseModel):
    """Symptom assessment response."""
    id: int
    family_member_id: int
    user_id: int
    symptoms: List[str]
    symptom_details: Optional[Dict[str, Dict[str, Any]]]
    intensity: int
    duration: str
    severity: SymptomSeverity
    emergency_flag: bool
    possible_conditions: List[str]
    advice: str
    warning_signs: List[str]
    recommended_action: str
    assessed_at: datetime
    follow_up_recommended: bool
    follow_up_timeframe: Optional[str]
    notes: Optional[str]
    engine_version: str
    disclaimer: str
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SymptomAssessmentListResponse(BaseModel):
    """Paginated symptom assessment list response."""
    assessments: List[SymptomAssessmentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class TriageRequest(BaseModel):
    """Triage assessment request (simplified for quick check)."""
    symptoms: List[str] = Field(..., min_length=1)
    age: Optional[int] = Field(None, ge=0, le=150)
    gender: Optional[str] = Field(None, max_length=20)
    medical_conditions: List[str] = []


class TriageResponse(BaseModel):
    """Triage assessment response."""
    severity: SymptomSeverity
    emergency_flag: bool
    possible_conditions: List[str]
    advice: str
    warning_signs: List[str]
    recommended_action: str
    disclaimer: str


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None