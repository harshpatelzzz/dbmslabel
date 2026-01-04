"""
Appointment routes.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.models.user import User
from app.appointments.schemas import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentCancel,
    AppointmentResponse
)
from app.appointments.service import AppointmentService
from uuid import UUID

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment_data: AppointmentCreate,
    current_user: User = Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db)
):
    """Create a new appointment (patient only)."""
    service = AppointmentService()
    appointment = await service.create_appointment(db, current_user.user_id, appointment_data)
    return appointment


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get appointment by ID."""
    service = AppointmentService()
    appointment = await service.get_appointment(
        db, appointment_id, current_user.user_id, current_user.role
    )
    return appointment


@router.get("", response_model=List[AppointmentResponse])
async def list_appointments(
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """List appointments (role-based filtering)."""
    service = AppointmentService()
    appointments = await service.list_appointments(
        db, current_user.user_id, current_user.role, status, limit, offset
    )
    return appointments


@router.patch("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: UUID,
    update_data: AppointmentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update appointment."""
    service = AppointmentService()
    appointment = await service.update_appointment(
        db, appointment_id, current_user.user_id, current_user.role, update_data
    )
    return appointment


@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    appointment_id: UUID,
    cancel_data: AppointmentCancel,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel an appointment."""
    service = AppointmentService()
    appointment = await service.cancel_appointment(
        db, appointment_id, current_user.user_id, current_user.role, cancel_data
    )
    return appointment

