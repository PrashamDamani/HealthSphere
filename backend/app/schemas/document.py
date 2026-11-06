"""
HealthSphere 2.0 - Document Schemas
Pydantic models for document and lab report API requests and responses.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class DocumentCategory(str, Enum):
    """Document categories."""
    PRESCRIPTION = "prescription"
    LAB_REPORT = "lab_report"
    XRAY = "xray"
    SCAN = "scan"
    DISCHARGE_SUMMARY = "discharge_summary"
    VACCINATION = "vaccination"
    MEDICAL_CERTIFICATE = "medical_certificate"
    ALLERGY_RECORD = "allergy_record"
    MEDICAL_HISTORY = "medical_history"
    INSURANCE = "insurance"
    GENERAL = "general"


class DocumentStatus(str, Enum):
    """Document processing status."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class DocumentBase(BaseModel):
    """Base document schema."""
    family_member_id: int
    category: DocumentCategory = DocumentCategory.GENERAL
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    document_date: Optional[datetime] = None
    provider_name: Optional[str] = Field(None, max_length=200)
    provider_type: Optional[str] = Field(None, max_length=100)
    tags: List[str] = []
    is_confidential: bool = False


class DocumentCreate(DocumentBase):
    """Create document request."""
    file_name: str = Field(..., min_length=1, max_length=255)
    file_size: int = Field(..., gt=0)
    mime_type: str = Field(..., min_length=1, max_length=100)
    storage_path: str = Field(..., min_length=1, max_length=500)
    checksum: Optional[str] = Field(None, max_length=64)


class DocumentUpdate(BaseModel):
    """Update document request."""
    category: Optional[DocumentCategory] = None
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    document_date: Optional[datetime] = None
    provider_name: Optional[str] = Field(None, max_length=200)
    provider_type: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    is_confidential: Optional[bool] = None
    status: Optional[DocumentStatus] = None
    ocr_text: Optional[str] = None
    ocr_confidence: Optional[float] = Field(None, ge=0, le=1)
    extracted_data: Optional[dict] = None


class DocumentResponse(DocumentBase):
    """Document response."""
    id: int
    user_id: int
    file_name: str
    file_size: int
    mime_type: str
    storage_path: str
    checksum: Optional[str]
    status: DocumentStatus
    ocr_text: Optional[str]
    ocr_confidence: Optional[float]
    extracted_data: Optional[dict]
    processing_error: Optional[str]
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LabParameterBase(BaseModel):
    """Laboratory result fields mapped to the lab_parameters table."""
    parameter_name: str = Field(..., min_length=1, max_length=200)
    display_name: Optional[str] = Field(None, max_length=200)
    value: float
    unit: str = Field(..., min_length=1, max_length=50)
    reference_range_low: Optional[float] = None
    reference_range_high: Optional[float] = None
    reference_range_text: Optional[str] = Field(None, max_length=100)
    flag: Optional[str] = Field(None, max_length=20)
    interpretation: Optional[str] = None
    method: Optional[str] = Field(None, max_length=100)
    loinc_code: Optional[str] = Field(None, max_length=20)
    display_order: int = 0


class LabParameterCreate(LabParameterBase):
    """Create a lab parameter request."""
    lab_report_id: int


class LabParameterResponse(LabParameterBase):
    """Persisted lab parameter."""
    id: int
    lab_report_id: int
    is_abnormal: bool = False
    is_critical: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class LabReportCreate(BaseModel):
    """Attach an already-uploaded document to a structured lab report."""
    family_member_id: int
    document_id: int
    lab_name: Optional[str] = Field(None, max_length=200)
    test_date: datetime
    report_date: Optional[datetime] = None
    status: str = Field(default="final", max_length=30)
    ordering_doctor: Optional[str] = Field(None, max_length=100)
    clinical_info: Optional[str] = None
    notes: Optional[str] = None


class LabReportUpdate(BaseModel):
    """Fields that may be edited if an update route is added later."""
    lab_name: Optional[str] = Field(None, max_length=200)
    test_date: Optional[datetime] = None
    report_date: Optional[datetime] = None
    status: Optional[str] = Field(None, max_length=30)
    ordering_doctor: Optional[str] = Field(None, max_length=100)
    clinical_info: Optional[str] = None
    notes: Optional[str] = None


class LabReportResponse(BaseModel):
    """Structured lab report response mapped to the lab_reports table."""
    id: int
    family_member_id: int
    document_id: int
    lab_name: Optional[str]
    test_date: datetime
    report_date: Optional[datetime]
    status: str
    ordering_doctor: Optional[str]
    clinical_info: Optional[str]
    notes: Optional[str]
    is_deleted: bool
    deleted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    parameters: List[LabParameterResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    id: int
    status: DocumentStatus
    message: str


class OCRProcessRequest(BaseModel):
    """OCR process request."""
    document_id: int


class OCRProcessResponse(BaseModel):
    """OCR process response."""
    document_id: int
    status: str
    extracted_text: Optional[str]
    confidence: Optional[float]
    extracted_data: Optional[dict]


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None


class DocumentCategoriesResponse(BaseModel):
    """Document categories response."""
    categories: List[str]