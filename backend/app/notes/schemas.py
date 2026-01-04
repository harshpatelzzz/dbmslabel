"""
Session notes schemas.
"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class SessionNoteCreate(BaseModel):
    """Session note creation schema."""
    appointment_id: UUID
    note_content: str = Field(..., min_length=1)


class SessionNoteUpdate(BaseModel):
    """Session note update schema."""
    note_content: str = Field(..., min_length=1)


class SessionNoteResponse(BaseModel):
    """Session note response schema."""
    session_note_id: UUID
    appointment_id: UUID
    therapist_id: UUID
    note_content: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

