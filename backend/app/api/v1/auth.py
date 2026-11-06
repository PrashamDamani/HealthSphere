"""
HealthSphere 2.0 - Authentication API Router
Endpoints for user registration, login, token management, and password reset.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    get_password_hash,
    decode_token,
    TokenType,
    blacklist_token,
    is_token_blacklisted,
    generate_verification_token,
    verify_verification_token,
    create_password_reset_token,
    verify_password_reset_token,
)
from app.models.user import User, UserSession, UserProfile
from app.models.family import FamilyMember, FamilyPermission
from app.models.audit import AuditLog
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    EmailVerificationRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    UserResponse,
    AuthResponse,
    MessageResponse,
    ErrorResponse,
)
from app.core.logging import get_logger, get_audit_logger
from app.main import limiter
from app.services.email_service import EmailService

logger = get_logger(__name__)
audit_logger = get_audit_logger()
security = HTTPBearer(auto_error=False)
router = APIRouter(tags=["Authentication"])
settings = get_settings()
email_service = EmailService()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user from access token."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if token is blacklisted
    if is_token_blacklisted(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decode token
    payload = decode_token(credentials.credentials, TokenType.ACCESS)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.sub
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user with profile eagerly loaded
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == int(user_id))
    )
    user = result.scalar_one_or_none()

    if not user or user.is_deleted or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify session exists and is active
    session_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.token_hash == UserSession.hash_token(credentials.credentials),
            UserSession.is_active == True,
            UserSession.expires_at > datetime.now(timezone.utc),
        )
    )
    session = session_result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
            headers={"WWW-Authenticate": "Bearer"},
        )

    request.state.current_session_id = session.id

    # Update session last used
    session.last_used_at = datetime.now(timezone.utc)
    await db.commit()

    return user


async def get_client_info(request: Request) -> tuple[str, str]:
    """Extract client IP and user agent from request."""
    ip = request.client.host if request.client else "unknown"
    # Check for forwarded headers
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        ip = forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        ip = real_ip

    user_agent = request.headers.get("User-Agent", "unknown")
    return ip, user_agent


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error or user exists"},
        422: {"model": ErrorResponse, "description": "Invalid input"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.AUTH_RATE_LIMIT_REQUESTS}/{settings.AUTH_RATE_LIMIT_WINDOW_SECONDS}second")
async def register(
    request: Request,
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """
    Register a new user account.

    Creates a new user with email verification required.
    Returns access and refresh tokens upon successful registration.
    """
    ip, user_agent = await get_client_info(request)

    # Check if user already exists
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        audit_logger.log_security_event(
            user_id=None,
            event_type="registration_failed_duplicate_email",
            ip_address=ip,
            user_agent=user_agent,
            details={"email": data.email},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists",
        )

    # Hash password
    password_hash = get_password_hash(data.password)

    # Create user
    user = User(
        email=data.email,
        password_hash=password_hash,
        name=data.name,
        role=data.role,
        is_verified=not settings.EMAIL_VERIFICATION_ENABLED,
        is_active=True,
        failed_login_attempts=0,
    )
    db.add(user)
    await db.flush()  # Get user ID

    # Create default family member for the user (self as primary patient)
    default_member = FamilyMember(
        user_id=user.id,
        name=data.name,
        family_relationship="self",
        is_primary_patient=True,
        is_active=True,
    )
    db.add(default_member)
    await db.flush()  # Get member ID

    # Grant caretaker permission to user for their own member
    default_permission = FamilyPermission(
        family_member_id=default_member.id,
        granted_to_user_id=user.id,
        permission_type="caretaker",
        granted_by_user_id=user.id,
    )
    db.add(default_permission)

    # Create default user profile
    default_profile = UserProfile(
        user_id=user.id,
        preferred_language="en",
        timezone="UTC",
    )
    db.add(default_profile)

    # Create initial session
    access_token = create_access_token(user.id, user.role, user.email)
    refresh_token = create_refresh_token(user.id, user.email)

    if not settings.EMAIL_VERIFICATION_ENABLED:
        session = UserSession(
            user_id=user.id,
            token_hash=UserSession.hash_token(access_token),
            refresh_token_hash=UserSession.hash_token(refresh_token),
            user_agent=user_agent,
            ip_address=ip,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        db.add(session)

    # Email verification is mandatory only when explicitly enabled. In that mode,
    # do not create an unusable account when SMTP is not configured or delivery fails.
    if settings.EMAIL_VERIFICATION_ENABLED:
        if not email_service.enabled:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Email verification is not configured. Contact the administrator.",
            )
        verification_token = generate_verification_token(user.id, data.email)
        sent = await email_service.send_verification_email(user.email, user.name, verification_token)
        if not sent:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Verification email could not be sent. Please try again later.",
            )

    await db.commit()

    # Log audit event
    audit_logger.log(
        user_id=user.id,
        action="register",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("User registered", user_id=user.id, email=user.email, ip=ip)

    return AuthResponse(
        user=UserResponse.model_validate(user),
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Account locked or not verified"},
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        422: {"model": ErrorResponse, "description": "Invalid input"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.AUTH_RATE_LIMIT_REQUESTS}/{settings.AUTH_RATE_LIMIT_WINDOW_SECONDS}second")
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """
    Authenticate user and return access tokens.

    Implements rate limiting and account lockout after failed attempts.
    """
    ip, user_agent = await get_client_info(request)

    # Fetch user
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    # Log failed attempt if user not found (but don't reveal)
    if not user:
        audit_logger.log_security_event(
            user_id=None,
            event_type="login_failed_user_not_found",
            ip_address=ip,
            user_agent=user_agent,
            details={"email": data.email},
        )
        # Use constant-time comparison to prevent user enumeration
        # Valid dummy Argon2 hash for constant-time verification
        verify_password("dummy", "$argon2id$v=19$m=65536,t=3,p=4$bY1Ryplzbo1xDuFcq5VSSg$iZq7GG+WVqvLHLAz8kAm3YH7hBU2rKYlXObL+cVN6aQ")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Check if account is locked
    if user.locked_until:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > datetime.now(timezone.utc):
            audit_logger.log_security_event(
                user_id=user.id,
                event_type="login_failed_account_locked",
                ip_address=ip,
                user_agent=user_agent,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Account temporarily locked. Try again after {locked_until.isoformat()}",
            )

    # Check if account is active
    if not user.is_active or user.is_deleted:
        audit_logger.log_security_event(
            user_id=user.id,
            event_type="login_failed_inactive_account",
            ip_address=ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )

    # Verify password
    if not verify_password(data.password, user.password_hash):
        # Increment failed attempts
        user.failed_login_attempts += 1

        # Lock account after 5 failed attempts
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
            audit_logger.log_security_event(
                user_id=user.id,
                event_type="account_locked",
                ip_address=ip,
                user_agent=user_agent,
                details={"failed_attempts": user.failed_login_attempts},
            )

        await db.commit()

        audit_logger.log_security_event(
            user_id=user.id,
            event_type="login_failed_invalid_password",
            ip_address=ip,
            user_agent=user_agent,
            details={"failed_attempts": user.failed_login_attempts},
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Check email verification
    if not user.is_verified:
        audit_logger.log_security_event(
            user_id=user.id,
            event_type="login_failed_unverified",
            ip_address=ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please verify your email address before logging in",
        )

    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)

    # Create tokens
    access_token = create_access_token(user.id, user.role, user.email)
    refresh_token = create_refresh_token(user.id, user.email)

    # Create session
    session = UserSession(
        user_id=user.id,
        token_hash=UserSession.hash_token(access_token),
        refresh_token_hash=UserSession.hash_token(refresh_token),
        user_agent=user_agent,
        ip_address=ip,
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS if data.remember_me else 1),
    )
    db.add(session)

    await db.commit()

    # Log audit event
    audit_logger.log(
        user_id=user.id,
        action="login",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("User logged in", user_id=user.id, email=user.email, ip=ip)

    return AuthResponse(
        user=UserResponse.model_validate(user),
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid or expired refresh token"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/{settings.RATE_LIMIT_WINDOW_SECONDS}second")
async def refresh_token(
    request: Request,
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Refresh access token using refresh token.

    Implements token rotation: old refresh token is blacklisted,
    new access and refresh tokens are issued.
    """
    ip, user_agent = await get_client_info(request)

    # Decode refresh token
    payload = decode_token(data.refresh_token, TokenType.REFRESH)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_id = payload.sub
    jti = payload.jti

    if not user_id or not jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    # Check if refresh token is blacklisted
    if is_token_blacklisted(data.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
        )

    # Find and validate session
    session_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == int(user_id),
            UserSession.refresh_token_hash == UserSession.hash_token(data.refresh_token),
            UserSession.is_active == True,
            UserSession.expires_at > datetime.now(timezone.utc),
        )
    )
    session = session_result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
        )

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == int(user_id)))
    user = user_result.scalar_one_or_none()

    if not user or not user.is_active or user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # Blacklist old tokens (token rotation)
    blacklist_token(session.token_hash)
    blacklist_token(session.refresh_token_hash)

    # Create new tokens
    new_access_token = create_access_token(user.id, user.role, user.email)
    new_refresh_token = create_refresh_token(user.id, user.email)

    # Update session with new tokens
    session.token_hash = UserSession.hash_token(new_access_token)
    session.refresh_token_hash = UserSession.hash_token(new_refresh_token)
    session.last_used_at = datetime.now(timezone.utc)
    session.expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    await db.commit()

    logger.info("Token refreshed", user_id=user.id, ip=ip)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    responses={
        401: {"model": ErrorResponse},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/{settings.RATE_LIMIT_WINDOW_SECONDS}second")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Logout current user session.

    Blacklists the current access and refresh tokens.
    """
    ip, user_agent = await get_client_info(request)

    # Find session
    session_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.token_hash == UserSession.hash_token(credentials.credentials),
            UserSession.is_active == True,
        )
    )
    session = session_result.scalar_one_or_none()

    if session:
        # Blacklist tokens
        blacklist_token(session.token_hash)
        blacklist_token(session.refresh_token_hash)

        # Deactivate session
        session.is_active = False
        await db.commit()

    # Log audit event
    audit_logger.log(
        user_id=current_user.id,
        action="logout",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("User logged out", user_id=current_user.id, ip=ip)

    return MessageResponse(message="Successfully logged out")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    responses={
        401: {"model": ErrorResponse},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/{settings.RATE_LIMIT_WINDOW_SECONDS}second")
async def logout_all_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Logout from all sessions (all devices).

    Blacklists all active tokens for the user.
    """
    ip, user_agent = await get_client_info(request)

    # Find all active sessions
    sessions_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.is_active == True,
        )
    )
    sessions = sessions_result.scalars().all()

    # Blacklist all tokens
    for session in sessions:
        blacklist_token(session.token_hash)
        blacklist_token(session.refresh_token_hash)
        session.is_active = False

    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="logout_all",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
        details={"sessions_revoked": len(sessions)},
    )

    logger.info("All sessions logged out", user_id=current_user.id, count=len(sessions), ip=ip)

    return MessageResponse(message=f"Logged out from {len(sessions)} sessions")


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid or expired token"},
        401: {"model": ErrorResponse},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/{settings.RATE_LIMIT_WINDOW_SECONDS}second")
async def verify_email(
    request: Request,
    data: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Verify user's email address using verification token.
    """
    ip, user_agent = await get_client_info(request)

    # Verify token
    payload = verify_verification_token(data.token)
    if not payload:
        audit_logger.log_security_event(
            user_id=None,
            event_type="email_verification_failed_invalid_token",
            ip_address=ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        )

    user_id = payload.sub
    email = payload.email

    if not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token payload",
        )

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == int(user_id)))
    user = user_result.scalar_one_or_none()

    if not user or user.email != email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token",
        )

    if user.is_verified:
        return MessageResponse(message="Email already verified")

    # Mark as verified
    user.is_verified = True
    await db.commit()

    audit_logger.log(
        user_id=user.id,
        action="verify_email",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Email verified", user_id=user.id, email=user.email, ip=ip)

    return MessageResponse(message="Email verified successfully")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    responses={429: {"model": ErrorResponse, "description": "Rate limit exceeded"}},
)
@limiter.limit(f"{settings.AUTH_RATE_LIMIT_REQUESTS}/{settings.AUTH_RATE_LIMIT_WINDOW_SECONDS}second")
async def resend_verification(
    request: Request,
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Resend an email verification message without revealing account existence."""
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if user and not user.is_verified and settings.EMAIL_VERIFICATION_ENABLED and email_service.enabled:
        verification_token = generate_verification_token(user.id, user.email)
        sent = await email_service.send_verification_email(user.email, user.name, verification_token)
        if not sent:
            logger.warning("Verification email delivery failed", user_id=user.id)
    return MessageResponse(
        message="If an unverified account exists for that address, a verification email has been sent."
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    responses={
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.AUTH_RATE_LIMIT_REQUESTS}/{settings.AUTH_RATE_LIMIT_WINDOW_SECONDS}second")
async def forgot_password(
    request: Request,
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Request password reset for an account.

    Sends password reset email if account exists.
    Always returns success to prevent user enumeration.
    """
    ip, user_agent = await get_client_info(request)

    # Fetch user (but don't reveal if exists)
    user_result = await db.execute(select(User).where(User.email == data.email))
    user = user_result.scalar_one_or_none()

    if user:
        # Generate password reset token
        reset_token = create_password_reset_token(user.id, user.email)

        # Keep the response generic to prevent account enumeration. Do not expose
        # reset tokens in API responses or logs.
        if email_service.enabled:
            sent = await email_service.send_password_reset_email(
                user.email, user.name, reset_token
            )
            if not sent:
                logger.warning("Password reset email delivery failed", user_id=user.id)
        else:
            logger.warning("Password reset requested but SMTP is not configured", user_id=user.id)

        audit_logger.log(
            user_id=user.id,
            action="password_reset_request",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip,
            user_agent=user_agent,
            success=True,
        )

        logger.info("Password reset requested", user_id=user.id, email=user.email, ip=ip)

    else:
        # Log attempt but don't reveal user doesn't exist
        audit_logger.log_security_event(
            user_id=None,
            event_type="password_reset_request_unknown_email",
            ip_address=ip,
            user_agent=user_agent,
            details={"email": data.email},
        )

    # Always return success to prevent user enumeration
    return MessageResponse(
        message="If an account with that email exists, a password reset link has been sent"
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid or expired token"},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
)
@limiter.limit(f"{settings.AUTH_RATE_LIMIT_REQUESTS}/{settings.AUTH_RATE_LIMIT_WINDOW_SECONDS}second")
async def reset_password(
    request: Request,
    data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Reset password using reset token.
    """
    ip, user_agent = await get_client_info(request)

    # Verify token
    payload = verify_password_reset_token(data.token)
    if not payload:
        audit_logger.log_security_event(
            user_id=None,
            event_type="password_reset_failed_invalid_token",
            ip_address=ip,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user_id = payload.sub
    email = payload.email

    if not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token payload",
        )

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == int(user_id)))
    user = user_result.scalar_one_or_none()

    if not user or user.email != email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset token",
        )

    # Hash new password
    user.password_hash = get_password_hash(data.new_password)

    # Logout all sessions (security best practice)
    sessions_result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.is_active == True,
        )
    )
    sessions = sessions_result.scalars().all()

    for session in sessions:
        blacklist_token(session.token_hash)
        blacklist_token(session.refresh_token_hash)
        session.is_active = False

    await db.commit()

    audit_logger.log(
        user_id=user.id,
        action="password_reset",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
        details={"sessions_revoked": len(sessions)},
    )

    logger.info("Password reset", user_id=user.id, ip=ip)

    return MessageResponse(message="Password has been reset successfully")


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse}},
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    Get current authenticated user's profile information.
    """
    return UserResponse.model_validate(current_user)