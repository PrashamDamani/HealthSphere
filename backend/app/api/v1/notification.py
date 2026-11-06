"""
HealthSphere 2.0 - Notification API Router
Endpoints for notification management and preferences.
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.notification import Notification, NotificationPreference, NotificationTemplate
from app.models import DeliveryStatus, NotificationType
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.notification import (
    NotificationCreate,
    NotificationUpdate,
    NotificationResponse,
    NotificationListResponse,
    NotificationPreferenceCreate,
    NotificationPreferenceUpdate,
    NotificationPreferenceResponse,
    NotificationTemplateCreate,
    NotificationTemplateResponse,
    NotificationStatsResponse,
    MarkAllReadRequest,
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
router = APIRouter(tags=["Notifications"])


# Notification Endpoints
@router.post(
    "/notifications",
    response_model=NotificationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_notification(
    request: Request,
    data: NotificationCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    """Create a notification for the authenticated user only."""
    ip, user_agent = await get_client_info(request)
    notification = Notification(user_id=current_user.id, **data.model_dump())
    db.add(notification)
    await db.commit()
    await db.refresh(notification)
    audit_logger.log(
        user_id=current_user.id, action="create_notification", resource_type="notification",
        resource_id=notification.id, ip_address=ip, user_agent=user_agent, success=True,
    )
    return NotificationResponse.model_validate(notification)


@router.get(
    "/notifications",
    response_model=NotificationListResponse,
)
async def list_notifications(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    notification_type: Optional[NotificationType] = None,
    channel: Optional[str] = None,
    is_read: Optional[bool] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20,
) -> NotificationListResponse:
    """List notifications using the actual notification model fields."""
    page = max(1, page)
    page_size = min(max(1, page_size), 100)
    query = select(Notification).where(Notification.user_id == current_user.id)
    if notification_type:
        query = query.where(Notification.type == notification_type)
    if channel:
        query = query.where(Notification.delivery_channel == channel)
    if is_read is not None:
        query = query.where(Notification.delivery_status == DeliveryStatus.READ if is_read else Notification.delivery_status != DeliveryStatus.READ)
    if start_date:
        query = query.where(Notification.created_at >= start_date)
    if end_date:
        query = query.where(Notification.created_at <= end_date)
    query = query.order_by(Notification.created_at.desc())
    total_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = total_result.scalar() or 0
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    notifications = result.scalars().all()
    unread_result = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            Notification.delivery_status != DeliveryStatus.READ,
        )
    )
    unread_count = unread_result.scalar() or 0
    return NotificationListResponse(
        notifications=[NotificationResponse.model_validate(item) for item in notifications],
        total=total, unread_count=unread_count, page=page, page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get(
    "/notifications/{notification_id}",
    response_model=NotificationResponse,
)
async def get_notification(
    notification_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id))
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return NotificationResponse.model_validate(notification)


@router.put(
    "/notifications/{notification_id}",
    response_model=NotificationResponse,
)
async def update_notification(
    request: Request,
    notification_id: int,
    data: NotificationUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id))
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(notification, field, value)
    if update_data.get("delivery_status") == DeliveryStatus.READ:
        notification.read_at = datetime.utcnow()
    await db.commit()
    await db.refresh(notification)
    audit_logger.log(user_id=current_user.id, action="update_notification", resource_type="notification", resource_id=notification_id, ip_address=ip, user_agent=user_agent, success=True)
    return NotificationResponse.model_validate(notification)


@router.post(
    "/notifications/mark-all-read",
    response_model=MessageResponse,
)
async def mark_all_notifications_read(
    request: Request,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(Notification).where(
        Notification.user_id == current_user.id,
        Notification.delivery_status != DeliveryStatus.READ,
    ))
    notifications = result.scalars().all()
    now = datetime.utcnow()
    for notification in notifications:
        notification.delivery_status = DeliveryStatus.READ
        notification.read_at = now
    await db.commit()
    audit_logger.log(user_id=current_user.id, action="mark_all_notifications_read", resource_type="notification", ip_address=ip, user_agent=user_agent, details={"count": len(notifications)}, success=True)
    return MessageResponse(message=f"Marked {len(notifications)} notifications as read")


@router.delete(
    "/notifications/{notification_id}",
    response_model=MessageResponse,
)
async def delete_notification(
    request: Request,
    notification_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id))
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    await db.delete(notification)
    await db.commit()
    audit_logger.log(user_id=current_user.id, action="delete_notification", resource_type="notification", resource_id=notification_id, ip_address=ip, user_agent=user_agent, success=True)
    return MessageResponse(message="Notification deleted successfully")


# Notification Preference Endpoints
@router.post("/preferences", response_model=NotificationPreferenceResponse)
async def create_notification_preference(
    request: Request,
    data: NotificationPreferenceCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    """Create or replace the authenticated user's single preference record."""
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == current_user.id))
    preference = result.scalar_one_or_none()
    values = data.model_dump(exclude_unset=True)
    if preference is None:
        preference = NotificationPreference(user_id=current_user.id, **values)
        db.add(preference)
    else:
        for field, value in values.items():
            setattr(preference, field, value)
    await db.commit()
    await db.refresh(preference)
    audit_logger.log(user_id=current_user.id, action="save_notification_preferences", resource_type="notification_preference", resource_id=current_user.id, ip_address=ip, user_agent=user_agent, success=True)
    return NotificationPreferenceResponse.model_validate(preference)


@router.get("/preferences", response_model=List[NotificationPreferenceResponse])
async def list_notification_preferences(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[NotificationPreferenceResponse]:
    result = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == current_user.id))
    return [NotificationPreferenceResponse.model_validate(item) for item in result.scalars().all()]


@router.put("/preferences", response_model=NotificationPreferenceResponse)
async def update_notification_preference(
    request: Request,
    data: NotificationPreferenceUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    ip, user_agent = await get_client_info(request)
    result = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == current_user.id))
    preference = result.scalar_one_or_none()
    values = data.model_dump(exclude_unset=True)
    if preference is None:
        preference = NotificationPreference(user_id=current_user.id, **values)
        db.add(preference)
    else:
        for field, value in values.items():
            setattr(preference, field, value)
    preference.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(preference)
    audit_logger.log(user_id=current_user.id, action="update_notification_preferences", resource_type="notification_preference", resource_id=current_user.id, ip_address=ip, user_agent=user_agent, success=True)
    return NotificationPreferenceResponse.model_validate(preference)


# Notification Template Endpoints (Admin)
@router.post(
    "/templates",
    response_model=NotificationTemplateResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_notification_template(
    request: Request,
    data: NotificationTemplateCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationTemplateResponse:
    """Create a notification template (admin only)."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    ip, user_agent = await get_client_info(request)

    template = NotificationTemplate(
        created_by_user_id=current_user.id,
        **data.model_dump(),
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    audit_logger.log(
        user_id=current_user.id,
        action="create_notification_template",
        resource_type="notification_template",
        resource_id=template.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Notification template created", user_id=current_user.id, template_id=template.id, ip=ip)
    return NotificationTemplateResponse.model_validate(template)


@router.get(
    "/templates",
    response_model=List[NotificationTemplateResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_notification_templates(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    is_active: Optional[bool] = True,
) -> List[NotificationTemplateResponse]:
    """List notification templates."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    query = select(NotificationTemplate)
    if is_active is not None:
        query = query.where(NotificationTemplate.is_active == is_active)
    query = query.order_by(NotificationTemplate.name)
    result = await db.execute(query)
    templates = result.scalars().all()
    return [NotificationTemplateResponse.model_validate(t) for t in templates]


# Notification Stats
@router.get("/stats", response_model=NotificationStatsResponse)
async def get_notification_stats(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationStatsResponse:
    query = select(Notification).where(Notification.user_id == current_user.id)
    total_result = await db.execute(select(func.count(Notification.id)).where(Notification.user_id == current_user.id))
    total = total_result.scalar() or 0
    unread_result = await db.execute(select(func.count(Notification.id)).where(
        Notification.user_id == current_user.id, Notification.delivery_status != DeliveryStatus.READ,
    ))
    unread = unread_result.scalar() or 0
    type_result = await db.execute(select(Notification.type, func.count(Notification.id)).where(
        Notification.user_id == current_user.id,
    ).group_by(Notification.type))
    by_type = {str(row[0].value if hasattr(row[0], "value") else row[0]): row[1] for row in type_result.all()}
    channel_result = await db.execute(select(Notification.delivery_channel, func.count(Notification.id)).where(
        Notification.user_id == current_user.id,
    ).group_by(Notification.delivery_channel))
    by_channel = {str(row[0] or "unspecified"): row[1] for row in channel_result.all()}
    from datetime import timedelta
    recent_result = await db.execute(select(func.count(Notification.id)).where(
        Notification.user_id == current_user.id,
        Notification.created_at >= datetime.utcnow() - timedelta(days=7),
    ))
    recent = recent_result.scalar() or 0
    return NotificationStatsResponse(
        total_notifications=total, unread_count=unread, by_type=by_type,
        by_channel=by_channel, recent_count=recent,
    )
