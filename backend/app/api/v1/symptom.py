"""
HealthSphere 2.0 - Symptom API Router
Endpoints for symptom assessment and triage.
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.symptom import SymptomAssessment
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.symptom import (
    SymptomAssessmentCreate,
    SymptomAssessmentResponse,
    SymptomAssessmentListResponse,
    TriageRequest,
    TriageResponse,
    MessageResponse,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.authorization import (
    AuthorizationService,
    get_auth_service,
    PermissionGroups,
)
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["Symptom Assessment"], redirect_slashes=True)


# Triage endpoint - no auth required (public triage)
@router.post(
    "/triage",
    response_model=TriageResponse,
    responses={422: {"description": "Validation error"}},
)
async def perform_triage(
    data: TriageRequest,
) -> TriageResponse:
    """
    Perform quick triage assessment without saving.
    No authentication required for basic triage.
    """
    severity, emergency_flag, possible_conditions, advice, warning_signs, recommended_action = _perform_triage(
        data.symptoms, 5, "1-3"  # Default intensity/duration for quick triage
    )

    disclaimer = (
        "This assessment is for informational purposes only and is not a medical diagnosis. "
        "Always consult a qualified healthcare professional for medical concerns. "
        "In an emergency, call your local emergency number immediately."
    )

    return TriageResponse(
        severity=severity,
        emergency_flag=emergency_flag,
        possible_conditions=possible_conditions,
        advice=advice,
        warning_signs=warning_signs,
        recommended_action=recommended_action,
        disclaimer=disclaimer,
    )


# Symptom Assessment Endpoints (authenticated)
@router.post(
    "/assessments",
    response_model=SymptomAssessmentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_symptom_assessment(
    request: Request,
    data: SymptomAssessmentCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> SymptomAssessmentResponse:
    """Create a new symptom assessment with triage."""
    ip, user_agent = await get_client_info(request)

    member = await auth_service.check_family_member_access(
        data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == data.family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to create symptom assessments for this family member",
        )

    # Perform triage assessment (simplified logic)
    severity, emergency_flag, possible_conditions, advice, warning_signs, recommended_action = _perform_triage(
        data.symptoms, data.intensity, data.duration
    )

    assessment = SymptomAssessment(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        symptoms=data.symptoms,
        symptom_details=data.symptom_details,
        intensity=data.intensity,
        duration=data.duration,
        severity=severity,
        emergency_flag=emergency_flag,
        possible_conditions=possible_conditions,
        advice=advice,
        warning_signs=warning_signs,
        recommended_action=recommended_action,
        notes=data.notes,
        assessed_at=datetime.utcnow(),
    )
    db.add(assessment)
    await db.commit()
    await db.refresh(assessment)

    audit_logger.log(
        user_id=current_user.id,
        action="create_symptom_assessment",
        resource_type="symptom_assessment",
        resource_id=assessment.id,
        ip_address=ip,
        user_agent=user_agent,
        details={
            "family_member_id": data.family_member_id,
            "symptoms": data.symptoms,
            "severity": severity.value,
            "emergency": emergency_flag,
        },
        success=True,
    )

    logger.info("Symptom assessment created", user_id=current_user.id, assessment_id=assessment.id, severity=severity.value, ip=ip)
    return SymptomAssessmentResponse.model_validate(assessment)


@router.get(
    "/assessments",
    response_model=SymptomAssessmentListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_symptom_assessments(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    severity: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> SymptomAssessmentListResponse:
    """List symptom assessments with pagination."""
    if family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            result = await auth_service.db.execute(
                select(FamilyMember).where(FamilyMember.id == family_member_id)
            )
            exists = result.scalar_one_or_none()
            if not exists:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Family member not found",
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's symptom assessments",
            )

    query = select(SymptomAssessment).where(SymptomAssessment.user_id == current_user.id)

    if family_member_id:
        query = query.where(SymptomAssessment.family_member_id == family_member_id)

    if severity:
        query = query.where(SymptomAssessment.severity == severity)

    if start_date:
        query = query.where(SymptomAssessment.assessed_at >= start_date)
    if end_date:
        query = query.where(SymptomAssessment.assessed_at <= end_date)

    query = query.where(SymptomAssessment.is_deleted == False)
    query = query.order_by(SymptomAssessment.assessed_at.desc())

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    assessments = result.scalars().all()

    return SymptomAssessmentListResponse(
        assessments=[SymptomAssessmentResponse.model_validate(a) for a in assessments],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get(
    "/assessments/{assessment_id}",
    response_model=SymptomAssessmentResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_symptom_assessment(
    assessment_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> SymptomAssessmentResponse:
    """Get a specific symptom assessment."""
    result = await db.execute(
        select(SymptomAssessment).where(SymptomAssessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Symptom assessment not found",
        )

    member = await auth_service.check_family_member_access(
        assessment.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this symptom assessment",
        )

    return SymptomAssessmentResponse.model_validate(assessment)


@router.delete(
    "/assessments/{assessment_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_symptom_assessment(
    request: Request,
    assessment_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a symptom assessment (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(SymptomAssessment).where(SymptomAssessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Symptom assessment not found",
        )

    member = await auth_service.check_family_member_access(
        assessment.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this symptom assessment",
        )

    assessment.is_deleted = True
    assessment.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_symptom_assessment",
        resource_type="symptom_assessment",
        resource_id=assessment_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Symptom assessment deleted", user_id=current_user.id, assessment_id=assessment_id, ip=ip)
    return MessageResponse(message="Symptom assessment deleted successfully")


def _perform_triage(
    symptoms: List[str],
    intensity: int,
    duration: str,
) -> tuple:
    """
    Perform triage assessment based on symptoms, intensity, and duration.
    Returns: (severity, emergency_flag, possible_conditions, advice, warning_signs, recommended_action)
    """
    # Emergency symptoms (immediate emergency)
    emergency_symptoms = [
        "chest pain", "difficulty breathing", "shortness of breath",
        "severe bleeding", "unconscious", "seizure", "stroke symptoms",
        "heart attack", "severe allergic reaction", "anaphylaxis",
        "suicidal thoughts", "severe head injury", "poisoning",
    ]

    # High severity symptoms (urgent care)
    high_symptoms = [
        "high fever", "severe pain", "persistent vomiting", "dehydration",
        "severe abdominal pain", "broken bone", "deep cut", "burn",
        "severe headache", "vision changes", "confusion", "fainting",
    ]

    # Moderate symptoms (doctor visit)
    moderate_symptoms = [
        "fever", "persistent cough", "ear pain", "sore throat",
        "urinary symptoms", "rash", "mild injury", "sprain",
        "mild allergic reaction", "digestive issues",
    ]

    # Check for emergency symptoms
    symptoms_lower = [s.lower() for s in symptoms]
    for symptom in symptoms_lower:
        for emergency in emergency_symptoms:
            if emergency in symptom:
                return (
                    "emergency",
                    True,
                    ["Medical emergency - requires immediate attention"],
                    "CALL EMERGENCY SERVICES IMMEDIATELY. Do not wait.",
                    ["Any worsening of symptoms", "Loss of consciousness", "Difficulty breathing"],
                    "emergency",
                )

    # Check for high severity
    for symptom in symptoms_lower:
        for high in high_symptoms:
            if high in symptom:
                return (
                    "high",
                    False,
                    ["Condition requiring urgent medical evaluation"],
                    "Seek urgent medical care within 2-4 hours. If symptoms worsen, call emergency services.",
                    ["Symptoms worsening", "New symptoms developing", "Fever above 103°F (39.4°C)"],
                    "urgent_care",
                )

    # Check intensity and duration for escalation
    if intensity >= 8:
        return (
            "high",
            False,
            ["Severe symptoms requiring medical evaluation"],
            "Contact your healthcare provider today or visit urgent care.",
            ["Pain not improving with rest", "New symptoms", "Fever developing"],
            "urgent_care",
        )

    if intensity >= 6 and duration in [">7 days", "4-7 days"]:
        return (
            "high",
            False,
            ["Persistent symptoms requiring medical evaluation"],
            "Schedule a doctor visit within 1-2 days. Symptoms persisting this long need evaluation.",
            ["Symptoms worsening", "New symptoms", "Impact on daily activities"],
            "doctor_visit",
        )

    # Check for moderate symptoms
    for symptom in symptoms_lower:
        for moderate in moderate_symptoms:
            if moderate in symptom:
                return (
                    "moderate",
                    False,
                    ["Common condition that may need medical attention"],
                    "Monitor symptoms and consider scheduling a doctor visit if they persist or worsen.",
                    ["Fever developing", "Symptoms worsening", "Not improving in 2-3 days"],
                    "doctor_visit",
                )

    # Default to low severity
    return (
        "low",
        False,
        ["Likely minor condition"],
        "Self-care measures may help. Monitor symptoms and seek medical advice if they persist or worsen.",
        ["Symptoms worsening", "New symptoms developing", "Not improving in 3-5 days"],
        "self_care",
    )