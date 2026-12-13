"""My profile: the signed-in account's own name, photo and Pulse notice record."""

from datetime import datetime

from pydantic import BaseModel, Field


class ProfileResponse(BaseModel):
    first_name: str
    last_name: str
    email: str
    avatar_url: str | None = None
    # Pulse use notice. notice_browser is worked out here from the saved user agent.
    notice_version: str | None = None
    notice_accepted_at: datetime | None = None
    notice_browser: str | None = None
    current_notice_version: str
    notice_required: bool


class ProfileUpdate(BaseModel):
    first_name: str = Field(max_length=80)
    last_name: str = Field(max_length=80)


class NoticeAccept(BaseModel):
    version: str = Field(min_length=1, max_length=16)
