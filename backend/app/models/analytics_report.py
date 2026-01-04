"""
Analytics report model.
"""
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base


class AnalyticsReport(Base):
    """Analytics report model for periodic snapshots."""
    
    __tablename__ = "analytics_reports"
    
    report_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(50), nullable=False, index=True)
    report_period_start = Column(Date, nullable=False, index=True)
    report_period_end = Column(Date, nullable=False, index=True)
    generated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    report_data = Column(JSONB, nullable=False)
    
    # Relationships
    user = relationship("User", backref="analytics_reports")
    
    __table_args__ = (
        CheckConstraint(
            "report_type IN ('patient_emotion_trends', 'therapist_workload', 'system_usage', 'patient_progress')",
            name="check_valid_report_type"
        ),
        CheckConstraint(
            "report_period_start <= report_period_end",
            name="check_valid_period"
        ),
    )
    
    def __repr__(self) -> str:
        return f"<AnalyticsReport(report_id={self.report_id}, type={self.report_type}, period={self.report_period_start} to {self.report_period_end})>"

