"""
HealthSphere 2.0 - Document Models
Health vault documents, lab reports, and lab parameters.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Date, Boolean, ForeignKey, Enum, Index, CheckConstraint, UniqueConstraint, func, BigInteger, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.models import TimestampMixin, SoftDeleteMixin, DocumentCategory

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class Document(Base, TimestampMixin, SoftDeleteMixin):
    """Health vault documents with OCR support."""
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_family_member_id", "family_member_id"),
        Index("ix_documents_uploaded_by_user_id", "uploaded_by_user_id"),
        Index("ix_documents_category", "category"),
        Index("ix_documents_upload_date", "upload_date"),
        Index("ix_documents_is_deleted", "is_deleted"),
        CheckConstraint("length(filename) > 0", name="ck_documents_filename_not_empty"),
        CheckConstraint("size_bytes > 0", name="ck_documents_size_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploaded_by_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[DocumentCategory] = mapped_column(
        Enum(DocumentCategory, native_enum=False),
        default=DocumentCategory.GENERAL,
        nullable=False,
    )
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)  # encrypted file path
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    ocr_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_language: Mapped[str] = mapped_column(String(10), default="eng", nullable=False)
    ocr_confidence: Mapped[Optional[float]] = mapped_column(nullable=True)
    ocr_processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ocr_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )  # pending, processing, completed, failed
    upload_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    document_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    provider_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_confidential: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)
    checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    tags: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    extracted_data: Mapped[Optional[dict]] = mapped_column(JSON, default=dict, nullable=True)
    is_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confirmed_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="documents")
    uploaded_by_user: Mapped["User"] = relationship("User", back_populates="documents", foreign_keys=[uploaded_by_user_id])
    confirmed_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[confirmed_by_user_id])
    lab_report: Mapped[Optional["LabReport"]] = relationship(
        "LabReport",
        back_populates="document",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # Properties to match DocumentResponse schema field names
    @property
    def user_id(self) -> int:
        """Alias for uploaded_by_user_id to match schema."""
        return self.uploaded_by_user_id

    @property
    def file_name(self) -> str:
        """Alias for original_filename to match schema."""
        return self.original_filename

    @property
    def file_size(self) -> int:
        """Alias for size_bytes to match schema."""
        return self.size_bytes

    @property
    def title(self) -> str:
        """Display title exposed by the API."""
        return self.filename

    @title.setter
    def title(self, value: str) -> None:
        self.filename = value

    @property
    def status(self) -> str:
        """Alias for ocr_status to match schema."""
        # Map model status to schema enum values
        status_map = {
            "pending": "uploaded",
            "processing": "processing",
            "completed": "processed",
            "failed": "failed",
        }
        return status_map.get(self.ocr_status, "uploaded")

    @status.setter
    def status(self, value: str) -> None:
        status_map = {
            "uploaded": "pending",
            "processing": "processing",
            "processed": "completed",
            "failed": "failed",
        }
        if value not in status_map:
            raise ValueError("Unsupported document status")
        self.ocr_status = status_map[value]

    @property
    def processing_error(self) -> Optional[str]:
        """Expose the OCR failure detail stored with the extraction result."""
        data = self.extracted_data or {}
        error = data.get("error") if isinstance(data, dict) else None
        return str(error) if error else None

    @processing_error.setter
    def processing_error(self, value: Optional[str]) -> None:
        data = dict(self.extracted_data or {})
        if value:
            data["error"] = value
        else:
            data.pop("error", None)
        self.extracted_data = data or None


class LabReport(Base, TimestampMixin, SoftDeleteMixin):
    """Structured laboratory reports linked to documents."""
    __tablename__ = "lab_reports"
    __table_args__ = (
        Index("ix_lab_reports_family_member_id", "family_member_id"),
        Index("ix_lab_reports_document_id", "document_id", unique=True),
        Index("ix_lab_reports_test_date", "test_date"),
        Index("ix_lab_reports_is_deleted", "is_deleted"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    lab_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    test_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    report_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        default="final",
        nullable=False,
    )  # preliminary, final, amended, cancelled
    ordering_doctor: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    clinical_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="lab_reports")
    document: Mapped["Document"] = relationship("Document", back_populates="lab_report")
    parameters: Mapped[List["LabParameter"]] = relationship(
        "LabParameter",
        back_populates="lab_report",
        cascade="all, delete-orphan",
    )


class LabParameter(Base, TimestampMixin):
    """Individual laboratory test parameters with reference ranges."""
    __tablename__ = "lab_parameters"
    __table_args__ = (
        Index("ix_lab_parameters_lab_report_id", "lab_report_id"),
        Index("ix_lab_parameters_parameter_name", "parameter_name"),
        Index("ix_lab_parameters_flag", "flag"),
        UniqueConstraint("lab_report_id", "parameter_name", "unit", name="uq_lab_parameter_unique"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lab_report_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("lab_reports.id", ondelete="CASCADE"),
        nullable=False,
    )
    parameter_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    value: Mapped[float] = mapped_column(nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    reference_range_low: Mapped[Optional[float]] = mapped_column(nullable=True)
    reference_range_high: Mapped[Optional[float]] = mapped_column(nullable=True)
    reference_range_text: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    flag: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )  # low, high, critical_low, critical_high, normal, abnormal
    interpretation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    method: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    loinc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    lab_report: Mapped["LabReport"] = relationship("LabReport", back_populates="parameters")

    @property
    def is_abnormal(self) -> bool:
        """Check if value is outside reference range."""
        if self.reference_range_low is not None and self.value < self.reference_range_low:
            return True
        if self.reference_range_high is not None and self.value > self.reference_range_high:
            return True
        return False

    @property
    def is_critical(self) -> bool:
        """Check if value is critically abnormal."""
        return self.flag in ("critical_low", "critical_high")