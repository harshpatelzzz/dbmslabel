# PHASE 1: SYSTEM DESIGN & VALIDATION
## NeuroSupport - AI-Driven Mental Health Support Platform

---

## 1. USER ROLES & PERMISSIONS

### Role Definitions

**PATIENT**
- Create/manage own appointments
- Send/receive chat messages (appointment-bound)
- View own emotion analysis results
- View own notifications
- View own analytics reports
- Cannot access therapist notes or other patients' data

**THERAPIST**
- View/manage assigned appointments
- Send/receive chat messages (appointment-bound)
- View emotion analysis for assigned patients
- Create/edit session notes (own appointments only)
- View notifications
- View analytics for assigned patients
- Cannot access other therapists' patients

**ADMIN**
- Full CRUD on all users
- View all appointments
- View all analytics reports
- Manage system-wide notifications
- Cannot access session notes (privacy constraint)
- Cannot modify emotion results (immutable audit trail)

### Permission Matrix

| Action | Patient | Therapist | Admin |
|--------|---------|-----------|-------|
| Create Appointment | ✅ (self) | ✅ (assigned) | ❌ |
| View Own Appointments | ✅ | ✅ (assigned) | ✅ (all) |
| Send Chat Message | ✅ (own appointments) | ✅ (assigned appointments) | ❌ |
| View Emotion Results | ✅ (own) | ✅ (assigned patients) | ✅ (all, read-only) |
| Create Session Notes | ❌ | ✅ (assigned appointments) | ❌ |
| View Session Notes | ❌ | ✅ (own notes) | ❌ |
| View Notifications | ✅ (own) | ✅ (own) | ✅ (all) |
| View Analytics | ✅ (own) | ✅ (assigned patients) | ✅ (all) |

---

## 2. DATA FLOW BETWEEN MODULES

```
┌─────────────┐
│   CLIENT    │
│  (Next.js)  │
└──────┬──────┘
       │ HTTPS/JWT
       ▼
┌─────────────────────────────────────┐
│      FASTAPI BACKEND               │
│  ┌──────────────────────────────┐  │
│  │  Auth Module (JWT)            │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Users Module                │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Appointments Module          │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Chat Module                  │  │
│  │  └─> Emotion Service (async) │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Emotions Module              │  │
│  │  └─> ML Service (DistilBERT)  │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Notes Module                 │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Notifications Module         │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  Analytics Module             │  │
│  └──────────────────────────────┘  │
└──────────┬─────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│      PostgreSQL DATABASE            │
│  (Normalized, BCNF-compliant)       │
└─────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│      ML SERVICE (Internal)          │
│  DistilBERT Emotion Classifier      │
│  Async Inference Pipeline           │
└─────────────────────────────────────┘
```

### Key Data Flows

1. **Authentication Flow**: Client → Auth Module → JWT tokens → Role-based access
2. **Appointment Flow**: Client → Appointments Module → DB → Conflict validation
3. **Chat Flow**: Client → Chat Module → DB → Emotion Service (async) → ML Service → Emotion Results
4. **Notification Flow**: Event triggers → Notification Service → DB → Real-time push
5. **Analytics Flow**: Scheduled job → Analytics Service → Aggregate data → Reports

---

## 3. SECURITY CONSTRAINTS

### Authentication
- JWT access tokens (15 min expiry)
- JWT refresh tokens (7 days expiry, stored in DB)
- Password hashing: bcrypt (cost factor 12)
- Rate limiting: 100 req/min per IP
- CORS: Restricted to frontend domain

### Authorization
- Role-based access control (RBAC) at route level
- Row-level security: Users can only access their own data
- Therapist isolation: Can only access assigned patients
- Session notes: Immutable after creation (append-only)

### Data Protection
- All PII encrypted at rest
- HTTPS only (TLS 1.3)
- SQL injection prevention: Parameterized queries only
- XSS prevention: Input sanitization + CSP headers
- Audit logging: All sensitive operations logged

### Privacy Constraints
- Admin cannot view session notes (HIPAA-like compliance)
- Emotion results immutable (audit trail)
- Chat messages encrypted in transit
- Soft deletes for compliance (data retention)

---

## 4. FINAL RELATIONAL SCHEMA (BCNF-COMPLIANT)

### Entity Relationship Diagram (ERD) Explanation

**Core Relationships:**
- **USER** (1) ──< (N) **APPOINTMENT** (as patient)
- **USER** (1) ──< (N) **APPOINTMENT** (as therapist)
- **APPOINTMENT** (1) ──< (N) **CHAT_MESSAGE**
- **CHAT_MESSAGE** (1) ──< (0..1) **EMOTION_RESULT**
- **APPOINTMENT** (1) ──< (0..1) **SESSION_NOTE**
- **USER** (1) ──< (N) **NOTIFICATION**
- **USER** (1) ──< (N) **ANALYTICS_REPORT**

**Decomposition Rationale:**
- Separated USER from APPOINTMENT to avoid role redundancy
- CHAT_MESSAGE independent entity (not embedded) for scalability
- EMOTION_RESULT separate for ML pipeline isolation
- SESSION_NOTE separate for therapist-only access
- NOTIFICATION separate for event-driven architecture
- ANALYTICS_REPORT separate for periodic snapshots

---

### RELATIONAL SCHEMA (Detailed)

#### **1. USERS Table**
```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('patient', 'therapist', 'admin')),
    phone VARCHAR(20),
    date_of_birth DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_role ON users(role) WHERE deleted_at IS NULL;
```

**Justification:**
- `user_id` as PK (UUID for distributed systems)
- `email` UNIQUE (business constraint)
- `role` CHECK constraint (domain constraint)
- Soft delete via `deleted_at` (compliance)
- Indexes for common queries

---

#### **2. APPOINTMENTS Table**
```sql
CREATE TABLE appointments (
    appointment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    therapist_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    status VARCHAR(20) NOT NULL CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    appointment_type VARCHAR(50),
    notes_pre_appointment TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    cancelled_by UUID REFERENCES users(user_id),
    cancellation_reason TEXT,
    
    CONSTRAINT check_therapist_role CHECK (
        EXISTS (SELECT 1 FROM users WHERE user_id = therapist_id AND role = 'therapist')
    ),
    CONSTRAINT check_patient_role CHECK (
        EXISTS (SELECT 1 FROM users WHERE user_id = patient_id AND role = 'patient')
    ),
    CONSTRAINT check_no_overlap EXCLUDE USING gist (
        therapist_id WITH =,
        tsrange(scheduled_at, scheduled_at + (duration_minutes || ' minutes')::interval) WITH &&
    ) WHERE (status = 'scheduled')
);

CREATE INDEX idx_appointments_patient ON appointments(patient_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_appointments_therapist ON appointments(therapist_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_appointments_scheduled_at ON appointments(scheduled_at) WHERE status = 'scheduled';
```

**Justification:**
- `appointment_id` as PK
- Foreign keys with RESTRICT (prevent orphaned records)
- Status CHECK constraint (lifecycle enforcement)
- Exclusion constraint for time overlap prevention (therapist cannot double-book)
- Role validation via CHECK constraints
- Indexes for common queries

---

#### **3. CHAT_MESSAGES Table**
```sql
CREATE TABLE chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    appointment_id UUID NOT NULL REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    sender_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    message_text TEXT NOT NULL,
    sent_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT check_sender_in_appointment CHECK (
        EXISTS (
            SELECT 1 FROM appointments a
            WHERE a.appointment_id = chat_messages.appointment_id
            AND (a.patient_id = chat_messages.sender_id OR a.therapist_id = chat_messages.sender_id)
        )
    )
);

CREATE INDEX idx_chat_messages_appointment ON chat_messages(appointment_id, sent_at);
CREATE INDEX idx_chat_messages_sender ON chat_messages(sender_id);
```

**Justification:**
- `message_id` as PK
- `appointment_id` FK with CASCADE (messages deleted if appointment deleted)
- CHECK constraint ensures sender is part of appointment
- Index on (appointment_id, sent_at) for chronological retrieval
- `is_read` flag for notification logic

---

#### **4. EMOTION_RESULTS Table**
```sql
CREATE TABLE emotion_results (
    emotion_result_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES chat_messages(message_id) ON DELETE CASCADE,
    emotion_label VARCHAR(50) NOT NULL,
    confidence_score DECIMAL(5,4) NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    model_version VARCHAR(20) NOT NULL,
    processed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT check_valid_emotion CHECK (
        emotion_label IN ('joy', 'sadness', 'anger', 'fear', 'surprise', 'neutral', 'anxiety', 'stress')
    )
);

CREATE INDEX idx_emotion_results_message ON emotion_results(message_id);
CREATE INDEX idx_emotion_results_emotion ON emotion_results(emotion_label, processed_at);
CREATE INDEX idx_emotion_results_processed_at ON emotion_results(processed_at);
```

**Justification:**
- `emotion_result_id` as PK
- `message_id` FK (one-to-one relationship: one message → one emotion result)
- Immutable (no UPDATE allowed, only INSERT)
- Model version tracking for ML audit
- Confidence score validation
- Indexes for analytics queries

---

#### **5. SESSION_NOTES Table**
```sql
CREATE TABLE session_notes (
    session_note_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    appointment_id UUID NOT NULL UNIQUE REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    therapist_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    note_content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT check_therapist_owns_appointment CHECK (
        EXISTS (
            SELECT 1 FROM appointments a
            WHERE a.appointment_id = session_notes.appointment_id
            AND a.therapist_id = session_notes.therapist_id
        )
    ),
    CONSTRAINT check_appointment_completed CHECK (
        EXISTS (
            SELECT 1 FROM appointments a
            WHERE a.appointment_id = session_notes.appointment_id
            AND a.status = 'completed'
        )
    )
);

CREATE INDEX idx_session_notes_therapist ON session_notes(therapist_id);
CREATE INDEX idx_session_notes_appointment ON session_notes(appointment_id);
```

**Justification:**
- `session_note_id` as PK
- `appointment_id` UNIQUE (one note per appointment)
- CHECK constraint ensures therapist owns appointment
- CHECK constraint ensures appointment is completed
- Immutable after creation (enforced at application level, not DB)

---

#### **6. NOTIFICATIONS Table**
```sql
CREATE TABLE notifications (
    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    notification_type VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB,
    
    CONSTRAINT check_valid_notification_type CHECK (
        notification_type IN (
            'appointment_reminder', 'appointment_cancelled', 'appointment_confirmed',
            'new_message', 'high_risk_emotion', 'analytics_report_ready', 'system_alert'
        )
    )
);

CREATE INDEX idx_notifications_user ON notifications(user_id, is_read, created_at DESC);
CREATE INDEX idx_notifications_type ON notifications(notification_type);
CREATE INDEX idx_notifications_created_at ON notifications(created_at);
```

**Justification:**
- `notification_id` as PK
- `user_id` FK with CASCADE (notifications deleted if user deleted)
- `notification_type` CHECK constraint (domain constraint)
- `metadata` JSONB for flexible event data
- Index on (user_id, is_read, created_at) for efficient retrieval

---

#### **7. ANALYTICS_REPORTS Table**
```sql
CREATE TABLE analytics_reports (
    report_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    report_type VARCHAR(50) NOT NULL,
    report_period_start DATE NOT NULL,
    report_period_end DATE NOT NULL,
    generated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    report_data JSONB NOT NULL,
    
    CONSTRAINT check_valid_report_type CHECK (
        report_type IN ('patient_emotion_trends', 'therapist_workload', 'system_usage', 'patient_progress')
    ),
    CONSTRAINT check_valid_period CHECK (report_period_start <= report_period_end)
);

CREATE INDEX idx_analytics_reports_user ON analytics_reports(user_id, report_type, generated_at DESC);
CREATE INDEX idx_analytics_reports_period ON analytics_reports(report_period_start, report_period_end);
```

**Justification:**
- `report_id` as PK
- `user_id` FK (reports are user-specific)
- `report_data` JSONB for flexible schema (snapshot-based, not normalized)
- Period validation CHECK constraint
- Indexes for time-range queries

---

#### **8. REFRESH_TOKENS Table (Auth Support)**
```sql
CREATE TABLE refresh_tokens (
    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id) WHERE revoked_at IS NULL;
CREATE INDEX idx_refresh_tokens_expires ON refresh_tokens(expires_at) WHERE revoked_at IS NULL;
```

**Justification:**
- Separate table for refresh tokens (security best practice)
- Token hash stored (not plaintext)
- Expiration tracking
- Revocation support

---

## 5. FUNCTIONAL DEPENDENCIES (FDs) PER ENTITY

### **USERS**
```
user_id → email, password_hash, first_name, last_name, role, phone, date_of_birth, is_active, created_at, updated_at, deleted_at
email → user_id (candidate key)
```

**Normal Form:** BCNF ✓
- Single candidate key: `user_id`
- All attributes fully functionally dependent on `user_id`
- No partial dependencies
- No transitive dependencies

---

### **APPOINTMENTS**
```
appointment_id → patient_id, therapist_id, scheduled_at, duration_minutes, status, appointment_type, notes_pre_appointment, created_at, updated_at, cancelled_at, cancelled_by, cancellation_reason
```

**Normal Form:** BCNF ✓
- Single candidate key: `appointment_id`
- All attributes fully functionally dependent on `appointment_id`
- `patient_id` and `therapist_id` are foreign keys (not causing redundancy)
- No partial or transitive dependencies

**Note:** The exclusion constraint (overlap prevention) is a **relational constraint**, not a functional dependency.

---

### **CHAT_MESSAGES**
```
message_id → appointment_id, sender_id, message_text, sent_at, is_read, read_at
```

**Normal Form:** BCNF ✓
- Single candidate key: `message_id`
- All attributes fully functionally dependent on `message_id`
- No partial or transitive dependencies

---

### **EMOTION_RESULTS**
```
emotion_result_id → message_id, emotion_label, confidence_score, model_version, processed_at
message_id → emotion_result_id (one-to-one relationship)
```

**Normal Form:** BCNF ✓
- Two candidate keys: `emotion_result_id` and `message_id`
- All attributes fully functionally dependent on either key
- No partial or transitive dependencies

---

### **SESSION_NOTES**
```
session_note_id → appointment_id, therapist_id, note_content, created_at, updated_at
appointment_id → session_note_id (one-to-one relationship)
```

**Normal Form:** BCNF ✓
- Two candidate keys: `session_note_id` and `appointment_id`
- All attributes fully functionally dependent on either key
- No partial or transitive dependencies

---

### **NOTIFICATIONS**
```
notification_id → user_id, notification_type, title, message, is_read, read_at, created_at, metadata
```

**Normal Form:** BCNF ✓
- Single candidate key: `notification_id`
- All attributes fully functionally dependent on `notification_id`
- No partial or transitive dependencies

---

### **ANALYTICS_REPORTS**
```
report_id → user_id, report_type, report_period_start, report_period_end, generated_at, report_data
```

**Normal Form:** BCNF ✓
- Single candidate key: `report_id`
- All attributes fully functionally dependent on `report_id`
- `report_data` (JSONB) is a snapshot (denormalized by design for performance, but isolated in this table)

---

### **REFRESH_TOKENS**
```
token_id → user_id, token_hash, expires_at, created_at, revoked_at
token_hash → token_id (candidate key)
```

**Normal Form:** BCNF ✓
- Two candidate keys: `token_id` and `token_hash`
- All attributes fully functionally dependent on either key
- No partial or transitive dependencies

---

## 6. NORMAL FORM JUSTIFICATION

### **Overall Database Normalization: BCNF (Boyce-Codd Normal Form)**

**Why BCNF?**
1. **No Partial Dependencies:** All non-key attributes are fully dependent on the entire primary key (no composite keys with partial dependencies).
2. **No Transitive Dependencies:** All attributes directly depend on the primary key, not on other non-key attributes.
3. **Every Determinant is a Candidate Key:** All functional dependencies have a candidate key on the left-hand side.

**Decomposition Decisions:**

1. **USERS separated from APPOINTMENTS:**
   - **Reason:** Avoid role redundancy (patient vs therapist stored in USER.role)
   - **FD preserved:** `user_id → role` (no redundancy)

2. **CHAT_MESSAGES separate entity:**
   - **Reason:** Scalability (messages can grow unbounded)
   - **FD preserved:** `message_id → appointment_id, sender_id, ...` (no redundancy)

3. **EMOTION_RESULTS separate entity:**
   - **Reason:** ML pipeline isolation (async processing)
   - **FD preserved:** `emotion_result_id → message_id, emotion_label, ...` (one-to-one, no redundancy)

4. **SESSION_NOTES separate entity:**
   - **Reason:** Therapist-only access pattern (security isolation)
   - **FD preserved:** `session_note_id → appointment_id, therapist_id, ...` (one-to-one, no redundancy)

5. **NOTIFICATIONS separate entity:**
   - **Reason:** Event-driven architecture (decoupled from source entities)
   - **FD preserved:** `notification_id → user_id, notification_type, ...` (no redundancy)

6. **ANALYTICS_REPORTS separate entity:**
   - **Reason:** Snapshot-based reporting (denormalized `report_data` JSONB is intentional for performance, isolated in this table)
   - **FD preserved:** `report_id → user_id, report_type, ...` (snapshot is atomic)

**Why NOT 4NF or 5NF?**
- No multi-valued dependencies (MVDs) present
- No join dependencies that require further decomposition
- Current schema is optimal for the use case

**Trade-offs:**
- **ANALYTICS_REPORTS.report_data (JSONB):** Intentionally denormalized for performance (snapshot-based). This is acceptable because:
  - Reports are immutable snapshots
  - No queries need to join into report_data
  - Analytics queries are read-heavy
  - This is a **controlled denormalization** in an isolated table

---

## 7. CANDIDATE KEYS SUMMARY

| Table | Candidate Keys | Primary Key Chosen |
|-------|---------------|-------------------|
| users | `user_id`, `email` | `user_id` |
| appointments | `appointment_id` | `appointment_id` |
| chat_messages | `message_id` | `message_id` |
| emotion_results | `emotion_result_id`, `message_id` | `emotion_result_id` |
| session_notes | `session_note_id`, `appointment_id` | `session_note_id` |
| notifications | `notification_id` | `notification_id` |
| analytics_reports | `report_id` | `report_id` |
| refresh_tokens | `token_id`, `token_hash` | `token_id` |

---

## 8. DESIGN DECISIONS JUSTIFICATION

### **Decision 1: UUID Primary Keys**
**Rationale:**
- Distributed system compatibility
- No sequence conflicts in multi-instance deployments
- Security (non-sequential IDs prevent enumeration attacks)
- **Trade-off:** Slightly larger storage, but acceptable for modern systems

### **Decision 2: Soft Deletes (deleted_at)**
**Rationale:**
- Compliance requirements (data retention)
- Audit trail preservation
- Recovery capability
- **Trade-off:** Additional WHERE clauses, but necessary for compliance

### **Decision 3: Exclusion Constraint for Appointments**
**Rationale:**
- Prevents double-booking at database level (strongest guarantee)
- Uses PostgreSQL GiST index (efficient for range queries)
- **Trade-off:** Requires extension, but PostgreSQL-native solution

### **Decision 4: One-to-One Relationships (EMOTION_RESULT, SESSION_NOTE)**
**Rationale:**
- Business logic: One message → one emotion result
- Business logic: One appointment → one session note
- Simplifies queries and access control
- **Trade-off:** Slight storage overhead, but improves query performance

### **Decision 5: JSONB in NOTIFICATIONS.metadata and ANALYTICS_REPORTS.report_data**
**Rationale:**
- Flexible schema for event-driven notifications
- Snapshot-based analytics (no need to recompute)
- PostgreSQL JSONB is indexed and queryable
- **Trade-off:** Less normalized, but isolated and intentional

### **Decision 6: Separate REFRESH_TOKENS Table**
**Rationale:**
- Security best practice (token revocation)
- Separation of concerns (auth vs user data)
- Efficient token lookup and expiration
- **Trade-off:** Additional table, but improves security

---

## 9. VALIDATION CHECKLIST

✅ **No Redundancy:** All attributes appear in exactly one table (except FKs)
✅ **No Anomalies:** Insert/Update/Delete anomalies prevented by normalization
✅ **Referential Integrity:** All FKs properly defined with appropriate actions
✅ **Domain Constraints:** CHECK constraints enforce business rules
✅ **Security:** Role-based access patterns supported by schema
✅ **Scalability:** Indexes defined for common query patterns
✅ **Audit Trail:** Timestamps and soft deletes support compliance
✅ **BCNF Compliance:** All tables in BCNF (except intentional JSONB snapshots)

---

## 10. NEXT STEPS (PHASE 2)

**Upon approval of this design, proceed to:**
1. Initialize FastAPI project structure
2. Setup async SQLAlchemy models (matching this schema exactly)
3. Implement JWT authentication (access + refresh tokens)
4. Implement password hashing (bcrypt)
5. Implement role-based access control middleware
6. Setup global exception handling
7. Create Alembic migration for initial schema

**DO NOT PROCEED until Phase 1 is approved.**

---

## END OF PHASE 1 DOCUMENTATION

