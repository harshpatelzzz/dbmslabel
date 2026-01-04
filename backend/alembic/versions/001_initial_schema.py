"""Initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('first_name', sa.String(100), nullable=False),
        sa.Column('last_name', sa.String(100), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('phone', sa.String(20), nullable=True),
        sa.Column('date_of_birth', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('patient', 'therapist', 'admin')", name='check_user_role')
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_users_role', 'users', ['role'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))

    # Create refresh_tokens table
    op.create_table(
        'refresh_tokens',
        sa.Column('token_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('token_hash', sa.String(255), nullable=False, unique=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE')
    )
    op.create_index('idx_refresh_tokens_user', 'refresh_tokens', ['user_id'], unique=False, postgresql_where=sa.text('revoked_at IS NULL'))
    op.create_index('idx_refresh_tokens_expires', 'refresh_tokens', ['expires_at'], unique=False, postgresql_where=sa.text('revoked_at IS NULL'))

    # Create appointments table
    op.create_table(
        'appointments',
        sa.Column('appointment_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('therapist_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('appointment_type', sa.String(50), nullable=True),
        sa.Column('notes_pre_appointment', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancelled_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['users.user_id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['therapist_id'], ['users.user_id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['cancelled_by'], ['users.user_id'], ondelete='SET NULL'),
        sa.CheckConstraint("status IN ('scheduled', 'completed', 'cancelled', 'no_show')", name='check_appointment_status'),
        sa.CheckConstraint('duration_minutes > 0', name='check_duration_positive')
    )
    op.create_index('idx_appointments_patient', 'appointments', ['patient_id'], unique=False)
    op.create_index('idx_appointments_therapist', 'appointments', ['therapist_id'], unique=False)
    op.create_index('idx_appointments_scheduled_at', 'appointments', ['scheduled_at'], unique=False, postgresql_where=sa.text("status = 'scheduled'"))
    
    # Create exclusion constraint for appointment overlap prevention (requires btree_gist extension)
    # Note: Exclusion constraint will be added via application-level validation for now
    # to avoid PostgreSQL extension issues. Can be enabled later if needed.
    # op.execute('CREATE EXTENSION IF NOT EXISTS btree_gist')
    # op.execute("""
    #     ALTER TABLE appointments
    #     ADD CONSTRAINT check_no_overlap
    #     EXCLUDE USING gist (
    #         therapist_id WITH =,
    #         tstzrange(scheduled_at, scheduled_at + (duration_minutes || ' minutes')::interval) WITH &&
    #     ) WHERE (status = 'scheduled')
    # """)

    # Create chat_messages table
    op.create_table(
        'chat_messages',
        sa.Column('message_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('appointment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sender_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('message_text', sa.Text(), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.appointment_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sender_id'], ['users.user_id'], ondelete='RESTRICT')
    )
    op.create_index('idx_chat_messages_appointment', 'chat_messages', ['appointment_id', 'sent_at'], unique=False)
    op.create_index('idx_chat_messages_sender', 'chat_messages', ['sender_id'], unique=False)

    # Create emotion_results table
    op.create_table(
        'emotion_results',
        sa.Column('emotion_result_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('message_id', postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column('emotion_label', sa.String(50), nullable=False),
        sa.Column('confidence_score', sa.Numeric(5, 4), nullable=False),
        sa.Column('model_version', sa.String(20), nullable=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['message_id'], ['chat_messages.message_id'], ondelete='CASCADE'),
        sa.CheckConstraint(
            "emotion_label IN ('joy', 'sadness', 'anger', 'fear', 'surprise', 'neutral', 'anxiety', 'stress')",
            name='check_valid_emotion'
        ),
        sa.CheckConstraint('confidence_score >= 0 AND confidence_score <= 1', name='check_confidence_range')
    )
    op.create_index('idx_emotion_results_message', 'emotion_results', ['message_id'], unique=False)
    op.create_index('idx_emotion_results_emotion', 'emotion_results', ['emotion_label', 'processed_at'], unique=False)
    op.create_index('idx_emotion_results_processed_at', 'emotion_results', ['processed_at'], unique=False)

    # Create session_notes table
    op.create_table(
        'session_notes',
        sa.Column('session_note_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('appointment_id', postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column('therapist_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('note_content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.appointment_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['therapist_id'], ['users.user_id'], ondelete='RESTRICT')
    )
    op.create_index('idx_session_notes_therapist', 'session_notes', ['therapist_id'], unique=False)
    op.create_index('idx_session_notes_appointment', 'session_notes', ['appointment_id'], unique=False)

    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('notification_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('metadata', postgresql.JSONB(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.CheckConstraint(
            "notification_type IN ('appointment_reminder', 'appointment_cancelled', 'appointment_confirmed', 'new_message', 'high_risk_emotion', 'analytics_report_ready', 'system_alert')",
            name='check_valid_notification_type'
        )
    )
    op.create_index('idx_notifications_user', 'notifications', ['user_id', 'is_read', sa.text('created_at DESC')], unique=False)
    op.create_index('idx_notifications_type', 'notifications', ['notification_type'], unique=False)
    op.create_index('idx_notifications_created_at', 'notifications', ['created_at'], unique=False)

    # Create analytics_reports table
    op.create_table(
        'analytics_reports',
        sa.Column('report_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('report_type', sa.String(50), nullable=False),
        sa.Column('report_period_start', sa.Date(), nullable=False),
        sa.Column('report_period_end', sa.Date(), nullable=False),
        sa.Column('generated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('report_data', postgresql.JSONB(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.CheckConstraint(
            "report_type IN ('patient_emotion_trends', 'therapist_workload', 'system_usage', 'patient_progress')",
            name='check_valid_report_type'
        ),
        sa.CheckConstraint('report_period_start <= report_period_end', name='check_valid_period')
    )
    op.create_index('idx_analytics_reports_user', 'analytics_reports', ['user_id', 'report_type', sa.text('generated_at DESC')], unique=False)
    op.create_index('idx_analytics_reports_period', 'analytics_reports', ['report_period_start', 'report_period_end'], unique=False)


def downgrade() -> None:
    op.drop_table('analytics_reports')
    op.drop_table('notifications')
    op.drop_table('session_notes')
    op.drop_table('emotion_results')
    op.drop_table('chat_messages')
    op.execute('ALTER TABLE appointments DROP CONSTRAINT IF EXISTS check_no_overlap')
    op.drop_table('appointments')
    op.drop_table('refresh_tokens')
    op.drop_table('users')
    op.execute('DROP EXTENSION IF EXISTS btree_gist')

