from sqlalchemy import Column, String, Integer, DateTime, SmallInteger
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func
import uuid
from app.db.base import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, nullable=False, unique=True)
    name = Column(String)  # full name, written with first_name and last_name
    first_name = Column(String)
    last_name = Column(String)
    avatar_url = Column(String)  # profile photo, public URL in workspace-logos/avatars/
    last_login = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    supabase_uid  = Column(String, unique=True, nullable=True)
    password_hash = Column(String, nullable=True)
    created_via   = Column(String, nullable=True)
    token_version    = Column(Integer,      nullable=False, server_default="1")
    max_workspaces   = Column(SmallInteger, nullable=False, server_default="1")
    # Pulse use notice (migration 086): last accepted version, server time, browser.
    notice_version     = Column(String(16), nullable=True)
    notice_accepted_at = Column(DateTime(timezone=True), nullable=True)
    notice_accepted_ua = Column(String(512), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
