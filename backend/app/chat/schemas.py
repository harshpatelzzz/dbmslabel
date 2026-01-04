"""
Chat schemas.
"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class ChatMessageCreate(BaseModel):
    """Chat message creation schema."""
    appointment_id: UUID
    message_text: str = Field(..., min_length=1, max_length=5000)


class ChatMessageResponse(BaseModel):
    """Chat message response schema."""
    message_id: UUID
    appointment_id: UUID
    sender_id: UUID
    message_text: str
    sent_at: datetime
    is_read: bool
    read_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ChatMessageUpdate(BaseModel):
    """Chat message update schema (mark as read)."""
    is_read: bool = True

