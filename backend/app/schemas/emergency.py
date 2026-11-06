"""
HealthSphere 2.0 - Emergency Schemas
Pydantic models for emergency contacts, medical ID, and SOS events API requests and responses.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from enum import Enum


class EmergencyEventStatus(str, Enum):
    """Emergency event status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    FALSE_ALARM = "false_alarm"


class EmergencyContactBase(BaseModel):
    """Base emergency contact schema."""
    family_member_id: int
    name: str = Field(..., min_length=1, max_length=100)
    contact_relationship: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., min_length=1, max_length=50)
    email: Optional[EmailStr] = None
    is_primary: bool = False
    can_receive_alerts: bool = True
    can_make_decisions: bool = False
    address: Optional[str] = None
    notes: Optional[str] = None
    priority_order: int = Field(default=0, ge=0)


class EmergencyContactCreate(EmergencyContactBase):
    """Create emergency contact request."""
    pass


class EmergencyContactUpdate(BaseModel):
    """Update emergency contact request."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    contact_relationship: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, min_length=1, max_length=50)
    email: Optional[EmailStr] = None
    is_primary: Optional[bool] = None
    can_receive_alerts: Optional[bool] = None
    can_make_decisions: Optional[bool] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    priority_order: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class EmergencyContactResponse(EmergencyContactBase):
    """Emergency contact response."""
    id: int
    user_id: int
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmergencyMedicalIdBase(BaseModel):
    """Base emergency medical ID schema."""
    family_member_id: int
    blood_group: Optional[str] = Field(None, max_length=10)
    allergies: List[str] = []
    medications: List[str] = []
    conditions: List[str] = []
    emergency_notes: Optional[str] = None
    organ_donor: Optional[bool] = None
    advance_directive: Optional[bool] = None
    physician_name: Optional[str] = Field(None, max_length=100)
    physician_phone: Optional[str] = Field(None, max_length=50)
    preferred_hospital: Optional[str] = Field(None, max_length=200)
    insurance_provider: Optional[str] = Field(None, max_length=100)
    insurance_policy_number: Optional[str] = Field(None, max_length=50)
    is_active: bool = True


class EmergencyMedicalIdCreate(EmergencyMedicalIdBase):
    """Create emergency medical ID request."""
    pass


class EmergencyMedicalIdUpdate(BaseModel):
    """Update emergency medical ID request."""
    blood_group: Optional[str] = Field(None, max_length=10)
    blood_group_verified: Optional[bool] = None
    allergies: Optional[List[str]] = None
    medications: Optional[List[str]] = None
    conditions: Optional[List[str]] = None
    emergency_notes: Optional[str] = None
    organ_donor: Optional[bool] = None
    advance_directive: Optional[bool] = None
    physician_name: Optional[str] = Field(None, max_length=100)
    physician_phone: Optional[str] = Field(None, max_length=50)
    preferred_hospital: Optional[str] = Field(None, max_length=200)
    insurance_provider: Optional[str] = Field(None, max_length=100)
    insurance_policy_number: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class EmergencyMedicalIdResponse(EmergencyMedicalIdBase):
    """Emergency medical ID response."""
    id: int
    user_id: int
    blood_group_verified: bool
    blood_group_verified_at: Optional[datetime]
    blood_group_verified_by_user_id: Optional[int]
    last_reviewed_at: Optional[datetime]
    reviewed_by_user_id: Optional[int]
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmergencyEventBase(BaseModel):
    """Base emergency event schema."""
    family_member_id: int
    message: Optional[str] = None
    location: Optional[str] = Field(None, max_length=500)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_accuracy: Optional[float] = None


class EmergencyEventCreate(EmergencyEventBase):
    """Create emergency event (SOS) request."""
    pass


class EmergencyEventUpdate(BaseModel):
    """Update emergency event request."""
    status: Optional[EmergencyEventStatus] = None
    resolution_notes: Optional[str] = None


class EmergencyEventResponse(EmergencyEventBase):
    """Emergency event response."""
    id: int
    triggered_by_user_id: int
    status: EmergencyEventStatus
    resolved_at: Optional[datetime]
    resolved_by_user_id: Optional[int]
    resolution_notes: Optional[str]
    notified_contacts: List[int]
    notification_results: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class EmergencyAccessLogResponse(BaseModel):
    """Emergency access log response."""
    id: int
    medical_id_id: int
    accessed_by_user_id: Optional[int]
    accessed_by_name: Optional[str]
    access_method: str
    ip_address: Optional[str]
    user_agent: Optional[str]
    location: Optional[str]
    accessed_at: datetime

    class Config:
        from_attributes = True


class EmergencySOSResponse(BaseModel):
    """Emergency SOS response with details."""
    event: EmergencyEventResponse
    contacts_notified: List[EmergencyContactResponse]
    medical_id: Optional[EmergencyMedicalIdResponse] = None


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None