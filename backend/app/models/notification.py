"""
Notification model.
"""
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base


class Notification(Base):
    """Notification model for user alerts."""
    
    __tablename__ = "notifications"
    
    notification_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    notification_type = Column(String(50), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False, index=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    notification_metadata = Column("metadata", JSONB, nullable=True)
    
    # Relationships
    user = relationship("User", backref="notifications")
    
    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('appointment_reminder', 'appointment_cancelled', 'appointment_confirmed', 'new_message', 'high_risk_emotion', 'analytics_report_ready', 'system_alert')",
            name="check_valid_notification_type"
        ),
    )
    
    def __repr__(self) -> str:
        return f"<Notification(notification_id={self.notification_id}, type={self.notification_type}, is_read={self.is_read})>"

