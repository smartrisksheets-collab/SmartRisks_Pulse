"""
backend/tests/test_owner_loop_bell.py

Batch 6: the owner answer bell (unread count, needs-review count, newest answers,
mark as seen), permission and workspace scoping, and the Home review counts.
"""

import asyncio
import os
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.owner_request import OwnerRequest
from app.schemas.incident import IncidentCreate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import RespondSubmit, ReviewDecision
from app.schemas.risk import RiskCreate
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as loop_svc
from app.services import owner_respond as svc
from app.services import risk as risk_svc

ACTOR = "analyst@x.com"
ME = "Lead@X.com"
ALL = {"manage_risks": True, "manage_incidents": True}
SOON = (date.today() + timedelta(days=10)).isoformat()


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


async def _tenant(s: AsyncSession, seed: dict) -> uuid.UUID:
    tid = uuid.uuid4()
    await s.execute(
        text("""
            INSERT INTO tenants (
                id, name, industry, plan, trial_start_date, trial_ends_at, payment_active,
                max_risks, max_users, modules, currency_symbol, created_by, timezone,
                created_at, updated_at
            ) VALUES (
                :id, 'Bell Test', 'Technology', 'TRIAL', CURRENT_DATE, CURRENT_DATE + 60, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, 'Africa/Lagos', now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    await lookup_svc.patch_lookups(s, tid, LookupPatch(
        risk_owner=["Ada", "Bola"], risk_owner_emails={"Ada": "ada@x.com", "Bola": "bola@x.com"},
    ))
    return tid


async def _open(s: AsyncSession, tid: uuid.UUID, record_id: str) -> str:
    req = (await s.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == record_id)
    )).scalars().first()
    assert req is not None
    raw = f"bell-{uuid.uuid4().hex}"
    req.status = "open"  # type: ignore[assignment]
    req.token_hash = loop_svc.hash_token(raw)  # type: ignore[assignment]
    req.sent_at = datetime.now(timezone.utc)  # type: ignore[assignment]
    req.expires_at = datetime.now(timezone.utc) + timedelta(days=14)  # type: ignore[assignment]
    await s.flush()
    return raw


async def _risk_answer(s: AsyncSession, tid: uuid.UUID, answer: str, desc: str) -> str:
    r = await risk_svc.create_risk(s, tid, RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description=desc, owner="Ada", treatment="Mitigate",
        likelihood=5, impact_score=5, mitigation_plan="Weekly checks",
    ), ACTOR)
    raw = await _open(s, tid, str(r.id))
    fields = ({"target_date": SOON} if answer == "accept_action"
              else {"alternative": "Automate the check", "reason": "Manual checks miss month end"})
    await svc.submit(s, raw, RespondSubmit(answer=answer, responder_name="Ada", fields=fields))
    return str(r.id)


async def _incident_answer(s: AsyncSession, tid: uuid.UUID) -> str:
    inc = await inc_svc.create_incident(s, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Bola"), ACTOR)
    raw = await _open(s, tid, str(inc.id))
    await svc.submit(s, raw, RespondSubmit(answer="acknowledge", responder_name="Bola", fields={"target_date": SOON}))
    return str(inc.id)


def _now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(seconds=1)


@pytest.mark.asyncio
async def test_bell_counts_lists_and_clears(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    r1 = await _risk_answer(session, tid, "accept_action", "Late regulatory filings")
    r2 = await _risk_answer(session, tid, "propose_action", "Loan officers bypass credit checks")
    bell = await svc.bell_feed(session, tid, ME, ALL, _now())
    assert (bell.unread, bell.needs_review) == (2, 1)
    assert [i.record_id for i in bell.items] == [r2, r1]  # newest first
    assert [(i.needs_review, i.unread) for i in bell.items] == [(True, True), (False, True)]
    assert bell.items[0].answer_label == "Propose a different action" and bell.items[0].owner_name == "Ada"

    await svc.mark_bell_seen(session, tid, ME, _now())
    bell = await svc.bell_feed(session, tid, ME.lower(), ALL, _now() + timedelta(seconds=1))
    assert (bell.unread, bell.needs_review) == (0, 1) and not any(i.unread for i in bell.items)
    await svc.mark_bell_seen(session, tid, ME, _now())  # a second time updates, never duplicates
    n = (await session.execute(text(
        "SELECT count(*) FROM notification_prefs WHERE tenant_id = :t AND user_email = :e"),
        {"t": str(tid), "e": ME.lower()})).scalar_one()
    assert n == 1

    await asyncio.sleep(1.5)
    r3 = await _risk_answer(session, tid, "accept_action", "Vendor contracts not renewed")
    bell = await svc.bell_feed(session, tid, ME, ALL, _now())
    assert bell.unread == 1 and bell.items[0].record_id == r3 and bell.items[0].unread


@pytest.mark.asyncio
async def test_bell_is_per_user(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await _risk_answer(session, tid, "accept_action", "Late regulatory filings")
    await svc.mark_bell_seen(session, tid, ME, _now())
    assert (await svc.bell_feed(session, tid, ME, ALL, _now())).unread == 0
    assert (await svc.bell_feed(session, tid, "someone.else@x.com", ALL, _now())).unread == 1


@pytest.mark.asyncio
async def test_bell_follows_permissions(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    rid = await _risk_answer(session, tid, "propose_action", "Late regulatory filings")
    iid = await _incident_answer(session, tid)
    risks_only = await svc.bell_feed(session, tid, ME, {"manage_risks": True}, _now())
    assert [i.record_id for i in risks_only.items] == [rid] and (risks_only.unread, risks_only.needs_review) == (1, 1)
    inc_only = await svc.bell_feed(session, tid, ME, {"manage_incidents": True}, _now())
    assert [i.record_id for i in inc_only.items] == [iid] and (inc_only.unread, inc_only.needs_review) == (1, 0)
    nobody = await svc.bell_feed(session, tid, ME, {"view_only": True}, _now())
    assert (nobody.unread, nobody.needs_review, nobody.items) == (0, 0, [])


@pytest.mark.asyncio
async def test_bell_never_shows_another_workspace(session: AsyncSession, seed: dict) -> None:
    t1 = await _tenant(session, seed)
    t2 = await _tenant(session, seed)
    await _risk_answer(session, t1, "propose_action", "Late regulatory filings")
    bell = await svc.bell_feed(session, t2, ME, ALL, _now())
    assert (bell.unread, bell.needs_review, bell.items) == (0, 0, [])
    await svc.mark_bell_seen(session, t2, ME, _now())
    assert (await svc.bell_feed(session, t1, ME, ALL, _now())).unread == 1


@pytest.mark.asyncio
async def test_first_open_counts_only_the_last_14_days(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    old = await _risk_answer(session, tid, "accept_action", "Late regulatory filings")
    await session.execute(update(OwnerRequest).where(OwnerRequest.tenant_id == tid)
                          .where(OwnerRequest.record_id == old)
                          .values(responded_at=datetime.now(timezone.utc) - timedelta(days=20)))
    new = await _risk_answer(session, tid, "accept_action", "Loan officers bypass credit checks")
    bell = await svc.bell_feed(session, tid, ME, ALL, _now())
    assert bell.unread == 1
    assert {i.record_id: i.unread for i in bell.items} == {new: True, old: False}


@pytest.mark.asyncio
async def test_home_counts_answers_waiting_for_review(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await _risk_answer(session, tid, "propose_action", "Late regulatory filings")
    await _risk_answer(session, tid, "accept_action", "Loan officers bypass credit checks")
    got = await loop_svc.team_counts(session, tid)
    assert (got["review_risks"], got["review_incidents"]) == (1, 0)


@pytest.mark.asyncio
async def test_record_panel_shows_waiting_not_mine_answer(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Bola"), ACTOR)
    iid = str(inc.id)
    raw = await _open(session, tid, iid)
    await svc.submit(session, raw, RespondSubmit(
        answer="not_mine", responder_name="Bola", fields={"reason": "IT owns the terminals", "suggested_owner": "Ada"}))

    got = await svc.pending_answers(session, tid, "incident", iid)
    assert len(got) == 1 and got[0].answer_label == "Not mine" and got[0].owner_name == "Bola"
    assert got[0].details == {"Why it is not yours": "IT owns the terminals", "Who should own it": "Ada"}
    assert await svc.pending_answers(session, tid, "risk", iid) == []  # same id, other record type
    other = await _tenant(session, seed)
    assert await svc.pending_answers(session, other, "incident", iid) == []  # other workspace

    listed = [r for r in await svc.list_responses(session, tid, ALL, True) if r.record_id == iid]
    assert listed[0].suggested_owner == "Ada"
    await svc.approve(session, tid, uuid.UUID(listed[0].id), ReviewDecision(new_owner="Ada"), ALL, ACTOR)
    assert await svc.pending_answers(session, tid, "incident", iid) == []


@pytest.mark.asyncio
async def test_bell_routes(client: AsyncClient, owner_headers: dict) -> None:
    r = await client.get("/api/v1/owner-loop/bell", headers=owner_headers)
    body = r.json()
    assert r.status_code == 200 and body["error"] is None
    assert set(body["data"]) == {"unread", "needs_review", "items"}
    r = await client.post("/api/v1/owner-loop/bell/seen", headers=owner_headers)
    assert r.status_code == 200 and r.json()["data"] == {"seen": True}
    r = await client.get("/api/v1/owner-loop/bell", headers=owner_headers)
    assert r.json()["data"]["unread"] == 0
    assert (await client.get("/api/v1/owner-loop/bell")).status_code in (401, 403)
