"""
Notification routes.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.notifications.schemas import NotificationResponse, NotificationUpdate
from app.notifications.service import NotificationService
from uuid import UUID

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=List[NotificationResponse])
async def get_notifications(
    is_read: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get notifications for current user."""
    service = NotificationService()
    notifications = await service.get_notifications(
        db, current_user.user_id, is_read, limit, offset
    )
    return notifications


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark notification as read."""
    service = NotificationService()
    notification = await service.mark_notification_read(db, notification_id, current_user.user_id)
    return notification


@router.post("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all notifications as read."""
    service = NotificationService()
    count = await service.mark_all_read(db, current_user.user_id)
    return {"notifications_marked_read": count}

