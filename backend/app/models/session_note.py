"""
Session note model.
"""
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base


class SessionNote(Base):
    """Session note model for therapist notes."""
    
    __tablename__ = "session_notes"
    
    session_note_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.appointment_id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    therapist_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False, index=True)
    note_content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    appointment = relationship("Appointment", backref="session_note", uselist=False)
    therapist = relationship("User", foreign_keys=[therapist_id], backref="session_notes")
    
    def __repr__(self) -> str:
        return f"<SessionNote(session_note_id={self.session_note_id}, appointment_id={self.appointment_id})>"

