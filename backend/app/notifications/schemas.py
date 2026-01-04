"""
Notification schemas.
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class NotificationResponse(BaseModel):
    """Notification response schema."""
    notification_id: UUID
    user_id: UUID
    notification_type: str
    title: str
    message: str
    is_read: bool
    read_at: Optional[datetime]
    created_at: datetime
    metadata: Optional[Dict[str, Any]]
    
    class Config:
        from_attributes = True


class NotificationUpdate(BaseModel):
    """Notification update schema."""
    is_read: bool = True

