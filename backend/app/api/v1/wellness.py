"""
HealthSphere 2.0 - Wellness API Router
Endpoints for wellness logs, vaccinations, screenings, and vital signs.
"""
from datetime import datetime, date, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.wellness import WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.wellness import (
    WellnessLogType,
    MoodLevel,
    SleepQuality,
    ExerciseType,
    VaccineStatus,
    ScreeningStatus,
    VitalSignType,
    WellnessLogCreate,
    WellnessLogUpdate,
    WellnessLogResponse,
    VaccinationCreate,
    VaccinationUpdate,
    VaccinationResponse,
    PreventiveScreeningCreate,
    PreventiveScreeningUpdate,
    PreventiveScreeningResponse,
    VitalSignsLogCreate,
    VitalSignsLogUpdate,
    VitalSignsLogResponse,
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
router = APIRouter(tags=["Wellness Tracking"], redirect_slashes=True)


def _temperature_to_celsius(value: float, unit: Optional[str]) -> float:
    """Normalize stored temperature measurements to Celsius while retaining original API value/unit."""
    normalized_unit = (unit or "c").strip().lower().replace("°", "")
    if normalized_unit in {"f", "fahrenheit"}:
        return round((value - 32) * 5 / 9, 1)
    return round(value, 1)


# Wellness Log Endpoints
@router.post(
    "/wellness-logs",
    response_model=WellnessLogResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_wellness_log(
    request: Request,
    data: WellnessLogCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> WellnessLogResponse:
    """Create a new wellness log entry."""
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
            detail="Access denied to create wellness logs for this family member",
        )

    logged_at = data.logged_at or datetime.utcnow()
    log_type = data.log_type.value
    numeric_value = data.value
    mood_value = data.mood_level.value if data.mood_level else data.value_text
    log = WellnessLog(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        log_date=logged_at.date(),
        logged_at=logged_at,
        log_type=log_type,
        value_numeric=numeric_value,
        value_text=data.value_text,
        unit=data.unit,
        sleep_hours=(data.sleep_duration_hours if data.sleep_duration_hours is not None else numeric_value) if log_type == "sleep" else None,
        exercise_minutes=(data.exercise_duration_minutes if data.exercise_duration_minutes is not None else (int(numeric_value) if numeric_value is not None else None)) if log_type == "exercise" else None,
        exercise_type=data.exercise_type.value if data.exercise_type else None,
        exercise_intensity=data.exercise_intensity,
        sleep_quality=data.sleep_quality.value if data.sleep_quality else None,
        water_liters=numeric_value if log_type == "water_intake" and (data.unit or "").lower() in {"l", "liter", "litre", "liters", "litres"} else None,
        weight_kg=numeric_value if log_type == "weight" else None,
        stress_level=(data.stress_level if data.stress_level is not None else (int(numeric_value) if numeric_value is not None else None)) if log_type == "stress" else None,
        mood=mood_value if log_type == "mood" else None,
        diet_quality=(int(numeric_value) if numeric_value is not None and 0 <= numeric_value <= 100 else None) if log_type == "nutrition" else None,
        notes=data.notes,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)

    audit_logger.log(
        user_id=current_user.id,
        action="create_wellness_log",
        resource_type="wellness_log",
        resource_id=log.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "log_type": data.log_type.value},
        success=True,
    )

    logger.info("Wellness log created", user_id=current_user.id, log_id=log.id, ip=ip)
    return WellnessLogResponse.model_validate(log)


@router.get(
    "/wellness-logs",
    response_model=List[WellnessLogResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_wellness_logs(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    log_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[WellnessLogResponse]:
    """List wellness logs."""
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
                detail="Access denied to this family member's wellness logs",
            )

    query = select(WellnessLog).where(WellnessLog.user_id == current_user.id)

    if family_member_id:
        query = query.where(WellnessLog.family_member_id == family_member_id)

    if log_type:
        query = query.where(WellnessLog.log_type == log_type)

    if start_date:
        query = query.where(WellnessLog.logged_at >= start_date)
    if end_date:
        query = query.where(WellnessLog.logged_at <= end_date)

    query = query.where(WellnessLog.is_deleted == False)
    query = query.order_by(WellnessLog.logged_at.desc()).limit(limit)

    result = await db.execute(query)
    logs = result.scalars().all()
    return [WellnessLogResponse.model_validate(l) for l in logs]


@router.put(
    "/wellness-logs/{log_id}",
    response_model=WellnessLogResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_wellness_log(
    request: Request,
    log_id: int,
    data: WellnessLogUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> WellnessLogResponse:
    """Update a wellness log."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(WellnessLog).where(WellnessLog.id == log_id)
    )
    log = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wellness log not found",
        )

    member = await auth_service.check_family_member_access(
        log.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this wellness log",
        )

    update_data = data.model_dump(exclude_unset=True)
    timestamp = update_data.pop("logged_at", None)
    if timestamp is not None:
        log.logged_at = timestamp
        log.log_date = timestamp.date()
    value = update_data.pop("value", None) if "value" in update_data else None
    if "value" in data.model_fields_set:
        log.value_numeric = value
    if "value_text" in update_data:
        log.value_text = update_data.pop("value_text")
        if log.log_type == "mood":
            log.mood = log.value_text
    if "unit" in update_data:
        log.unit = update_data.pop("unit")
    if "mood_level" in update_data:
        mood = update_data.pop("mood_level")
        log.mood = mood.value if mood else None
    if "sleep_duration_hours" in update_data:
        log.sleep_hours = update_data.pop("sleep_duration_hours")
    if "exercise_duration_minutes" in update_data:
        log.exercise_minutes = update_data.pop("exercise_duration_minutes")
    if "exercise_type" in update_data:
        exercise_type = update_data.pop("exercise_type")
        log.exercise_type = exercise_type.value if exercise_type else None
    if "sleep_quality" in update_data:
        sleep_quality = update_data.pop("sleep_quality")
        log.sleep_quality = sleep_quality.value if sleep_quality else None
    if "exercise_intensity" in update_data:
        log.exercise_intensity = update_data.pop("exercise_intensity")
    for field, value in update_data.items():
        if hasattr(log, field):
            setattr(log, field, value)
    if log.log_type == "sleep" and "value" in data.model_fields_set:
        log.sleep_hours = log.value_numeric
    elif log.log_type == "exercise" and "value" in data.model_fields_set and log.value_numeric is not None:
        log.exercise_minutes = int(log.value_numeric)
    elif log.log_type == "water_intake" and "value" in data.model_fields_set and (log.unit or "").lower() in {"l", "liter", "litre", "liters", "litres"}:
        log.water_liters = log.value_numeric
    elif log.log_type == "weight" and "value" in data.model_fields_set:
        log.weight_kg = log.value_numeric
    elif log.log_type == "stress" and "value" in data.model_fields_set and log.value_numeric is not None:
        log.stress_level = int(log.value_numeric)

    log.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(log)

    audit_logger.log(
        user_id=current_user.id,
        action="update_wellness_log",
        resource_type="wellness_log",
        resource_id=log_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Wellness log updated", user_id=current_user.id, log_id=log_id, ip=ip)
    return WellnessLogResponse.model_validate(log)


@router.delete(
    "/wellness-logs/{log_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_wellness_log(
    request: Request,
    log_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a wellness log (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(WellnessLog).where(WellnessLog.id == log_id)
    )
    log = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wellness log not found",
        )

    member = await auth_service.check_family_member_access(
        log.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this wellness log",
        )

    log.is_deleted = True
    log.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_wellness_log",
        resource_type="wellness_log",
        resource_id=log_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Wellness log deleted", user_id=current_user.id, log_id=log_id, ip=ip)
    return MessageResponse(message="Wellness log deleted successfully")


# Vaccination Endpoints
@router.post(
    "/vaccinations",
    response_model=VaccinationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_vaccination(
    request: Request,
    data: VaccinationCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> VaccinationResponse:
    """Create a new vaccination record."""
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
            detail="Access denied to create vaccination records for this family member",
        )

    vaccination = Vaccination(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        vaccine_name=data.vaccine_name,
        vaccine_type=data.vaccine_type,
        manufacturer=data.manufacturer,
        lot_number=data.lot_number,
        dose_number=data.dose_number,
        total_doses=data.total_doses,
        administered_date=data.administered_at.date() if data.administered_at else None,
        next_due_date=data.next_due_at.date() if data.next_due_at else None,
        provider=data.administered_by,
        location=data.location,
        status=data.status.value,
        is_due=data.status in {VaccineStatus.DUE, VaccineStatus.OVERDUE},
        notes=data.notes,
        adverse_reaction=data.reaction,
    )
    db.add(vaccination)
    await db.commit()
    await db.refresh(vaccination)

    audit_logger.log(
        user_id=current_user.id,
        action="create_vaccination",
        resource_type="vaccination",
        resource_id=vaccination.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "vaccine": data.vaccine_name},
        success=True,
    )

    logger.info("Vaccination created", user_id=current_user.id, vaccination_id=vaccination.id, ip=ip)
    return VaccinationResponse.model_validate(vaccination)


@router.get(
    "/vaccinations",
    response_model=List[VaccinationResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_vaccinations(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    include_deleted: bool = False,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[VaccinationResponse]:
    """List vaccinations."""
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
                detail="Access denied to this family member's vaccinations",
            )

    query = select(Vaccination).where(Vaccination.user_id == current_user.id)

    if family_member_id:
        query = query.where(Vaccination.family_member_id == family_member_id)

    if status_filter:
        query = query.where(Vaccination.status == status_filter)

    if not include_deleted:
        query = query.where(Vaccination.is_deleted == False)

    query = query.order_by(Vaccination.created_at.desc())
    result = await db.execute(query)
    vaccinations = result.scalars().all()
    return [VaccinationResponse.model_validate(v) for v in vaccinations]


@router.put(
    "/vaccinations/{vaccination_id}",
    response_model=VaccinationResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_vaccination(
    request: Request,
    vaccination_id: int,
    data: VaccinationUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> VaccinationResponse:
    """Update a vaccination record."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Vaccination).where(Vaccination.id == vaccination_id)
    )
    vaccination = result.scalar_one_or_none()

    if not vaccination:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vaccination not found",
        )

    member = await auth_service.check_family_member_access(
        vaccination.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this vaccination",
        )

    update_data = data.model_dump(exclude_unset=True)
    field_map = {
        "administered_at": "administered_date",
        "next_due_at": "next_due_date",
        "administered_by": "provider",
        "reaction": "adverse_reaction",
    }
    for field, value in update_data.items():
        target = field_map.get(field, field)
        if field in {"administered_at", "next_due_at"}:
            value = value.date() if value else None
        elif field == "status" and value is not None:
            value = value.value
            vaccination.is_due = value in {"due", "overdue"}
        setattr(vaccination, target, value)

    vaccination.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(vaccination)

    audit_logger.log(
        user_id=current_user.id,
        action="update_vaccination",
        resource_type="vaccination",
        resource_id=vaccination_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Vaccination updated", user_id=current_user.id, vaccination_id=vaccination_id, ip=ip)
    return VaccinationResponse.model_validate(vaccination)


@router.delete(
    "/vaccinations/{vaccination_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_vaccination(
    request: Request,
    vaccination_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a vaccination record (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Vaccination).where(Vaccination.id == vaccination_id)
    )
    vaccination = result.scalar_one_or_none()

    if not vaccination:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vaccination not found",
        )

    member = await auth_service.check_family_member_access(
        vaccination.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this vaccination",
        )

    vaccination.is_deleted = True
    vaccination.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_vaccination",
        resource_type="vaccination",
        resource_id=vaccination_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Vaccination deleted", user_id=current_user.id, vaccination_id=vaccination_id, ip=ip)
    return MessageResponse(message="Vaccination deleted successfully")


# Preventive Screening Endpoints
@router.post(
    "/screenings",
    response_model=PreventiveScreeningResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_screening(
    request: Request,
    data: PreventiveScreeningCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PreventiveScreeningResponse:
    """Create a new preventive screening record."""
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
            detail="Access denied to create screening records for this family member",
        )

    screening = PreventiveScreening(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        screening_name=data.screening_name,
        screening_type=data.screening_type,
        recommended_age_start=data.recommended_age_start,
        recommended_age_end=data.recommended_age_end,
        frequency_months=data.frequency_months,
        last_performed_date=data.last_screened_at.date() if data.last_screened_at else None,
        next_due_date=data.next_due_at.date() if data.next_due_at else None,
        status=data.status.value,
        is_due=data.status in {ScreeningStatus.DUE, ScreeningStatus.OVERDUE},
        result=data.result,
        provider=data.provider,
        notes=data.notes,
    )
    db.add(screening)
    await db.commit()
    await db.refresh(screening)

    audit_logger.log(
        user_id=current_user.id,
        action="create_screening",
        resource_type="preventive_screening",
        resource_id=screening.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "screening": data.screening_name},
        success=True,
    )

    logger.info("Screening created", user_id=current_user.id, screening_id=screening.id, ip=ip)
    return PreventiveScreeningResponse.model_validate(screening)


@router.get(
    "/screenings",
    response_model=List[PreventiveScreeningResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_screenings(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    include_deleted: bool = False,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[PreventiveScreeningResponse]:
    """List preventive screenings."""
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
                detail="Access denied to this family member's screenings",
            )

    query = select(PreventiveScreening).where(PreventiveScreening.user_id == current_user.id)

    if family_member_id:
        query = query.where(PreventiveScreening.family_member_id == family_member_id)

    if status_filter:
        query = query.where(PreventiveScreening.status == status_filter)

    if not include_deleted:
        query = query.where(PreventiveScreening.is_deleted == False)

    query = query.order_by(PreventiveScreening.created_at.desc())
    result = await db.execute(query)
    screenings = result.scalars().all()
    return [PreventiveScreeningResponse.model_validate(s) for s in screenings]


@router.put(
    "/screenings/{screening_id}",
    response_model=PreventiveScreeningResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_screening(
    request: Request,
    screening_id: int,
    data: PreventiveScreeningUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> PreventiveScreeningResponse:
    """Update a preventive screening record."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(PreventiveScreening).where(PreventiveScreening.id == screening_id)
    )
    screening = result.scalar_one_or_none()

    if not screening:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Screening not found",
        )

    member = await auth_service.check_family_member_access(
        screening.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this screening",
        )

    update_data = data.model_dump(exclude_unset=True)
    field_map = {"last_screened_at": "last_performed_date", "next_due_at": "next_due_date"}
    for field, value in update_data.items():
        target = field_map.get(field, field)
        if field in {"last_screened_at", "next_due_at"}:
            value = value.date() if value else None
        elif field == "status" and value is not None:
            value = value.value
            screening.is_due = value in {"due", "overdue"}
        setattr(screening, target, value)

    screening.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(screening)

    audit_logger.log(
        user_id=current_user.id,
        action="update_screening",
        resource_type="preventive_screening",
        resource_id=screening_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Screening updated", user_id=current_user.id, screening_id=screening_id, ip=ip)
    return PreventiveScreeningResponse.model_validate(screening)


@router.delete(
    "/screenings/{screening_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_screening(
    request: Request,
    screening_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a preventive screening record (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(PreventiveScreening).where(PreventiveScreening.id == screening_id)
    )
    screening = result.scalar_one_or_none()

    if not screening:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Screening not found",
        )

    member = await auth_service.check_family_member_access(
        screening.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this screening",
        )

    screening.is_deleted = True
    screening.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_screening",
        resource_type="preventive_screening",
        resource_id=screening_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Screening deleted", user_id=current_user.id, screening_id=screening_id, ip=ip)
    return MessageResponse(message="Screening deleted successfully")


@router.get("/stats", responses={401: {"description": "Unauthorized"}})
async def get_wellness_stats(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    auth_service: AuthorizationService = Depends(get_auth_service),
):
    """Return simple recorded wellness totals; this endpoint does not assess health."""
    if family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this family member's wellness data")

    cutoff = datetime.utcnow() - timedelta(days=7)
    log_query = select(WellnessLog).where(
        WellnessLog.user_id == current_user.id,
        WellnessLog.is_deleted == False,
        WellnessLog.logged_at >= cutoff,
    )
    vital_query = select(func.count(VitalSignsLog.id)).where(
        VitalSignsLog.user_id == current_user.id,
        VitalSignsLog.is_deleted == False,
        VitalSignsLog.logged_at >= cutoff,
    )
    if family_member_id:
        log_query = log_query.where(WellnessLog.family_member_id == family_member_id)
        vital_query = vital_query.where(VitalSignsLog.family_member_id == family_member_id)

    log_result = await db.execute(log_query)
    logs = log_result.scalars().all()
    vital_result = await db.execute(vital_query)
    vital_count = vital_result.scalar_one() or 0

    sleep_values = [float(log.sleep_hours if log.sleep_hours is not None else log.value_numeric)
                    for log in logs if log.log_type == "sleep" and (log.sleep_hours is not None or log.value_numeric is not None)]
    exercise_total = sum((log.exercise_minutes if log.exercise_minutes is not None else int(log.value_numeric or 0))
                         for log in logs if log.log_type == "exercise")
    hydration_liters = sum(float(log.water_liters or 0) for log in logs if log.log_type in {"water_intake", "hydration"})

    return {
        "hydration": {"liters_recorded_last_7_days": round(hydration_liters, 2)},
        "sleep": {"average_hours_last_7_days": round(sum(sleep_values) / len(sleep_values), 2) if sleep_values else None},
        "activity": {"minutes_recorded_last_7_days": int(exercise_total)},
        "vitals": {"measurements_recorded_last_7_days": int(vital_count)},
        "period_days": 7,
    }


# Vital Signs Endpoints
@router.post(
    "/vital-signs",
    response_model=VitalSignsLogResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_vital_signs(
    request: Request,
    data: VitalSignsLogCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> VitalSignsLogResponse:
    """Create a new vital signs log entry."""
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
            detail="Access denied to create vital signs logs for this family member",
        )

    # Map schema fields to model fields based on vital_type
    data_dict = data.model_dump()
    vital_type = data_dict.pop("vital_type")  # schema uses vital_type
    value = data_dict.pop("value")
    unit = data_dict.pop("unit")
    measured_at = data_dict.pop("measured_at", None)  # schema uses measured_at
    data_dict.pop("position", None)  # Not persisted by the current model.
    notes = data_dict.pop("notes", None)

    # Create vital signs log with explicit schema-to-model mapping.
    vital = VitalSignsLog(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        measurement_type=vital_type.value,
        logged_at=measured_at or datetime.utcnow(),
        notes=notes,
        unit=unit,
    )

    # Map value to the appropriate field based on vital_type
    if vital_type == VitalSignType.HEART_RATE:
        vital.heart_rate_bpm = int(value)
        vital.value_numeric = value
    elif vital_type == VitalSignType.BLOOD_PRESSURE_SYSTOLIC:
        vital.systolic = int(value)
        vital.value_numeric = value
    elif vital_type == VitalSignType.BLOOD_PRESSURE_DIASTOLIC:
        vital.diastolic = int(value)
        vital.value_numeric = value
    elif vital_type == VitalSignType.TEMPERATURE:
        vital.temperature_c = _temperature_to_celsius(value, unit)
        vital.value_numeric = value
    elif vital_type == VitalSignType.RESPIRATORY_RATE:
        vital.value_numeric = value
    elif vital_type == VitalSignType.OXYGEN_SATURATION:
        vital.spo2_percent = int(value)
        vital.value_numeric = value
    elif vital_type == VitalSignType.BLOOD_GLUCOSE:
        vital.glucose_mg_dl = int(value)
        vital.value_numeric = value
    elif vital_type == VitalSignType.WEIGHT:
        vital.weight_kg = value
        vital.value_numeric = value
    elif vital_type == VitalSignType.HEIGHT:
        vital.value_numeric = value
    elif vital_type == VitalSignType.BMI:
        vital.value_numeric = value
    else:
        vital.value_numeric = value

    vital.unit = unit
    db.add(vital)
    await db.commit()
    await db.refresh(vital)

    audit_logger.log(
        user_id=current_user.id,
        action="create_vital_signs",
        resource_type="vital_signs_log",
        resource_id=vital.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "type": data.vital_type.value, "value": data.value},
        success=True,
    )

    logger.info("Vital signs created", user_id=current_user.id, vital_id=vital.id, ip=ip)
    return VitalSignsLogResponse.model_validate(vital)


@router.get(
    "/vital-signs",
    response_model=List[VitalSignsLogResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_vital_signs(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    vital_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[VitalSignsLogResponse]:
    """List vital signs logs."""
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
                detail="Access denied to this family member's vital signs",
            )

    query = select(VitalSignsLog).where(VitalSignsLog.user_id == current_user.id)

    if family_member_id:
        query = query.where(VitalSignsLog.family_member_id == family_member_id)

    if vital_type:
        query = query.where(VitalSignsLog.measurement_type == vital_type)

    if start_date:
        query = query.where(VitalSignsLog.logged_at >= start_date)
    if end_date:
        query = query.where(VitalSignsLog.logged_at <= end_date)

    query = query.where(VitalSignsLog.is_deleted == False)
    query = query.order_by(VitalSignsLog.logged_at.desc()).limit(limit)

    result = await db.execute(query)
    vitals = result.scalars().all()
    return [VitalSignsLogResponse.model_validate(v) for v in vitals]


@router.get(
    "/vital-signs/{vital_id}",
    response_model=VitalSignsLogResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_vital_signs(
    vital_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> VitalSignsLogResponse:
    """Get a specific vital signs log."""
    result = await db.execute(
        select(VitalSignsLog).where(VitalSignsLog.id == vital_id)
    )
    vital = result.scalar_one_or_none()

    if not vital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vital signs log not found",
        )

    member = await auth_service.check_family_member_access(
        vital.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this vital signs log",
        )

    return VitalSignsLogResponse.model_validate(vital)


@router.put(
    "/vital-signs/{vital_id}",
    response_model=VitalSignsLogResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_vital_signs(
    request: Request,
    vital_id: int,
    data: VitalSignsLogUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> VitalSignsLogResponse:
    """Update a vital signs log."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(VitalSignsLog).where(VitalSignsLog.id == vital_id)
    )
    vital = result.scalar_one_or_none()

    if not vital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vital signs log not found",
        )

    member = await auth_service.check_family_member_access(
        vital.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this vital signs log",
        )

    update_data = data.model_dump(exclude_unset=True)
    # Map the public vital_type field to the persisted measurement_type.
    if "vital_type" in update_data:
        vital.measurement_type = update_data.pop("vital_type").value

    # Map value to the appropriate persisted column based on the current measurement type.
    if "value" in update_data:
        value = update_data.pop("value")
        mtype = vital.measurement_type
        effective_unit = update_data.get("unit", vital.unit)
        if mtype == "heart_rate":
            vital.heart_rate_bpm = int(value)
            vital.value_numeric = value
        elif mtype == "blood_pressure_systolic":
            vital.systolic = int(value)
            vital.value_numeric = value
        elif mtype == "blood_pressure_diastolic":
            vital.diastolic = int(value)
            vital.value_numeric = value
        elif mtype == "temperature":
            vital.temperature_c = _temperature_to_celsius(value, effective_unit)
            vital.value_numeric = value
        elif mtype == "respiratory_rate":
            vital.value_numeric = value
        elif mtype == "oxygen_saturation":
            vital.spo2_percent = int(value)
            vital.value_numeric = value
        elif mtype == "blood_glucose":
            vital.glucose_mg_dl = int(value)
            vital.value_numeric = value
        elif mtype == "weight":
            vital.weight_kg = value
            vital.value_numeric = value
        elif mtype == "height":
            vital.value_numeric = value
        elif mtype == "bmi":
            vital.value_numeric = value
        else:
            vital.value_numeric = value

    if "measured_at" in update_data:
        vital.logged_at = update_data.pop("measured_at")
    update_data.pop("position", None)
    for field, value in update_data.items():
        if field == "unit":
            vital.unit = value
        elif field == "notes":
            vital.notes = value

    vital.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(vital)

    audit_logger.log(
        user_id=current_user.id,
        action="update_vital_signs",
        resource_type="vital_signs_log",
        resource_id=vital_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Vital signs updated", user_id=current_user.id, vital_id=vital_id, ip=ip)
    return VitalSignsLogResponse.model_validate(vital)


@router.delete(
    "/vital-signs/{vital_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_vital_signs(
    request: Request,
    vital_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a vital signs log (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(VitalSignsLog).where(VitalSignsLog.id == vital_id)
    )
    vital = result.scalar_one_or_none()

    if not vital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vital signs log not found",
        )

    member = await auth_service.check_family_member_access(
        vital.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this vital signs log",
        )

    vital.is_deleted = True
    vital.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_vital_signs",
        resource_type="vital_signs_log",
        resource_id=vital_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Vital signs deleted", user_id=current_user.id, vital_id=vital_id, ip=ip)
    return MessageResponse(message="Vital signs log deleted successfully")