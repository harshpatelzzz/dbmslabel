"""
Notification service.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.notification import Notification
from app.core.exceptions import NotFoundError


class NotificationService:
    """Service for notification operations."""
    
    @staticmethod
    async def create_notification(
        db: AsyncSession,
        user_id: UUID,
        notification_type: str,
        title: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Notification:
        """
        Create a notification.
        
        Args:
            db: Database session
            user_id: User ID to notify
            notification_type: Type of notification
            title: Notification title
            message: Notification message
            metadata: Optional metadata
            
        Returns:
            Created notification
        """
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            metadata=metadata,
            is_read=False
        )
        
        db.add(notification)
        await db.flush()
        await db.refresh(notification)
        
        return notification
    
    @staticmethod
    async def get_notifications(
        db: AsyncSession,
        user_id: UUID,
        is_read: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Notification]:
        """
        Get notifications for a user.
        
        Args:
            db: Database session
            user_id: User ID
            is_read: Optional read status filter
            limit: Maximum results
            offset: Offset for pagination
            
        Returns:
            List of notifications
        """
        query = select(Notification).where(Notification.user_id == user_id)
        
        if is_read is not None:
            query = query.where(Notification.is_read == is_read)
        
        query = query.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def mark_notification_read(
        db: AsyncSession,
        notification_id: UUID,
        user_id: UUID
    ) -> Notification:
        """
        Mark notification as read.
        
        Args:
            db: Database session
            notification_id: Notification ID
            user_id: User ID
            
        Returns:
            Updated notification
            
        Raises:
            NotFoundError: If notification not found
        """
        result = await db.execute(
            select(Notification).where(
                Notification.notification_id == notification_id,
                Notification.user_id == user_id
            )
        )
        notification = result.scalar_one_or_none()
        
        if not notification:
            raise NotFoundError("Notification", str(notification_id))
        
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = datetime.utcnow()
            await db.commit()
            await db.refresh(notification)
        
        return notification
    
    @staticmethod
    async def mark_all_read(
        db: AsyncSession,
        user_id: UUID
    ) -> int:
        """
        Mark all notifications as read for a user.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            Number of notifications marked as read
        """
        result = await db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.is_read == False
            )
        )
        notifications = result.scalars().all()
        
        count = 0
        for notification in notifications:
            notification.is_read = True
            notification.read_at = datetime.utcnow()
            count += 1
        
        await db.commit()
        return count

