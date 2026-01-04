"""
Seed script for test data.
"""
import asyncio
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User
from app.models.appointment import Appointment
from app.models.chat_message import ChatMessage
from app.models.notification import Notification

# Create async engine
engine = create_async_engine(settings.DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def seed_data():
    """Seed database with test data."""
    async with AsyncSessionLocal() as session:
        try:
            # Create admin user
            admin = User(
                email="admin@neurosupport.com",
                password_hash=hash_password("admin123"),
                first_name="Admin",
                last_name="User",
                role="admin",
                is_active=True
            )
            session.add(admin)
            await session.flush()

            # Create therapist users
            therapist1 = User(
                email="therapist1@neurosupport.com",
                password_hash=hash_password("therapist123"),
                first_name="Dr. Sarah",
                last_name="Johnson",
                role="therapist",
                phone="+1234567890",
                is_active=True
            )
            therapist2 = User(
                email="therapist2@neurosupport.com",
                password_hash=hash_password("therapist123"),
                first_name="Dr. Michael",
                last_name="Chen",
                role="therapist",
                phone="+1234567891",
                is_active=True
            )
            session.add(therapist1)
            session.add(therapist2)
            await session.flush()

            # Create patient users
            patient1 = User(
                email="patient1@neurosupport.com",
                password_hash=hash_password("patient123"),
                first_name="John",
                last_name="Doe",
                role="patient",
                phone="+1234567892",
                date_of_birth=datetime(1990, 1, 1).date(),
                is_active=True
            )
            patient2 = User(
                email="patient2@neurosupport.com",
                password_hash=hash_password("patient123"),
                first_name="Jane",
                last_name="Smith",
                role="patient",
                phone="+1234567893",
                date_of_birth=datetime(1985, 5, 15).date(),
                is_active=True
            )
            session.add(patient1)
            session.add(patient2)
            await session.flush()

            # Create appointments
            appointment1 = Appointment(
                patient_id=patient1.user_id,
                therapist_id=therapist1.user_id,
                scheduled_at=datetime.utcnow() + timedelta(days=1),
                duration_minutes=60,
                status="scheduled",
                appointment_type="therapy_session"
            )
            appointment2 = Appointment(
                patient_id=patient2.user_id,
                therapist_id=therapist1.user_id,
                scheduled_at=datetime.utcnow() + timedelta(days=2),
                duration_minutes=45,
                status="scheduled",
                appointment_type="consultation"
            )
            session.add(appointment1)
            session.add(appointment2)
            await session.flush()

            # Create chat messages
            message1 = ChatMessage(
                appointment_id=appointment1.appointment_id,
                sender_id=patient1.user_id,
                message_text="Hello, I'm looking forward to our session.",
                is_read=True
            )
            message2 = ChatMessage(
                appointment_id=appointment1.appointment_id,
                sender_id=therapist1.user_id,
                message_text="Hello! I'm excited to work with you. How are you feeling today?",
                is_read=True
            )
            session.add(message1)
            session.add(message2)
            await session.flush()

            # Create notifications
            notification1 = Notification(
                user_id=patient1.user_id,
                notification_type="appointment_reminder",
                title="Appointment Reminder",
                message="You have an appointment tomorrow at 10:00 AM",
                is_read=False
            )
            notification2 = Notification(
                user_id=therapist1.user_id,
                notification_type="new_message",
                title="New Message",
                message="You have a new message from John Doe",
                is_read=False
            )
            session.add(notification1)
            session.add(notification2)

            await session.commit()
            print("✅ Seed data created successfully!")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Error seeding data: {e}")
            raise
        finally:
            await session.close()


if __name__ == "__main__":
    asyncio.run(seed_data())

