# app/schemas/owner_loop.py

from pydantic import BaseModel, Field, field_validator


class OwnerLoopTrigger(BaseModel):
    key: str
    record_type: str
    label: str
    description: str
    enabled: bool


class OwnerLoopSettingsResponse(BaseModel):
    triggers: list[OwnerLoopTrigger]


class OwnerLoopSettingsPatch(BaseModel):
    triggers: dict[str, bool]

    @field_validator("triggers")
    @classmethod
    def _size(cls, v: dict[str, bool]) -> dict[str, bool]:
        if len(v) > 50 or any(len(k) > 64 for k in v):
            raise ValueError("Too many trigger switches.")
        return v


# ── Owner response page (public, token-bound) ─────────────────────────────────

class RespondField(BaseModel):
    key: str
    label: str
    type: str                     # date, text, textarea, url, select, money
    required: bool
    options: list[str] | None = None
    help: str | None = None


class RespondAnswer(BaseModel):
    key: str
    label: str
    help: str
    fields: list[RespondField]


class RespondView(BaseModel):
    workspace: str
    logo_url: str | None = None   # workspace logo from Settings, shown in the page header
    record_type: str
    ref: str
    title: str
    rating: str
    due: str
    reason: str
    owner_name: str
    expires_at: str
    today: str                    # workspace date (ISO), the earliest date the owner may pick
    answers: list[RespondAnswer]


class RespondSubmit(BaseModel):
    answer: str = Field(min_length=1, max_length=40)
    responder_name: str = Field(min_length=1, max_length=120)
    responder_email: str | None = Field(default=None, max_length=320)
    fields: dict[str, str] = {}
    website: str = ''             # honeypot, always empty for people

    @field_validator("fields")
    @classmethod
    def _fields_size(cls, v: dict[str, str]) -> dict[str, str]:
        if len(v) > 10 or any(len(k) > 40 or len(x) > 2000 for k, x in v.items()):
            raise ValueError("Too many or too long answers.")
        return v


class RespondResult(BaseModel):
    message: str
    needs_review: bool


# ── Risk team review ──────────────────────────────────────────────────────────

class OwnerResponseItem(BaseModel):
    id: str
    record_type: str
    record_id: str
    title: str
    trigger_label: str
    owner_name: str
    answer: str
    answer_label: str
    details: dict[str, str]
    responder_name: str
    responder_email: str | None
    responded_at: str | None
    review_status: str | None
    reviewed_by: str | None
    reviewed_at: str | None
    review_note: str | None
    # "Not mine" answers: the name the owner suggested, if any (pre-selects the new owner).
    suggested_owner: str | None = None


class OwnerAwaitingItem(BaseModel):
    id: str
    record_type: str
    record_id: str
    title: str
    trigger_label: str
    owner_name: str
    status: str                   # awaiting, unreachable, no_owner
    status_label: str
    raised_at: str | None
    sent_at: str | None
    reminded_at: str | None
    awaiting_at: str | None


class CloseRequest(BaseModel):
    note: str = Field(min_length=1, max_length=1000)

    @field_validator("note")
    @classmethod
    def _note(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Add a note saying how it was followed up.")
        return v


class ReviewDecision(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
    new_owner: str | None = Field(default=None, max_length=200)


class OwnerEmailFix(BaseModel):
    """An email for the owner of an Awaiting owner item, saved on the owner list."""
    email: str = Field(min_length=3, max_length=254)


class OwnerEmailFixResult(BaseModel):
    owner: str
    email: str
    resent: int
    paused: bool


class OwnerBellItem(BaseModel):
    id: str
    record_type: str
    record_id: str
    title: str
    owner_name: str
    answer_label: str
    responded_at: str | None
    needs_review: bool
    unread: bool


class OwnerBell(BaseModel):
    unread: int
    needs_review: int
    items: list[OwnerBellItem]


class OwnerPendingAnswer(BaseModel):
    """An owner answer on this record that waits for the risk team (record side panels)."""
    id: str
    answer: str
    answer_label: str
    owner_name: str
    responder_name: str
    responded_at: str | None
    details: dict[str, str]
