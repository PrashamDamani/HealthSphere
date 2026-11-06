"""
HealthSphere 2.0 - Emergency API Router
Endpoints for emergency contacts, medical ID, and SOS events.
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent, EmergencyAccessLog
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.emergency import (
    EmergencyEventStatus,
    EmergencyContactCreate,
    EmergencyContactUpdate,
    EmergencyContactResponse,
    EmergencyMedicalIdCreate,
    EmergencyMedicalIdUpdate,
    EmergencyMedicalIdResponse,
    EmergencyEventCreate,
    EmergencyEventUpdate,
    EmergencyEventResponse,
    EmergencyAccessLogResponse,
    EmergencySOSResponse,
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
router = APIRouter(tags=["Emergency"])


# Emergency Contact Endpoints
@router.post(
    "/contacts",
    response_model=EmergencyContactResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_emergency_contact(
    request: Request,
    data: EmergencyContactCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyContactResponse:
    """Create a new emergency contact."""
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
            detail="Access denied to create emergency contacts for this family member",
        )

    contact = EmergencyContact(
        user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(contact)
    await db.commit()
    await db.refresh(contact)

    audit_logger.log(
        user_id=current_user.id,
        action="create_emergency_contact",
        resource_type="emergency_contact",
        resource_id=contact.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "name": data.name},
        success=True,
    )

    logger.info("Emergency contact created", user_id=current_user.id, contact_id=contact.id, ip=ip)
    return EmergencyContactResponse.model_validate(contact)


@router.get(
    "/contacts",
    response_model=List[EmergencyContactResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_emergency_contacts(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    include_deleted: bool = False,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[EmergencyContactResponse]:
    """List emergency contacts."""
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
                detail="Access denied to this family member's emergency contacts",
            )

    query = select(EmergencyContact).where(EmergencyContact.user_id == current_user.id)

    if family_member_id:
        query = query.where(EmergencyContact.family_member_id == family_member_id)

    if not include_deleted:
        query = query.where(EmergencyContact.is_deleted == False)

    query = query.order_by(EmergencyContact.priority_order, EmergencyContact.created_at)
    result = await db.execute(query)
    contacts = result.scalars().all()
    return [EmergencyContactResponse.model_validate(c) for c in contacts]


@router.get(
    "/contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_emergency_contact(
    contact_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyContactResponse:
    """Get a specific emergency contact."""
    result = await db.execute(
        select(EmergencyContact).where(EmergencyContact.id == contact_id)
    )
    contact = result.scalar_one_or_none()

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact not found",
        )

    member = await auth_service.check_family_member_access(
        contact.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this emergency contact",
        )

    return EmergencyContactResponse.model_validate(contact)


@router.put(
    "/contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_emergency_contact(
    request: Request,
    contact_id: int,
    data: EmergencyContactUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyContactResponse:
    """Update an emergency contact."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(EmergencyContact).where(EmergencyContact.id == contact_id)
    )
    contact = result.scalar_one_or_none()

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact not found",
        )

    member = await auth_service.check_family_member_access(
        contact.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this emergency contact",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(contact, field, value)

    contact.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(contact)

    audit_logger.log(
        user_id=current_user.id,
        action="update_emergency_contact",
        resource_type="emergency_contact",
        resource_id=contact_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Emergency contact updated", user_id=current_user.id, contact_id=contact_id, ip=ip)
    return EmergencyContactResponse.model_validate(contact)


@router.delete(
    "/contacts/{contact_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_emergency_contact(
    request: Request,
    contact_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete an emergency contact (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(EmergencyContact).where(EmergencyContact.id == contact_id)
    )
    contact = result.scalar_one_or_none()

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact not found",
        )

    member = await auth_service.check_family_member_access(
        contact.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this emergency contact",
        )

    contact.is_deleted = True
    contact.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_emergency_contact",
        resource_type="emergency_contact",
        resource_id=contact_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Emergency contact deleted", user_id=current_user.id, contact_id=contact_id, ip=ip)
    return MessageResponse(message="Emergency contact deleted successfully")


# Emergency Medical ID Endpoints
@router.post(
    "/medical-id",
    response_model=EmergencyMedicalIdResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_emergency_medical_id(
    request: Request,
    data: EmergencyMedicalIdCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyMedicalIdResponse:
    """Create or update emergency medical ID."""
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
            detail="Access denied to create medical ID for this family member",
        )

    # Check if medical ID already exists for this member
    existing_result = await db.execute(
        select(EmergencyMedicalId).where(
            EmergencyMedicalId.family_member_id == data.family_member_id,
            EmergencyMedicalId.is_deleted == False,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Medical ID already exists for this family member. Use PUT to update.",
        )

    medical_id = EmergencyMedicalId(
        user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(medical_id)
    await db.commit()
    await db.refresh(medical_id)

    audit_logger.log(
        user_id=current_user.id,
        action="create_emergency_medical_id",
        resource_type="emergency_medical_id",
        resource_id=medical_id.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id},
        success=True,
    )

    logger.info("Emergency medical ID created", user_id=current_user.id, medical_id_id=medical_id.id, ip=ip)
    return EmergencyMedicalIdResponse.model_validate(medical_id)


@router.get(
    "/medical-id/{family_member_id}",
    response_model=Optional[EmergencyMedicalIdResponse],
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Family member not found"}},
)
async def get_emergency_medical_id(
    family_member_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> Optional[EmergencyMedicalIdResponse]:
    """Get the medical ID for a family member; return null when none exists."""
    # Authorize before checking whether an ID exists so a missing record does not
    # bypass family-member access checks or reveal another member's record state.
    member = await auth_service.check_family_member_access(
        family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        member_result = await db.execute(
            select(FamilyMember).where(FamilyMember.id == family_member_id)
        )
        if member_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this medical ID",
        )

    result = await db.execute(
        select(EmergencyMedicalId).where(
            EmergencyMedicalId.family_member_id == family_member_id,
            EmergencyMedicalId.is_deleted == False,
        )
    )
    medical_id = result.scalar_one_or_none()
    return EmergencyMedicalIdResponse.model_validate(medical_id) if medical_id else None


@router.put(
    "/medical-id/{medical_id_id}",
    response_model=EmergencyMedicalIdResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_emergency_medical_id(
    request: Request,
    medical_id_id: int,
    data: EmergencyMedicalIdUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyMedicalIdResponse:
    """Update emergency medical ID."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(EmergencyMedicalId).where(EmergencyMedicalId.id == medical_id_id)
    )
    medical_id = result.scalar_one_or_none()

    if not medical_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency medical ID not found",
        )

    member = await auth_service.check_family_member_access(
        medical_id.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this medical ID",
        )

    update_data = data.model_dump(exclude_unset=True)

    # Handle blood group verification
    if "blood_group_verified" in update_data and update_data["blood_group_verified"]:
        if not medical_id.blood_group_verified:
            medical_id.blood_group_verified = True
            medical_id.blood_group_verified_at = datetime.utcnow()
            medical_id.blood_group_verified_by_user_id = current_user.id

    # Handle review tracking
    if update_data.get("is_active") is not None:
        medical_id.last_reviewed_at = datetime.utcnow()
        medical_id.reviewed_by_user_id = current_user.id

    for field, value in update_data.items():
        if field not in ["blood_group_verified", "is_active"]:
            setattr(medical_id, field, value)

    medical_id.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(medical_id)

    audit_logger.log(
        user_id=current_user.id,
        action="update_emergency_medical_id",
        resource_type="emergency_medical_id",
        resource_id=medical_id_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Emergency medical ID updated", user_id=current_user.id, medical_id_id=medical_id_id, ip=ip)
    return EmergencyMedicalIdResponse.model_validate(medical_id)


@router.delete(
    "/medical-id/{medical_id_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_emergency_medical_id(
    request: Request,
    medical_id_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete emergency medical ID (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(EmergencyMedicalId).where(EmergencyMedicalId.id == medical_id_id)
    )
    medical_id = result.scalar_one_or_none()

    if not medical_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency medical ID not found",
        )

    member = await auth_service.check_family_member_access(
        medical_id.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this medical ID",
        )

    medical_id.is_deleted = True
    medical_id.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_emergency_medical_id",
        resource_type="emergency_medical_id",
        resource_id=medical_id_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Emergency medical ID deleted", user_id=current_user.id, medical_id_id=medical_id_id, ip=ip)
    return MessageResponse(message="Emergency medical ID deleted successfully")


# Emergency Event (SOS) Endpoints
@router.post(
    "/sos",
    response_model=EmergencyEventResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def trigger_sos(
    request: Request,
    data: EmergencyEventCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyEventResponse:
    """Trigger an SOS emergency event."""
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
            detail="Access denied to trigger SOS for this family member",
        )

    event = EmergencyEvent(
        user_id=current_user.id,
        triggered_by_user_id=current_user.id,
        family_member_id=data.family_member_id,
        message=data.message,
        location=data.location,
        latitude=data.latitude,
        longitude=data.longitude,
        location_accuracy=data.location_accuracy,
        status=EmergencyEventStatus.ACTIVE,
        created_at=datetime.utcnow(),
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    # TODO: Notify emergency contacts asynchronously
    # await notify_emergency_contacts(event.id)

    audit_logger.log(
        user_id=current_user.id,
        action="trigger_sos",
        resource_type="emergency_event",
        resource_id=event.id,
        ip_address=ip,
        user_agent=user_agent,
        details={
            "family_member_id": data.family_member_id,
            "location": data.location,
            "coordinates": f"{data.latitude},{data.longitude}" if data.latitude and data.longitude else None,
        },
        success=True,
    )

    logger.critical("SOS triggered", user_id=current_user.id, event_id=event.id, family_member_id=data.family_member_id, ip=ip)
    return EmergencyEventResponse.model_validate(event)


@router.get(
    "/events",
    response_model=List[EmergencyEventResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_emergency_events(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[EmergencyEventResponse]:
    """List emergency events."""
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
                detail="Access denied to this family member's emergency events",
            )

    query = select(EmergencyEvent).where(EmergencyEvent.triggered_by_user_id == current_user.id)

    if family_member_id:
        query = query.where(EmergencyEvent.family_member_id == family_member_id)

    if status_filter:
        query = query.where(EmergencyEvent.status == status_filter)

    query = query.order_by(EmergencyEvent.created_at.desc())
    result = await db.execute(query)
    events = result.scalars().all()
    return [EmergencyEventResponse.model_validate(e) for e in events]


@router.get(
    "/events/{event_id}",
    response_model=EmergencyEventResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_emergency_event(
    event_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyEventResponse:
    """Get a specific emergency event."""
    result = await db.execute(
        select(EmergencyEvent).where(EmergencyEvent.id == event_id)
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency event not found",
        )

    member = await auth_service.check_family_member_access(
        event.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this emergency event",
        )

    return EmergencyEventResponse.model_validate(event)


@router.put(
    "/events/{event_id}",
    response_model=EmergencyEventResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def resolve_emergency_event(
    request: Request,
    event_id: int,
    data: EmergencyEventUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> EmergencyEventResponse:
    """Resolve or update an emergency event."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(EmergencyEvent).where(EmergencyEvent.id == event_id)
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency event not found",
        )

    member = await auth_service.check_family_member_access(
        event.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this emergency event",
        )

    update_data = data.model_dump(exclude_unset=True)

    if "status" in update_data and update_data["status"] == EmergencyEventStatus.RESOLVED:
        event.resolved_at = datetime.utcnow()
        event.resolved_by_user_id = current_user.id

    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event)

    audit_logger.log(
        user_id=current_user.id,
        action="resolve_emergency_event",
        resource_type="emergency_event",
        resource_id=event_id,
        ip_address=ip,
        user_agent=user_agent,
        details={"new_status": data.status.value if data.status else None},
        success=True,
    )

    logger.info("Emergency event updated", user_id=current_user.id, event_id=event_id, ip=ip)
    return EmergencyEventResponse.model_validate(event)


@router.get(
    "/access-logs/{medical_id_id}",
    response_model=List[EmergencyAccessLogResponse],
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Medical ID not found"}},
)
async def get_emergency_access_logs(
    medical_id_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[EmergencyAccessLogResponse]:
    """Get access logs for an emergency medical ID."""
    result = await db.execute(
        select(EmergencyMedicalId).where(EmergencyMedicalId.id == medical_id_id)
    )
    medical_id = result.scalar_one_or_none()

    if not medical_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency medical ID not found",
        )

    member = await auth_service.check_family_member_access(
        medical_id.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this medical ID's access logs",
        )

    result = await db.execute(
        select(EmergencyAccessLog).where(
            EmergencyAccessLog.medical_id_id == medical_id_id,
        ).order_by(EmergencyAccessLog.accessed_at.desc())
    )
    logs = result.scalars().all()
    return [EmergencyAccessLogResponse.model_validate(l) for l in logs]