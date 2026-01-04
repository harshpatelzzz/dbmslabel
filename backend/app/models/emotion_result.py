"""
Emotion result model.
"""
from sqlalchemy import Column, String, DateTime, Numeric, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base


class EmotionResult(Base):
    """Emotion result model for ML inference results."""
    
    __tablename__ = "emotion_results"
    
    emotion_result_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("chat_messages.message_id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    emotion_label = Column(String(50), nullable=False, index=True)
    confidence_score = Column(Numeric(5, 4), nullable=False)
    model_version = Column(String(20), nullable=False)
    processed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    message = relationship("ChatMessage", backref="emotion_result", uselist=False)
    
    __table_args__ = (
        CheckConstraint(
            "emotion_label IN ('joy', 'sadness', 'anger', 'fear', 'surprise', 'neutral', 'anxiety', 'stress')",
            name="check_valid_emotion"
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="check_confidence_range"
        ),
    )
    
    def __repr__(self) -> str:
        return f"<EmotionResult(emotion_result_id={self.emotion_result_id}, emotion={self.emotion_label}, confidence={self.confidence_score})>"

