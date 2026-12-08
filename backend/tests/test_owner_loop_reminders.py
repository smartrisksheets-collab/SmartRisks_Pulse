"""
backend/tests/test_owner_loop_reminders.py

Owner loop batch 4: working days, urgent sends, the 8 AM daily summary, reminders
with a second link, the move to Awaiting owner, the risk team list and close, and
the Home count. Each test uses its own tenant in Africa/Lagos (UTC+1).
"""

import asyncio
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError
from app.models.audit_log import AuditLog
from app.models.owner_request import OwnerRequest
from app.models.tenant import Tenant
from app.schemas.incident import IncidentCreate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import CloseRequest, RespondSubmit
from app.schemas.risk import RiskCreate
from app.services import email as email_svc
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as svc
from app.services import owner_respond as respond_svc
from app.services import risk as risk_svc
from app.services.incident_severity import get_severity_ranks, high_severity_labels
from app.services.working_days import working_days_between

ACTOR = "analyst@x.com"
ALL = {"manage_risks": True, "manage_incidents": True}
LAGOS = ZoneInfo("Africa/Lagos")


def _monday() -> date:
    """The next Monday after today, so every date in a test is in the future."""
    d = date.today() + timedelta(days=1)
    return d + timedelta(days=(7 - d.weekday()) % 7)


def _at(d: date, hour: int = 8, minute: int = 10) -> datetime:
    """A Lagos wall time as a UTC datetime."""
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=LAGOS).astimezone(timezone.utc)


MON = _monday()
TUE, WED, THU, FRI = (MON + timedelta(days=i) for i in range(1, 5))
NEXT_TUE = MON + timedelta(days=8)


@pytest_asyncio.fixture(autouse=True)
async def _drain_error_log_writes():
    """4xx answers write api_error_log in a fire-and-forget task. Wait for them."""
    yield
    pending = [t for t in asyncio.all_tasks()
               if t is not asyncio.current_task() and t.get_coro().__name__ == "_persist"]
    if pending:
        await asyncio.wait(pending, timeout=5)


@pytest_asyncio.fixture
async def session(seed):
    engine = create_async_engine(os.environ["DATABASE_URL"], echo=False)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        yield s
        await s.rollback()
    await engine.dispose()


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """Captures summary and urgent emails instead of sending them."""
    sent: list[dict] = []

    def summary(*, to: str, workspace: str, items: list[dict], days: int, logo_url: str | None = None) -> str | None:
        sent.append({"to": to, "items": items, "kind": "summary"})
        return f"em_{len(sent)}"

    def single(**kw: object) -> str | None:
        sent.append({**kw, "kind": "single"})
        return f"em_{len(sent)}"

    monkeypatch.setattr(email_svc, "send_owner_summary_email", summary)
    monkeypatch.setattr(email_svc, "send_owner_request_email", single)
    return sent


async def _tenant(s: AsyncSession, seed: dict) -> Tenant:
    tid = uuid.uuid4()
    await s.execute(
        text("""
            INSERT INTO tenants (
                id, name, industry, plan, trial_start_date, trial_ends_at, payment_active,
                max_risks, max_users, modules, currency_symbol, created_by, timezone,
                created_at, updated_at
            ) VALUES (
                :id, 'Reminder Test', 'Technology', 'TRIAL', CURRENT_DATE, CURRENT_DATE + 60, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, 'Africa/Lagos', now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    await lookup_svc.patch_lookups(s, tid, LookupPatch(
        risk_owner=["Ada", "Bola", "Nomail"], risk_owner_emails={"Ada": "ada@x.com", "Bola": "bola@x.com"},
    ))
    tenant = await s.get(Tenant, tid)
    assert tenant is not None
    return tenant


async def _risk(s: AsyncSession, tid: uuid.UUID, owner: str = "Ada", desc: str = "Late regulatory filings") -> str:
    r = await risk_svc.create_risk(s, tid, RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description=desc, owner=owner, treatment="Mitigate",
        likelihood=5, impact_score=5, mitigation_plan="Weekly checks",
    ), ACTOR)
    return str(r.id)


async def _req(s: AsyncSession, tid: uuid.UUID, rid: str) -> OwnerRequest:
    return (await s.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == rid)
        .execution_options(populate_existing=True)
    )).scalars().one()


async def _open_sent(s: AsyncSession, req: OwnerRequest, sent: datetime) -> str:
    """Mark a request as emailed at a given time, with a known first link."""
    raw = f"first-{uuid.uuid4().hex}"
    req.status = "open"  # type: ignore[assignment]
    req.token_hash = svc.hash_token(raw)  # type: ignore[assignment]
    req.sent_at = sent  # type: ignore[assignment]
    req.expires_at = sent + timedelta(days=14)  # type: ignore[assignment]
    await s.flush()
    return raw


def _token(url: str) -> str:
    return url.rsplit("/", 1)[-1]


# ── Urgent versus summary ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_only_high_severity_incidents_are_urgent(session: AsyncSession, seed: dict) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    high = high_severity_labels(await get_severity_ranks(session, tid))[0]
    hi = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Core banking outage at head office", category="Compliance", severity=high,
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada"), ACTOR)
    lo = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada"), ACTOR)
    rid = await _risk(session, tid)
    rows = (await session.execute(select(OwnerRequest).where(OwnerRequest.tenant_id == tid))).scalars().all()
    urgent = {(str(r.record_id), str(r.trigger)): bool(r.urgent) for r in rows}
    # A new high severity incident asks once (batch 5): high severity, not also "assigned".
    assert urgent[(str(hi.id), "incident_high_severity")] and (str(hi.id), "incident_assigned") not in urgent
    assert not urgent[(str(lo.id), "incident_assigned")] and not urgent[(rid, "risk_escalated")]
    ids = set(await svc.queued_ids(session, limit=10_000))
    mine = {uuid.UUID(str(r.id)) for r in rows}
    assert ids & mine == {uuid.UUID(str(r.id)) for r in rows if bool(r.urgent)}


# ── Daily summary ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_summary_combines_one_owners_items_and_runs_once(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    r1 = await _risk(session, tid, desc="Late regulatory filings")
    r2 = await _risk(session, tid, desc="Loan officers bypass credit checks")
    r3 = await _risk(session, tid, owner="Bola", desc="Single hosting supplier")
    counts = await svc.run_daily_summary(session, t, _at(MON))
    assert counts["emails"] == 2 and counts["new"] == 3
    by_to = {m["to"]: m for m in outbox}
    assert sorted(i["ref"] for i in by_to["ada@x.com"]["items"]) == sorted([r1, r2])
    assert [i["ref"] for i in by_to["bola@x.com"]["items"]] == [r3]
    assert all(not i["reminder"] and "/respond/" in i["url"] for m in outbox for i in m["items"])
    for rid in (r1, r2, r3):
        req = await _req(session, tid, rid)
        assert req.status == "open" and req.token_hash is not None and req.sent_at == _at(MON)
    again = await svc.run_daily_summary(session, t, _at(MON, 8, 40))
    assert again["emails"] == 0 and len(outbox) == 2
    sent_audits = (await session.execute(
        select(AuditLog).where(AuditLog.tenant_id == tid).where(AuditLog.action == "OWNER_EMAIL_SENT")
    )).scalars().all()
    assert len(sent_audits) == 3 and all("daily summary" in str(a.summary) for a in sent_audits)


@pytest.mark.asyncio
async def test_summary_failure_counts_then_gives_up(session: AsyncSession, seed: dict, monkeypatch) -> None:
    monkeypatch.setattr(email_svc, "send_owner_summary_email", lambda **kw: None)
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    for n in range(1, svc.MAX_SEND_ATTEMPTS + 1):
        await svc.run_daily_summary(session, t, _at(MON + timedelta(days=7 * n)))
        req = await _req(session, tid, rid)
        assert req.send_attempts == (n if n < svc.MAX_SEND_ATTEMPTS else svc.MAX_SEND_ATTEMPTS)
    assert req.status == "unreachable"


@pytest.mark.asyncio
async def test_summary_sends_nothing_when_the_plan_ended(session: AsyncSession, seed: dict, outbox: list[dict]) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    await session.execute(update(Tenant).where(Tenant.id == tid).values(plan="EXPIRED"))
    await session.refresh(t)
    await svc.run_daily_summary(session, t, _at(MON))
    assert outbox == [] and (await _req(session, tid, rid)).status == "blocked_plan"


# ── Reminder and Awaiting owner ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_reminder_after_three_working_days_then_awaiting(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    req = await _req(session, tid, rid)
    first = await _open_sent(session, req, _at(MON, 14, 0))

    assert (await svc.run_daily_summary(session, t, _at(WED)))["reminders"] == 0
    counts = await svc.run_daily_summary(session, t, _at(THU))
    assert counts == {"emails": 1, "new": 0, "reminders": 1, "awaiting": 0, "failed": 0}
    item = outbox[-1]["items"][0]
    assert item["reminder"] is True and item["ref"] == rid
    second = _token(item["url"])
    req = await _req(session, tid, rid)
    assert req.reminded_at == _at(THU) and req.prev_token_hash == svc.hash_token(first)
    # Both links open the page.
    assert (await respond_svc.get_view(session, first)).ref == rid
    assert (await respond_svc.get_view(session, second)).ref == rid

    # Reminded Thursday: Friday, Monday, Tuesday make 3 working days.
    assert (await svc.run_daily_summary(session, t, _at(MON + timedelta(days=7))))["awaiting"] == 0
    counts = await svc.run_daily_summary(session, t, _at(NEXT_TUE))
    assert counts["awaiting"] == 1 and counts["emails"] == 0
    req = await _req(session, tid, rid)
    assert req.status == "awaiting" and req.awaiting_at == _at(NEXT_TUE)
    assert len(outbox) == 1
    # The owner can still answer late, with either link, once.
    await respond_svc.submit(session, first, RespondSubmit(
        answer="accept_action", responder_name="Ada", fields={"target_date": (date.today() + timedelta(days=30)).isoformat()},
    ))
    with pytest.raises(respond_svc.LinkUnavailable):
        await respond_svc.get_view(session, second)


@pytest.mark.asyncio
async def test_urgent_incident_reminds_after_one_working_day(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    high = high_severity_labels(await get_severity_ranks(session, tid))[0]
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Core banking outage at head office", category="Compliance", severity=high,
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada"), ACTOR)
    rows = (await session.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == str(inc.id))
    )).scalars().all()
    for r in rows:
        await _open_sent(session, r, _at(FRI, 16, 0))
    # Friday afternoon, then Monday is 1 working day.
    counts = await svc.run_daily_summary(session, t, _at(MON + timedelta(days=7)))
    assert counts["reminders"] == len(rows) and counts["emails"] == 1
    counts = await svc.run_daily_summary(session, t, _at(TUE + timedelta(days=7)))
    assert counts["awaiting"] == len(rows)


@pytest.mark.asyncio
async def test_reminder_is_not_sent_to_a_changed_owner(session: AsyncSession, seed: dict, outbox: list[dict]) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    req = await _req(session, tid, rid)
    await _open_sent(session, req, _at(MON, 14, 0))
    # The owner changed without the normal save (data fix): the reminder must not go to Ada.
    await session.execute(text("UPDATE risks SET owner = 'Bola' WHERE tenant_id = :t AND id = :i"), {"t": str(tid), "i": rid})
    await svc.run_daily_summary(session, t, _at(THU))
    assert outbox == [] and (await _req(session, tid, rid)).status == "cancelled"


# ── Risk team list, close and Home count ─────────────────────────────────────

@pytest.mark.asyncio
async def test_awaiting_list_close_and_home_count(session: AsyncSession, seed: dict) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    r_none = await _risk(session, tid, owner="Nomail", desc="Owner without email")
    r_wait = await _risk(session, tid, desc="Silent owner")
    await session.execute(update(OwnerRequest).where(OwnerRequest.tenant_id == tid)
                          .where(OwnerRequest.record_id == r_wait).values(status="awaiting"))
    await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="No owner yet on this incident", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to=None), ACTOR)

    assert {k: v for k, v in (await svc.team_counts(session, tid)).items() if k in ("risks", "incidents")} == {"risks": 2, "incidents": 0}
    items = await respond_svc.list_awaiting(session, tid, ALL)
    labels = {i.record_id: i.status_label for i in items if i.record_type == "risk"}
    assert labels == {r_none: "Owner has no working email", r_wait: "No answer after reminder"}
    assert [i.record_type for i in await respond_svc.list_awaiting(session, tid, {"manage_risks": True})] == ["risk", "risk"]
    assert await respond_svc.list_awaiting(session, tid, {"manage_incidents": True}) == []
    with pytest.raises(PermissionDeniedError):
        await respond_svc.list_awaiting(session, tid, {})

    wait_id = uuid.UUID(next(i.id for i in items if i.record_id == r_wait))
    other = await _tenant(session, seed)
    with pytest.raises(ResourceNotFoundError):
        await respond_svc.close_request(session, other.id, wait_id, CloseRequest(note="x"), ALL, ACTOR)  # type: ignore[arg-type]
    with pytest.raises(PermissionDeniedError):
        await respond_svc.close_request(session, tid, wait_id, CloseRequest(note="x"), {"manage_incidents": True}, ACTOR)
    await respond_svc.close_request(session, tid, wait_id, CloseRequest(note="  Called Ada, done  "), ALL, ACTOR)
    req = await _req(session, tid, r_wait)
    assert (req.status, req.review_note, req.reviewed_by) == ("cancelled", "Called Ada, done", ACTOR)
    with pytest.raises(ResourceNotFoundError):
        await respond_svc.close_request(session, tid, wait_id, CloseRequest(note="again"), ALL, ACTOR)
    assert {k: v for k, v in (await svc.team_counts(session, tid)).items() if k in ("risks", "incidents")} == {"risks": 1, "incidents": 0}
    with pytest.raises(ValueError):
        CloseRequest(note="   ")


@pytest.mark.asyncio
async def test_awaiting_routes_and_home_field(client: AsyncClient, owner_headers: dict) -> None:
    r = await client.get("/api/v1/owner-loop/awaiting", headers=owner_headers)
    assert r.status_code == 200 and isinstance(r.json()["data"], list)
    r = await client.post(f"/api/v1/owner-loop/requests/{uuid.uuid4()}/close", json={"note": "done"}, headers=owner_headers)
    assert r.status_code == 404 and r.json()["data"] is None
    r = await client.post(f"/api/v1/owner-loop/requests/{uuid.uuid4()}/close", json={"note": ""}, headers=owner_headers)
    assert r.status_code == 422
    r = await client.get("/api/v1/home", headers=owner_headers)
    assert r.status_code == 200 and set(r.json()["data"]["owner_awaiting"]) == {"risks", "incidents", "review_risks", "review_incidents"}
    r = await client.get("/api/v1/owner-loop/awaiting")
    assert r.status_code in (401, 403)


# Plain (non-async) tests stay at the end: placed first, they leave the shared
# event loop unset and the async session teardown fails (see CHECKS D8).
# ── Working days ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("start,end,expected", [
    (MON, THU, 3), (FRI, FRI + timedelta(days=5), 3), (FRI, FRI + timedelta(days=3), 1),
    (MON, MON, 0), (THU, MON, 0), (MON, MON + timedelta(days=14), 10),
    (MON - timedelta(days=2), MON, 1), (MON - timedelta(days=1), MON, 1),
])
def test_working_days_between(start: date, end: date, expected: int) -> None:
    assert working_days_between(start, end) == expected


def test_summary_runs_in_the_8am_hour_of_working_days_only() -> None:
    assert svc.summary_due(_at(MON).astimezone(LAGOS))
    assert svc.summary_due(_at(FRI, 8, 59).astimezone(LAGOS))
    assert not svc.summary_due(_at(MON, 9, 0).astimezone(LAGOS))
    assert not svc.summary_due(_at(MON, 7, 59).astimezone(LAGOS))
    assert not svc.summary_due(_at(MON + timedelta(days=5)).astimezone(LAGOS))
