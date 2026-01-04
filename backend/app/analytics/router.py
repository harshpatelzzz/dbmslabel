"""
Analytics routes.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.analytics.schemas import AnalyticsReportResponse, ReportGenerateRequest
from app.analytics.service import AnalyticsService
from uuid import UUID

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.post("/reports", response_model=AnalyticsReportResponse, status_code=201)
async def generate_report(
    report_data: ReportGenerateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate an analytics report."""
    service = AnalyticsService()
    report = await service.generate_report(db, current_user.user_id, current_user.role, report_data)
    return report


@router.get("/reports", response_model=List[AnalyticsReportResponse])
async def get_reports(
    report_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get analytics reports for current user."""
    service = AnalyticsService()
    reports = await service.get_reports(db, current_user.user_id, report_type, limit, offset)
    return reports


@router.get("/reports/{report_id}", response_model=AnalyticsReportResponse)
async def get_report(
    report_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific analytics report."""
    service = AnalyticsService()
    report = await service.get_report(db, report_id, current_user.user_id)
    return report

