"""
HealthSphere 2.0 - Medication API Router
Endpoints for medication, schedules, and adherence management.
"""
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status, Path
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.medication import Medication, MedicationSchedule, MedicationAdherence, Prescription
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.medication import (
    MedicationCreate,
    MedicationUpdate,
    MedicationResponse,
    MedicationListResponse,
    MedicationScheduleCreate,
    MedicationScheduleUpdate,
    MedicationScheduleResponse,
    MedicationScheduleListResponse,
    MedicationAdherenceCreate,
    MedicationAdherenceUpdate,
    MedicationAdherenceResponse,
    MedicationAdherenceListResponse,
    MedicationWithSchedulesResponse,
    MedicationAdherenceSummary,
    AdherenceStatsResponse,
    MessageResponse,
    PrescriptionCreate,
    PrescriptionUpdate,
    PrescriptionResponse,
    PrescriptionListResponse,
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

# Main router for medication CRUD and parameterized endpoints
router = APIRouter(tags=["Medications"])

# Static router for global endpoints (no medication_id in path)
# This router must be included FIRST in main.py to avoid path conflicts
static_router = APIRouter(tags=["Medications"], prefix="/medications")


def _parse_dosage(dosage_str: str) -> tuple[float, str]:
    """Parse dosage string like '10mg' into (10.0, 'mg')."""
    import re
    match = re.match(r'^([\d.]+)\s*(\w+)$', dosage_str.strip())
    if not match:
        raise ValueError("Dosage must include a positive number and unit, for example 10mg or 0.5ml")
    value = float(match.group(1))
    if value <= 0:
        raise ValueError("Dosage must be greater than zero")
    return value, match.group(2)


# Medication Endpoints (main router)
@router.post(
    "/medications",
    response_model=MedicationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_medication(
    request: Request,
    data: MedicationCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationResponse:
    """Create a new medication."""
    ip, user_agent = await get_client_info(request)

    # Determine family_member_id - use provided or find primary/default
    family_member_id = data.family_member_id
    if family_member_id is None:
        # Find user's primary family member or first active one
        result = await db.execute(
            select(FamilyMember).where(
                FamilyMember.user_id == current_user.id,
                FamilyMember.is_deleted == False,
                FamilyMember.is_active == True,
            ).order_by(FamilyMember.is_primary_patient.desc(), FamilyMember.created_at)
        )
        member = result.scalars().first()
        if not member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No family member found. Please create a family member first or provide family_member_id",
            )
        family_member_id = member.id
    else:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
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
                detail="Access denied to manage medications for this family member",
            )

    # Parse dosage string into the numeric value and unit stored by the model.
    try:
        dosage_value, dosage_unit = _parse_dosage(data.dosage)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    # Create medication with resolved family_member_id
    medication_data = data.model_dump(exclude={"family_member_id", "dosage"})
    medication = Medication(
        user_id=current_user.id,
        family_member_id=family_member_id,
        dosage=dosage_value,
        dosage_unit=dosage_unit,
        **medication_data,
    )
    db.add(medication)
    await db.commit()
    await db.refresh(medication)

    audit_logger.log(
        user_id=current_user.id,
        action="create_medication",
        resource_type="medication",
        resource_id=medication.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": family_member_id, "medication": data.name},
        success=True,
    )

    logger.info("Medication created", user_id=current_user.id, medication_id=medication.id, ip=ip)
    return MedicationResponse.model_validate(medication)


@router.get(
    "/medications",
    response_model=MedicationListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_medications(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    include_inactive: bool = False,
    page: int = 1,
    per_page: int = 20,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationListResponse:
    """List medications with pagination."""
    # If family_member_id provided, check authorization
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
                detail="Access denied to this family member's medications",
            )

    query = select(Medication).where(Medication.user_id == current_user.id)

    if family_member_id:
        query = query.where(Medication.family_member_id == family_member_id)

    if status_filter:
        query = query.where(Medication.status == status_filter)

    if not include_inactive:
        query = query.where(Medication.is_active == True, Medication.is_deleted == False)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(Medication.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    medications = result.scalars().all()

    return MedicationListResponse(
        items=[MedicationResponse.model_validate(m) for m in medications],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get(
    "/medications/{medication_id}",
    response_model=MedicationWithSchedulesResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_medication(
    medication_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationWithSchedulesResponse:
    """Get a specific medication with schedules."""
    result = await db.execute(
        select(Medication)
        .options(selectinload(Medication.schedules))
        .where(Medication.id == medication_id)
    )
    medication = result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this medication",
        )

    # Sort schedules by time_of_day
    schedules = sorted(medication.schedules, key=lambda s: s.time_of_day)

    response = MedicationWithSchedulesResponse.model_validate(medication)
    response.schedules = [MedicationScheduleResponse.model_validate(s) for s in schedules]
    return response


@router.patch(
    "/medications/{medication_id}",
    response_model=MedicationResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_medication(
    request: Request,
    medication_id: int,
    data: MedicationUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationResponse:
    """Update a medication."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Medication).where(Medication.id == medication_id)
    )
    medication = result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this medication",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "status" in update_data and update_data["status"] == "discontinued":
        medication.discontinued_date = datetime.utcnow()
        if "discontinuation_reason" not in update_data:
            update_data["discontinuation_reason"] = "Discontinued by user"

    # Parse dosage string if provided
    if "dosage" in update_data and isinstance(update_data["dosage"], str):
        try:
            dosage_value, dosage_unit = _parse_dosage(update_data["dosage"])
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        update_data["dosage"] = dosage_value
        update_data["dosage_unit"] = dosage_unit

    for field, value in update_data.items():
        setattr(medication, field, value)

    medication.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(medication)

    audit_logger.log(
        user_id=current_user.id,
        action="update_medication",
        resource_type="medication",
        resource_id=medication_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Medication updated", user_id=current_user.id, medication_id=medication_id, ip=ip)
    return MedicationResponse.model_validate(medication)


@router.delete(
    "/medications/{medication_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_medication(
    request: Request,
    medication_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> None:
    """Delete a medication (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Medication).where(Medication.id == medication_id)
    )
    medication = result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this medication",
        )

    medication.is_deleted = True
    medication.deleted_at = datetime.utcnow()
    medication.is_active = False
    medication.status = "discontinued"
    medication.discontinued_date = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_medication",
        resource_type="medication",
        resource_id=medication_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Medication deleted", user_id=current_user.id, medication_id=medication_id, ip=ip)
    return None


# Medication Schedule Endpoints (main router - parameterized)
@router.get(
    "/medications/{medication_id:int}/schedules",
    response_model=List[MedicationScheduleResponse],
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Medication not found"}},
)
async def list_medication_schedules(
    medication_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[MedicationScheduleResponse]:
    """List medication schedules for a specific medication."""
    med_result = await db.execute(
        select(Medication).where(Medication.id == medication_id)
    )
    medication = med_result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to view schedules for this medication",
        )

    result = await db.execute(
        select(MedicationSchedule).where(
            MedicationSchedule.medication_id == medication_id,
        ).order_by(MedicationSchedule.time_of_day)
    )
    schedules = result.scalars().all()
    return [MedicationScheduleResponse.model_validate(s) for s in schedules]


@router.post(
    "/medications/{medication_id:int}/schedules",
    response_model=MedicationScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Medication not found"}, 422: {"description": "Validation error"}},
)
async def create_medication_schedule(
    request: Request,
    medication_id: int,
    data: MedicationScheduleCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationScheduleResponse:
    """Create a medication schedule."""
    ip, user_agent = await get_client_info(request)

    # Verify medication exists and user has access
    med_result = await db.execute(
        select(Medication).where(Medication.id == medication_id)
    )
    medication = med_result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to manage schedules for this medication",
        )

    # Set medication_id from path parameter
    schedule_data = data.model_dump()
    schedule_data["medication_id"] = medication_id

    schedule = MedicationSchedule(**schedule_data)
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)

    audit_logger.log(
        user_id=current_user.id,
        action="create_medication_schedule",
        resource_type="medication_schedule",
        resource_id=schedule.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Medication schedule created", user_id=current_user.id, schedule_id=schedule.id, ip=ip)
    return MedicationScheduleResponse.model_validate(schedule)


@router.put(
    "/schedules/{schedule_id}",
    response_model=MedicationScheduleResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_medication_schedule(
    request: Request,
    schedule_id: int,
    data: MedicationScheduleUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationScheduleResponse:
    """Update a medication schedule."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(MedicationSchedule).where(MedicationSchedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    # Check access via medication
    med_result = await db.execute(
        select(Medication).where(Medication.id == schedule.medication_id)
    )
    medication = med_result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this schedule",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(schedule, field, value)

    await db.commit()
    await db.refresh(schedule)

    audit_logger.log(
        user_id=current_user.id,
        action="update_medication_schedule",
        resource_type="medication_schedule",
        resource_id=schedule_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Medication schedule updated", user_id=current_user.id, schedule_id=schedule_id, ip=ip)
    return MedicationScheduleResponse.model_validate(schedule)


@router.delete(
    "/schedules/{schedule_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_medication_schedule(
    request: Request,
    schedule_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a medication schedule."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(MedicationSchedule).where(MedicationSchedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    # Check access via medication
    med_result = await db.execute(
        select(Medication).where(Medication.id == schedule.medication_id)
    )
    medication = med_result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this schedule",
        )

    await db.delete(schedule)
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_medication_schedule",
        resource_type="medication_schedule",
        resource_id=schedule_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Medication schedule deleted", user_id=current_user.id, schedule_id=schedule_id, ip=ip)
    return MessageResponse(message="Medication schedule deleted successfully")


# Medication Adherence Endpoints (main router - parameterized)
@router.post(
    "/medications/{medication_id:int}/adherence",
    response_model=MedicationAdherenceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Medication not found"}, 422: {"description": "Validation error"}},
)
async def record_medication_adherence(
    request: Request,
    medication_id: int,
    data: MedicationAdherenceCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationAdherenceResponse:
    """Record medication adherence (taken/missed/skipped) for a specific medication."""
    ip, user_agent = await get_client_info(request)

    # Verify medication exists and user has access
    med_result = await db.execute(
        select(Medication).where(Medication.id == medication_id)
    )
    medication = med_result.scalar_one_or_none()

    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    member = await auth_service.check_family_member_access(
        medication.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to record adherence for this medication",
        )

    # If schedule_id provided, verify it belongs to medication
    if data.schedule_id:
        schedule_result = await db.execute(
            select(MedicationSchedule).where(
                MedicationSchedule.id == data.schedule_id,
                MedicationSchedule.medication_id == medication_id,
            )
        )
        if not schedule_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Schedule does not belong to this medication",
            )

    # Use actual_time (from taken_at) as scheduled_time if not provided
    scheduled_time = data.scheduled_time or data.actual_time or datetime.utcnow()
    actual_time = data.actual_time
    if data.status == "taken" and actual_time is None:
        actual_time = datetime.utcnow()

    if data.schedule_id:
        duplicate_result = await db.execute(
            select(MedicationAdherence).where(
                MedicationAdherence.schedule_id == data.schedule_id,
                MedicationAdherence.scheduled_time == scheduled_time,
            )
        )
        if duplicate_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A dose entry already exists for this schedule and time.",
            )

    adherence = MedicationAdherence(
        user_id=current_user.id,
        medication_id=medication_id,
        schedule_id=data.schedule_id,
        scheduled_time=scheduled_time,
        actual_time=actual_time,
        status=data.status,
        notes=data.notes,
        recorded_by_user_id=data.recorded_by_user_id or current_user.id,
    )
    db.add(adherence)
    await db.commit()
    await db.refresh(adherence)

    audit_logger.log(
        user_id=current_user.id,
        action="record_adherence",
        resource_type="medication_adherence",
        resource_id=adherence.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"medication_id": medication_id, "status": data.status},
        success=True,
    )

    logger.info("Adherence recorded", user_id=current_user.id, adherence_id=adherence.id, ip=ip)
    return MedicationAdherenceResponse.model_validate(adherence)


# ============================================================
# STATIC ROUTER ENDPOINTS (global endpoints without medication_id in path)
# These are mounted at /api/v1/medications via static_router
# ============================================================

@static_router.get(
    "/schedules",
    response_model=MedicationScheduleListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_all_medication_schedules(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    medication_id: Optional[int] = None,
    page: int = 1,
    per_page: int = 20,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationScheduleListResponse:
    """List all medication schedules for the user (global)."""
    query = select(MedicationSchedule).join(Medication).where(Medication.user_id == current_user.id)

    if medication_id:
        # Verify access to specific medication
        med_result = await db.execute(
            select(Medication).where(Medication.id == medication_id)
        )
        medication = med_result.scalar_one_or_none()
        if not medication:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication not found",
            )
        member = await auth_service.check_family_member_access(
            medication.family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to view schedules for this medication",
            )
        query = query.where(MedicationSchedule.medication_id == medication_id)
    elif family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's schedules",
            )
        query = query.where(Medication.family_member_id == family_member_id)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(MedicationSchedule.time_of_day)
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    schedules = result.scalars().all()

    return MedicationScheduleListResponse(
        items=[MedicationScheduleResponse.model_validate(s) for s in schedules],
        total=total,
        page=page,
        per_page=per_page,
    )


@static_router.get(
    "/adherence",
    response_model=MedicationAdherenceListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_medication_adherence(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    medication_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    per_page: int = 20,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicationAdherenceListResponse:
    """List medication adherence records with pagination (global)."""
    query = select(MedicationAdherence).where(MedicationAdherence.user_id == current_user.id)

    if medication_id:
        med_result = await db.execute(
            select(Medication).where(Medication.id == medication_id)
        )
        medication = med_result.scalar_one_or_none()
        if not medication:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication not found",
            )
        member = await auth_service.check_family_member_access(
            medication.family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this medication's adherence records",
            )
        query = query.where(MedicationAdherence.medication_id == medication_id)
    elif family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's adherence records",
            )
        # Join with medication to filter by family_member_id
        query = query.join(Medication).where(Medication.family_member_id == family_member_id)

    if start_date:
        query = query.where(MedicationAdherence.scheduled_time >= start_date)
    if end_date:
        query = query.where(MedicationAdherence.scheduled_time <= end_date)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(MedicationAdherence.scheduled_time.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    records = result.scalars().all()

    return MedicationAdherenceListResponse(
        items=[MedicationAdherenceResponse.model_validate(r) for r in records],
        total=total,
        page=page,
        per_page=per_page,
    )


@static_router.get(
    "/adherence/stats",
    response_model=AdherenceStatsResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_medication_adherence_stats(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    medication_id: Optional[int] = None,
    days: int = 30,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AdherenceStatsResponse:
    """Get medication adherence statistics for a period (global)."""
    start_date = datetime.utcnow() - timedelta(days=days)
    end_date = datetime.utcnow()

    query = select(Medication).where(Medication.user_id == current_user.id)

    if medication_id:
        med_result = await db.execute(
            select(Medication).where(Medication.id == medication_id)
        )
        medication = med_result.scalar_one_or_none()
        if not medication:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication not found",
            )
        member = await auth_service.check_family_member_access(
            medication.family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this medication's adherence stats",
            )
        query = query.where(Medication.id == medication_id)
    elif family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's adherence stats",
            )
        query = query.where(Medication.family_member_id == family_member_id)

    query = query.where(Medication.status == "active")
    med_result = await db.execute(query)
    medications = med_result.scalars().all()

    total_scheduled = 0
    taken = 0
    missed = 0
    skipped = 0

    for med in medications:
        adher_result = await db.execute(
            select(MedicationAdherence).where(
                MedicationAdherence.medication_id == med.id,
                MedicationAdherence.scheduled_time >= start_date,
                MedicationAdherence.scheduled_time <= end_date,
            )
        )
        adherence_records = adher_result.scalars().all()

        total_scheduled += len(adherence_records)
        taken += sum(1 for a in adherence_records if a.status.value == "taken")
        missed += sum(1 for a in adherence_records if a.status.value == "missed")
        skipped += sum(1 for a in adherence_records if a.status.value == "skipped")

    adherence_rate = (taken / total_scheduled * 100) if total_scheduled > 0 else 0

    return AdherenceStatsResponse(
        adherence_rate=round(adherence_rate, 2),
        total_scheduled=total_scheduled,
        taken=taken,
        missed=missed,
        skipped=skipped,
        period_start=start_date,
        period_end=end_date,
    )


@static_router.get(
    "/prescriptions",
    response_model=PrescriptionListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_prescriptions(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    include_inactive: bool = False,
    page: int = 1,
    per_page: int = 20,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PrescriptionListResponse:
    """List prescriptions with pagination (global)."""
    query = select(Prescription).where(Prescription.user_id == current_user.id)

    if family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's prescriptions",
            )
        query = query.where(Prescription.family_member_id == family_member_id)

    if status_filter:
        query = query.where(Prescription.status == status_filter)

    if not include_inactive:
        query = query.where(Prescription.is_active == True, Prescription.is_deleted == False)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(Prescription.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    prescriptions = result.scalars().all()

    return PrescriptionListResponse(
        items=[PrescriptionResponse.model_validate(p) for p in prescriptions],
        total=total,
        page=page,
        per_page=per_page,
    )


@static_router.post(
    "/prescriptions",
    response_model=PrescriptionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_prescription(
    request: Request,
    data: PrescriptionCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PrescriptionResponse:
    """Create a new prescription."""
    ip, user_agent = await get_client_info(request)

    # Determine family_member_id - use provided or find primary/default
    family_member_id = data.family_member_id
    if family_member_id is None:
        # Find user's primary family member or first active one
        result = await db.execute(
            select(FamilyMember).where(
                FamilyMember.user_id == current_user.id,
                FamilyMember.is_deleted == False,
                FamilyMember.is_active == True,
            ).order_by(FamilyMember.is_primary_patient.desc(), FamilyMember.created_at)
        )
        member = result.scalars().first()
        if not member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No family member found. Please create a family member first or provide family_member_id",
            )
        family_member_id = member.id
    else:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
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
                detail="Access denied to manage prescriptions for this family member",
            )

    prescription = Prescription(
        user_id=current_user.id,
        family_member_id=family_member_id,
        refills_remaining=data.refills,
        **data.model_dump(exclude={"family_member_id"}),
    )
    db.add(prescription)
    await db.commit()
    await db.refresh(prescription)

    audit_logger.log(
        user_id=current_user.id,
        action="create_prescription",
        resource_type="prescription",
        resource_id=prescription.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": family_member_id, "medication": data.medication_name},
        success=True,
    )

    logger.info("Prescription created", user_id=current_user.id, prescription_id=prescription.id, ip=ip)
    return PrescriptionResponse.model_validate(prescription)

@static_router.get(
    "/prescriptions/{prescription_id}",
    response_model=PrescriptionResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_prescription(
    prescription_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PrescriptionResponse:
    result = await db.execute(select(Prescription).where(
        Prescription.id == prescription_id,
        Prescription.user_id == current_user.id,
        Prescription.is_deleted == False,
    ))
    prescription = result.scalar_one_or_none()
    if not prescription:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    member = await auth_service.check_family_member_access(
        prescription.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this prescription")
    return PrescriptionResponse.model_validate(prescription)


@static_router.put(
    "/prescriptions/{prescription_id}",
    response_model=PrescriptionResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_prescription(
    request: Request,
    prescription_id: int,
    data: PrescriptionUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PrescriptionResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(Prescription).where(
        Prescription.id == prescription_id,
        Prescription.user_id == current_user.id,
        Prescription.is_deleted == False,
    ))
    prescription = result.scalar_one_or_none()
    if not prescription:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    member = await auth_service.check_family_member_access(
        prescription.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to update this prescription")

    changes = data.model_dump(exclude_unset=True)
    new_refills = changes.get("refills", prescription.refills)
    if "refills" in changes and "refills_remaining" not in changes:
        prescription.refills_remaining = min(prescription.refills_remaining, new_refills)
    for field, value in changes.items():
        if field == "refills_remaining":
            if value > new_refills:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Remaining refills cannot exceed total refills")
            prescription.refills_remaining = value
        elif field == "status":
            if value not in {"active", "completed", "cancelled"}:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Status must be active, completed, or cancelled")
            prescription.status = value
            prescription.is_active = value == "active"
        else:
            setattr(prescription, field, value)

    prescription.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(prescription)
    audit_logger.log(
        user_id=current_user.id, action="update_prescription", resource_type="prescription",
        resource_id=prescription_id, ip_address=ip, user_agent=user_agent, success=True,
    )
    return PrescriptionResponse.model_validate(prescription)


@static_router.delete(
    "/prescriptions/{prescription_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_prescription(
    request: Request,
    prescription_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(Prescription).where(
        Prescription.id == prescription_id,
        Prescription.user_id == current_user.id,
        Prescription.is_deleted == False,
    ))
    prescription = result.scalar_one_or_none()
    if not prescription:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    member = await auth_service.check_family_member_access(
        prescription.family_member_id, current_user, PermissionGroups.MEDICATION_ACCESS
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to delete this prescription")
    prescription.is_deleted = True
    prescription.deleted_at = datetime.utcnow()
    prescription.is_active = False
    await db.commit()
    audit_logger.log(
        user_id=current_user.id, action="delete_prescription", resource_type="prescription",
        resource_id=prescription_id, ip_address=ip, user_agent=user_agent, success=True,
    )
    return MessageResponse(message="Prescription deleted successfully")
