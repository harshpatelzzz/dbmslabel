"""
Emotion analysis routes.
"""
from typing import List
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.emotions.schemas import EmotionResultResponse
from app.emotions.service import EmotionService
from uuid import UUID

router = APIRouter(prefix="/emotions", tags=["emotions"])


@router.post("/messages/{message_id}/analyze", response_model=EmotionResultResponse)
async def analyze_message(
    message_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze emotion for a message."""
    service = EmotionService()
    # Run in background for async processing
    emotion_result = await service.analyze_message_emotion(db, message_id)
    return emotion_result


@router.get("/appointments/{appointment_id}/results", response_model=List[EmotionResultResponse])
async def get_emotion_results(
    appointment_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get emotion results for an appointment."""
    service = EmotionService()
    results = await service.get_emotion_results(
        db, appointment_id, current_user.user_id, current_user.role
    )
    return results

