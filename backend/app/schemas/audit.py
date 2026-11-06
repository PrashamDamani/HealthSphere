"""
HealthSphere 2.0 - Audit Schemas
Pydantic models for audit logging, consent, and data rights API requests and responses.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class ConsentType(str, Enum):
    """Consent types for data processing."""
    DATA_PROCESSING = "data_processing"
    FAMILY_SHARING = "family_sharing"
    MARKETING = "marketing"
    RESEARCH = "research"
    EMERGENCY_CONTACT = "emergency_contact"


class ConsentBase(BaseModel):
    """Base consent schema."""
    consent_type: ConsentType
    version: str = Field(default="1.0", max_length=20)
    granted: bool = False
    consent_text: Optional[str] = None
    method: str = Field(default="explicit", max_length=50)
    jurisdiction: str = Field(default="IN", max_length=10)


class ConsentCreate(ConsentBase):
    """Create consent request."""
    pass


class ConsentUpdate(BaseModel):
    """Update consent request."""
    granted: Optional[bool] = None
    consent_text: Optional[str] = None


class ConsentResponse(ConsentBase):
    """Consent response."""
    id: int
    user_id: int
    granted_at: Optional[datetime]
    revoked_at: Optional[datetime]
    revoked_by_user_id: Optional[int]
    ip_address: Optional[str]
    user_agent: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConsentBulkUpdateRequest(BaseModel):
    """Bulk consent update request."""
    consents: List[Dict[str, Any]] = Field(..., min_length=1)


class AuditLogResponse(BaseModel):
    """Audit log response."""
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: Optional[str]
    resource_owner_id: Optional[int]
    ip_address: Optional[str]
    user_agent: Optional[str]
    success: bool
    error_message: Optional[str]
    details: Optional[Dict[str, Any]]
    request_id: Optional[str]
    session_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Paginated audit log list response."""
    logs: List[AuditLogResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DataExportRequestBase(BaseModel):
    """Base data export request schema."""
    format: str = Field(default="json", max_length=20)
    requested_data_types: List[str] = []


class DataExportRequestCreate(DataExportRequestBase):
    """Create data export request."""
    pass


class DataExportRequestResponse(DataExportRequestBase):
    """Data export request response."""
    id: int
    user_id: int
    status: str
    file_path: Optional[str]
    file_size_bytes: Optional[int]
    expires_at: Optional[datetime]
    downloaded_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class DataDeletionRequestBase(BaseModel):
    """Base data deletion request schema."""
    scope: str = Field(default="all", max_length=30)
    specific_data_types: List[str] = []
    reason: Optional[str] = None


class DataDeletionRequestCreate(DataDeletionRequestBase):
    """Create data deletion request."""
    pass


class DataDeletionRequestResponse(DataDeletionRequestBase):
    """Data deletion request response."""
    id: int
    user_id: int
    status: str
    verified_by_user_id: Optional[int]
    verified_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogFilter(BaseModel):
    """Audit log filter request."""
    user_id: Optional[int] = None
    action: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    success: Optional[bool] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    ip_address: Optional[str] = None


class AuditStatsResponse(BaseModel):
    """Audit statistics response."""
    total_logs: int
    success_rate: float
    by_action: Dict[str, int]
    by_resource_type: Dict[str, int]
    by_user: Dict[str, int]
    by_date: Dict[str, int]
    failed_actions: Dict[str, int]


class ComplianceReportRequest(BaseModel):
    """Compliance report generation request."""
    start_date: datetime
    end_date: datetime
    user_ids: Optional[List[int]] = None
    actions: Optional[List[str]] = None
    resource_types: Optional[List[str]] = None
    include_failed_only: bool = False


class ComplianceReportResponse(BaseModel):
    """Compliance report response."""
    report_id: str
    generated_at: datetime
    summary: Dict[str, Any]
    data: Dict[str, Any]


class DataExportRequest(BaseModel):
    """Data export request for DPDP compliance."""
    user_id: Optional[int] = None
    format: str = Field(default="json", max_length=20)


class DataExportResponse(BaseModel):
    """Data export response."""
    export_id: str
    status: str
    message: str
    estimated_completion: datetime
    download_url: Optional[str] = None


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None