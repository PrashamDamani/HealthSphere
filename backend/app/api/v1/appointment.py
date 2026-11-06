"""
HealthSphere 2.0 - Appointment API Router
Endpoints for doctor and appointment management.
"""
from datetime import date, datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from sqlalchemy import select, and_, String, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.appointment import Doctor, Appointment, AppointmentPrescription, DoctorAvailability, DoctorAvailabilityException
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.appointment import (
    AppointmentStatus,
    AppointmentType,
    DoctorCreate,
    DoctorUpdate,
    DoctorResponse,
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
    AppointmentWithDoctorResponse,
    AppointmentPrescriptionCreate,
    AppointmentPrescriptionResponse,
    AppointmentWithPrescriptionsResponse,
    MessageResponse,
    DoctorAvailabilityCreate,
    DoctorAvailabilityUpdate,
    DoctorAvailabilityResponse,
    DoctorAvailabilityExceptionCreate,
    DoctorAvailabilityExceptionUpdate,
    DoctorAvailabilityExceptionResponse,
    DoctorAvailabilityQuery,
    TimeSlot,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.authorization import (
    AuthorizationService,
    get_auth_service,
    PermissionGroups,
)
from app.main import limiter
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["Appointments"], redirect_slashes=False)


async def _validate_doctor_appointment_slot(
    db: AsyncSession,
    user_id: int,
    doctor_id: Optional[int],
    scheduled_at: datetime,
    duration_minutes: int,
    appointment_type: str,
) -> None:
    """Ensure an appointment uses a real slot from the doctor's saved schedule."""
    if doctor_id is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A doctor must be selected")
    if scheduled_at.tzinfo is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Appointment times must use the local schedule time without a UTC offset",
        )

    doctor_result = await db.execute(
        select(Doctor).where(
            Doctor.id == doctor_id,
            Doctor.user_id == user_id,
            Doctor.is_deleted == False,
        )
    )
    doctor = doctor_result.scalar_one_or_none()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    if not doctor.is_active or not doctor.accepting_patients:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This doctor is not currently accepting appointments")
    if appointment_type == "telehealth" and not doctor.telehealth_available:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This doctor does not offer telehealth appointments")

    requested_start = scheduled_at.replace(tzinfo=None)
    appointment_day = requested_start.date()
    availability_result = await db.execute(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == doctor.id,
            DoctorAvailability.day_of_week == requested_start.weekday(),
            DoctorAvailability.appointment_type == appointment_type,
            DoctorAvailability.is_active == True,
            DoctorAvailability.is_deleted == False,
            (DoctorAvailability.effective_from.is_(None)) | (DoctorAvailability.effective_from <= appointment_day),
            (DoctorAvailability.effective_until.is_(None)) | (DoctorAvailability.effective_until >= appointment_day),
        )
    )
    availability_rows = availability_result.scalars().all()
    exception_result = await db.execute(
        select(DoctorAvailabilityException).where(
            DoctorAvailabilityException.doctor_id == doctor.id,
            DoctorAvailabilityException.exception_date == appointment_day,
            DoctorAvailabilityException.is_active == True,
            DoctorAvailabilityException.is_deleted == False,
        )
    )
    exceptions = exception_result.scalars().all()

    requested_end = requested_start + timedelta(minutes=duration_minutes)
    schedule_match = False
    for availability in availability_rows:
        exception = next((item for item in exceptions if item.availability_id in (None, availability.id)), None)
        if exception and exception.exception_type == "unavailable":
            continue
        start_time = (exception.start_time if exception and exception.exception_type == "different_hours" else None) or availability.start_time
        end_time = (exception.end_time if exception and exception.exception_type == "different_hours" else None) or availability.end_time
        window_start = datetime.combine(appointment_day, start_time)
        window_end = datetime.combine(appointment_day, end_time)
        minutes_from_open = int((requested_start - window_start).total_seconds() // 60)
        if (
            requested_start >= window_start
            and requested_end <= window_end
            and duration_minutes == availability.duration_minutes
            and requested_start.second == 0
            and requested_start.microsecond == 0
            and availability.slot_interval_minutes > 0
            and minutes_from_open % availability.slot_interval_minutes == 0
        ):
            schedule_match = True
            break

    if not schedule_match:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The selected time is no longer available in the doctor's schedule. Refresh available times and choose another slot.",
        )


# Doctor Endpoints
@router.post(
    "/appointments/doctors",
    response_model=DoctorResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def create_doctor(
    request: Request,
    data: DoctorCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DoctorResponse:
    """Create a new doctor record."""
    ip, user_agent = await get_client_info(request)

    doctor = Doctor(
        user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(doctor)
    await db.commit()
    await db.refresh(doctor)

    audit_logger.log(
        user_id=current_user.id,
        action="create_doctor",
        resource_type="doctor",
        resource_id=doctor.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"name": data.name, "specialty": data.specialty},
        success=True,
    )

    logger.info("Doctor created", user_id=current_user.id, doctor_id=doctor.id, ip=ip)
    return DoctorResponse.model_validate(doctor)


@router.get(
    "/appointments/doctors",
    response_model=List[DoctorResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_doctors(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
    specialty: Optional[str] = None,
    is_active: Optional[bool] = True,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
) -> List[DoctorResponse]:
    """List doctors."""
    query = select(Doctor).where(Doctor.user_id == current_user.id)

    if specialty:
        query = query.where(Doctor.specialty == specialty)
    if is_active is not None:
        query = query.where(Doctor.is_active == is_active)

    query = query.where(Doctor.is_deleted == False)
    query = query.order_by(Doctor.created_at.desc())

    # Apply pagination
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    doctors = result.scalars().all()
    return [DoctorResponse.model_validate(d) for d in doctors]


@router.get(
    "/appointments/doctors/{doctor_id}",
    response_model=DoctorResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}},
)
async def get_doctor(
    doctor_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DoctorResponse:
    """Get a specific doctor."""
    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(Doctor).where(Doctor.id == doctor_id)
    )
    doctor = result.scalar_one_or_none()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    return DoctorResponse.model_validate(doctor)


@router.put(
    "/appointments/doctors/{doctor_id}",
    response_model=DoctorResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_doctor(
    request: Request,
    doctor_id: int,
    data: DoctorUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DoctorResponse:
    """Update a doctor record."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(Doctor).where(Doctor.id == doctor_id)
    )
    doctor = result.scalar_one_or_none()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(doctor, field, value)

    doctor.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(doctor)

    audit_logger.log(
        user_id=current_user.id,
        action="update_doctor",
        resource_type="doctor",
        resource_id=doctor_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Doctor updated", user_id=current_user.id, doctor_id=doctor_id, ip=ip)
    return DoctorResponse.model_validate(doctor)


@router.delete(
    "/appointments/doctors/{doctor_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}},
)
async def delete_doctor(
    request: Request,
    doctor_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a doctor record (soft delete)."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(Doctor).where(Doctor.id == doctor_id)
    )
    doctor = result.scalar_one_or_none()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    doctor.is_deleted = True
    doctor.deleted_at = datetime.utcnow()
    doctor.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_doctor",
        resource_type="doctor",
        resource_id=doctor_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Doctor deleted", user_id=current_user.id, doctor_id=doctor_id, ip=ip)
    return MessageResponse(message="Doctor deleted successfully")


# Appointment Endpoints
@router.post(
    "/appointments",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
@limiter.limit("10/minute")
async def create_appointment(
    request: Request,
    data: AppointmentCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AppointmentResponse:
    """Create a new appointment."""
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
            detail="Access denied to create appointments for this family member",
        )

    await _validate_doctor_appointment_slot(
        db=db,
        user_id=current_user.id,
        doctor_id=data.doctor_id,
        scheduled_at=data.scheduled_at,
        duration_minutes=data.duration_minutes,
        appointment_type=data.appointment_type,
    )

    requested_start = data.scheduled_at
    # Serialize bookings for this doctor on databases that support row locks,
    # then check overlapping appointments. SQLite ignores FOR UPDATE in tests.
    await db.execute(select(Doctor.id).where(Doctor.id == data.doctor_id).with_for_update())
    requested_end = requested_start + timedelta(minutes=data.duration_minutes)

    # Fetch potential overlapping appointments and check in Python to avoid
    # backend-specific datetime arithmetic differences.
    overlapping_query = select(Appointment).where(
        Appointment.doctor_id == data.doctor_id,
        Appointment.is_deleted == False,
        Appointment.status.in_([AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]),
        Appointment.appointment_date < requested_end,
    ).with_for_update()

    overlapping_result = await db.execute(overlapping_query)
    overlapping_appointments = overlapping_result.scalars().all()

    # Check for actual overlap in Python
    for existing in overlapping_appointments:
        existing_end = existing.appointment_date + timedelta(minutes=existing.duration_minutes)
        if existing_end > requested_start:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Doctor already has an appointment at this time (appointment #{existing.id})",
            )

    appointment_data = data.model_dump()
    appointment_data["appointment_date"] = appointment_data.pop("scheduled_at")
    appointment = Appointment(
        user_id=current_user.id,
        **appointment_data,
        status=AppointmentStatus.REQUESTED,
    )
    db.add(appointment)
    await db.commit()
    await db.refresh(appointment)

    audit_logger.log(
        user_id=current_user.id,
        action="create_appointment",
        resource_type="appointment",
        resource_id=appointment.id,
        ip_address=ip,
        user_agent=user_agent,
        details={
            "family_member_id": data.family_member_id,
            "doctor_id": data.doctor_id,
            "scheduled_at": data.scheduled_at.isoformat(),
            "type": data.appointment_type,
        },
        success=True,
    )

    logger.info("Appointment created", user_id=current_user.id, appointment_id=appointment.id, ip=ip)
    return AppointmentResponse.model_validate(appointment)


@router.get(
    "/appointments",
    response_model=List[AppointmentWithDoctorResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_appointments(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    include_deleted: bool = False,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[AppointmentWithDoctorResponse]:
    """List appointments with doctor details."""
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
                detail="Access denied to this family member's appointments",
            )

    query = select(Appointment).where(Appointment.user_id == current_user.id)

    if family_member_id:
        query = query.where(Appointment.family_member_id == family_member_id)

    if status_filter:
        query = query.where(Appointment.status == status_filter)

    if start_date:
        query = query.where(Appointment.appointment_date >= start_date)
    if end_date:
        query = query.where(Appointment.appointment_date <= end_date)

    if not include_deleted:
        query = query.where(Appointment.is_deleted == False)

    query = query.order_by(Appointment.appointment_date.desc())

    # Apply pagination
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    appointments = result.scalars().all()

    # Get doctor details for each appointment
    responses = []
    for appt in appointments:
        doctor_result = await db.execute(
            select(Doctor).where(Doctor.id == appt.doctor_id)
        )
        doctor = doctor_result.scalar_one_or_none()

        response = AppointmentWithDoctorResponse.model_validate(appt)
        if doctor:
            response.doctor = DoctorResponse.model_validate(doctor)
        responses.append(response)

    return responses


# Appointment Statistics Endpoint
from app.schemas.appointment import AppointmentStatisticsResponse

@router.get(
    "/appointments/statistics",
    response_model=AppointmentStatisticsResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_appointment_statistics(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AppointmentStatisticsResponse:
    """Get appointment statistics for the user."""
    from sqlalchemy import func

    # Base query
    base_query = select(Appointment).where(Appointment.user_id == current_user.id, Appointment.is_deleted == False)

    # Filter by family member if provided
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
                detail="Access denied to this family member's appointments",
            )
        base_query = base_query.where(Appointment.family_member_id == family_member_id)

    # Filter by date range
    if start_date:
        base_query = base_query.where(Appointment.appointment_date >= start_date)
    if end_date:
        base_query = base_query.where(Appointment.appointment_date <= end_date)

    # Total appointments
    total_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = total_result.scalar()

    # By status
    status_query = select(Appointment.status, func.count()).select_from(base_query.subquery()).group_by(Appointment.status)
    status_result = await db.execute(status_query)
    by_status = {row[0].value: row[1] for row in status_result.all()}

    # By type
    type_query = select(Appointment.appointment_type, func.count()).select_from(base_query.subquery()).group_by(Appointment.appointment_type)
    type_result = await db.execute(type_query)
    by_type = {row[0]: row[1] for row in type_result.all()}

    # By doctor
    doctor_query = select(Doctor.name, func.count()).select_from(
        base_query.join(Doctor, Appointment.doctor_id == Doctor.id, isouter=True).subquery()
    ).group_by(Doctor.name)
    doctor_result = await db.execute(doctor_query)
    by_doctor = {row[0] or "Unknown": row[1] for row in doctor_result.all()}

    # Upcoming appointments (next 30 days)
    upcoming_start = datetime.utcnow()
    upcoming_end = upcoming_start + timedelta(days=30)
    upcoming_query = base_query.where(
        Appointment.appointment_date >= upcoming_start,
        Appointment.appointment_date <= upcoming_end,
        Appointment.status.in_([AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]),
    )
    upcoming_result = await db.execute(select(func.count()).select_from(upcoming_query.subquery()))
    upcoming = upcoming_result.scalar()

    # Past appointments (completed)
    past_query = base_query.where(Appointment.status == AppointmentStatus.COMPLETED)
    past_result = await db.execute(select(func.count()).select_from(past_query.subquery()))
    past = past_result.scalar()

    # No-shows
    noshow_query = base_query.where(Appointment.status == AppointmentStatus.NO_SHOW)
    noshow_result = await db.execute(select(func.count()).select_from(noshow_query.subquery()))
    no_shows = noshow_result.scalar()

    return AppointmentStatisticsResponse(
        total=total,
        by_status=by_status,
        by_type=by_type,
        by_doctor=by_doctor,
        upcoming_30_days=upcoming,
        completed=past,
        no_shows=no_shows,
    )


@router.get(
    "/appointments/{appointment_id}",
    response_model=AppointmentWithPrescriptionsResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_appointment(
    appointment_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AppointmentWithPrescriptionsResponse:
    """Get a specific appointment with prescriptions."""
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Appointment)
        .options(selectinload(Appointment.prescriptions))
        .where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )

    member = await auth_service.check_family_member_access(
        appointment.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this appointment",
        )

    # Get doctor
    doctor_result = await db.execute(
        select(Doctor).where(Doctor.id == appointment.doctor_id)
    )
    doctor = doctor_result.scalar_one_or_none()

    # Get prescriptions (already loaded via selectinload)
    prescriptions = appointment.prescriptions

    response = AppointmentWithPrescriptionsResponse.model_validate(appointment)
    if doctor:
        response.doctor = DoctorResponse.model_validate(doctor)
    response.prescriptions = [AppointmentPrescriptionResponse.model_validate(rx) for rx in prescriptions]

    return response


@router.put(
    "/appointments/{appointment_id}",
    response_model=AppointmentResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_appointment(
    request: Request,
    appointment_id: int,
    data: AppointmentUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AppointmentResponse:
    """Update an appointment."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )

    member = await auth_service.check_family_member_access(
        appointment.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this appointment",
        )

    update_data = data.model_dump(exclude_unset=True)

    schedule_fields = {"doctor_id", "scheduled_at", "duration_minutes", "appointment_type"}
    if schedule_fields.intersection(update_data):
        target_doctor_id = update_data.get("doctor_id", appointment.doctor_id)
        target_scheduled_at = update_data.get("scheduled_at", appointment.appointment_date)
        target_duration = update_data.get("duration_minutes", appointment.duration_minutes)
        target_type = update_data.get("appointment_type", appointment.appointment_type)
        if target_scheduled_at is None or target_duration is None or target_type is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Appointment time, duration, and type cannot be empty",
            )
        await _validate_doctor_appointment_slot(
            db=db,
            user_id=current_user.id,
            doctor_id=target_doctor_id,
            scheduled_at=target_scheduled_at,
            duration_minutes=target_duration,
            appointment_type=target_type,
        )

        target_start_naive = target_scheduled_at.replace(tzinfo=None)
        target_end_naive = target_start_naive + timedelta(minutes=target_duration)
        await db.execute(select(Doctor.id).where(Doctor.id == target_doctor_id).with_for_update())
        conflicts_result = await db.execute(
            select(Appointment).where(
                Appointment.id != appointment.id,
                Appointment.doctor_id == target_doctor_id,
                Appointment.is_deleted == False,
                Appointment.status.in_([AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]),
                Appointment.appointment_date < target_end_naive,
            )
        )
        for existing in conflicts_result.scalars().all():
            existing_start = existing.appointment_date.replace(tzinfo=None)
            existing_end = existing_start + timedelta(minutes=existing.duration_minutes)
            if existing_end > target_start_naive:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Doctor already has an appointment at this time")

    # Map scheduled_at to appointment_date
    if "scheduled_at" in update_data:
        update_data["appointment_date"] = update_data.pop("scheduled_at")

    # Handle status changes
    if "status" in update_data:
        new_status = update_data["status"]
        old_status = appointment.status

        # Define valid status transitions
        valid_transitions = {
            AppointmentStatus.REQUESTED: [AppointmentStatus.SCHEDULED, AppointmentStatus.CANCELLED],
            AppointmentStatus.SCHEDULED: [AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED, AppointmentStatus.REQUESTED],
            AppointmentStatus.CONFIRMED: [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW, AppointmentStatus.SCHEDULED],
            AppointmentStatus.COMPLETED: [AppointmentStatus.CANCELLED],  # Allow cancellation after completion for corrections
            AppointmentStatus.CANCELLED: [AppointmentStatus.REQUESTED],  # Allow reopening
            AppointmentStatus.NO_SHOW: [AppointmentStatus.CANCELLED, AppointmentStatus.REQUESTED],
        }

        if new_status not in valid_transitions.get(old_status, []):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status transition from {old_status.value} to {new_status.value}. Valid transitions: {[s.value for s in valid_transitions.get(old_status, [])]}",
            )

        if new_status == AppointmentStatus.CONFIRMED and old_status in [AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED]:
            appointment.confirmed_at = datetime.utcnow()
        elif new_status == AppointmentStatus.COMPLETED and old_status != AppointmentStatus.COMPLETED:
            appointment.completed_at = datetime.utcnow()
        elif new_status == AppointmentStatus.CANCELLED and old_status != AppointmentStatus.CANCELLED:
            appointment.cancelled_at = datetime.utcnow()
            if "cancellation_reason" in update_data:
                appointment.cancellation_reason = update_data["cancellation_reason"]

    for field, value in update_data.items():
        if field not in ["cancellation_reason"]:  # Handled above
            setattr(appointment, field, value)

    appointment.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(appointment)

    audit_logger.log(
        user_id=current_user.id,
        action="update_appointment",
        resource_type="appointment",
        resource_id=appointment_id,
        ip_address=ip,
        user_agent=user_agent,
        details={"new_status": data.status.value if data.status else None},
        success=True,
    )

    logger.info("Appointment updated", user_id=current_user.id, appointment_id=appointment_id, ip=ip)
    return AppointmentResponse.model_validate(appointment)


@router.delete(
    "/appointments/{appointment_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_appointment(
    request: Request,
    appointment_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete an appointment (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )

    member = await auth_service.check_family_member_access(
        appointment.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this appointment",
        )

    appointment.is_deleted = True
    appointment.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_appointment",
        resource_type="appointment",
        resource_id=appointment_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Appointment deleted", user_id=current_user.id, appointment_id=appointment_id, ip=ip)
    return MessageResponse(message="Appointment deleted successfully")


# Appointment Prescription Endpoints
@router.post(
    "/appointments/{appointment_id}/prescriptions",
    response_model=AppointmentPrescriptionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Appointment not found"}, 422: {"description": "Validation error"}},
)
async def create_appointment_prescription(
    request: Request,
    appointment_id: int,
    data: AppointmentPrescriptionCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AppointmentPrescriptionResponse:
    """Add a prescription to an appointment."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()

    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )

    member = await auth_service.check_family_member_access(
        appointment.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to add prescriptions to this appointment",
        )

    if data.appointment_id != appointment_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Appointment ID mismatch",
        )

    prescription = AppointmentPrescription(
        prescribed_by_user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(prescription)
    await db.commit()
    await db.refresh(prescription)

    audit_logger.log(
        user_id=current_user.id,
        action="create_appointment_prescription",
        resource_type="appointment_prescription",
        resource_id=prescription.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"appointment_id": appointment_id, "medication": data.medication_name},
        success=True,
    )

    logger.info("Prescription added", user_id=current_user.id, prescription_id=prescription.id, ip=ip)
    return AppointmentPrescriptionResponse.model_validate(prescription)


# Doctor Availability Endpoints
@router.post(
    "/appointments/doctors/{doctor_id}/availability",
    response_model=DoctorAvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Doctor not found"}, 422: {"description": "Validation error"}},
)
async def create_doctor_availability(
    request: Request,
    doctor_id: int,
    data: DoctorAvailabilityCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DoctorAvailabilityResponse:
    """Create a doctor availability schedule entry."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    availability = DoctorAvailability(
        doctor_id=doctor_id,
        **data.model_dump(),
    )
    db.add(availability)
    await db.commit()
    await db.refresh(availability)

    audit_logger.log(
        user_id=current_user.id,
        action="create_doctor_availability",
        resource_type="doctor_availability",
        resource_id=availability.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"doctor_id": doctor_id, "day_of_week": data.day_of_week},
        success=True,
    )

    logger.info("Doctor availability created", user_id=current_user.id, availability_id=availability.id, ip=ip)
    return DoctorAvailabilityResponse.model_validate(availability)


@router.get(
    "/appointments/doctors/{doctor_id}/availability",
    response_model=List[DoctorAvailabilityResponse],
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Doctor not found"}},
)
async def list_doctor_availability(
    doctor_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
    is_active: Optional[bool] = True,
) -> List[DoctorAvailabilityResponse]:
    """List doctor availability schedule."""
    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    query = select(DoctorAvailability).where(DoctorAvailability.doctor_id == doctor_id)

    if is_active is not None:
        query = query.where(DoctorAvailability.is_active == is_active)

    query = query.where(DoctorAvailability.is_deleted == False)
    query = query.order_by(DoctorAvailability.day_of_week, DoctorAvailability.start_time)

    result = await db.execute(query)
    availability = result.scalars().all()
    return [DoctorAvailabilityResponse.model_validate(a) for a in availability]


@router.put(
    "/appointments/doctors/{doctor_id}/availability/{availability_id}",
    response_model=DoctorAvailabilityResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_doctor_availability(
    request: Request,
    doctor_id: int,
    availability_id: int,
    data: DoctorAvailabilityUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DoctorAvailabilityResponse:
    """Update a doctor availability schedule entry."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(DoctorAvailability).where(
            DoctorAvailability.id == availability_id,
            DoctorAvailability.doctor_id == doctor_id,
        )
    )
    availability = result.scalar_one_or_none()

    if not availability:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(availability, field, value)

    availability.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(availability)

    audit_logger.log(
        user_id=current_user.id,
        action="update_doctor_availability",
        resource_type="doctor_availability",
        resource_id=availability_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Doctor availability updated", user_id=current_user.id, availability_id=availability_id, ip=ip)
    return DoctorAvailabilityResponse.model_validate(availability)


@router.delete(
    "/appointments/doctors/{doctor_id}/availability/{availability_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}},
)
async def delete_doctor_availability(
    request: Request,
    doctor_id: int,
    availability_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a doctor availability schedule entry (soft delete)."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(DoctorAvailability).where(
            DoctorAvailability.id == availability_id,
            DoctorAvailability.doctor_id == doctor_id,
        )
    )
    availability = result.scalar_one_or_none()

    if not availability:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability not found",
        )

    availability.is_deleted = True
    availability.deleted_at = datetime.utcnow()
    availability.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_doctor_availability",
        resource_type="doctor_availability",
        resource_id=availability_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Doctor availability deleted", user_id=current_user.id, availability_id=availability_id, ip=ip)
    return MessageResponse(message="Doctor availability deleted successfully")


# Doctor Availability Exceptions Endpoints
@router.post(
    "/appointments/doctors/{doctor_id}/availability/exceptions",
    response_model=DoctorAvailabilityExceptionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Doctor not found"}, 422: {"description": "Validation error"}},
)
async def create_doctor_availability_exception(
    request: Request,
    doctor_id: int,
    data: DoctorAvailabilityExceptionCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DoctorAvailabilityExceptionResponse:
    """Create a doctor availability exception (holiday, break, different hours)."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Verify availability_id if provided
    if data.availability_id:
        avail_result = await db.execute(
            select(DoctorAvailability).where(
                DoctorAvailability.id == data.availability_id,
                DoctorAvailability.doctor_id == doctor_id,
            )
        )
        if not avail_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Availability not found",
            )

    exception = DoctorAvailabilityException(
        doctor_id=doctor_id,
        **data.model_dump(),
    )
    db.add(exception)
    await db.commit()
    await db.refresh(exception)

    audit_logger.log(
        user_id=current_user.id,
        action="create_doctor_availability_exception",
        resource_type="doctor_availability_exception",
        resource_id=exception.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"doctor_id": doctor_id, "exception_date": data.exception_date.isoformat(), "exception_type": data.exception_type},
        success=True,
    )

    logger.info("Doctor availability exception created", user_id=current_user.id, exception_id=exception.id, ip=ip)
    return DoctorAvailabilityExceptionResponse.model_validate(exception)


@router.get(
    "/appointments/doctors/{doctor_id}/availability/exceptions",
    response_model=List[DoctorAvailabilityExceptionResponse],
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Doctor not found"}},
)
async def list_doctor_availability_exceptions(
    doctor_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    is_active: Optional[bool] = True,
) -> List[DoctorAvailabilityExceptionResponse]:
    """List doctor availability exceptions."""
    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    query = select(DoctorAvailabilityException).where(DoctorAvailabilityException.doctor_id == doctor_id)

    if start_date:
        query = query.where(DoctorAvailabilityException.exception_date >= start_date)
    if end_date:
        query = query.where(DoctorAvailabilityException.exception_date <= end_date)
    if is_active is not None:
        query = query.where(DoctorAvailabilityException.is_active == is_active)

    query = query.where(DoctorAvailabilityException.is_deleted == False)
    query = query.order_by(DoctorAvailabilityException.exception_date)

    result = await db.execute(query)
    exceptions = result.scalars().all()
    return [DoctorAvailabilityExceptionResponse.model_validate(e) for e in exceptions]


@router.delete(
    "/appointments/doctors/{doctor_id}/availability/exceptions/{exception_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Not found"}},
)
async def delete_doctor_availability_exception(
    request: Request,
    doctor_id: int,
    exception_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a doctor availability exception (soft delete)."""
    ip, user_agent = await get_client_info(request)

    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    result = await db.execute(
        select(DoctorAvailabilityException).where(
            DoctorAvailabilityException.id == exception_id,
            DoctorAvailabilityException.doctor_id == doctor_id,
        )
    )
    exception = result.scalar_one_or_none()

    if not exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found",
        )

    exception.is_deleted = True
    exception.deleted_at = datetime.utcnow()
    exception.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_doctor_availability_exception",
        resource_type="doctor_availability_exception",
        resource_id=exception_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Doctor availability exception deleted", user_id=current_user.id, exception_id=exception_id, ip=ip)
    return MessageResponse(message="Doctor availability exception deleted successfully")


# Get available time slots for booking
@router.get(
    "/appointments/doctors/{doctor_id}/availability/slots",
    response_model=List[TimeSlot],
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Doctor not found"}},
)
async def get_doctor_availability_slots(
    doctor_id: int,
    date: datetime = Query(..., description="Date to get available slots for"),
    appointment_type: Optional[str] = Query(None, description="Filter by appointment type"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[TimeSlot]:
    """Get available time slots for a doctor on a specific date."""
    has_access = await auth_service.check_doctor_access(doctor_id, current_user)
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Get day of week (0=Monday, 6=Sunday)
    day_of_week = date.weekday()

    # Get recurring availability for this day
    query = select(DoctorAvailability).where(
        DoctorAvailability.doctor_id == doctor_id,
        DoctorAvailability.day_of_week == day_of_week,
        DoctorAvailability.is_active == True,
        DoctorAvailability.is_deleted == False,
    )

    if appointment_type:
        query = query.where(DoctorAvailability.appointment_type == appointment_type)

    # Filter by effective dates
    query = query.where(
        (DoctorAvailability.effective_from.is_(None)) | (DoctorAvailability.effective_from <= date.date())
    ).where(
        (DoctorAvailability.effective_until.is_(None)) | (DoctorAvailability.effective_until >= date.date())
    )

    result = await db.execute(query)
    availability_list = result.scalars().all()

    if not availability_list:
        return []

    # Check for exceptions on this date
    exception_query = select(DoctorAvailabilityException).where(
        DoctorAvailabilityException.doctor_id == doctor_id,
        DoctorAvailabilityException.exception_date == date.date(),
        DoctorAvailabilityException.is_active == True,
        DoctorAvailabilityException.is_deleted == False,
    )
    exception_result = await db.execute(exception_query)
    exceptions = exception_result.scalars().all()

    # Get existing appointments for this doctor on this date
    start_of_day = datetime.combine(date.date(), datetime.min.time()).replace(tzinfo=date.tzinfo)
    end_of_day = datetime.combine(date.date(), datetime.max.time()).replace(tzinfo=date.tzinfo)

    appt_query = select(Appointment).where(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date >= start_of_day,
        Appointment.appointment_date <= end_of_day,
        Appointment.is_deleted == False,
        Appointment.status.in_([AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]),
    )
    appt_result = await db.execute(appt_query)
    existing_appointments = appt_result.scalars().all()

    # Build time slots
    slots = []
    for avail in availability_list:
        # Check if this availability has an exception
        exception = next((e for e in exceptions if e.availability_id in (None, avail.id)), None)

        if exception and exception.exception_type == "unavailable":
            continue  # Skip this availability entirely

        if exception and exception.exception_type == "different_hours":
            start_time = exception.start_time or avail.start_time
            end_time = exception.end_time or avail.end_time
        else:
            start_time = avail.start_time
            end_time = avail.end_time

        # Generate slots
        current = datetime.combine(date.date(), start_time).replace(tzinfo=date.tzinfo)
        end = datetime.combine(date.date(), end_time).replace(tzinfo=date.tzinfo)
        interval = timedelta(minutes=avail.slot_interval_minutes)
        duration = timedelta(minutes=avail.duration_minutes)

        while current + duration <= end:
            slot_end = current + duration

            # Check if slot conflicts with existing appointment
            conflict = False
            for appt in existing_appointments:
                appt_start = appt.appointment_date
                appt_end = appt_start + timedelta(minutes=appt.duration_minutes)
                if current < appt_end and slot_end > appt_start:
                    conflict = True
                    break

            slots.append(TimeSlot(
                start=current,
                end=slot_end,
                available=not conflict
            ))

            current += interval

    return slots


# Double-booking prevention in create_appointment
# This is already handled by checking existing appointments in get_doctor_availability_slots
# But we also need to add a database-level check in create_appointment

from datetime import timedelta