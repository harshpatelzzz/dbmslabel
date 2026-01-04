"""
Session notes routes.
"""
from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.models.user import User
from app.notes.schemas import SessionNoteCreate, SessionNoteUpdate, SessionNoteResponse
from app.notes.service import SessionNoteService
from uuid import UUID

router = APIRouter(prefix="/notes", tags=["session-notes"])


@router.post("", response_model=SessionNoteResponse, status_code=201)
async def create_note(
    note_data: SessionNoteCreate,
    current_user: User = Depends(require_role("therapist")),
    db: AsyncSession = Depends(get_db)
):
    """Create a session note (therapist only)."""
    service = SessionNoteService()
    note = await service.create_note(db, current_user.user_id, note_data)
    return note


@router.get("/appointments/{appointment_id}", response_model=SessionNoteResponse)
async def get_note(
    appointment_id: UUID,
    current_user: User = Depends(require_role("therapist")),
    db: AsyncSession = Depends(get_db)
):
    """Get session note for an appointment (therapist only)."""
    service = SessionNoteService()
    note = await service.get_note(db, appointment_id, current_user.user_id, current_user.role)
    return note


@router.patch("/appointments/{appointment_id}", response_model=SessionNoteResponse)
async def update_note(
    appointment_id: UUID,
    update_data: SessionNoteUpdate,
    current_user: User = Depends(require_role("therapist")),
    db: AsyncSession = Depends(get_db)
):
    """Update session note (therapist only)."""
    service = SessionNoteService()
    note = await service.update_note(db, appointment_id, current_user.user_id, update_data)
    return note


@router.get("", response_model=List[SessionNoteResponse])
async def list_notes(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_role("therapist")),
    db: AsyncSession = Depends(get_db)
):
    """List session notes for current therapist."""
    service = SessionNoteService()
    notes = await service.list_notes(db, current_user.user_id, limit, offset)
    return notes

