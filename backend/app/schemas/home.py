"""Response shape for GET /api/v1/home: everything the Home page shows."""

from datetime import date

from pydantic import BaseModel, Field

from app.schemas.dashboard import (
    ActivityEntry,
    IncidentFeedEntry,
    RecommendedAction,
    UnifiedBriefResponse,
)


class HomeTile(BaseModel):
    value: float | None = None
    status: str | None = None
    note: str = ""


class HomeTiles(BaseModel):
    health: HomeTile = Field(default_factory=HomeTile)
    outside_appetite: HomeTile = Field(default_factory=HomeTile)
    open_incidents: HomeTile = Field(default_factory=HomeTile)
    open_high: int = 0
    open_actions: HomeTile = Field(default_factory=HomeTile)


class HomeAction(RecommendedAction):
    # risk | risks | incident | incidents | category | none
    target_kind: str = "none"


class HomeRiskRow(BaseModel):
    id: str
    title: str | None = None
    level: str | None = None
    residual: float | None = None
    tags: list[str] = Field(default_factory=list)


class HomeIncidentRow(BaseModel):
    id: str
    title: str | None = None
    severity: str | None = None
    status: str | None = None
    tags: list[str] = Field(default_factory=list)


class HomeFocus(BaseModel):
    kind: str = ""
    id: str = ""


class HomeSetupStep(BaseModel):
    # workspace | matrix | appetite | risks | incidents | team | briefings | followup
    key: str
    done: bool = False


class HomeSetup(BaseModel):
    matrix: bool = False
    appetite: bool = False
    risks: bool = False
    incidents: bool = False
    team: bool = False
    # Daily brief switched on with a recipient (brief.brief_set_up).
    briefings: bool = False
    # At least one risk owner has a saved email (Taxonomy, Dept/Risk Owner).
    followup: bool = False
    # Setup status: the steps that apply to this workspace's modules, in order,
    # and the share done. Home, the top bar pill and the Ready screen all read these.
    steps: list[HomeSetupStep] = Field(default_factory=list)
    done_count: int = 0
    total: int = 0
    percent: int = 0
    # True while the workspace has no risks and no incidents: Home shows the setup view.
    first_run: bool = True


class HomeOwnerAwaiting(BaseModel):
    # Owner follow-ups the risk team has to pick up (no answer after reminder, no owner, no email).
    risks: int = 0
    incidents: int = 0
    # Owner answers waiting for the risk team to approve or reject (batch 6).
    review_risks: int = 0
    review_incidents: int = 0


class HomeResponse(BaseModel):
    first_name: str | None = None
    workspace: str = ""
    # Workspace clock (Settings time zone): drives the greeting, the sky and the date line.
    timezone: str = "UTC"
    local_date: date | None = None
    day_part: str = "morning"
    status: str = ""
    confidence: str = ""
    verdict: str = ""
    focus: HomeFocus | None = None
    tiles: HomeTiles = Field(default_factory=HomeTiles)
    actions: list[HomeAction] = Field(default_factory=list)
    actions_total: int = 0
    top_risks: list[HomeRiskRow] = Field(default_factory=list)
    open_incidents: list[HomeIncidentRow] = Field(default_factory=list)
    activity_feed: list[ActivityEntry] = Field(default_factory=list)
    incident_feed: list[IncidentFeedEntry] = Field(default_factory=list)
    brief: UnifiedBriefResponse | None = None
    setup: HomeSetup = Field(default_factory=HomeSetup)
    owner_awaiting: HomeOwnerAwaiting = Field(default_factory=HomeOwnerAwaiting)
