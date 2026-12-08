"""
backend/tests/test_owner_respond.py

Owner loop batch 3: the public response link (view, answers, single use,
expiry, validation, honeypot), the risk team review (approve, reject,
reassign, permissions, tenant isolation), the two batch 2 queue fixes and
the error-log token redaction. Each test uses its own tenant.
"""

import asyncio
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError, ValidationError
from app.middleware.error_log import _redact_path
from app.models.audit_log import AuditLog
from app.models.incident import Incident
from app.models.owner_request import OwnerRequest
from app.models.risk import Risk
from app.models.tenant import Tenant
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import RespondSubmit, ReviewDecision
from app.schemas.risk import RiskCreate, RiskUpdate
from app.services import email as email_svc
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as loop_svc
from app.services import owner_respond as svc
from app.services import risk as risk_svc

ACTOR = "analyst@x.com"
ALL = {"manage_risks": True, "manage_incidents": True}
TODAY = datetime.now(timezone.utc).date()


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
                id, name, industry, plan, trial_start_date, payment_active,
                max_risks, max_users, modules, currency_symbol, created_by,
                created_at, updated_at
            ) VALUES (
                :id, 'Respond Test', 'Technology', 'TRIAL', CURRENT_DATE, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    await lookup_svc.patch_lookups(s, tid, LookupPatch(
        risk_owner=["Ada", "Bola"], risk_owner_emails={"Ada": "ada@x.com", "Bola": "bola@x.com"},
    ))
    return tid


async def _open(s: AsyncSession, tid: uuid.UUID, record_type: str = "risk") -> tuple[str, str, OwnerRequest]:
    """An escalated risk (or high incident) with its request opened under a known token."""
    if record_type == "risk":
        r = await risk_svc.create_risk(s, tid, RiskCreate(  # type: ignore[call-arg]
            category="Compliance", description="Late regulatory filings", owner="Ada",
            treatment="Mitigate", likelihood=5, impact_score=5, mitigation_plan="Weekly checks",
        ), ACTOR)
        rid = r.id
    else:
        i = await inc_svc.create_incident(s, tid, IncidentCreate(  # type: ignore[call-arg]
            description="Card terminal offline at the branch", category="Compliance",
            severity="Low", reported_by="Tunde", reported_at=date.today(), assigned_to="Ada",
        ), ACTOR)
        rid = i.id
    req = (await s.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == rid)
    )).scalars().first()
    assert req is not None
    raw = f"tok-{uuid.uuid4().hex}"
    req.token_hash = loop_svc.hash_token(raw)  # type: ignore[assignment]
    req.status = "open"  # type: ignore[assignment]
    req.expires_at = datetime.now(timezone.utc) + timedelta(days=14)  # type: ignore[assignment]
    await s.flush()
    return raw, rid, req


def _body(answer: str, **fields: str) -> RespondSubmit:
    return RespondSubmit(answer=answer, responder_name="Ada Obi", responder_email="Ada@X.com", fields=fields)


async def _risk(s: AsyncSession, tid: uuid.UUID, rid: str) -> Risk:
    q = select(Risk).where(Risk.tenant_id == tid).where(Risk.id == rid).execution_options(populate_existing=True)
    return (await s.execute(q)).scalar_one()


async def _incident(s: AsyncSession, tid: uuid.UUID, rid: str) -> Incident:
    q = select(Incident).where(Incident.tenant_id == tid).where(Incident.id == rid).execution_options(populate_existing=True)
    return (await s.execute(q)).scalar_one()


# ── Link states ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_view_shows_summary_only(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, _ = await _open(session, tid)
    view = await svc.get_view(session, raw)
    assert (view.ref, view.record_type, view.owner_name, view.workspace) == (rid, "risk", "Ada", "Respond Test")
    assert [a.key for a in view.answers] == ["accept_action", "propose_action", "already_done", "not_mine"]
    assert "Weekly checks" not in view.model_dump_json()
    assert view.logo_url is None


@pytest.mark.asyncio
async def test_view_carries_workspace_logo(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await session.execute(update(Tenant).where(Tenant.id == tid).values(logo_url="https://cdn.example.com/logo.png"))
    raw, _, _ = await _open(session, tid)
    view = await svc.get_view(session, raw)
    assert view.logo_url == "https://cdn.example.com/logo.png"


@pytest.mark.asyncio
async def test_unknown_short_expired_and_used_links(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    for bad in ("short", "x" * 300, f"tok-{uuid.uuid4().hex}"):
        with pytest.raises(svc.LinkUnavailable) as e:
            await svc.get_view(session, bad)
        assert e.value.state == "invalid"
    raw, _, req = await _open(session, tid)
    req.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)  # type: ignore[assignment]
    with pytest.raises(svc.LinkUnavailable) as e:
        await svc.get_view(session, raw)
    assert e.value.state == "expired"
    req.expires_at = datetime.now(timezone.utc) + timedelta(days=1)  # type: ignore[assignment]
    await svc.submit(session, raw, _body("accept_action", target_date=(TODAY + timedelta(days=10)).isoformat()))
    with pytest.raises(svc.LinkUnavailable) as e:
        await svc.submit(session, raw, _body("accept_action", target_date=(TODAY + timedelta(days=10)).isoformat()))
    assert e.value.state == "used"


@pytest.mark.asyncio
async def test_ended_plan_or_deleted_record_hides_link(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, _ = await _open(session, tid)
    await session.execute(update(Risk).where(Risk.tenant_id == tid).where(Risk.id == rid)
                          .values(deleted_at=datetime.now(timezone.utc)))
    with pytest.raises(svc.LinkUnavailable):
        await svc.get_view(session, raw)
    tid2 = await _tenant(session, seed)
    raw2, _, _ = await _open(session, tid2)
    await session.execute(text("UPDATE tenants SET plan = 'EXPIRED' WHERE id = :t"), {"t": str(tid2)})
    with pytest.raises(svc.LinkUnavailable) as e:
        await svc.get_view(session, raw2)
    assert e.value.state == "paused"  # works again after renewal (decision 2026-12-01)


@pytest.mark.asyncio
async def test_today_is_the_workspace_date(session: AsyncSession, seed: dict) -> None:
    """A workspace far behind UTC may pick its own today, which can be yesterday in UTC."""
    from zoneinfo import ZoneInfo
    tid = await _tenant(session, seed)
    await session.execute(text("UPDATE tenants SET timezone = 'Pacific/Pago_Pago' WHERE id = :id"), {"id": str(tid)})
    raw, rid, req = await _open(session, tid)
    local_today = datetime.now(ZoneInfo("Pacific/Pago_Pago")).date()
    assert (await svc.get_view(session, raw)).today == local_today.isoformat()
    await svc.submit(session, raw, _body("accept_action", target_date=local_today.isoformat()))
    assert (await _risk(session, tid, rid)).target_date == local_today


# ── Validation ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
@pytest.mark.parametrize("fields,msg", [
    ({"target_date": (TODAY - timedelta(days=1)).isoformat()}, "choose a date from today"),
    ({"target_date": (TODAY + timedelta(days=366 * 4)).isoformat()}, "choose a date from today"),
    ({"target_date": "not-a-date"}, "valid date"),
    ({}, "Target date is required"),
    ({"target_date": TODAY.isoformat(), "extra": "x"}, "Unexpected fields"),
])
async def test_accept_action_validation(session: AsyncSession, seed: dict, fields: dict, msg: str) -> None:
    tid = await _tenant(session, seed)
    raw, _, req = await _open(session, tid)
    with pytest.raises(ValidationError) as e:
        await svc.submit(session, raw, _body("accept_action", **fields))
    assert msg in str(e.value)
    assert req.status == "open"


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://x.com/a", "https://", "https://a b.com", "x" * 600])
def test_evidence_link_rejects_unsafe_urls(url: str) -> None:
    with pytest.raises(ValidationError):
        svc.clean_fields("risk", "already_done", {"comment": "done", "evidence_link": url}, TODAY)


def test_answer_must_match_record_type_and_money_rules() -> None:
    with pytest.raises(ValidationError):
        svc.clean_fields("risk", "acknowledge", {"target_date": TODAY.isoformat()}, TODAY)
    ok = svc.clean_fields("incident", "update_progress", {"stage": "Remediating", "cost": "1,250.50"}, TODAY)
    assert ok == {"stage": "Remediating", "cost": "1250.50"}
    for bad in ("-1", "1.234", "abc", "NaN", "Infinity"):
        with pytest.raises(ValidationError):
            svc.clean_fields("incident", "update_progress", {"stage": "Remediating", "cost": bad}, TODAY)
    with pytest.raises(ValidationError):
        svc.clean_fields("incident", "update_progress", {"stage": "Closed"}, TODAY)


@pytest.mark.asyncio
async def test_bad_responder_email_and_honeypot(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    bad = RespondSubmit(answer="accept_action", responder_name="Ada", responder_email="nope",
                        fields={"target_date": TODAY.isoformat()})
    with pytest.raises(ValidationError):
        await svc.submit(session, raw, bad)
    bot = RespondSubmit(answer="accept_action", responder_name="Bot", website="http://spam",
                        fields={"target_date": TODAY.isoformat()})
    await svc.submit(session, raw, bot)
    assert req.status == "open" and (await _risk(session, tid, rid)).mitigation_status == "Open"


# ── Risk answers ──────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_accept_action_updates_risk_and_logs(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    target = TODAY + timedelta(days=20)
    res = await svc.submit(session, raw, _body("accept_action", target_date=target.isoformat()))
    assert res.needs_review is False
    r = await _risk(session, tid, rid)
    assert (r.target_date, r.mitigation_status) == (target, "In Progress")
    assert (req.status, req.answer, req.responder_email, req.review_status) == ("responded", "accept_action", "ada@x.com", None)
    summaries = (await session.execute(
        select(AuditLog.summary).where(AuditLog.tenant_id == tid).where(AuditLog.action == "OWNER_RESPONSE")
    )).scalars().all()
    assert summaries == ["Accept the action, answered by Ada Obi (ada@x.com)"]


@pytest.mark.asyncio
async def test_propose_action_waits_for_approval(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    res = await svc.submit(session, raw, _body("propose_action", alternative="Daily automated check", reason="Cheaper"))
    assert res.needs_review and req.review_status == "pending"
    assert (await _risk(session, tid, rid)).mitigation_plan == "Weekly checks"
    items = await svc.list_responses(session, tid, ALL, pending_only=True)
    session.expire(req)  # re-read the JSONB answer from the database, which reorders keys
    items = await svc.list_responses(session, tid, ALL, pending_only=True)
    assert [(i.answer_label, list(i.details.items())) for i in items] == [
        ("Propose a different action", [("Your alternative action", "Daily automated check"), ("Why", "Cheaper")]),
    ]
    await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(note="ok"), ALL, ACTOR)
    assert (await _risk(session, tid, rid)).mitigation_plan == "Daily automated check"
    assert req.review_status == "approved" and req.reviewed_by == ACTOR
    with pytest.raises(ValidationError):
        await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(), ALL, ACTOR)
    assert await svc.list_responses(session, tid, ALL, pending_only=True) == []


@pytest.mark.asyncio
async def test_already_done_closes_only_on_approval(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    await svc.submit(session, raw, _body("already_done", comment="Done in May", evidence_link="https://docs.x.com/a"))
    assert (await _risk(session, tid, rid)).mitigation_status == "Open"
    await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(), ALL, ACTOR)
    assert (await _risk(session, tid, rid)).mitigation_status == "Closed"


@pytest.mark.asyncio
async def test_reject_leaves_record(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    await svc.submit(session, raw, _body("already_done", comment="Done"))
    await svc.reject(session, tid, uuid.UUID(str(req.id)), ReviewDecision(note="No evidence"), ALL, ACTOR)
    assert (await _risk(session, tid, rid)).mitigation_status == "Open"
    assert (req.review_status, req.review_note) == ("rejected", "No evidence")


@pytest.mark.asyncio
async def test_not_mine_risk_reassigns_and_asks_new_owner(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    await session.execute(update(Risk).where(Risk.tenant_id == tid).where(Risk.id == rid).values(owner_email="ada.typed@x.com"))
    await svc.submit(session, raw, _body("not_mine", reason="Finance owns it", suggested_owner="Bola"))
    with pytest.raises(ValidationError):
        await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(), ALL, ACTOR)
    with pytest.raises(ValidationError):
        await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(new_owner="Ghost"), ALL, ACTOR)
    await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(new_owner="Bola"), ALL, ACTOR)
    r = await _risk(session, tid, rid)
    assert (r.owner, r.owner_email) == ("Bola", None)
    new = (await session.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.owner_name == "Bola")
    )).scalars().all()
    assert [(n.trigger, n.status, n.owner_email) for n in new] == [("risk_escalated", "queued", "bola@x.com")]


@pytest.mark.asyncio
async def test_editing_the_owner_closes_old_links_and_asks_the_new_owner(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid)
    await risk_svc.update_risk(session, tid, rid, RiskUpdate(owner="Bola"), ACTOR)  # type: ignore[call-arg]
    assert req.status == "cancelled"
    with pytest.raises(svc.LinkUnavailable):
        await svc.get_view(session, raw)
    live = (await session.execute(
        select(OwnerRequest.owner_name, OwnerRequest.status)
        .where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == rid).where(OwnerRequest.status != "cancelled")
    )).all()
    assert [tuple(x) for x in live] == [("Bola", "queued")]
    # Saving again without an owner change raises nothing new.
    await risk_svc.update_risk(session, tid, rid, RiskUpdate(mitigation_plan="Daily checks"), ACTOR)  # type: ignore[call-arg]
    count = (await session.execute(
        select(OwnerRequest.id).where(OwnerRequest.tenant_id == tid).where(OwnerRequest.record_id == rid)
    )).all()
    assert len(count) == 2


@pytest.mark.asyncio
async def test_reassigning_an_incident_closes_the_old_link(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid, "incident")
    await inc_svc.update_incident(session, tid, rid, IncidentUpdate(assigned_to="Bola"), ACTOR)  # type: ignore[call-arg]
    assert req.status == "cancelled"
    with pytest.raises(svc.LinkUnavailable):
        await svc.get_view(session, raw)


# ── Incident answers ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_acknowledge_moves_forward_never_back(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, _ = await _open(session, tid, "incident")
    target = TODAY + timedelta(days=5)
    await svc.submit(session, raw, _body("acknowledge", target_date=target.isoformat()))
    inc = await _incident(session, tid, rid)
    assert (inc.status, inc.owner_target_date) == ("Investigating", target)

    tid2 = await _tenant(session, seed)
    raw2, rid2, _ = await _open(session, tid2, "incident")
    await inc_svc.update_incident(session, tid2, rid2, IncidentUpdate(status="Remediating"), ACTOR)  # type: ignore[call-arg]
    await svc.submit(session, raw2, _body("acknowledge", target_date=target.isoformat()))
    assert (await _incident(session, tid2, rid2)).status == "Remediating"


@pytest.mark.asyncio
async def test_update_progress_saves_fields(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid, "incident")
    await svc.submit(session, raw, _body("update_progress", stage="Remediating", root_cause="Power cut", cost="1200"))
    inc = await _incident(session, tid, rid)
    assert (inc.status, inc.root_cause, inc.financial_impact) == ("Remediating", "Power cut", Decimal("1200"))
    assert req.review_status is None


@pytest.mark.asyncio
async def test_resolved_and_incident_reassign(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    raw, rid, req = await _open(session, tid, "incident")
    await svc.submit(session, raw, _body("resolved", note="Replaced the terminal", evidence_link="https://x.com/t"))
    assert (await _incident(session, tid, rid)).status == "New"
    await svc.approve(session, tid, uuid.UUID(str(req.id)), ReviewDecision(), ALL, ACTOR)
    inc = await _incident(session, tid, rid)
    assert (inc.status, inc.resolution_summary, inc.evidence_link) == ("Resolved", "Replaced the terminal", "https://x.com/t")

    tid2 = await _tenant(session, seed)
    raw2, rid2, req2 = await _open(session, tid2, "incident")
    await svc.submit(session, raw2, _body("not_mine", reason="IT owns terminals"))
    await svc.approve(session, tid2, uuid.UUID(str(req2.id)), ReviewDecision(new_owner="Bola"), ALL, ACTOR)
    assert (await _incident(session, tid2, rid2)).assigned_to == "Bola"
    keys = (await session.execute(
        select(OwnerRequest.event_key).where(OwnerRequest.tenant_id == tid2).where(OwnerRequest.trigger == "incident_assigned")
    )).scalars().all()
    assert sorted(keys) == ["Ada", "Bola"]


# ── Review permissions and isolation ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_review_permissions_and_tenant_isolation(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    other = await _tenant(session, seed)
    raw, _, req = await _open(session, tid, "incident")
    await svc.submit(session, raw, _body("resolved", note="Fixed"))
    rid = uuid.UUID(str(req.id))
    with pytest.raises(PermissionDeniedError):
        await svc.approve(session, tid, rid, ReviewDecision(), {"manage_risks": True}, ACTOR)
    with pytest.raises(PermissionDeniedError):
        await svc.list_responses(session, tid, {}, True)
    assert await svc.list_responses(session, tid, {"manage_risks": True}, True) == []
    with pytest.raises(ResourceNotFoundError):
        await svc.approve(session, other, rid, ReviewDecision(), ALL, ACTOR)
    assert await svc.list_responses(session, other, ALL, False) == []


# ── Batch 2 queue fixes ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_send_cancels_when_owner_changed(session: AsyncSession, seed: dict, monkeypatch) -> None:
    monkeypatch.setattr(email_svc, "send_owner_request_email", lambda **kw: "em_test")
    tid = await _tenant(session, seed)
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance",
        severity="Low", reported_by="Tunde", reported_at=date.today(), assigned_to="Ada",
    ), ACTOR)
    first = (await session.execute(select(OwnerRequest).where(OwnerRequest.tenant_id == tid))).scalar_one()
    await inc_svc.update_incident(session, tid, inc.id, IncidentUpdate(assigned_to="Bola"), ACTOR)  # type: ignore[call-arg]
    assert await loop_svc.send_one(session, first, TODAY) == "cancelled"


@pytest.mark.asyncio
async def test_send_error_is_counted_then_gives_up(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await risk_svc.create_risk(session, tid, RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description="Late regulatory filings", owner="Ada",
        treatment="Mitigate", likelihood=5, impact_score=5,
    ), ACTOR)
    req = (await session.execute(select(OwnerRequest).where(OwnerRequest.tenant_id == tid))).scalar_one()
    for _ in range(loop_svc.MAX_SEND_ATTEMPTS - 1):
        await loop_svc.record_send_error(session, uuid.UUID(str(req.id)))
    assert (req.status, req.send_attempts) == ("queued", loop_svc.MAX_SEND_ATTEMPTS - 1)
    await loop_svc.record_send_error(session, uuid.UUID(str(req.id)))
    assert req.status == "unreachable"


def test_error_log_never_stores_link_tokens() -> None:
    assert _redact_path("/api/v1/respond/abc123") == "/api/v1/respond/[token]"
    assert _redact_path("/api/v1/submissions/form/abc123") == "/api/v1/submissions/form/[token]"
    assert _redact_path("/api/v1/risks") == "/api/v1/risks"


# ── HTTP ──────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_public_routes_envelope(client: AsyncClient, session: AsyncSession, seed: dict) -> None:
    r = await client.get(f"/api/v1/respond/tok-{uuid.uuid4().hex}")
    assert r.status_code == 410
    body = r.json()
    assert body["data"] is None and "not valid" in body["error"]
    tid = await _tenant(session, seed)
    raw, rid, _ = await _open(session, tid)
    await session.commit()
    r = await client.get(f"/api/v1/respond/{raw}")
    assert r.status_code == 200 and r.json()["data"]["ref"] == rid
    r = await client.post(f"/api/v1/respond/{raw}", json={
        "answer": "accept_action", "responder_name": "Ada", "fields": {"target_date": "2000-01-01"},
    })
    assert r.status_code == 422 and r.json()["data"] is None
    r = await client.post(f"/api/v1/respond/{raw}", json={
        "answer": "accept_action", "responder_name": "Ada",
        "fields": {"target_date": (TODAY + timedelta(days=3)).isoformat()},
    })
    assert r.status_code == 200 and r.json()["data"]["needs_review"] is False
    r = await client.get(f"/api/v1/respond/{raw}")
    assert r.status_code == 410 and "already been used" in r.json()["error"]


@pytest.mark.asyncio
async def test_team_routes_envelope(client: AsyncClient, owner_headers: dict) -> None:
    r = await client.get("/api/v1/owner-loop/responses", headers=owner_headers)
    assert r.status_code == 200 and isinstance(r.json()["data"], list)
    r = await client.post(f"/api/v1/owner-loop/responses/{uuid.uuid4()}/approve", json={}, headers=owner_headers)
    assert r.status_code == 404 and r.json()["data"] is None
    r = await client.get("/api/v1/owner-loop/responses")
    assert r.status_code in (401, 403)
