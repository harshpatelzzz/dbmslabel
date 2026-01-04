"""
Chat routes.
"""
from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.chat.schemas import ChatMessageCreate, ChatMessageResponse
from app.chat.service import ChatService
from uuid import UUID

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/messages", response_model=ChatMessageResponse, status_code=201)
async def send_message(
    message_data: ChatMessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Send a chat message."""
    service = ChatService()
    message = await service.send_message(db, current_user.user_id, message_data)
    return message


@router.get("/appointments/{appointment_id}/messages", response_model=List[ChatMessageResponse])
async def get_messages(
    appointment_id: UUID,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get messages for an appointment."""
    service = ChatService()
    messages = await service.get_messages(
        db, appointment_id, current_user.user_id, current_user.role, limit, offset
    )
    return messages


@router.post("/messages/{message_id}/read", response_model=ChatMessageResponse)
async def mark_message_read(
    message_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark a message as read."""
    service = ChatService()
    message = await service.mark_message_read(db, message_id, current_user.user_id, current_user.role)
    return message


@router.post("/appointments/{appointment_id}/read-all")
async def mark_all_read(
    appointment_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all messages in an appointment as read."""
    service = ChatService()
    count = await service.mark_all_read(db, appointment_id, current_user.user_id, current_user.role)
    return {"messages_marked_read": count}

