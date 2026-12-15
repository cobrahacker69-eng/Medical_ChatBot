"""Private MedInsight foundation. Frozen DDL, no mutable model imports."""
from alembic import op

revision = "001_private"
down_revision = None


def upgrade():
    op.execute("CREATE SCHEMA medinsight")
    op.execute("CREATE ROLE medinsight_runtime NOLOGIN NOINHERIT")
    op.execute("REVOKE ALL ON SCHEMA medinsight, medinsight_meta FROM PUBLIC, anon, authenticated, service_role, medinsight_runtime")
    for statement in DDL:
        op.execute(statement)
    op.execute("REVOKE ALL ON ALL TABLES IN SCHEMA medinsight, medinsight_meta FROM PUBLIC, anon, authenticated, service_role, medinsight_runtime")
    op.execute("GRANT USAGE ON SCHEMA medinsight TO medinsight_runtime")
    for name in TABLES:
        op.execute(f"ALTER TABLE medinsight.{name} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE medinsight.{name} FORCE ROW LEVEL SECURITY")
    for name in ("conversations", "messages", "conversation_context"):
        predicate = "user_id = nullif(current_setting('medinsight.owner', true), '')::uuid"
        op.execute(f"CREATE POLICY owned ON medinsight.{name} TO medinsight_runtime "
                   f"USING ({predicate}) WITH CHECK ({predicate})")
        op.execute(f"GRANT SELECT, INSERT ON medinsight.{name} TO medinsight_runtime")
    op.execute("GRANT DELETE, UPDATE(title, revision, updated_at) ON medinsight.conversations TO medinsight_runtime")
    op.execute("GRANT UPDATE(memory, urgency_floor, reasons, updated_at) ON medinsight.conversation_context TO medinsight_runtime")
    op.execute("""CREATE FUNCTION medinsight.keep_emergency() RETURNS trigger
        LANGUAGE plpgsql SET search_path = pg_catalog AS $$
        BEGIN
          IF OLD.urgency_floor = 'emergency' AND NEW.urgency_floor <> 'emergency' THEN
            RAISE EXCEPTION 'Emergency floor protected';
          END IF;
          RETURN NEW;
        END $$""")
    op.execute("REVOKE EXECUTE ON FUNCTION medinsight.keep_emergency() FROM PUBLIC, anon, authenticated, service_role")
    op.execute("""CREATE TRIGGER protect_floor BEFORE UPDATE ON medinsight.conversation_context
                  FOR EACH ROW EXECUTE FUNCTION medinsight.keep_emergency()""")


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a tested backup or roll forward.")

TABLES = ('profiles', 'audit_events', 'consents', 'conversations', 'emergency_contacts', 'health_profiles', 'medical_reports', 'preferences', 'assessments', 'conversation_context', 'feedback', 'messages', 'report_findings', 'assessment_symptoms')
DDL = (
    """CREATE TABLE medinsight.profiles (
    id UUID NOT NULL,
    display_name VARCHAR(80),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(id) REFERENCES auth.users (id) ON DELETE CASCADE
)""",
    """CREATE TABLE medinsight.audit_events (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID,
    category VARCHAR(24) NOT NULL,
    action VARCHAR(24) NOT NULL,
    outcome VARCHAR(16) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CHECK (category IN ('security','privacy','storage') AND action IN ('access','write','delete','consent','login','logout') AND outcome IN ('success','denied','failure')),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE SET NULL
)""",
    """CREATE INDEX ix_medinsight_audit_events_user_id ON medinsight.audit_events (user_id)""",
    """CREATE TABLE medinsight.consents (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    purpose VARCHAR(32) NOT NULL,
    policy_version VARCHAR(64) NOT NULL,
    granted BOOLEAN NOT NULL,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CHECK (purpose IN ('chat_retention','health_memory','external_ai')),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX consent_history ON medinsight.consents (user_id, purpose, recorded_at)""",
    """CREATE INDEX ix_medinsight_consents_user_id ON medinsight.consents (user_id)""",
    """CREATE TABLE medinsight.conversations (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    title VARCHAR(120) NOT NULL,
    revision INTEGER DEFAULT '0' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (id, user_id),
    CHECK (revision >= 0 AND length(trim(title)) > 0),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_conversations_user_id ON medinsight.conversations (user_id)""",
    """CREATE INDEX recent_chats ON medinsight.conversations (user_id, updated_at)""",
    """CREATE TABLE medinsight.emergency_contacts (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    contact_name VARCHAR(100) NOT NULL,
    relationship VARCHAR(60),
    phone VARCHAR(32) NOT NULL,
    preferred BOOLEAN DEFAULT false NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_emergency_contacts_user_id ON medinsight.emergency_contacts (user_id)""",
    """CREATE TABLE medinsight.health_profiles (
    user_id UUID NOT NULL,
    age_group VARCHAR(40),
    allergies JSONB,
    conditions JSONB,
    medications JSONB,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (user_id),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE TABLE medinsight.medical_reports (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    title VARCHAR(160) NOT NULL,
    report_type VARCHAR(80) NOT NULL,
    object_id UUID,
    status VARCHAR(24) NOT NULL,
    report_date DATE,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (id, user_id),
    CHECK (status IN ('pending','processing','complete','failed')),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE,
    UNIQUE (object_id)
)""",
    """CREATE INDEX ix_medinsight_medical_reports_user_id ON medinsight.medical_reports (user_id)""",
    """CREATE TABLE medinsight.preferences (
    user_id UUID NOT NULL,
    theme VARCHAR(32),
    language VARCHAR(16),
    text_size VARCHAR(16),
    contrast BOOLEAN,
    explanation_detail VARCHAR(32),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (user_id),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE TABLE medinsight.assessments (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    conversation_id UUID,
    urgency VARCHAR(32) NOT NULL,
    reasons JSONB NOT NULL,
    next_action TEXT NOT NULL,
    source_references JSONB NOT NULL,
    rules_version VARCHAR(64) NOT NULL,
    model_version VARCHAR(128),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(conversation_id, user_id) REFERENCES medinsight.conversations (id, user_id) ON DELETE CASCADE,
    UNIQUE (id, user_id),
    CHECK (urgency IN ('undetermined','information','clinical_review','urgent','emergency')),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_assessments_conversation_id ON medinsight.assessments (conversation_id)""",
    """CREATE INDEX ix_medinsight_assessments_user_id ON medinsight.assessments (user_id)""",
    """CREATE TABLE medinsight.conversation_context (
    conversation_id UUID NOT NULL,
    user_id UUID NOT NULL,
    memory JSONB NOT NULL,
    urgency_floor VARCHAR(32) NOT NULL,
    reasons JSONB NOT NULL,
    state_version INTEGER NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (conversation_id),
    FOREIGN KEY(conversation_id, user_id) REFERENCES medinsight.conversations (id, user_id) ON DELETE CASCADE,
    CHECK (urgency_floor IN ('undetermined','information','clinical_review','urgent','emergency')),
    CHECK (state_version > 0 AND jsonb_typeof(memory)='object' AND jsonb_typeof(reasons)='array'),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_conversation_context_user_id ON medinsight.conversation_context (user_id)""",
    """CREATE TABLE medinsight.feedback (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    conversation_id UUID,
    category VARCHAR(40) NOT NULL,
    rating INTEGER,
    comments VARCHAR(1000),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(conversation_id, user_id) REFERENCES medinsight.conversations (id, user_id) ON DELETE CASCADE,
    CHECK (rating BETWEEN 1 AND 5),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_feedback_conversation_id ON medinsight.feedback (conversation_id)""",
    """CREATE INDEX ix_medinsight_feedback_user_id ON medinsight.feedback (user_id)""",
    """CREATE TABLE medinsight.messages (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    conversation_id UUID NOT NULL,
    role VARCHAR(12) NOT NULL,
    content TEXT NOT NULL,
    structured_response JSONB,
    source_references JSONB NOT NULL,
    provider_mode VARCHAR(40),
    sequence_number INTEGER NOT NULL,
    request_id VARCHAR(128) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(conversation_id, user_id) REFERENCES medinsight.conversations (id, user_id) ON DELETE CASCADE,
    UNIQUE (conversation_id, sequence_number),
    UNIQUE (conversation_id, request_id, role),
    CHECK (role IN ('user','assistant') AND sequence_number > 0 AND length(request_id)>0 AND jsonb_typeof(source_references)='array'),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_messages_user_id ON medinsight.messages (user_id)""",
    """CREATE TABLE medinsight.report_findings (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    report_id UUID NOT NULL,
    measurement VARCHAR(120) NOT NULL,
    reported_value TEXT NOT NULL,
    unit VARCHAR(60),
    reference_range TEXT,
    uncertainty TEXT,
    verified BOOLEAN DEFAULT false NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(report_id, user_id) REFERENCES medinsight.medical_reports (id, user_id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_report_findings_report_id ON medinsight.report_findings (report_id)""",
    """CREATE INDEX ix_medinsight_report_findings_user_id ON medinsight.report_findings (user_id)""",
    """CREATE TABLE medinsight.assessment_symptoms (
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    user_id UUID NOT NULL,
    assessment_id UUID NOT NULL,
    symptom_name VARCHAR(128) NOT NULL,
    presence VARCHAR(16) NOT NULL,
    severity VARCHAR(64),
    duration VARCHAR(100),
    context TEXT,
    uncertainty TEXT,
    PRIMARY KEY (id),
    FOREIGN KEY(assessment_id, user_id) REFERENCES medinsight.assessments (id, user_id) ON DELETE CASCADE,
    CHECK (presence IN ('present','absent','historical','uncertain')),
    FOREIGN KEY(user_id) REFERENCES medinsight.profiles (id) ON DELETE CASCADE
)""",
    """CREATE INDEX ix_medinsight_assessment_symptoms_assessment_id ON medinsight.assessment_symptoms (assessment_id)""",
    """CREATE INDEX ix_medinsight_assessment_symptoms_user_id ON medinsight.assessment_symptoms (user_id)""",
)
