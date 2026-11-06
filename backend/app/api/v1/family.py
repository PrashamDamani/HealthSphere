"""
HealthSphere 2.0 - Family API Router
Endpoints for family member management and permissions.
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.family import FamilyMember, FamilyPermission
from app.models.user import User
from app.schemas.family import (
    FamilyMemberCreate,
    FamilyMemberUpdate,
    FamilyMemberResponse,
    FamilyPermissionCreate,
    FamilyPermissionUpdate,
    FamilyPermissionResponse,
    FamilyMemberWithPermissionsResponse,
    MessageResponse,
    PermissionType,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["Family Management"])


@router.post(
    "/members",
    response_model=FamilyMemberResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def create_family_member(
    request: Request,
    data: FamilyMemberCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FamilyMemberResponse:
    """Create a new family member."""
    ip, user_agent = await get_client_info(request)

    member = FamilyMember(
        user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(member)
    await db.flush()

    # Grant caretaker permission to the account owner in the same transaction.
    permission = FamilyPermission(
        family_member_id=member.id,
        granted_to_user_id=current_user.id,
        permission_type="caretaker",
        granted_by_user_id=current_user.id,
    )
    db.add(permission)
    await db.commit()
    await db.refresh(member)

    audit_logger.log(
        user_id=current_user.id,
        action="create_family_member",
        resource_type="family_member",
        resource_id=member.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Family member created", user_id=current_user.id, member_id=member.id, ip=ip)
    return FamilyMemberResponse.model_validate(member)


@router.get(
    "/members",
    response_model=List[FamilyMemberResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_family_members(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    include_inactive: bool = False,
) -> List[FamilyMemberResponse]:
    """List all family members for current user."""
    query = select(FamilyMember).where(FamilyMember.user_id == current_user.id)
    if not include_inactive:
        query = query.where(FamilyMember.is_active == True, FamilyMember.is_deleted == False)
    query = query.order_by(FamilyMember.created_at.desc())

    result = await db.execute(query)
    members = result.scalars().all()
    return [FamilyMemberResponse.model_validate(m) for m in members]


@router.get(
    "/members/{member_id}",
    response_model=FamilyMemberWithPermissionsResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Family member not found"}},
)
async def get_family_member(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FamilyMemberWithPermissionsResponse:
    """Get a specific family member with permissions."""
    result = await db.execute(
        select(FamilyMember)
        .options(selectinload(FamilyMember.permissions))
        .where(
            FamilyMember.id == member_id,
            FamilyMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Family member not found",
        )

    # Filter active permissions
    active_permissions = [p for p in member.permissions if p.is_active]

    response = FamilyMemberWithPermissionsResponse.model_validate(member)
    response.permissions = [FamilyPermissionResponse.model_validate(p) for p in active_permissions]
    return response


@router.patch(
    "/members/{member_id}",
    response_model=FamilyMemberResponse,
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Family member not found"},
        422: {"description": "Validation error"},
    },
)
async def update_family_member(
    request: Request,
    member_id: int,
    data: FamilyMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FamilyMemberResponse:
    """Update a family member."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Family member not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(member, field, value)

    member.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(member)

    audit_logger.log(
        user_id=current_user.id,
        action="update_family_member",
        resource_type="family_member",
        resource_id=member_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Family member updated", user_id=current_user.id, member_id=member_id, ip=ip)
    return FamilyMemberResponse.model_validate(member)


@router.delete(
    "/members/{member_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Family member not found"}},
)
async def delete_family_member(
    request: Request,
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Delete a family member (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Family member not found",
        )

    member.is_deleted = True
    member.deleted_at = datetime.utcnow()
    member.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_family_member",
        resource_type="family_member",
        resource_id=member_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Family member deleted", user_id=current_user.id, member_id=member_id, ip=ip)
    return MessageResponse(message="Family member deleted successfully")


@router.post(
    "/permissions",
    response_model=FamilyPermissionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def grant_permission(
    request: Request,
    data: FamilyPermissionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FamilyPermissionResponse:
    """Grant permission to a user for a family member."""
    ip, user_agent = await get_client_info(request)

    # Verify member belongs to current user
    member_result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == data.family_member_id,
            FamilyMember.user_id == current_user.id,
        )
    )
    member = member_result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Family member not found",
        )

    # Verify target user exists
    target_result = await db.execute(
        select(User).where(User.id == data.target_user_id)
    )
    target_user = target_result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user not found",
        )

    # Check if permission already exists
    existing_result = await db.execute(
        select(FamilyPermission).where(
            FamilyPermission.family_member_id == data.family_member_id,
            FamilyPermission.target_user_id == data.target_user_id,
            FamilyPermission.permission_type == data.permission_type,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Permission already exists",
            )
        # Reactivate if previously revoked
        existing.is_active = True
        existing.revoked_at = None
        existing.granted_by_user_id = current_user.id
        await db.commit()
        await db.refresh(existing)
        return FamilyPermissionResponse.model_validate(existing)

    permission = FamilyPermission(
        family_member_id=data.family_member_id,
        target_user_id=data.target_user_id,
        permission_type=data.permission_type,
        granted_by_user_id=current_user.id,
    )
    db.add(permission)
    await db.commit()
    await db.refresh(permission)

    audit_logger.log(
        user_id=current_user.id,
        action="grant_permission",
        resource_type="family_permission",
        resource_id=permission.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "target_user_id": data.target_user_id, "type": data.permission_type},
        success=True,
    )

    logger.info("Permission granted", user_id=current_user.id, family_member_id=data.family_member_id, target_user_id=data.target_user_id, ip=ip)
    return FamilyPermissionResponse.model_validate(permission)


@router.get(
    "/permissions/{member_id}",
    response_model=List[FamilyPermissionResponse],
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Family member not found"}},
)
async def list_permissions(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[FamilyPermissionResponse]:
    """List all permissions for a family member."""
    # Verify member belongs to current user
    member_result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.user_id == current_user.id,
        )
    )
    member = member_result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Family member not found",
        )

    result = await db.execute(
        select(FamilyPermission).where(
            FamilyPermission.family_member_id == member_id,
            FamilyPermission.is_active == True,
        )
    )
    permissions = result.scalars().all()
    return [FamilyPermissionResponse.model_validate(p) for p in permissions]


@router.delete(
    "/permissions/{permission_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Permission not found"}},
)
async def revoke_permission(
    request: Request,
    permission_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke a permission."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(FamilyPermission).where(
            FamilyPermission.id == permission_id,
            FamilyPermission.granted_by_user_id == current_user.id,
        )
    )
    permission = result.scalar_one_or_none()

    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found or you don't have authority to revoke it",
        )

    permission.is_active = False
    permission.revoked_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="revoke_permission",
        resource_type="family_permission",
        resource_id=permission_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Permission revoked", user_id=current_user.id, permission_id=permission_id, ip=ip)
    return MessageResponse(message="Permission revoked successfully")


# Family dashboard aggregate endpoint
# Family Dashboard
@router.get(
    "/dashboard",
    response_model=dict,
    responses={401: {"description": "Unauthorized"}},
)
async def get_family_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get family dashboard with members and upcoming appointments."""
    from datetime import datetime, timedelta
    from app.models.appointment import Appointment, AppointmentStatus

    # Get family members
    member_result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.user_id == current_user.id,
            FamilyMember.is_active == True,
            FamilyMember.is_deleted == False,
        )
    )
    members = member_result.scalars().all()

    # Get upcoming appointments for all family members
    member_ids = [m.id for m in members]
    upcoming_appointments = []
    if member_ids:
        appt_result = await db.execute(
            select(Appointment).where(
                Appointment.family_member_id.in_(member_ids),
                Appointment.appointment_date >= datetime.utcnow(),
                Appointment.status.in_([AppointmentStatus.REQUESTED, AppointmentStatus.SCHEDULED, AppointmentStatus.CONFIRMED]),
                Appointment.is_deleted == False,
            ).order_by(Appointment.appointment_date.asc()).limit(10)
        )
        appointments = appt_result.scalars().all()
        for appt in appointments:
            member = next((m for m in members if m.id == appt.family_member_id), None)
            upcoming_appointments.append({
                "id": appt.id,
                "family_member_id": appt.family_member_id,
                "family_member_name": member.name if member else "Unknown",
                "doctor_id": appt.doctor_id,
                "appointment_type": appt.appointment_type,
                "scheduled_at": appt.appointment_date.isoformat(),
                "status": appt.status.value,
                "reason": appt.reason,
            })

    return {
        "members": [
            {
                "id": m.id,
                "name": m.name,
                "family_relationship": m.family_relationship,
                "date_of_birth": m.date_of_birth.isoformat() if m.date_of_birth else None,
                "gender": m.gender,
                "avatar_color": m.avatar_color,
            }
            for m in members
        ],
        "upcoming_appointments": upcoming_appointments,
    }


