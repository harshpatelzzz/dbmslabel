"""
Session notes service.
"""
from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.session_note import SessionNote
from app.models.appointment import Appointment
from app.core.exceptions import NotFoundError, ForbiddenError, ConflictError
from app.notes.schemas import SessionNoteCreate, SessionNoteUpdate


class SessionNoteService:
    """Service for session notes operations."""
    
    @staticmethod
    async def create_note(
        db: AsyncSession,
        therapist_id: UUID,
        note_data: SessionNoteCreate
    ) -> SessionNote:
        """
        Create a session note.
        
        Args:
            db: Database session
            therapist_id: Therapist user ID
            note_data: Note data
            
        Returns:
            Created note
            
        Raises:
            NotFoundError: If appointment not found
            ForbiddenError: If therapist doesn't own appointment or appointment not completed
            ConflictError: If note already exists
        """
        # Verify appointment exists
        result = await db.execute(
            select(Appointment).where(Appointment.appointment_id == note_data.appointment_id)
        )
        appointment = result.scalar_one_or_none()
        
        if not appointment:
            raise NotFoundError("Appointment", str(note_data.appointment_id))
        
        # Verify therapist owns appointment
        if appointment.therapist_id != therapist_id:
            raise ForbiddenError("You do not have permission to create notes for this appointment")
        
        # Verify appointment is completed
        if appointment.status != "completed":
            raise ForbiddenError("Can only create notes for completed appointments")
        
        # Check if note already exists
        result = await db.execute(
            select(SessionNote).where(SessionNote.appointment_id == note_data.appointment_id)
        )
        existing_note = result.scalar_one_or_none()
        
        if existing_note:
            raise ConflictError("Note already exists for this appointment")
        
        # Create note
        note = SessionNote(
            appointment_id=note_data.appointment_id,
            therapist_id=therapist_id,
            note_content=note_data.note_content
        )
        
        db.add(note)
        await db.flush()
        await db.refresh(note)
        
        return note
    
    @staticmethod
    async def get_note(
        db: AsyncSession,
        appointment_id: UUID,
        user_id: UUID,
        user_role: str
    ) -> SessionNote:
        """
        Get session note for an appointment.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            user_id: User ID
            user_role: User role
            
        Returns:
            Session note
            
        Raises:
            NotFoundError: If note not found
            ForbiddenError: If user cannot access note
        """
        # Only therapist can access notes
        if user_role != "therapist":
            raise ForbiddenError("Only therapists can access session notes")
        
        result = await db.execute(
            select(SessionNote).where(SessionNote.appointment_id == appointment_id)
        )
        note = result.scalar_one_or_none()
        
        if not note:
            raise NotFoundError("Session note", str(appointment_id))
        
        # Verify therapist owns the note
        if note.therapist_id != user_id:
            raise ForbiddenError("You do not have permission to access this note")
        
        return note
    
    @staticmethod
    async def update_note(
        db: AsyncSession,
        appointment_id: UUID,
        therapist_id: UUID,
        update_data: SessionNoteUpdate
    ) -> SessionNote:
        """
        Update session note.
        
        Args:
            db: Database session
            appointment_id: Appointment ID
            therapist_id: Therapist ID
            update_data: Update data
            
        Returns:
            Updated note
            
        Raises:
            NotFoundError: If note not found
            ForbiddenError: If therapist doesn't own note
        """
        result = await db.execute(
            select(SessionNote).where(SessionNote.appointment_id == appointment_id)
        )
        note = result.scalar_one_or_none()
        
        if not note:
            raise NotFoundError("Session note", str(appointment_id))
        
        if note.therapist_id != therapist_id:
            raise ForbiddenError("You do not have permission to update this note")
        
        note.note_content = update_data.note_content
        
        await db.commit()
        await db.refresh(note)
        
        return note
    
    @staticmethod
    async def list_notes(
        db: AsyncSession,
        therapist_id: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[SessionNote]:
        """
        List session notes for a therapist.
        
        Args:
            db: Database session
            therapist_id: Therapist ID
            limit: Maximum results
            offset: Offset for pagination
            
        Returns:
            List of notes
        """
        result = await db.execute(
            select(SessionNote)
            .where(SessionNote.therapist_id == therapist_id)
            .order_by(SessionNote.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

