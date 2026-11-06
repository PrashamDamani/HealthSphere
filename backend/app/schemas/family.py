"""
HealthSphere 2.0 - Family Schemas
Pydantic models for family management API requests and responses.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from enum import Enum


class PermissionType(str, Enum):
    """Permission types for family access."""
    VIEW = "view"
    MEDICATION = "medication"
    HEALTH_RECORDS = "health_records"
    CARETAKER = "caretaker"


class FamilyMemberBase(BaseModel):
    """Base family member schema."""
    name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, max_length=20)
    blood_group: Optional[str] = Field(None, max_length=10)
    height_cm: Optional[float] = Field(None, ge=0, le=300)
    weight_kg: Optional[float] = Field(None, ge=0, le=500)
    family_relationship: str = Field(..., min_length=1, max_length=50)
    medical_notes: Optional[str] = None
    avatar_color: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None


class FamilyMemberCreate(FamilyMemberBase):
    """Create family member request."""
    pass


class FamilyMemberUpdate(BaseModel):
    """Update family member request."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, max_length=20)
    blood_group: Optional[str] = Field(None, max_length=10)
    height_cm: Optional[float] = Field(None, ge=0, le=300)
    weight_kg: Optional[float] = Field(None, ge=0, le=500)
    family_relationship: Optional[str] = Field(None, min_length=1, max_length=50)
    medical_notes: Optional[str] = None
    avatar_color: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None


class FamilyMemberResponse(FamilyMemberBase):
    """Family member response."""
    id: int
    user_id: int
    is_active: bool
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FamilyPermissionBase(BaseModel):
    """Base family permission schema."""
    permission_type: PermissionType
    can_view: bool = True
    can_edit: bool = False
    can_delete: bool = False
    granted_by_user_id: int


class FamilyPermissionCreate(FamilyPermissionBase):
    """Create family permission request."""
    family_member_id: int
    target_user_id: int


class FamilyPermissionUpdate(BaseModel):
    """Update family permission request."""
    can_view: Optional[bool] = None
    can_edit: Optional[bool] = None
    can_delete: Optional[bool] = None
    is_active: Optional[bool] = None


class FamilyPermissionResponse(FamilyPermissionBase):
    """Family permission response."""
    id: int
    family_member_id: int
    granted_to_user_id: int
    is_active: bool
    granted_at: datetime
    revoked_at: Optional[datetime]

    class Config:
        from_attributes = True


class FamilyMemberWithPermissionsResponse(FamilyMemberResponse):
    """Family member with permissions response."""
    permissions: List[FamilyPermissionResponse] = []


class InviteFamilyMemberRequest(BaseModel):
    """Invite family member request."""
    email: EmailStr
    member_id: int
    permission_type: PermissionType
    message: Optional[str] = None


class FamilyInvitationCreate(BaseModel):
    """Create family invitation request (test format)."""
    email: EmailStr
    role: str
    permissions: List[str]


class FamilyInvitationResponse(BaseModel):
    """Family invitation response (test format)."""
    id: int
    email: str
    role: str
    permissions: List[str]
    token: str
    status: str
    invited_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True


class FamilyInvitationListResponse(BaseModel):
    """Family invitation list response."""
    items: List[FamilyInvitationResponse] = []


class FamilyMemberInvitationResponse(BaseModel):
    """Family member invitation response."""
    id: int
    email: str
    member_id: int
    permission_type: PermissionType
    status: str
    invited_by_user_id: int
    invited_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None