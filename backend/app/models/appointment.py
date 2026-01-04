"""
Appointment model.
"""
from sqlalchemy import Column, String, Integer, DateTime, Text, CheckConstraint, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base


class Appointment(Base):
    """Appointment model for scheduling sessions."""
    
    __tablename__ = "appointments"
    
    appointment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False, index=True)
    therapist_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False, index=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=False, index=True)
    duration_minutes = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, index=True)
    appointment_type = Column(String(50), nullable=True)
    notes_pre_appointment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    
    # Relationships
    patient = relationship("User", foreign_keys=[patient_id], backref="appointments_as_patient")
    therapist = relationship("User", foreign_keys=[therapist_id], backref="appointments_as_therapist")
    
    __table_args__ = (
        CheckConstraint("status IN ('scheduled', 'completed', 'cancelled', 'no_show')", name="check_appointment_status"),
        CheckConstraint("duration_minutes > 0", name="check_duration_positive"),
        # Note: Exclusion constraint for overlap prevention will be added via Alembic migration
        # as it requires PostgreSQL-specific syntax
    )
    
    def __repr__(self) -> str:
        return f"<Appointment(appointment_id={self.appointment_id}, status={self.status}, scheduled_at={self.scheduled_at})>"

