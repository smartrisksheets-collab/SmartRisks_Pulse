"""
backend/tests/test_owner_loop_triggers.py

Owner loop batch 2: trigger switches, risk and incident triggers, the daily
date scan, de-duplication and cool-down, the owner/self/plan rules, and the
send queue (email sender stubbed, no network). Each test uses its own tenant.
"""

import os
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import ValidationError
from app.models.audit_log import AuditLog
from app.models.owner_request import OwnerRequest
from app.models.risk import Risk
from app.models.tenant import Tenant
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import OwnerLoopSettingsPatch
from app.schemas.risk import RiskCreate, RiskUpdate
from app.services import email as email_svc
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as svc
from app.services import risk as risk_svc
from app.services.incident_severity import get_severity_ranks, high_severity_labels

ACTOR = "analyst@x.com"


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
                id, name, industry, plan, trial_start_date, payment_active,
                max_risks, max_users, modules, currency_symbol, created_by,
                created_at, updated_at
            ) VALUES (
                :id, 'Owner Loop Test', 'Technology', 'TRIAL', CURRENT_DATE, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    await lookup_svc.patch_lookups(s, tid, LookupPatch(
        risk_owner=["Ada", "No Email", "Self"],
        risk_owner_emails={"Ada": "ada@x.com", "Self": ACTOR},
    ))
    return tid


def _risk(owner: str = "Ada", likelihood: int = 5, impact: int = 5, **kw: object) -> RiskCreate:
    return RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description="Late regulatory filings", owner=owner,
        treatment="Mitigate", likelihood=likelihood, impact_score=impact, **kw,
    )


def _inc(owner: str | None = "Ada", severity: str = "Low", **kw: object) -> IncidentCreate:
    return IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance",
        severity=severity, reported_by="Tunde", reported_at=date.today(), assigned_to=owner, **kw,
    )


async def _requests(s: AsyncSession, tid: uuid.UUID, trigger: str | None = None) -> list[OwnerRequest]:
    q = select(OwnerRequest).where(OwnerRequest.tenant_id == tid).order_by(OwnerRequest.created_at)
    if trigger:
        q = q.where(OwnerRequest.trigger == trigger)
    return list((await s.execute(q)).scalars().all())


# ── Settings ──────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_settings_defaults_patch_and_isolation(session: AsyncSession, seed: dict) -> None:
    a = await _tenant(session, seed)
    b = await _tenant(session, seed)
    got = {t.key: t.enabled for t in (await svc.get_settings(session, a)).triggers}
    assert got["risk_escalated"] and got["incident_assigned"] and not got["incident_closure_incomplete"]
    assert len(got) == 6
    out = await svc.update_settings(session, a, OwnerLoopSettingsPatch(triggers={"risk_escalated": False}), ACTOR)
    assert {t.key: t.enabled for t in out.triggers}["risk_escalated"] is False
    assert (await svc.enabled_triggers(session, b))["risk_escalated"] is True
    audits = (await session.execute(
        select(AuditLog.summary).where(AuditLog.tenant_id == a).where(AuditLog.record_id == "owner_loop")
    )).scalars().all()
    assert audits == ["Owner follow-up: Risk escalated or over appetite off"]
    with pytest.raises(ValidationError):
        await svc.update_settings(session, a, OwnerLoopSettingsPatch(triggers={"made_up": True}), ACTOR)


# ── Risk triggers ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_escalated_risk_on_create_queues_once(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    r = await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    reqs = await _requests(session, tid, "risk_escalated")
    assert len(reqs) == 1
    assert (reqs[0].status, reqs[0].owner_email, reqs[0].record_id) == ("queued", "ada@x.com", r.id)
    # Still escalated on the next save: no second request.
    await risk_svc.update_risk(session, tid, r.id, RiskUpdate(comments="reviewed"), ACTOR)  # type: ignore[call-arg]
    assert len(await _requests(session, tid, "risk_escalated")) == 1


@pytest.mark.asyncio
async def test_update_into_escalation_and_cooldown(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    r = await risk_svc.create_risk(session, tid, _risk(likelihood=1, impact=1), ACTOR)
    assert await _requests(session, tid) == []
    await risk_svc.update_risk(session, tid, r.id, RiskUpdate(likelihood=5, impact_score=5), ACTOR)  # type: ignore[call-arg]
    assert len(await _requests(session, tid, "risk_escalated")) == 1
    # Drops out and back in on the same week: cool-down holds the email.
    await risk_svc.update_risk(session, tid, r.id, RiskUpdate(likelihood=1, impact_score=1), ACTOR)  # type: ignore[call-arg]
    await risk_svc.update_risk(session, tid, r.id, RiskUpdate(likelihood=5, impact_score=5), ACTOR)  # type: ignore[call-arg]
    assert len(await _requests(session, tid, "risk_escalated")) == 1
    later = await svc.raise_request(
        session, tid, record_type="risk", record_id=r.id, trigger="risk_escalated",
        event_key="2099-01-01", owner="Ada", record_email=None, actor=ACTOR, today=date.today(),
    )
    assert later is None


@pytest.mark.asyncio
async def test_appetite_breach_counts_as_escalation(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await session.execute(text(
        "INSERT INTO appetite_thresholds (tenant_id, category, threshold) VALUES (:t, 'Compliance', 2)"
    ), {"t": str(tid)})
    await risk_svc.create_risk(session, tid, _risk(likelihood=2, impact=2), ACTOR)
    assert len(await _requests(session, tid, "risk_escalated")) == 1


@pytest.mark.asyncio
async def test_owner_rules_self_unreachable_and_switch_off(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await risk_svc.create_risk(session, tid, _risk(owner="Self"), ACTOR)
    await risk_svc.create_risk(session, tid, _risk(owner="No Email"), ACTOR)
    # An email typed on the risk wins over the list.
    await risk_svc.create_risk(session, tid, _risk(owner="No Email", owner_email="Direct@X.com"), ACTOR)
    statuses = sorted((q.owner_name, q.status, q.owner_email) for q in await _requests(session, tid))
    assert statuses == [
        ("No Email", "queued", "direct@x.com"),
        ("No Email", "unreachable", None),
        ("Self", "skipped_self", ACTOR),
    ]
    await svc.update_settings(session, tid, OwnerLoopSettingsPatch(triggers={"risk_escalated": False}), ACTOR)
    await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    assert len(await _requests(session, tid)) == 3


@pytest.mark.asyncio
async def test_bulk_import_path_never_fires(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await risk_svc.create_risk(session, tid, _risk(), ACTOR, fire_triggers=False)
    assert await _requests(session, tid) == []


@pytest.mark.asyncio
async def test_expired_plan_blocks_email(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await session.execute(update(Tenant).where(Tenant.id == tid).values(plan="EXPIRED"))
    await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    assert [q.status for q in await _requests(session, tid)] == ["blocked_plan"]


# ── Incident triggers ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_incident_assigned_and_reassigned(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    inc = await inc_svc.create_incident(session, tid, _inc(), ACTOR)
    await inc_svc.update_incident(session, tid, inc.id, IncidentUpdate(root_cause="cable"), ACTOR)  # type: ignore[call-arg]
    assert [q.event_key for q in await _requests(session, tid, "incident_assigned")] == ["Ada"]
    await inc_svc.update_incident(session, tid, inc.id, IncidentUpdate(assigned_to="No Email"), ACTOR)  # type: ignore[call-arg]
    got = [(q.event_key, q.status) for q in await _requests(session, tid, "incident_assigned")]
    # Reassigning cancels the email still queued for Ada (batch 3).
    assert got == [("Ada", "cancelled"), ("No Email", "unreachable")]


@pytest.mark.asyncio
async def test_unassigned_incident_never_emails(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    high = high_severity_labels(await get_severity_ranks(session, tid))[0]
    await inc_svc.create_incident(session, tid, _inc(owner=None, severity=high), ACTOR)
    assert [(q.trigger, q.status) for q in await _requests(session, tid)] == [("incident_high_severity", "no_owner")]


@pytest.mark.asyncio
async def test_high_severity_on_rerate(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    ranks = await get_severity_ranks(session, tid)
    high = high_severity_labels(ranks)[0]
    low = max(ranks, key=lambda k: ranks[k])
    inc = await inc_svc.create_incident(session, tid, _inc(severity=low), ACTOR)
    assert await _requests(session, tid, "incident_high_severity") == []
    await inc_svc.update_incident(session, tid, inc.id, IncidentUpdate(severity=high), ACTOR)  # type: ignore[call-arg]
    assert len(await _requests(session, tid, "incident_high_severity")) == 1


@pytest.mark.asyncio
async def test_closure_incomplete_only_when_switched_on(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    a = await inc_svc.create_incident(session, tid, _inc(), ACTOR)
    await inc_svc.update_incident(session, tid, a.id, IncidentUpdate(status="Closed"), ACTOR)  # type: ignore[call-arg]
    assert await _requests(session, tid, "incident_closure_incomplete") == []
    await svc.update_settings(
        session, tid, OwnerLoopSettingsPatch(triggers={"incident_closure_incomplete": True}), ACTOR,
    )
    b = await inc_svc.create_incident(session, tid, _inc(), ACTOR)
    await inc_svc.update_incident(session, tid, b.id, IncidentUpdate(status="Closed"), ACTOR)  # type: ignore[call-arg]
    c = await inc_svc.create_incident(session, tid, _inc(), ACTOR)
    await inc_svc.update_incident(session, tid, c.id, IncidentUpdate(
        status="Closed", root_cause="Power cut", financial_impact=0,
    ), ACTOR)  # type: ignore[call-arg]
    assert [q.record_id for q in await _requests(session, tid, "incident_closure_incomplete")] == [b.id]


# ── Daily scan ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_scan_action_due_soon_then_overdue(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    today = date.today()
    r = await risk_svc.create_risk(session, tid, _risk(likelihood=1, impact=1, target_date=today + timedelta(days=3)), ACTOR)
    far = await risk_svc.create_risk(session, tid, _risk(likelihood=1, impact=1, target_date=today + timedelta(days=30)), ACTOR)
    done = await risk_svc.create_risk(session, tid, _risk(
        likelihood=1, impact=1, target_date=today - timedelta(days=1), mitigation_status="Closed",
    ), ACTOR)
    assert await svc.scan_dates(session, tid, today) == 1
    assert await svc.scan_dates(session, tid, today) == 0
    assert await svc.scan_dates(session, tid, today + timedelta(days=4)) == 1
    keys = sorted(q.event_key for q in await _requests(session, tid, "risk_action_due"))
    target = (today + timedelta(days=3)).isoformat()
    assert keys == [f"overdue:{target}", f"soon:{target}"]
    ids = {q.record_id for q in await _requests(session, tid, "risk_action_due")}
    assert ids == {r.id} and far.id not in ids and done.id not in ids


@pytest.mark.asyncio
async def test_scan_incident_overdue_once(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    inc = await inc_svc.create_incident(session, tid, _inc(), ACTOR)
    await session.execute(text(
        "UPDATE incidents SET reported_at = CURRENT_DATE - 60 WHERE tenant_id = :t AND id = :i"
    ), {"t": str(tid), "i": inc.id})
    assert await svc.scan_dates(session, tid, date.today()) == 1
    assert await svc.scan_dates(session, tid, date.today()) == 0


# ── Send queue ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_send_one_opens_with_hashed_token(session: AsyncSession, seed: dict, monkeypatch) -> None:
    sent: list[dict] = []

    def fake_send(**kw: object) -> str | None:
        sent.append(kw)
        return "em_test"

    monkeypatch.setattr(email_svc, "send_owner_request_email", fake_send)
    tid = await _tenant(session, seed)
    r = await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    req = (await _requests(session, tid))[0]
    assert await svc.send_one(session, req, date.today()) == "open"
    assert len(sent) == 1
    mail = sent[0]
    assert mail["to"] == "ada@x.com" and mail["ref"] == r.id and mail["workspace"] == "Owner Loop Test"
    raw = str(mail["url"]).rsplit("/respond/", 1)[1]
    assert req.token_hash == svc.hash_token(raw) and raw not in str(req.token_hash)
    assert req.expires_at is not None and req.sent_at is not None
    left = req.expires_at - datetime.now(timezone.utc)
    assert timedelta(days=13, hours=23) < left <= timedelta(days=14)
    assert set(mail) == {"to", "workspace", "record_type", "url", "days", "ref", "title", "rating", "due", "ask", "reason", "logo_url"}


@pytest.mark.asyncio
async def test_send_one_failures_deleted_and_expired(session: AsyncSession, seed: dict, monkeypatch) -> None:
    monkeypatch.setattr(email_svc, "send_owner_request_email", lambda **kw: None)
    tid = await _tenant(session, seed)
    a = await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    req = (await _requests(session, tid))[0]
    for _ in range(svc.MAX_SEND_ATTEMPTS - 1):
        assert await svc.send_one(session, req, date.today()) == "queued"
    assert await svc.send_one(session, req, date.today()) == "unreachable"
    assert req.token_hash is None

    monkeypatch.setattr(email_svc, "send_owner_request_email", lambda **kw: "em_test")
    await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    gone = (await _requests(session, tid))[1]
    await session.execute(update(Risk).where(Risk.tenant_id == tid).where(Risk.id == gone.record_id)
                          .values(deleted_at=datetime.now(timezone.utc)))
    assert await svc.send_one(session, gone, date.today()) == "cancelled"

    await risk_svc.create_risk(session, tid, _risk(), ACTOR)
    late = (await _requests(session, tid))[2]
    await session.execute(update(Tenant).where(Tenant.id == tid).values(plan="EXPIRED"))
    assert await svc.send_one(session, late, date.today()) == "blocked_plan"
    assert a.id


# ── API ───────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_settings_endpoints_envelope(client: AsyncClient, owner_headers: dict) -> None:
    r = await client.get("/api/v1/owner-loop/settings", headers=owner_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["error"] is None and len(body["data"]["triggers"]) == 6
    r = await client.patch(
        "/api/v1/owner-loop/settings", json={"triggers": {"incident_overdue": False}}, headers=owner_headers,
    )
    assert r.status_code == 200
    flags = {t["key"]: t["enabled"] for t in r.json()["data"]["triggers"]}
    assert flags["incident_overdue"] is False
    r = await client.patch(
        "/api/v1/owner-loop/settings", json={"triggers": {"nope": True}}, headers=owner_headers,
    )
    assert r.status_code in (400, 422) and r.json()["data"] is None
    await client.patch(
        "/api/v1/owner-loop/settings", json={"triggers": {"incident_overdue": True}}, headers=owner_headers,
    )


# ── Scheduler jobs ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_jobs_scan_and_send_committed_rows(session: AsyncSession, seed: dict, monkeypatch) -> None:
    from app.scheduler.jobs import job_owner_loop_scan, job_owner_loop_send, job_owner_loop_summary
    monkeypatch.setattr(email_svc, "send_owner_request_email", lambda **kw: "em_test")
    monkeypatch.setattr(email_svc, "send_owner_summary_email", lambda **kw: "em_test")
    tid = await _tenant(session, seed)
    await risk_svc.create_risk(session, tid, _risk(likelihood=1, impact=1, target_date=date.today() + timedelta(days=2)), ACTOR)
    await session.commit()
    await job_owner_loop_scan()
    # Not urgent (batch 4): the 2-minute job leaves it for the 8 AM summary.
    await job_owner_loop_send()
    session.expire_all()
    assert [q.status for q in await _requests(session, tid, "risk_action_due")] == ["queued"]
    monkeypatch.setattr(svc, "summary_due", lambda local: True)
    await job_owner_loop_summary()
    session.expire_all()
    reqs = await _requests(session, tid, "risk_action_due")
    assert [(q.status, q.token_hash is not None) for q in reqs] == [("open", True)]
    await job_owner_loop_summary()
    assert (await session.execute(
        select(AuditLog.action).where(AuditLog.tenant_id == tid).where(AuditLog.action == "OWNER_EMAIL_SENT")
    )).scalars().all() == ["OWNER_EMAIL_SENT"]
