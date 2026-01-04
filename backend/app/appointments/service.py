"""
Appointment service.
"""
from typing import List, Optional
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.exc import IntegrityError
from app.models.appointment import Appointment
from app.models.user import User
from app.core.exceptions import NotFoundError, ConflictError, ForbiddenError
from app.appointments.schemas import AppointmentCreate, AppointmentUpdate, AppointmentCancel


class AppointmentService:
    """Service for appointment operations."""
    
    @staticmethod
    async def create_appointment(
        db: AsyncSession,
        patient_id: UUID,
        appointment_data: AppointmentCreate
    ) -> Appointment:
        """
        Create a new appointment.
        
        Args:
            db: Database session
            patient_id: Patient user ID
            appointment_data: Appointment data
            
        Returns:
            Created appointment
            
        Raises:
            NotFoundError: If therapist not found
            ConflictError: If time conflict exists
            ForbiddenError: If therapist is not active
        """
        # Verify therapist exists and is active
        result = await db.execute(
            select(User).where(
                User.user_id == appointment_data.therapist_id,
                User.role == "therapist",
                User.is_active == True,
                User.deleted_at.is_(None)
            )
        )
        therapist = result.scalar_one_or_none()
        
        if not therapist:
            raise NotFoundError("Therapist", str(appointment_data.therapist_id))
        
        # Check for time conflicts (therapist cannot have overlapping scheduled appointments)
        end_time = appointment_data.scheduled_at + timedelta(minutes=appointment_data.duration_minutes)
        
        conflict_result = await db.execute(
            select(Appointment).where(
                Appointment.therapist_id == appointment_data.therapist_id,
                Appointment.status == "scheduled",
                or_(
                    and_(
                        Appointment.scheduled_at <= appointment_data.scheduled_at,
                        Appointment.scheduled_at + timedelta(minutes=Appointment.duration_minutes) > appointment_data.scheduled_at
                    ),
                    and_(
                        Appointment.scheduled_at < end_time,
                        Appointment.scheduled_at + timedelta(minutes=Appointment.duration_minutes) >= end_time
                    ),
                    and_(
                        Appointment.scheduled_at >= appointment_data.scheduled_at,
                        Appointment.scheduled_at + timedelta(minutes=Appointment.duration_minutes) <= end_time
                    )
                )
            )
        )
        conflicting_appointment = conflict_result.scalar_one_or_none()
        
        if conflicting_appointment:
            raise ConflictError(
                f"Therapist has a conflicting appointment at {conflicting_appointment.scheduled_at}"
            )
        
        # Create appointment
        appointment = Appointment(
            patient_id=patient_id,
            therapist_id=appointment_data.therapist_id,
            scheduled_at=appointment_data.scheduled_at,
            duration_minutes=appointment_data.duration_minutes,
            status="scheduled",
            appointment_type=appointment_data.appointment_type,
            notes_pre_appointment=appointment_data.notes_pre_appointment
        )
        
        db.add(appointment)
        await db.flush()
        await db.refresh(appointment)
        
        return appointment
    
    @staticmethod
    async def get_appointment(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str
    ) -> Appointment:
        """
        Get appointment by ID with access control.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID requesting access
            user_role: User role
            
        Returns:
            Appointment
            
        Raises:
            NotFoundError: If appointment not found or access denied
        """
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(appointment_id))
        
        # Access control
        if user_role == "patient" and appointment.patient_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        elif user_role == "therapist" and appointment.therapist_id != user_id:
            raise NotFoundError("Appointment", str(appointment_id))
        # Admin can access all
        
        return appointment
    
    @staticmethod
    async def list_appointments(
        db: AsyncSession,
        user_id: UUID,
        user_role: str,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Appointment]:
        """
        List appointments with role-based filtering.
        
        Args:
            db: Database session
            user_id: User ID
            user_role: User role
            status: Optional status filter
            limit: Maximum number of results
            offset: Offset for pagination
            
        Returns:
            List of appointments
        """
        query = select(Appointment)
        
        # Role-based filtering
        if user_role == "patient":
            query = query.where(Appointment.patient_id == user_id)
        elif user_role == "therapist":
            query = query.where(Appointment.therapist_id == user_id)
        # Admin can see all
        
        # Status filter
        if status:
            query = query.where(Appointment.status == status)
        
        # Ordering and pagination
        query = query.order_by(Appointment.scheduled_at.desc()).limit(limit).offset(offset)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def update_appointment(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str,
        update_data: AppointmentUpdate
    ) -> Appointment:
        """
        Update appointment.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID
            user_role: User role
            update_data: Update data
            
        Returns:
            Updated appointment
            
        Raises:
            NotFoundError: If appointment not found
            ForbiddenError: If user cannot update
            ConflictError: If time conflict exists
        """
        appointment = await AppointmentService.get_appointment(db, appointment_id, user_id, user_role)
        
        # Only patient or therapist can update (admin can too)
        if user_role not in ["admin"] and appointment.patient_id != user_id and appointment.therapist_id != user_id:
            raise ForbiddenError("You do not have permission to update this appointment")
        
        # Cannot update completed or cancelled appointments
        if appointment.status in ["completed", "cancelled"]:
            raise ForbiddenError(f"Cannot update appointment with status '{appointment.status}'")
        
        # Update fields
        if update_data.scheduled_at is not None:
            appointment.scheduled_at = update_data.scheduled_at
        if update_data.duration_minutes is not None:
            appointment.duration_minutes = update_data.duration_minutes
        if update_data.appointment_type is not None:
            appointment.appointment_type = update_data.appointment_type
        if update_data.notes_pre_appointment is not None:
            appointment.notes_pre_appointment = update_data.notes_pre_appointment
        if update_data.status is not None:
            appointment.status = update_data.status
        
        # Check for conflicts if time changed
        if update_data.scheduled_at is not None or update_data.duration_minutes is not None:
            end_time = appointment.scheduled_at + timedelta(minutes=appointment.duration_minutes)
            
            conflict_result = await db.execute(
                select(Appointment).where(
                    Appointment.appointment_id != appointment_id,
                    Appointment.therapist_id == appointment.therapist_id,
                    Appointment.status == "scheduled",
                    or_(
                        and_(
                            Appointment.scheduled_at <= appointment.scheduled_at,
                            Appointment.scheduled_at + timedelta(minutes=Appointment.duration_minutes) > appointment.scheduled_at
                        ),
                        and_(
                            Appointment.scheduled_at < end_time,
                            Appointment.scheduled_at + timedelta(minutes=Appointment.duration_minutes) >= end_time
                        )
                    )
                )
            )
            conflicting_appointment = conflict_result.scalar_one_or_none()
            
            if conflicting_appointment:
                raise ConflictError("Time conflict with existing appointment")
        
        await db.commit()
        await db.refresh(appointment)
        
        return appointment
    
    @staticmethod
    async def cancel_appointment(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str,
        cancel_data: AppointmentCancel
    ) -> Appointment:
        """
        Cancel an appointment.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID
            user_role: User role
            cancel_data: Cancellation data
            
        Returns:
            Cancelled appointment
            
        Raises:
            NotFoundError: If appointment not found
            ForbiddenError: If cannot cancel
        """
        appointment = await AppointmentService.get_appointment(db, appointment_id, user_id, user_role)
        
        # Only patient or therapist can cancel (admin can too)
        if user_role not in ["admin"] and appointment.patient_id != user_id and appointment.therapist_id != user_id:
            raise ForbiddenError("You do not have permission to cancel this appointment")
        
        # Cannot cancel already completed or cancelled appointments
        if appointment.status in ["completed", "cancelled"]:
            raise ForbiddenError(f"Cannot cancel appointment with status '{appointment.status}'")
        
        appointment.status = "cancelled"
        appointment.cancelled_at = datetime.utcnow()
        appointment.cancelled_by = user_id
        appointment.cancellation_reason = cancel_data.cancellation_reason
        
        await db.commit()
        await db.refresh(appointment)
        
        return appointment

