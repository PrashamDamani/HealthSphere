"""
HealthSphere 2.0 - Symptom Models
Symptom assessments and triage support.
"""
from datetime import datetime, timezone
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Integer, DateTime, Boolean, ForeignKey, Enum, Index, CheckConstraint, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base, SQLiteCompatibleJSONB, SQLiteCompatibleArray
from app.models import TimestampMixin, SoftDeleteMixin, SymptomSeverity

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.family import FamilyMember


class SymptomAssessment(Base, TimestampMixin, SoftDeleteMixin):
    """Symptom assessment records with triage guidance."""
    __tablename__ = "symptom_assessments"
    __table_args__ = (
        Index("ix_symptom_assessments_family_member_id", "family_member_id"),
        Index("ix_symptom_assessments_user_id", "user_id"),
        Index("ix_symptom_assessments_severity", "severity"),
        Index("ix_symptom_assessments_assessed_at", "assessed_at"),
        Index("ix_symptom_assessments_is_deleted", "is_deleted"),
        Index("ix_symptom_assessments_emergency", "emergency_flag"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_member_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("family_members.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    symptoms: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), nullable=False)
    symptom_details: Mapped[Optional[dict]] = mapped_column(SQLiteCompatibleJSONB, nullable=True)  # {symptom: {duration, intensity, notes}}
    intensity: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    duration: Mapped[str] = mapped_column(String(20), nullable=False)  # <1, 1-3, 4-7, >7 days
    severity: Mapped[SymptomSeverity] = mapped_column(
        Enum(SymptomSeverity, native_enum=False),
        nullable=False,
    )
    emergency_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    possible_conditions: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), default=list, nullable=False)
    advice: Mapped[str] = mapped_column(Text, nullable=False)
    warning_signs: Mapped[List[str]] = mapped_column(SQLiteCompatibleArray(item_type=String), default=list, nullable=False)
    recommended_action: Mapped[str] = mapped_column(String(50), nullable=False)  # emergency, urgent_care, doctor_visit, self_care, monitor
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    follow_up_recommended: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    follow_up_timeframe: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    engine_version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)

    # Relationships
    family_member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="symptom_assessments")
    user: Mapped["User"] = relationship("User", back_populates="symptom_assessments")

    # Medical disclaimer - stored with every assessment
    disclaimer: Mapped[str] = mapped_column(
        Text,
        default="This assessment is for informational purposes only and is not a medical diagnosis. Always consult a qualified healthcare professional for medical concerns. In an emergency, call your local emergency number immediately.",
        nullable=False,
    )