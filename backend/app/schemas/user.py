"""
HealthSphere 2.0 - User Schemas
Pydantic models for user management API requests and responses.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from enum import Enum

from app.schemas.auth import UserResponse


class UserRole(str, Enum):
    """User roles in the system."""
    PATIENT = "patient"
    CARETAKER = "caretaker"
    FAMILY = "family"
    ADMIN = "admin"


class UserProfileResponse(BaseModel):
    """User profile response with extended information."""
    id: int
    email: str
    name: str
    phone: Optional[str]
    role: str
    is_verified: bool
    is_active: bool
    last_login_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    preferred_language: str = "en"
    timezone: str = "UTC"

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    """User profile update request."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, max_length=20)
    blood_group: Optional[str] = Field(None, max_length=10)
    height_cm: Optional[float] = Field(None, ge=0, le=300)
    weight_kg: Optional[float] = Field(None, ge=0, le=500)
    preferred_language: Optional[str] = Field(None, max_length=10)
    timezone: Optional[str] = Field(None, max_length=50)


class ChangePasswordRequest(BaseModel):
    """Change password request."""
    current_password: str
    new_password: str = Field(..., min_length=11, max_length=128)
    confirm_password: Optional[str] = None

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password meets complexity requirements."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v

    @model_validator(mode='after')
    def validate_confirm_password(self) -> 'ChangePasswordRequest':
        """Validate confirm_password matches new_password if provided."""
        if self.confirm_password is not None and self.confirm_password != self.new_password:
            raise ValueError("Password confirmation does not match")
        return self


class UserSessionResponse(BaseModel):
    """User session response."""
    id: int
    user_id: int
    current: bool = False
    user_agent: Optional[str]
    ip_address: Optional[str]
    created_at: datetime
    last_used_at: Optional[datetime]
    expires_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class UserSessionListResponse(BaseModel):
    """Paginated user session list response."""
    items: List[UserSessionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class LoginHistoryResponse(BaseModel):
    """Login history response."""
    id: int
    user_id: int
    ip_address: Optional[str]
    user_agent: Optional[str]
    success: bool
    failure_reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """Paginated user list response."""
    users: list[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None


class UserSettingsResponse(BaseModel):
    """User settings response."""
    timezone: str = "UTC"
    language: str = "en"
    date_format: str = "YYYY-MM-DD"
    time_format: str = "24h"
    notifications_enabled: bool = True
    email_notifications: bool = True
    push_notifications: bool = True
    sms_notifications: bool = False

    class Config:
        from_attributes = True


class UserSettingsUpdate(BaseModel):
    """User settings update request."""
    timezone: Optional[str] = Field(None, max_length=50)
    language: Optional[str] = Field(None, max_length=10)
    date_format: Optional[str] = Field(None, max_length=20)
    time_format: Optional[str] = Field(None, max_length=10)
    notifications_enabled: Optional[bool] = None
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    sms_notifications: Optional[bool] = None


class DeleteAccountRequest(BaseModel):
    """Delete account request."""
    password: str
    confirm: bool = Field(..., description="Must be true to confirm deletion")