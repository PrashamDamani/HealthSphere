"""
HealthSphere 2.0 - Notification Schemas
Pydantic models for notification and preferences API requests and responses.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

from app.models import NotificationType, DeliveryStatus


class DeliveryChannel(str, Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    PUSH = "push"
    IN_APP = "in_app"
    SMS = "sms"


class NotificationBase(BaseModel):
    """Base notification schema."""
    type: NotificationType
    title: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1)
    reference_id: Optional[int] = None
    reference_type: Optional[str] = Field(None, max_length=50)
    delivery_channel: Optional[DeliveryChannel] = None


class NotificationCreate(NotificationBase):
    """Create a notification for the authenticated user."""
    pass


class NotificationResponse(NotificationBase):
    """Notification response."""
    id: int
    user_id: int
    delivery_status: DeliveryStatus
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    failed_at: Optional[datetime]
    failure_reason: Optional[str]
    retry_count: int
    max_retries: int
    extra_data: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """Paginated notification list response."""
    notifications: List[NotificationResponse]
    total: int
    unread_count: int
    page: int
    page_size: int
    total_pages: int


class NotificationPreferenceBase(BaseModel):
    """Base notification preference schema."""
    email_enabled: bool = True
    push_enabled: bool = True
    in_app_enabled: bool = True
    sms_enabled: bool = False
    medication_reminders: bool = True
    missed_medication_alerts: bool = True
    appointment_reminders: bool = True
    follow_up_reminders: bool = True
    document_processing_updates: bool = True
    family_care_alerts: bool = True
    account_security_alerts: bool = True
    emergency_sos_alerts: bool = True
    health_updates: bool = True
    wellness_reminders: bool = False
    vaccination_reminders: bool = True
    screening_reminders: bool = True
    quiet_hours_start: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    quiet_hours_end: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    timezone: str = Field(default="UTC", max_length=50)
    digest_enabled: bool = False
    digest_frequency: str = Field(default="daily", max_length=20)
    digest_time: str = Field(default="08:00", pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")


class NotificationUpdate(BaseModel):
    """Update notification delivery/read state."""
    delivery_status: Optional[DeliveryStatus] = None
    failure_reason: Optional[str] = None


class NotificationPreferenceCreate(NotificationPreferenceBase):
    """Create notification preferences for the authenticated user."""
    pass


class NotificationPreferenceUpdate(BaseModel):
    """Update notification preference request."""
    email_enabled: Optional[bool] = None
    push_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    medication_reminders: Optional[bool] = None
    missed_medication_alerts: Optional[bool] = None
    appointment_reminders: Optional[bool] = None
    follow_up_reminders: Optional[bool] = None
    document_processing_updates: Optional[bool] = None
    family_care_alerts: Optional[bool] = None
    account_security_alerts: Optional[bool] = None
    emergency_sos_alerts: Optional[bool] = None
    health_updates: Optional[bool] = None
    wellness_reminders: Optional[bool] = None
    vaccination_reminders: Optional[bool] = None
    screening_reminders: Optional[bool] = None
    quiet_hours_start: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    quiet_hours_end: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    timezone: Optional[str] = Field(None, max_length=50)
    digest_enabled: Optional[bool] = None
    digest_frequency: Optional[str] = Field(None, max_length=20)
    digest_time: Optional[str] = Field(None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")


class NotificationStatsResponse(BaseModel):
    """Notification statistics response."""
    total_notifications: int
    unread_count: int
    by_type: Dict[str, int]
    by_channel: Dict[str, int]
    recent_count: int


class MarkAllReadRequest(BaseModel):
    """Mark all notifications as read request."""
    family_member_id: Optional[int] = None


class NotificationPreferenceResponse(NotificationPreferenceBase):
    """Notification preference response."""
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NotificationTemplateBase(BaseModel):
    """Base notification template schema."""
    type: NotificationType
    name: str = Field(..., min_length=1, max_length=100)
    subject_template: str
    body_template: str
    push_title_template: str = Field(..., min_length=1, max_length=200)
    push_body_template: str
    variables: List[str] = []
    is_active: bool = True
    version: int = Field(default=1, ge=1)


class NotificationTemplateCreate(NotificationTemplateBase):
    """Create notification template request."""
    pass


class NotificationTemplateUpdate(BaseModel):
    """Update notification template request."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    subject_template: Optional[str] = None
    body_template: Optional[str] = None
    push_title_template: Optional[str] = Field(None, min_length=1, max_length=200)
    push_body_template: Optional[str] = None
    variables: Optional[List[str]] = None
    is_active: Optional[bool] = None
    version: Optional[int] = Field(None, ge=1)


class NotificationTemplateResponse(NotificationTemplateBase):
    """Notification template response."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MarkNotificationReadRequest(BaseModel):
    """Mark notification as read request."""
    notification_ids: List[int] = Field(..., min_length=1)


class MarkAllNotificationsReadResponse(BaseModel):
    """Mark all notifications as read response."""
    marked_count: int


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None