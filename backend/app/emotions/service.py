"""
Emotion analysis service.
"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.emotion_result import EmotionResult
from app.models.chat_message import ChatMessage
from app.models.appointment import Appointment
from app.core.exceptions import NotFoundError
import httpx
from app.core.config import settings


class EmotionService:
    """Service for emotion analysis operations."""
    
    @staticmethod
    async def analyze_message_emotion(
        db: AsyncSession,
        message_id: UUID
    ) -> EmotionResult:
        """
        Analyze emotion for a message (async ML service call).
        
        Args:
            db: Database session
            message_id: Message ID to analyze
            
        Returns:
            Emotion result
            
        Raises:
            NotFoundError: If message not found
        """
        # Get message
        result = await db.execute(
            select(ChatMessage).where(ChatMessage.message_id == message_id)
        )
        message = result.scalar_one_or_none()
        
        if not message:
            raise NotFoundError("Message", str(message_id))
        
        # Check if already analyzed
        result = await db.execute(
            select(EmotionResult).where(EmotionResult.message_id == message_id)
        )
        existing_result = result.scalar_one_or_none()
        
        if existing_result:
            return existing_result
        
        # Call ML service (async)
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{settings.ML_SERVICE_URL}/analyze",
                    json={"text": message.message_text}
                )
                response.raise_for_status()
                ml_result = response.json()
        except httpx.RequestError as e:
            # Fallback to neutral if ML service unavailable
            ml_result = {
                "emotion": "neutral",
                "confidence": 0.5,
                "model_version": settings.ML_MODEL_NAME
            }
        
        # Create emotion result
        emotion_result = EmotionResult(
            message_id=message_id,
            emotion_label=ml_result.get("emotion", "neutral"),
            confidence_score=float(ml_result.get("confidence", 0.5)),
            model_version=ml_result.get("model_version", settings.ML_MODEL_NAME)
        )
        
        db.add(emotion_result)
        await db.flush()
        await db.refresh(emotion_result)
        
        return emotion_result
    
    @staticmethod
    async def get_emotion_results(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str
    ) -> List[EmotionResult]:
        """
        Get emotion results for an appointment.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID
            user_role: User role
            
        Returns:
            List of emotion results
            
        Raises:
            NotFoundError: If appointment not found or access denied
        """
        # Verify appointment access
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
        
        # Get emotion results for messages in this appointment
        result = await db.execute(
            select(EmotionResult)
            .join(ChatMessage, EmotionResult.message_id == ChatMessage.message_id)
            .where(ChatMessage.appointment_id == appointment_id)
            .order_by(EmotionResult.processed_at.desc())
        )
        return list(result.scalars().all())

