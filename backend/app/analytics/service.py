"""
Analytics service.
"""
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from app.models.analytics_report import AnalyticsReport
from app.models.emotion_result import EmotionResult
from app.models.chat_message import ChatMessage
from app.models.appointment import Appointment
from app.models.user import User
from app.core.exceptions import NotFoundError, ForbiddenError
from app.analytics.schemas import ReportGenerateRequest


class AnalyticsService:
    """Service for analytics operations."""
    
    @staticmethod
    async def generate_report(
        db: AsyncSession,
        user_id: UUID,
        user_role: str,
        report_data: ReportGenerateRequest
    ) -> AnalyticsReport:
        """
        Generate an analytics report.
        
        Args:
            db: Database session
            user_id: User ID
            user_role: User role
            report_data: Report generation data
            
        Returns:
            Generated report
            
        Raises:
            ForbiddenError: If user cannot generate this report type
        """
        # Role-based report generation
        if report_data.report_type == "patient_emotion_trends" and user_role not in ["patient", "therapist", "admin"]:
            raise ForbiddenError("You do not have permission to generate this report")
        elif report_data.report_type == "therapist_workload" and user_role not in ["therapist", "admin"]:
            raise ForbiddenError("You do not have permission to generate this report")
        elif report_data.report_type == "system_usage" and user_role != "admin":
            raise ForbiddenError("Only admins can generate system usage reports")
        elif report_data.report_type == "patient_progress" and user_role not in ["patient", "therapist", "admin"]:
            raise ForbiddenError("You do not have permission to generate this report")
        
        # Generate report data based on type
        report_data_dict = await AnalyticsService._generate_report_data(
            db, user_id, user_role, report_data.report_type, report_data.report_period_start, report_data.report_period_end
        )
        
        # Create report
        report = AnalyticsReport(
            user_id=user_id,
            report_type=report_data.report_type,
            report_period_start=report_data.report_period_start,
            report_period_end=report_data.report_period_end,
            report_data=report_data_dict
        )
        
        db.add(report)
        await db.flush()
        await db.refresh(report)
        
        return report
    
    @staticmethod
    async def _generate_report_data(
        db: AsyncSession,
        user_id: UUID,
        user_role: str,
        report_type: str,
        period_start: date,
        period_end: date
    ) -> Dict[str, Any]:
        """Generate report data based on type."""
        if report_type == "patient_emotion_trends":
            # Get emotion trends for patient
            result = await db.execute(
                select(EmotionResult)
                .join(ChatMessage, EmotionResult.message_id == ChatMessage.message_id)
                .join(Appointment, ChatMessage.appointment_id == Appointment.appointment_id)
                .where(
                    Appointment.patient_id == user_id,
                    func.date(EmotionResult.processed_at) >= period_start,
                    func.date(EmotionResult.processed_at) <= period_end
                )
            )
            emotions = result.scalars().all()
            
            # Aggregate by emotion
            emotion_counts = {}
            for emotion in emotions:
                label = emotion.emotion_label
                emotion_counts[label] = emotion_counts.get(label, 0) + 1
            
            return {
                "emotion_distribution": emotion_counts,
                "total_analyses": len(emotions),
                "period": {"start": str(period_start), "end": str(period_end)}
            }
        
        elif report_type == "therapist_workload":
            # Get appointment statistics for therapist
            result = await db.execute(
                select(func.count(Appointment.appointment_id), func.sum(Appointment.duration_minutes))
                .where(
                    Appointment.therapist_id == user_id,
                    func.date(Appointment.scheduled_at) >= period_start,
                    func.date(Appointment.scheduled_at) <= period_end
                )
            )
            stats = result.first()
            
            return {
                "total_appointments": stats[0] or 0,
                "total_minutes": int(stats[1] or 0),
                "period": {"start": str(period_start), "end": str(period_end)}
            }
        
        elif report_type == "system_usage":
            # System-wide statistics
            users_result = await db.execute(select(func.count(User.user_id)))
            appointments_result = await db.execute(
                select(func.count(Appointment.appointment_id))
                .where(
                    func.date(Appointment.scheduled_at) >= period_start,
                    func.date(Appointment.scheduled_at) <= period_end
                )
            )
            
            return {
                "total_users": users_result.scalar() or 0,
                "total_appointments": appointments_result.scalar() or 0,
                "period": {"start": str(period_start), "end": str(period_end)}
            }
        
        else:  # patient_progress
            return {
                "message": "Patient progress report",
                "period": {"start": str(period_start), "end": str(period_end)}
            }
    
    @staticmethod
    async def get_reports(
        db: AsyncSession,
        user_id: UUID,
        report_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[AnalyticsReport]:
        """
        Get analytics reports for a user.
        
        Args:
            db: Database session
            user_id: User ID
            report_type: Optional report type filter
            limit: Maximum results
            offset: Offset for pagination
            
        Returns:
            List of reports
        """
        query = select(AnalyticsReport).where(AnalyticsReport.user_id == user_id)
        
        if report_type:
            query = query.where(AnalyticsReport.report_type == report_type)
        
        query = query.order_by(AnalyticsReport.generated_at.desc()).limit(limit).offset(offset)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def get_report(
        db: AsyncSession,
        report_id: UUID,
        user_id: UUID
    ) -> AnalyticsReport:
        """
        Get a specific report.
        
        Args:
            db: Database session
            report_id: Report ID
            user_id: User ID
            
        Returns:
            Report
            
        Raises:
            NotFoundError: If report not found
        """
        result = await db.execute(
            select(AnalyticsReport).where(
                AnalyticsReport.report_id == report_id,
                AnalyticsReport.user_id == user_id
            )
        )
        report = result.scalar_one_or_none()
        
        if not report:
            raise NotFoundError("Analytics report", str(report_id))
        
        return report

