# app/models/owner_request.py

import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.sql import func
from app.db.base import Base


class OwnerRequest(Base):
    """One owner follow-up per record, trigger and event (migration 079)."""
    __tablename__ = "owner_requests"
    __table_args__ = (
        UniqueConstraint("tenant_id", "record_type", "record_id", "trigger", "event_key",
                         name="uq_owner_requests_event"),
    )

    id            = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id     = Column(PG_UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    record_type   = Column(Text, nullable=False)
    record_id     = Column(Text, nullable=False)
    trigger       = Column(Text, nullable=False)
    event_key     = Column(Text, nullable=False, server_default="")
    owner_name    = Column(Text)
    owner_email   = Column(Text)
    status        = Column(Text, nullable=False, server_default="queued")
    token_hash    = Column(Text, unique=True)
    prev_token_hash = Column(Text, unique=True)   # first link, still valid after a reminder (081)
    urgent        = Column(Boolean, nullable=False, server_default="false")  # sent at once, 1-day clock (081)
    email_id      = Column(Text)   # Resend id of the email that carried it, for bounce reports (082)
    expires_at    = Column(DateTime(timezone=True))
    send_attempts = Column(Integer, nullable=False, server_default="0")
    sent_at       = Column(DateTime(timezone=True))
    reminded_at   = Column(DateTime(timezone=True))
    awaiting_at   = Column(DateTime(timezone=True))
    responded_at  = Column(DateTime(timezone=True))
    responded_by  = Column(Text)
    response      = Column(JSONB)
    answer          = Column(Text)
    responder_name  = Column(Text)
    responder_email = Column(Text)
    review_status   = Column(Text)
    reviewed_by     = Column(Text)
    reviewed_at     = Column(DateTime(timezone=True))
    review_note     = Column(Text)
    created_by    = Column(Text)
    created_at    = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at    = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class OwnerLoopSettings(Base):
    """Per-workspace owner loop trigger switches (migration 079)."""
    __tablename__ = "owner_loop_settings"

    tenant_id  = Column(PG_UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True)
    triggers   = Column(JSONB, nullable=False, server_default="{}")
    updated_by = Column(Text)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class OwnerEmailBounce(Base):
    """An owner address Resend reported as bounced, complained or suppressed (migration 082).
    No owner emails go to it until it is entered again on the owner list."""
    __tablename__ = "owner_email_bounces"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_owner_email_bounces"),)

    id         = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id  = Column(PG_UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    email      = Column(Text, nullable=False)
    reason     = Column(Text, nullable=False)
    detail     = Column(Text)
    email_id   = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
