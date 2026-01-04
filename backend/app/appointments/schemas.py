"""
Appointment schemas.
"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class AppointmentCreate(BaseModel):
    """Appointment creation schema."""
    therapist_id: UUID
    scheduled_at: datetime
    duration_minutes: int = Field(..., ge=15, le=180, description="Duration in minutes (15-180)")
    appointment_type: Optional[str] = Field(None, max_length=50)
    notes_pre_appointment: Optional[str] = None


class AppointmentUpdate(BaseModel):
    """Appointment update schema."""
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=15, le=180)
    appointment_type: Optional[str] = Field(None, max_length=50)
    notes_pre_appointment: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(scheduled|completed|cancelled|no_show)$")


class AppointmentCancel(BaseModel):
    """Appointment cancellation schema."""
    cancellation_reason: Optional[str] = None


class AppointmentResponse(BaseModel):
    """Appointment response schema."""
    appointment_id: UUID
    patient_id: UUID
    therapist_id: UUID
    scheduled_at: datetime
    duration_minutes: int
    status: str
    appointment_type: Optional[str]
    notes_pre_appointment: Optional[str]
    created_at: datetime
    updated_at: datetime
    cancelled_at: Optional[datetime]
    cancelled_by: Optional[UUID]
    cancellation_reason: Optional[str]
    
    class Config:
        from_attributes = True

