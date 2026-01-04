"""
Analytics schemas.
"""
from typing import Dict, Any
from pydantic import BaseModel, Field
from datetime import date, datetime
from uuid import UUID


class AnalyticsReportResponse(BaseModel):
    """Analytics report response schema."""
    report_id: UUID
    user_id: UUID
    report_type: str
    report_period_start: date
    report_period_end: date
    generated_at: datetime
    report_data: Dict[str, Any]
    
    class Config:
        from_attributes = True


class ReportGenerateRequest(BaseModel):
    """Report generation request schema."""
    report_type: str = Field(..., pattern="^(patient_emotion_trends|therapist_workload|system_usage|patient_progress)$")
    report_period_start: date
    report_period_end: date

