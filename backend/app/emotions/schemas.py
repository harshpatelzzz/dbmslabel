"""
Emotion analysis schemas.
"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from decimal import Decimal


class EmotionResultResponse(BaseModel):
    """Emotion result response schema."""
    emotion_result_id: UUID
    message_id: UUID
    emotion_label: str
    confidence_score: Decimal
    model_version: str
    processed_at: datetime
    
    class Config:
        from_attributes = True

