"""
HealthSphere 2.0 - User API Router
Endpoints for user profile management and account settings.
"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status, UploadFile, File
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash
from app.models.user import User, UserSession, LoginHistory, UserProfile
from app.schemas.user import (
    UserProfileResponse,
    UserProfileUpdate,
    ChangePasswordRequest,
    UserSessionResponse,
    UserSessionListResponse,
    LoginHistoryResponse,
    UserListResponse,
    MessageResponse,
    UserSettingsResponse,
    UserSettingsUpdate,
    DeleteAccountRequest,
)
from app.schemas.auth import UserResponse
from app.api.v1.auth import get_current_user, get_client_info
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["User Management"])
settings = get_settings()


def _profile_response(user: User) -> UserProfileResponse:
    profile = user.profile
    return UserProfileResponse.model_validate({
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "phone": user.phone,
        "role": user.role,
        "is_verified": user.is_verified,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "date_of_birth": profile.date_of_birth if profile else None,
        "gender": profile.sex if profile else None,
        "blood_group": profile.blood_group if profile else None,
        "height_cm": profile.height_cm if profile else None,
        "weight_kg": profile.weight_kg if profile else None,
        "preferred_language": profile.preferred_language if profile else "en",
        "timezone": profile.timezone if profile else "UTC",
    })


def _apply_profile_update(user: User, update_data: dict) -> None:
    profile_fields = {
        "date_of_birth": "date_of_birth",
        "gender": "sex",
        "blood_group": "blood_group",
        "height_cm": "height_cm",
        "weight_kg": "weight_kg",
        "preferred_language": "preferred_language",
        "timezone": "timezone",
    }
    if "name" in update_data:
        user.name = update_data.pop("name")
    if "phone" in update_data:
        user.phone = update_data.pop("phone")
    if profile_fields.keys() & update_data.keys():
        if user.profile is None:
            user.profile = UserProfile(user_id=user.id)
        for request_field, model_field in profile_fields.items():
            if request_field in update_data:
                setattr(user.profile, model_field, update_data[request_field])
        user.profile.updated_at = datetime.utcnow()



@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Get current user's basic info."""
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserProfileResponse,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def update_me(
    request: Request,
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    """Update current user's profile (alias for /profile)."""
    ip, user_agent = await get_client_info(request)

    update_data = data.model_dump(exclude_unset=True)
    _apply_profile_update(current_user, update_data)
    current_user.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(current_user)
    if current_user.profile:
        await db.refresh(current_user.profile)

    audit_logger.log(
        user_id=current_user.id,
        action="update_profile",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Profile updated via /me", user_id=current_user.id, ip=ip)
    return _profile_response(current_user)


@router.get(
    "/me/settings",
    response_model=UserSettingsResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_settings(
    current_user: User = Depends(get_current_user),
) -> UserSettingsResponse:
    """Get current user's settings."""
    # Return default settings for now - could be stored in user profile or separate table
    return UserSettingsResponse(
        timezone=current_user.profile.timezone if current_user.profile else "UTC",
        language=current_user.profile.preferred_language if current_user.profile else "en",
    )


@router.patch(
    "/me/settings",
    response_model=UserSettingsResponse,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def update_settings(
    request: Request,
    data: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserSettingsResponse:
    """Update current user's settings."""
    ip, user_agent = await get_client_info(request)

    if current_user.profile:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "language":
                setattr(current_user.profile, "preferred_language", value)
            else:
                setattr(current_user.profile, field, value)

        current_user.profile.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(current_user.profile)

    audit_logger.log(
        user_id=current_user.id,
        action="update_settings",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Settings updated", user_id=current_user.id, ip=ip)
    return UserSettingsResponse(
        timezone=current_user.profile.timezone if current_user.profile else "UTC",
        language=current_user.profile.preferred_language if current_user.profile else "en",
    )


@router.post(
    "/me/password",
    response_model=MessageResponse,
    responses={
        400: {"description": "Current password incorrect or password mismatch"},
        401: {"description": "Unauthorized"},
        422: {"description": "Validation error"},
    },
)
async def change_password_me(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Change current user's password (alias for /change-password)."""
    ip, user_agent = await get_client_info(request)

    # Parse request body manually to handle validation
    body = await request.json()

    # Validate required fields
    current_password = body.get("current_password")
    new_password = body.get("new_password")
    confirm_password = body.get("confirm_password")

    if not current_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="current_password is required",
        )
    if not new_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="new_password is required",
        )

    # Validate password strength (same as schema)
    if len(new_password) < 11:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 11 characters",
        )
    if not any(c.isupper() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain at least one uppercase letter",
        )
    if not any(c.islower() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain at least one lowercase letter",
        )
    if not any(c.isdigit() for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain at least one digit",
        )
    if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in new_password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain at least one special character",
        )

    # Verify current password
    if not verify_password(current_password, current_user.password_hash):
        audit_logger.log(
            user_id=current_user.id,
            action="change_password",
            resource_type="user",
            resource_id=current_user.id,
            ip_address=ip,
            user_agent=user_agent,
            success=False,
            details={"reason": "incorrect_current_password"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Verify confirm_password matches new_password (if provided)
    if confirm_password is not None and confirm_password != new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password confirmation does not match",
        )

    # Update password
    current_user.password_hash = get_password_hash(new_password)
    current_user.updated_at = datetime.utcnow()

    # Revoke all sessions except current (optional - for security)
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="change_password",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Password changed via /me/password", user_id=current_user.id, ip=ip)
    return MessageResponse(message="Password changed successfully")


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_profile(
    current_user: User = Depends(get_current_user),
) -> UserProfileResponse:
    """Get current user's account and extended profile fields."""
    return _profile_response(current_user)


@router.put(
    "/profile",
    response_model=UserProfileResponse,
    responses={401: {"description": "Unauthorized"}, 422: {"description": "Validation error"}},
)
async def update_profile(
    request: Request,
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    """Update current user's profile."""
    ip, user_agent = await get_client_info(request)

    update_data = data.model_dump(exclude_unset=True)
    _apply_profile_update(current_user, update_data)
    current_user.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(current_user)
    if current_user.profile:
        await db.refresh(current_user.profile)

    audit_logger.log(
        user_id=current_user.id,
        action="update_profile",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Profile updated", user_id=current_user.id, ip=ip)
    return _profile_response(current_user)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    responses={
        400: {"description": "Current password incorrect"},
        401: {"description": "Unauthorized"},
        422: {"description": "Validation error"},
    },
)
async def change_password(
    request: Request,
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Change current user's password."""
    ip, user_agent = await get_client_info(request)

    # Verify current password
    if not verify_password(data.current_password, current_user.password_hash):
        audit_logger.log_security_event(
            user_id=current_user.id,
            event_type="password_change_failed",
            ip_address=ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Hash new password
    current_user.password_hash = get_password_hash(data.new_password)
    current_user.failed_login_attempts = 0
    current_user.locked_until = None
    await db.commit()

    # Invalidate all other sessions
    sessions_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.is_active == True,
        )
    )
    sessions = sessions_result.scalars().all()
    for session in sessions:
        session.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="change_password",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Password changed", user_id=current_user.id, ip=ip)
    return MessageResponse(message="Password changed successfully. Please log in again.")


@router.get(
    "/me/sessions",
    response_model=UserSessionListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    per_page: int = 20,
) -> UserSessionListResponse:
    """Get all active sessions for current user with pagination."""
    from sqlalchemy import func

    query = select(UserSession).where(
        UserSession.user_id == current_user.id,
        UserSession.is_active == True,
    ).order_by(UserSession.last_used_at.desc())

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    sessions = result.scalars().all()

    total_pages = (total + per_page - 1) // per_page if total > 0 else 0

    current_session_id = getattr(request, "state", None) and getattr(request.state, "current_session_id", None)
    return UserSessionListResponse(
        items=[
            UserSessionResponse.model_validate(session).model_copy(
                update={"current": session.id == current_session_id}
            )
            for session in sessions
        ],
        total=total,
        page=page,
        page_size=per_page,
        total_pages=total_pages,
    )


@router.delete(
    "/me/sessions",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def revoke_all_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke all sessions for current user."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.is_active == True,
        )
    )
    sessions = result.scalars().all()

    for session in sessions:
        session.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="revoke_all_sessions",
        resource_type="session",
        resource_id=str(current_user.id),
        ip_address=ip,
        user_agent=user_agent,
        success=True,
        details={"sessions_revoked": len(sessions)},
    )

    logger.info("All sessions revoked", user_id=current_user.id, count=len(sessions), ip=ip)
    return MessageResponse(message=f"Revoked {len(sessions)} sessions")


@router.delete(
    "/me/sessions/{session_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 404: {"description": "Session not found"}},
)
async def revoke_session(
    request: Request,
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke a specific session."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(UserSession).where(
            UserSession.id == session_id,
            UserSession.user_id == current_user.id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    session.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="revoke_session",
        resource_type="session",
        resource_id=str(session_id),
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Session revoked", user_id=current_user.id, session_id=session_id, ip=ip)
    return MessageResponse(message="Session revoked successfully")


@router.get(
    "/login-history",
    response_model=list[LoginHistoryResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def get_login_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
) -> list[LoginHistoryResponse]:
    """Get login history for current user."""
    result = await db.execute(
        select(LoginHistory).where(
            LoginHistory.user_id == current_user.id,
        ).order_by(LoginHistory.created_at.desc()).limit(limit)
    )
    history = result.scalars().all()
    return [LoginHistoryResponse.model_validate(h) for h in history]


@router.delete(
    "/me",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 400: {"description": "Account deletion failed"}},
)
async def delete_account(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Delete current user's account (soft delete)."""
    ip, user_agent = await get_client_info(request)

    # Parse request body manually
    body = await request.json()
    password = body.get("password")
    confirm = body.get("confirm")

    if not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="password is required",
        )
    if confirm is not True:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deletion not confirmed",
        )

    # Verify password
    if not verify_password(password, current_user.password_hash):
        audit_logger.log(
            user_id=current_user.id,
            action="delete_account",
            resource_type="user",
            resource_id=current_user.id,
            ip_address=ip,
            user_agent=user_agent,
            success=False,
            details={"reason": "incorrect_password"},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password is incorrect",
        )

    # Soft delete
    current_user.is_deleted = True
    current_user.deleted_at = datetime.utcnow()
    current_user.is_active = False
    current_user.email = f"deleted_{current_user.id}_{current_user.email}"
    await db.commit()

    # Invalidate all sessions
    sessions_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.is_active == True,
        )
    )
    sessions = sessions_result.scalars().all()
    for session in sessions:
        session.is_active = False
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_account",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Account deleted", user_id=current_user.id, ip=ip)
    return MessageResponse(message="Account deleted successfully")