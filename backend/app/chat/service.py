"""
Chat service.
"""
from typing import List
from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.chat_message import ChatMessage
from app.models.appointment import Appointment
from app.core.exceptions import NotFoundError, ForbiddenError
from app.chat.schemas import ChatMessageCreate, ChatMessageUpdate


class ChatService:
    """Service for chat operations."""
    
    @staticmethod
    async def send_message(
        db: AsyncSession,
        sender_id: UUID,
        message_data: ChatMessageCreate
    ) -> ChatMessage:
        """
        Send a chat message.
        
        Args:
            db: Database session
            sender_id: Sender user ID
            message_data: Message data
            
        Returns:
            Created message
            
        Raises:
            NotFoundError: If appointment not found
            ForbiddenError: If sender is not part of appointment
        """
        # Verify appointment exists and sender is part of it
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == message_data.appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(message_data.appointment_id))
        
        # Verify sender is patient or therapist of this appointment
        if appointment.patient_id != sender_id and appointment.therapist_id != sender_id:
            raise ForbiddenError("You are not authorized to send messages for this appointment")
        
        # Create message
        message = ChatMessage(
            appointment_id=message_data.appointment_id,
            sender_id=sender_id,
            message_text=message_data.message_text,
            is_read=False
        )
        
        db.add(message)
        await db.flush()
        await db.refresh(message)
        
        return message
    
    @staticmethod
    async def get_messages(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[ChatMessage]:
        """
        Get messages for an appointment.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID requesting messages
            user_role: User role
            
        Returns:
            List of messages
            
        Raises:
            NotFoundError: If appointment not found or access denied
        """
        # Verify appointment exists and user has access
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(appointment_id))
        
        # Access control
        if user_role == "patient" and appointment.patient_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        elif user_role == "therapist" and appointment.therapist_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        # Admin can access all
        
        # Get messages
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.appointment_id == appointment_id)
            .order_by(ChatMessage.sent_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def mark_message_read(
        db: AsyncSession,
        message_id: UUID,
        user_id: UUID,
        user_role: str
    ) -> ChatMessage:
        """
        Mark a message as read.
        
        Args:
            db: Database session
            message_id: Message ID
            user_id: User ID marking as read
            user_role: User role
            
        Returns:
            Updated message
            
        Raises:
            NotFoundError: If message not found
            ForbiddenError: If user cannot mark this message as read
        """
        result = await db.execute(
            select(ChatMessage).where(ChatMessage.message_id == message_id)
        )
        message = result.scalar_one_or_none()
        
        if not message:
            raise NotFoundError("Message", str(message_id))
        
        # Get appointment to verify access
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == message.appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(message.appointment_id))
        
        # User can only mark messages as read if they're part of the appointment
        # and the message was not sent by them
        if message.sender_id == user_id:
            raise ForbiddenError("You cannot mark your own messages as read")
        
        if user_role == "patient" and appointment.patient_id != user_id:
            raise ForbiddenError("You do not have access to this message")
        elif user_role == "therapist" and appointment.therapist_id != user_id:
            raise ForbiddenError("You do not have access to this message")
        
        # Mark as read
        if not message.is_read:
            message.is_read = True
            message.read_at = datetime.utcnow()
            await db.commit()
            await db.refresh(message)
        
        return message
    
    @staticmethod
    async def mark_all_read(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str
    ) -> int:
        """
        Mark all messages in an appointment as read.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID
            user_role: User role
            
        Returns:
            Number of messages marked as read
        """
        # Verify appointment and access
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(appointment_id))
        
        # Access control
        if user_role == "patient" and appointment.patient_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        elif user_role == "therapist" and appointment.therapist_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        
        # Mark all unread messages (not sent by user) as read
        result = await db.execute(
            select(ChatMessage).where(
                and_(
                    ChatMessage.appointment_id == appointment_id,
                    ChatMessage.sender_id != user_id,
                    ChatMessage.is_read == False
                )
            )
        )
        messages = result.scalars().all()
        
        count = 0
        for message in messages:
            message.is_read = True
            message.read_at = datetime.utcnow()
            count += 1
        
        await db.commit()
        return count

