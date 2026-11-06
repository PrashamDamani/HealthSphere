"""
HealthSphere 2.0 - Database Models
SQLAlchemy 2.0 models for all entities.
"""
import enum
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import (
    String, Text, Integer, BigInteger, DateTime, Date, Time, Boolean,
    ForeignKey, Enum, Index, UniqueConstraint, CheckConstraint, JSON,
    func, text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, declarative_mixin
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember, FamilyPermission
    from app.models.medical import MedicalHistory, Allergy
    from app.models.medication import Medication, MedicationSchedule, MedicationAdherence
    from app.models.document import Document, LabReport, LabParameter
    from app.models.symptom import SymptomAssessment
    from app.models.wellness import WellnessLog, Vaccination
    from app.models.appointment import Doctor, Appointment
    from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent
    from app.models.notification import Notification, NotificationPreference
    from app.models.audit import AuditLog, ConsentRecord


class UserRole(str, enum.Enum):
    """User roles in the system."""
    PATIENT = "patient"
    CARETAKER = "caretaker"
    FAMILY = "family"
    ADMIN = "admin"


class PermissionType(str, enum.Enum):
    """Permission types for family access."""
    VIEW = "view"
    MEDICATION = "medication"
    HEALTH_RECORDS = "health_records"
    CARETAKER = "caretaker"


class MedicationStatus(str, enum.Enum):
    """Medication status."""
    ACTIVE = "active"
    DISCONTINUED = "discontinued"
    COMPLETED = "completed"
    ON_HOLD = "on_hold"


class MedicationRoute(str, enum.Enum):
    """Medication administration routes."""
    ORAL = "oral"
    TOPICAL = "topical"
    INJECTION = "injection"
    INHALATION = "inhalation"
    SUBLINGUAL = "sublingual"
    RECTAL = "rectal"
    TRANSDERMAL = "transdermal"
    OTHER = "other"


class AdherenceStatus(str, enum.Enum):
    """Medication adherence status."""
    TAKEN = "taken"
    MISSED = "missed"
    SKIPPED = "skipped"


class DocumentCategory(str, enum.Enum):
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


class AppointmentStatus(str, enum.Enum):
    """Appointment status."""
    REQUESTED = "requested"
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class SymptomSeverity(str, enum.Enum):
    """Symptom assessment severity."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    EMERGENCY = "emergency"


class EmergencyEventStatus(str, enum.Enum):
    """Emergency event status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    FALSE_ALARM = "false_alarm"


class NotificationType(str, enum.Enum):
    """Notification types."""
    MEDICATION_REMINDER = "medication_reminder"
    MISSED_MEDICATION = "missed_medication"
    APPOINTMENT_REMINDER = "appointment_reminder"
    FOLLOW_UP_REMINDER = "follow_up_reminder"
    DOCUMENT_PROCESSING = "document_processing"
    FAMILY_CARE_ALERT = "family_care_alert"
    ACCOUNT_SECURITY = "account_security"
    EMERGENCY_SOS = "emergency_sos"
    HEALTH_UPDATE = "health_update"
    WELLNESS_REMINDER = "wellness_reminder"
    VACCINATION_REMINDER = "vaccination_reminder"
    SCREENING_REMINDER = "screening_reminder"


class DeliveryStatus(str, enum.Enum):
    """Notification delivery status."""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"


class ConsentType(str, enum.Enum):
    """Consent types for data processing."""
    DATA_PROCESSING = "data_processing"
    FAMILY_SHARING = "family_sharing"
    MARKETING = "marketing"
    RESEARCH = "research"
    EMERGENCY_CONTACT = "emergency_contact"


# Timestamp mixin for consistent created_at/updated_at
class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
        server_onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )


# Re-export all models for easy imports
from app.models.user import User, UserSession, UserProfile, LoginHistory
from app.models.family import FamilyMember, FamilyPermission
from app.models.medical import MedicalHistory, Allergy
from app.models.medication import Medication, MedicationSchedule, MedicationAdherence
from app.models.document import Document, LabReport, LabParameter
from app.models.symptom import SymptomAssessment
from app.models.wellness import WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog
from app.models.appointment import Doctor, Appointment, AppointmentPrescription
from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent, EmergencyAccessLog
from app.models.notification import Notification, NotificationPreference, NotificationTemplate
from app.models.audit import AuditLog, ConsentRecord, DataExportRequest, DataDeletionRequest

__all__ = [
    # Enums
    "UserRole",
    "PermissionType",
    "MedicationStatus",
    "MedicationRoute",
    "AdherenceStatus",
    "DocumentCategory",
    "AppointmentStatus",
    "SymptomSeverity",
    "EmergencyEventStatus",
    "NotificationType",
    "DeliveryStatus",
    "ConsentType",
    # Mixins
    "TimestampMixin",
    "SoftDeleteMixin",
    # Models
    "User",
    "UserSession",
    "UserProfile",
    "LoginHistory",
    "FamilyMember",
    "FamilyPermission",
    "MedicalHistory",
    "Allergy",
    "Medication",
    "MedicationSchedule",
    "MedicationAdherence",
    "Document",
    "LabReport",
    "LabParameter",
    "SymptomAssessment",
    "WellnessLog",
    "Vaccination",
    "PreventiveScreening",
    "VitalSignsLog",
    "Doctor",
    "Appointment",
    "AppointmentPrescription",
    "EmergencyContact",
    "EmergencyMedicalId",
    "EmergencyEvent",
    "EmergencyAccessLog",
    "Notification",
    "NotificationPreference",
    "NotificationTemplate",
    "AuditLog",
    "ConsentRecord",
    "DataExportRequest",
    "DataDeletionRequest",
]