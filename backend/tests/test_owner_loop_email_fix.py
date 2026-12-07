"""
backend/tests/test_owner_loop_email_fix.py

Batch 6c: adding an owner's email from the Awaiting owner window. The email goes on
the owner list, a bounced address gets another chance, and that owner's unreachable
items are queued again. Workspace, permission and plan checks.
"""

import asyncio
import os
import uuid
from datetime import date

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError, ValidationError
from app.models.audit_log import AuditLog
from app.models.owner_request import OwnerEmailBounce, OwnerRequest
from app.models.risk import Risk
from app.schemas.incident import IncidentCreate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import OwnerEmailFix
from app.schemas.risk import RiskCreate
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as loop_svc
from app.services import owner_respond as svc
from app.services import risk as risk_svc

ACTOR = "analyst@x.com"
ALL = {"manage_risks": True, "manage_incidents": True, "manage_settings": True}


@pytest_asyncio.fixture(autouse=True)
async def _drain_error_log_writes():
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
                :id, 'Email Fix Test', 'Technology', 'TRIAL', CURRENT_DATE, CURRENT_DATE + 60, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, 'Africa/Lagos', now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    # Cara is on the owner list with no email.
    await lookup_svc.patch_lookups(s, tid, LookupPatch(
        risk_owner=["Ada", "Cara"], risk_owner_emails={"Ada": "ada@x.com"},
    ))
    return tid


async def _risk(s: AsyncSession, tid: uuid.UUID, desc: str, owner_email: str | None = None) -> str:
    r = await risk_svc.create_risk(s, tid, RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description=desc, owner="Cara", owner_email=owner_email, treatment="Mitigate",
        likelihood=5, impact_score=5, mitigation_plan="Weekly checks",
    ), ACTOR)
    return str(r.id)


async def _incident(s: AsyncSession, tid: uuid.UUID) -> str:
    inc = await inc_svc.create_incident(s, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Power outage at the head office", category="Compliance", severity="High",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Cara"), ACTOR)
    return str(inc.id)


async def _rows(s: AsyncSession, tid: uuid.UUID, record_id: str) -> list[OwnerRequest]:
    return list((await s.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == record_id)
    )).scalars().all())


@pytest.mark.asyncio
async def test_email_saves_to_list_and_queues_that_owners_items(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    rid = await _risk(session, tid, "Late regulatory filings")
    iid = await _incident(session, tid)
    risk_req, inc_req = (await _rows(session, tid, rid))[0], (await _rows(session, tid, iid))[0]
    assert (risk_req.status, inc_req.status) == ("unreachable", "unreachable")

    got = await svc.set_owner_email(session, tid, risk_req.id, OwnerEmailFix(email=" Cara@X.com "), ALL, ACTOR)  # type: ignore[arg-type]
    assert (got.owner, got.email, got.resent, got.paused) == ("Cara", "cara@x.com", 2, False)
    assert (await lookup_svc.get_lookups(session, tid)).risk_owner_emails == {"Ada": "ada@x.com", "Cara": "cara@x.com"}
    for r in (risk_req, inc_req):
        assert (r.status, r.send_attempts, r.owner_email) == ("queued", 0, "cara@x.com")
    assert inc_req.id in await loop_svc.queued_ids(session, 500)  # urgent incident goes within minutes
    audit = (await session.execute(select(AuditLog).where(AuditLog.tenant_id == tid)
                                   .where(AuditLog.action == "OWNER_EMAIL_ADDED"))).scalars().all()
    assert len(audit) == 1 and audit[0].user_email == ACTOR

    with pytest.raises(ResourceNotFoundError):  # a second click finds nothing left to fix
        await svc.set_owner_email(session, tid, risk_req.id, OwnerEmailFix(email="cara@x.com"), ALL, ACTOR)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_bad_email_changes_nothing(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    req = (await _rows(session, tid, await _risk(session, tid, "Late regulatory filings")))[0]
    with pytest.raises(ValidationError):
        await svc.set_owner_email(session, tid, req.id, OwnerEmailFix(email="cara@"), ALL, ACTOR)  # type: ignore[arg-type]
    assert req.status == "unreachable"
    assert "Cara" not in (await lookup_svc.get_lookups(session, tid)).risk_owner_emails


@pytest.mark.asyncio
async def test_bounced_and_typed_risk_email_get_replaced(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    session.add(OwnerEmailBounce(tenant_id=tid, email="old@x.com", reason="bounced"))
    await session.flush()
    rid = await _risk(session, tid, "Loan officers bypass credit checks", owner_email="old@x.com")
    req = (await _rows(session, tid, rid))[0]
    assert req.status == "unreachable"
    # Entering the bounced address again is a deliberate retry.
    await svc.set_owner_email(session, tid, req.id, OwnerEmailFix(email="new@x.com"), ALL, ACTOR)  # type: ignore[arg-type]
    risk = (await session.execute(select(Risk).where(Risk.tenant_id == tid).where(Risk.id == rid))).scalar_one()
    assert risk.owner_email is None and req.status == "queued"

    rid2 = await _risk(session, tid, "Vendor contracts not renewed", owner_email="new@x.com")
    session.add(OwnerEmailBounce(tenant_id=tid, email="new@x.com", reason="bounced"))
    await session.flush()
    req2 = (await _rows(session, tid, rid2))[0]
    req2.status = "unreachable"  # type: ignore[assignment]
    await session.flush()
    await svc.set_owner_email(session, tid, req2.id, OwnerEmailFix(email="new@x.com"), ALL, ACTOR)  # type: ignore[arg-type]
    assert not await loop_svc.is_bounced(session, tid, "new@x.com") and req2.status == "queued"


@pytest.mark.asyncio
async def test_scope_permission_and_ended_plan(session: AsyncSession, seed: dict) -> None:
    t1 = await _tenant(session, seed)
    t2 = await _tenant(session, seed)
    rid = await _risk(session, t1, "Late regulatory filings")
    req = (await _rows(session, t1, rid))[0]
    req_id = req.id
    with pytest.raises(ResourceNotFoundError):  # another workspace
        await svc.set_owner_email(session, t2, req.id, OwnerEmailFix(email="cara@x.com"), ALL, ACTOR)  # type: ignore[arg-type]
    with pytest.raises(PermissionDeniedError):  # incidents only, risk item
        await svc.set_owner_email(session, t1, req.id, OwnerEmailFix(email="cara@x.com"),  # type: ignore[arg-type]
                                  {"manage_incidents": True, "manage_settings": True}, ACTOR)

    await session.execute(text("UPDATE tenants SET plan = 'EXPIRED' WHERE id = :t"), {"t": str(t1)})
    session.expire_all()
    got = await svc.set_owner_email(session, t1, req_id, OwnerEmailFix(email="cara@x.com"), ALL, ACTOR)  # type: ignore[arg-type]
    assert (got.resent, got.paused) == (0, True)
    assert (await lookup_svc.get_lookups(session, t1)).risk_owner_emails["Cara"] == "cara@x.com"
    assert (await _rows(session, t1, rid))[0].status == "unreachable"


@pytest.mark.asyncio
async def test_owner_removed_from_list_is_refused(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    req = (await _rows(session, tid, await _risk(session, tid, "Late regulatory filings")))[0]
    req.owner_name = "Former Owner"  # type: ignore[assignment]
    await session.flush()
    with pytest.raises(ValidationError):
        await svc.set_owner_email(session, tid, req.id, OwnerEmailFix(email="cara@x.com"), ALL, ACTOR)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_owner_email_route(client: AsyncClient, owner_headers: dict, analyst_headers: dict) -> None:
    url = f"/api/v1/owner-loop/requests/{uuid.uuid4()}/owner-email"
    r = await client.post(url, json={"email": "cara@x.com"}, headers=analyst_headers)
    assert r.status_code == 403  # no manage_settings
    r = await client.post(url, json={"email": "cara@x.com"}, headers=owner_headers)
    assert r.status_code == 404 and r.json()["data"] is None
    assert (await client.post(url, json={}, headers=owner_headers)).status_code == 422
