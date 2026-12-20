"""Schema shared by ORM queries and drift checks."""
from sqlalchemy import (Column, Table, MetaData, Uuid, ForeignKey, ForeignKeyConstraint,
                        UniqueConstraint, CheckConstraint, String, Integer, Text, Date,
                        Boolean, DateTime, Index, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    metadata = MetaData(schema="medinsight")


# Reference only. Excluded from migrations.
Table("users", Base.metadata, Column("id", Uuid, primary_key=True), schema="auth")


def key():
    return Column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))


def owner(single=False):
    return Column(Uuid, ForeignKey("medinsight.profiles.id", ondelete="CASCADE"),
                  primary_key=single, nullable=False, index=not single)


def link(field, parent):
    return ForeignKeyConstraint([field, "user_id"],
                                [f"medinsight.{parent}.id", f"medinsight.{parent}.user_id"],
                                ondelete="CASCADE")


def stamp():
    return Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


def required(kind):
    return Column(kind, nullable=False)


urgencies = "('undetermined','information','clinical_review','urgent','emergency')"


class Profile(Base):
    __tablename__ = "profiles"
    id = Column(Uuid, ForeignKey("auth.users.id", ondelete="CASCADE"), primary_key=True)
    display_name = Column(String(80))
    created_at = stamp()
    updated_at = stamp()


class ConversationRow(Base):
    __tablename__ = "conversations"
    id = key()
    user_id = owner()
    title = required(String(120))
    revision = Column(Integer, nullable=False, server_default="0")
    created_at = stamp()
    updated_at = stamp()
    __table_args__ = (UniqueConstraint("id", "user_id"),
                      CheckConstraint("revision >= 0 AND length(trim(title)) > 0"),
                      Index("recent_chats", "user_id", "updated_at"))


class Message(Base):
    __tablename__ = "messages"
    id = key()
    user_id = owner()
    conversation_id = required(Uuid)
    role = required(String(12))
    content = required(Text)
    structured_response = Column(JSONB)
    source_references = required(JSONB)
    provider_mode = Column(String(40))
    sequence_number = required(Integer)
    request_id = required(String(128))
    created_at = stamp()
    __table_args__ = (link("conversation_id", "conversations"),
                      UniqueConstraint("conversation_id", "sequence_number"),
                      UniqueConstraint("conversation_id", "request_id", "role"),
                      CheckConstraint("role IN ('user','assistant') AND sequence_number > 0 "
                                      "AND length(request_id)>0 AND jsonb_typeof(source_references)='array'"))


class Context(Base):
    __tablename__ = "conversation_context"
    conversation_id = Column(Uuid, primary_key=True)
    user_id = owner()
    memory = required(JSONB)
    urgency_floor = required(String(32))
    reasons = required(JSONB)
    state_version = required(Integer)
    updated_at = stamp()
    __table_args__ = (link("conversation_id", "conversations"),
                      CheckConstraint("urgency_floor IN " + urgencies),
                      CheckConstraint("state_version > 0 AND jsonb_typeof(memory)='object' "
                                      "AND jsonb_typeof(reasons)='array'"))


class Assessment(Base):
    __tablename__ = "assessments"
    id = key()
    user_id = owner()
    conversation_id = Column(Uuid, index=True)
    urgency = required(String(32))
    reasons = required(JSONB)
    next_action = required(Text)
    source_references = required(JSONB)
    rules_version = required(String(64))
    model_version = Column(String(128))
    created_at = stamp()
    __table_args__ = (link("conversation_id", "conversations"),
                      UniqueConstraint("id", "user_id"), CheckConstraint("urgency IN " + urgencies))


class Symptom(Base):
    __tablename__ = "assessment_symptoms"
    id = key()
    user_id = owner()
    assessment_id = Column(Uuid, nullable=False, index=True)
    symptom_name = required(String(128))
    presence = required(String(16))
    severity = Column(String(64))
    duration = Column(String(100))
    context = Column(Text)
    uncertainty = Column(Text)
    __table_args__ = (link("assessment_id", "assessments"),
                      CheckConstraint("presence IN ('present','absent','historical','uncertain')"))


class HealthProfile(Base):
    __tablename__ = "health_profiles"
    user_id = owner(True)
    preference = Column(String(160))
    age_group = Column(String(40))
    allergies = Column(JSONB)
    conditions = Column(JSONB)
    medications = Column(JSONB)
    updated_at = stamp()


class Report(Base):
    __tablename__ = "medical_reports"
    id = key()
    user_id = owner()
    title = required(String(160))
    report_type = required(String(80))
    object_id = Column(Uuid, unique=True)
    status = required(String(24))
    report_date = Column(Date)
    uploaded_at = stamp()
    __table_args__ = (UniqueConstraint("id", "user_id"),
                      CheckConstraint("status IN ('pending','processing','complete','failed')"))


class Finding(Base):
    __tablename__ = "report_findings"
    id = key()
    user_id = owner()
    report_id = Column(Uuid, nullable=False, index=True)
    measurement = required(String(120))
    reported_value = required(Text)
    unit = Column(String(60))
    reference_range = Column(Text)
    uncertainty = Column(Text)
    verified = Column(Boolean, server_default=text("false"), nullable=False)
    __table_args__ = (link("report_id", "medical_reports"),)


class Contact(Base):
    __tablename__ = "emergency_contacts"
    id = key()
    user_id = owner()
    contact_name = required(String(100))
    relationship = Column(String(60))
    phone = required(String(32))
    preferred = Column(Boolean, server_default=text("false"), nullable=False)
    created_at = stamp()


class Preferences(Base):
    __tablename__ = "preferences"
    user_id = owner(True)
    theme = Column(String(32))
    language = Column(String(16))
    text_size = Column(String(16))
    contrast = Column(Boolean)
    explanation_detail = Column(String(32))
    updated_at = stamp()


class Consent(Base):
    __tablename__ = "consents"
    id = key()
    user_id = owner()
    purpose = required(String(32))
    policy_version = required(String(64))
    granted = required(Boolean)
    recorded_at = stamp()
    __table_args__ = (CheckConstraint("purpose IN ('chat_retention','health_memory','external_ai')"),
                      Index("consent_history", "user_id", "purpose", "recorded_at"))


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id = key()
    user_id = Column(Uuid, ForeignKey("medinsight.profiles.id", ondelete="SET NULL"), index=True)
    category = required(String(24))
    action = required(String(24))
    outcome = required(String(16))
    created_at = stamp()
    __table_args__ = (CheckConstraint("category IN ('security','privacy','storage') AND "
                                      "action IN ('access','write','delete','consent','login','logout') "
                                      "AND outcome IN ('success','denied','failure')"),)


class Feedback(Base):
    __tablename__ = "feedback"
    id = key()
    user_id = owner()
    conversation_id = Column(Uuid, index=True)
    category = required(String(40))
    rating = Column(Integer)
    comments = Column(String(1000))
    created_at = stamp()
    __table_args__ = (link("conversation_id", "conversations"), CheckConstraint("rating BETWEEN 1 AND 5"))
