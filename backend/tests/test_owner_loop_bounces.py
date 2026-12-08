"""
backend/tests/test_owner_loop_bounces.py

Owner loop batch 5: the Resend webhook (signature, bounces, complaints, repeats),
bounced addresses skipped until entered again, links and reminders paused while the
plan has ended, reminders to the owner's current email, and edge cases (an incident
and its linked risk in one email, a record deleted before its reminder, one email
for a new high severity incident, one answer closing the owner's other links).
Each test uses its own tenant in Africa/Lagos (UTC+1).
"""

import asyncio
import json
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.owner_request import OwnerEmailBounce, OwnerRequest
from app.models.risk import Risk
from app.models.tenant import Tenant
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.schemas.lookup import LookupPatch
from app.schemas.owner_loop import RespondSubmit
from app.schemas.risk import RiskCreate
from app.services import email as email_svc
from app.services import incident as inc_svc
from app.services import lookup as lookup_svc
from app.services import owner_loop as svc
from app.services import owner_respond as respond_svc
from app.services import resend_webhook as hook
from app.services import risk as risk_svc
from app.services.incident_severity import get_severity_ranks, high_severity_labels

ACTOR = "analyst@x.com"
ALL = {"manage_risks": True, "manage_incidents": True}
LAGOS = ZoneInfo("Africa/Lagos")
SECRET = "whsec_" + "c2VjcmV0LWZvci10ZXN0cy1vbmx5LW5vdC1yZWFs"  # base64 of a test-only string


def _monday() -> date:
    d = date.today() + timedelta(days=1)
    return d + timedelta(days=(7 - d.weekday()) % 7)


def _at(d: date, hour: int = 8, minute: int = 10) -> datetime:
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=LAGOS).astimezone(timezone.utc)


MON = _monday()
TUE, WED, THU = (MON + timedelta(days=i) for i in range(1, 4))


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
    """Captures summary and urgent emails. Each gets a Resend-like id em_<n>."""
    sent: list[dict] = []

    def summary(*, to: str, workspace: str, items: list[dict], days: int, logo_url: str | None = None) -> str | None:
        sent.append({"to": to, "items": items, "kind": "summary"})
        return f"em_{uuid.uuid4().hex[:8]}_{len(sent)}"

    def single(**kw: object) -> str | None:
        sent.append({**kw, "kind": "single"})
        return f"em_{uuid.uuid4().hex[:8]}_{len(sent)}"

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
                :id, 'Bounce Test', 'Technology', 'TRIAL', CURRENT_DATE, CURRENT_DATE + 60, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, 'Africa/Lagos', now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    await _emails(s, tid, {"Ada": "ada@x.com", "Bola": "bola@x.com"})
    tenant = await s.get(Tenant, tid)
    assert tenant is not None
    return tenant


async def _emails(s: AsyncSession, tid: uuid.UUID, emails: dict[str, str]) -> None:
    await lookup_svc.patch_lookups(s, tid, LookupPatch(risk_owner=["Ada", "Bola"], risk_owner_emails=emails))


async def _risk(s: AsyncSession, tid: uuid.UUID, owner: str = "Ada", desc: str = "Late regulatory filings") -> str:
    r = await risk_svc.create_risk(s, tid, RiskCreate(  # type: ignore[call-arg]
        category="Compliance", description=desc, owner=owner, treatment="Mitigate",
        likelihood=5, impact_score=5, mitigation_plan="Weekly checks",
    ), ACTOR)
    return str(r.id)


async def _reqs(s: AsyncSession, tid: uuid.UUID, rid: str | None = None) -> list[OwnerRequest]:
    q = select(OwnerRequest).where(OwnerRequest.tenant_id == tid)
    if rid is not None:
        q = q.where(OwnerRequest.record_id == rid)
    return list((await s.execute(q.execution_options(populate_existing=True))).scalars().all())


async def _req(s: AsyncSession, tid: uuid.UUID, rid: str) -> OwnerRequest:
    rows = await _reqs(s, tid, rid)
    assert len(rows) == 1
    return rows[0]


def _token(url: str) -> str:
    return url.rsplit("/", 1)[-1]


def _event(kind: str, email_id: str, to: list[str], bounce_type: str = "Permanent") -> dict:
    data: dict = {"email_id": email_id, "to": to, "from": "noreply@test.com", "subject": "Action needed"}
    if kind == "email.bounced":
        data["bounce"] = {"type": bounce_type, "subType": "General", "message": "Mailbox does not exist"}
    return {"type": kind, "created_at": "2026-12-01T09:00:00Z", "data": data}


async def _sent_once(s: AsyncSession, t: Tenant, outbox: list[dict], rid: str) -> OwnerRequest:
    """Send the Monday summary and return the request with its Resend id."""
    await svc.run_daily_summary(s, t, _at(MON))
    req = await _req(s, t.id, rid)  # type: ignore[arg-type]
    assert req.status == "open" and str(req.email_id or "").startswith("em_")
    return req


# ── Bounce reports ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_permanent_bounce_moves_requests_to_the_team_once(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    r1 = await _risk(session, tid)
    r2 = await _risk(session, tid, desc="Loan officers bypass credit checks")
    rb = await _risk(session, tid, owner="Bola", desc="Single hosting supplier")
    req = await _sent_once(session, t, outbox, r1)
    raw = _token(next(m for m in outbox if m["to"] == "ada@x.com")["items"][0]["url"])

    got = await hook.handle_event(session, _event("email.bounced", str(req.email_id), ["ADA@x.com"]))
    assert got == {"addresses": 1, "requests": 2}
    assert {(await _req(session, tid, r)).status for r in (r1, r2)} == {"unreachable"}
    assert (await _req(session, tid, rb)).status == "open"  # Bola's email was fine
    bounce = (await session.execute(
        select(OwnerEmailBounce).where(OwnerEmailBounce.tenant_id == tid)
    )).scalars().one()
    assert bounce.email == "ada@x.com" and bounce.reason == "bounced" and "Permanent" in str(bounce.detail)
    with pytest.raises(respond_svc.LinkUnavailable):
        await respond_svc.get_view(session, raw)
    listed = await respond_svc.list_awaiting(session, tid, ALL)
    assert {i.record_id for i in listed} == {r1, r2}
    assert {i.status_label for i in listed} == {"Owner has no working email"}
    audits = (await session.execute(
        select(AuditLog).where(AuditLog.tenant_id == tid).where(AuditLog.action == "OWNER_EMAIL_BOUNCED")
    )).scalars().all()
    assert len(audits) == 2 and all("bounced" in str(a.summary) for a in audits)

    again = await hook.handle_event(session, _event("email.bounced", str(req.email_id), ["ada@x.com"]))
    assert again == {"addresses": 0, "requests": 0}


@pytest.mark.asyncio
async def test_temporary_bounce_and_other_emails_are_ignored(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    req = await _sent_once(session, t, outbox, rid)
    none = {"addresses": 0, "requests": 0}
    assert await hook.handle_event(session, _event("email.bounced", str(req.email_id), ["ada@x.com"], "Temporary")) == none
    assert await hook.handle_event(session, _event("email.delivered", str(req.email_id), ["ada@x.com"])) == none
    assert await hook.handle_event(session, _event("email.bounced", "em_not_an_owner_email", ["ada@x.com"])) == none
    assert await hook.handle_event(session, {"type": "email.bounced", "data": "nonsense"}) == none
    assert (await _req(session, tid, rid)).status == "open"


@pytest.mark.asyncio
async def test_complaint_blocks_the_address_until_entered_again(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    req = await _sent_once(session, t, outbox, rid)
    got = await hook.handle_event(session, _event("email.complained", str(req.email_id), ["ada@x.com"]))
    assert got["requests"] == 1 and await svc.is_bounced(session, tid, "Ada@X.com")

    # A new request for Ada goes straight to the team, with no email.
    r2 = await _risk(session, tid, desc="Loan officers bypass credit checks")
    assert (await _req(session, tid, r2)).status == "unreachable"

    # A corrected email starts emailing again, and the old address stays blocked.
    await _emails(session, tid, {"Ada": "ada.new@x.com", "Bola": "bola@x.com"})
    r3 = await _risk(session, tid, desc="Vendor contracts not renewed")
    new = await _req(session, tid, r3)
    assert new.status == "queued" and new.owner_email == "ada.new@x.com"
    assert await svc.is_bounced(session, tid, "ada@x.com")

    # Entering the old address again gives it another chance.
    await _emails(session, tid, {"Ada": "ada@x.com", "Bola": "bola@x.com"})
    assert not await svc.is_bounced(session, tid, "ada@x.com")


@pytest.mark.asyncio
async def test_bounce_in_one_workspace_does_not_touch_another(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t1 = await _tenant(session, seed)
    t2 = await _tenant(session, seed)
    r1 = await _risk(session, t1.id)  # type: ignore[arg-type]
    r2 = await _risk(session, t2.id)  # type: ignore[arg-type]
    req1 = await _sent_once(session, t1, outbox, r1)
    await svc.run_daily_summary(session, t2, _at(MON))
    await hook.handle_event(session, _event("email.bounced", str(req1.email_id), ["ada@x.com"]))
    assert (await _req(session, t1.id, r1)).status == "unreachable"  # type: ignore[arg-type]
    assert (await _req(session, t2.id, r2)).status == "open"  # type: ignore[arg-type]
    assert not await svc.is_bounced(session, t2.id, "ada@x.com")  # type: ignore[arg-type]


# ── Plan ended: paused until renewal ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_plan_ended_pauses_links_and_reminders_until_renewal(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    await _sent_once(session, t, outbox, rid)
    raw = _token(outbox[0]["items"][0]["url"])

    await session.execute(update(Tenant).where(Tenant.id == tid).values(plan="EXPIRED"))
    await session.refresh(t)
    counts = await svc.run_daily_summary(session, t, _at(THU))
    assert counts == {"emails": 0, "new": 0, "reminders": 0, "awaiting": 0, "failed": 0}
    req = await _req(session, tid, rid)
    assert req.status == "open" and req.reminded_at is None and len(outbox) == 1
    with pytest.raises(respond_svc.LinkUnavailable) as e:
        await respond_svc.get_view(session, raw)
    assert e.value.state == "paused"

    await session.execute(update(Tenant).where(Tenant.id == tid).values(plan="TRIAL"))
    await session.refresh(t)
    assert (await respond_svc.get_view(session, raw)).ref == rid
    counts = await svc.run_daily_summary(session, t, _at(THU + timedelta(days=1)))
    assert counts["reminders"] == 1 and outbox[-1]["items"][0]["reminder"] is True


# ── Reminders follow the owner list ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_reminder_goes_to_the_owners_current_email(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    rb = await _risk(session, tid, owner="Bola", desc="Single hosting supplier")
    await svc.run_daily_summary(session, t, _at(MON))
    await _emails(session, tid, {"Ada": "ada.new@x.com"})  # Bola's email removed
    counts = await svc.run_daily_summary(session, t, _at(THU))
    assert counts["reminders"] == 1
    assert outbox[-1]["to"] == "ada.new@x.com" and outbox[-1]["items"][0]["ref"] == rid
    assert (await _req(session, tid, rid)).owner_email == "ada.new@x.com"
    bola = await _req(session, tid, rb)
    assert bola.status == "unreachable" and bola.reminded_at is None


# ── Edge cases ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_incident_and_its_linked_risk_share_one_email(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada", linked_risk_id=rid), ACTOR)
    counts = await svc.run_daily_summary(session, t, _at(MON))
    assert counts["emails"] == 1 and counts["new"] == 2
    assert sorted(i["record_type"] for i in outbox[0]["items"]) == ["incident", "risk"]
    ids = {str(r.email_id) for r in await _reqs(session, tid)}
    assert len(ids) == 1
    assert {i["ref"] for i in outbox[0]["items"]} == {rid, str(inc.id)}


@pytest.mark.asyncio
async def test_record_deleted_before_its_reminder_is_cancelled(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    rid = await _risk(session, tid)
    await svc.run_daily_summary(session, t, _at(MON))
    await session.execute(update(Risk).where(Risk.tenant_id == tid).where(Risk.id == rid)
                          .values(deleted_at=datetime.now(timezone.utc)))
    counts = await svc.run_daily_summary(session, t, _at(THU))
    assert counts["reminders"] == 0 and len(outbox) == 1
    assert (await _req(session, tid, rid)).status == "cancelled"


@pytest.mark.asyncio
async def test_new_high_severity_incident_sends_one_email(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    high = high_severity_labels(await get_severity_ranks(session, tid))[0]
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Core banking outage at head office", category="Compliance", severity=high,
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada"), ACTOR)
    assert [str(r.trigger) for r in await _reqs(session, tid, str(inc.id))] == ["incident_high_severity"]


@pytest.mark.asyncio
async def test_answering_one_link_closes_the_owners_other_links(
    session: AsyncSession, seed: dict, outbox: list[dict],
) -> None:
    t = await _tenant(session, seed)
    tid: uuid.UUID = t.id  # type: ignore[assignment]
    high = high_severity_labels(await get_severity_ranks(session, tid))[0]
    inc = await inc_svc.create_incident(session, tid, IncidentCreate(  # type: ignore[call-arg]
        description="Card terminal offline at the branch", category="Compliance", severity="Low",
        reported_by="Tunde", reported_at=date.today(), assigned_to="Ada"), ACTOR)
    await inc_svc.update_incident(session, tid, inc.id, IncidentUpdate(severity=high), ACTOR)  # type: ignore[call-arg]
    rows = await _reqs(session, tid, str(inc.id))
    assert sorted(str(r.trigger) for r in rows) == ["incident_assigned", "incident_high_severity"]
    raws = []
    for r in rows:
        raw = f"link-{uuid.uuid4().hex}"
        r.status = "open"  # type: ignore[assignment]
        r.token_hash = svc.hash_token(raw)  # type: ignore[assignment]
        r.sent_at = _at(MON)  # type: ignore[assignment]
        r.expires_at = datetime.now(timezone.utc) + timedelta(days=14)  # type: ignore[assignment]
        raws.append(raw)
    await session.flush()
    await respond_svc.submit(session, raws[0], RespondSubmit(
        answer="acknowledge", responder_name="Ada", fields={"target_date": (date.today() + timedelta(days=7)).isoformat()}))
    other = [r for r in await _reqs(session, tid, str(inc.id)) if str(r.token_hash) == svc.hash_token(raws[1])][0]
    assert other.status == "cancelled" and other.review_note == svc.ANSWERED_ELSEWHERE
    with pytest.raises(respond_svc.LinkUnavailable) as e:
        await respond_svc.get_view(session, raws[1])
    assert e.value.state == "used"
    counts = await svc.run_daily_summary(session, t, _at(THU))
    assert counts["reminders"] == 0 and outbox == []


# ── The route ─────────────────────────────────────────────────────────────────

def _signed(body: bytes, secret: str = SECRET, ts: int | None = None) -> dict[str, str]:
    stamp = str(ts if ts is not None else int(datetime.now(timezone.utc).timestamp()))
    msg_id = f"msg_{uuid.uuid4().hex}"
    return {
        "svix-id": msg_id, "svix-timestamp": stamp,
        "svix-signature": "v1," + hook.sign(secret, msg_id, stamp, body),
        "content-type": "application/json",
    }


@pytest.mark.asyncio
async def test_route_needs_a_secret_and_a_valid_signature(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = "/api/v1/webhooks/resend"
    body = json.dumps(_event("email.delivered", "em_x", ["a@x.com"])).encode()
    monkeypatch.setattr(settings, "RESEND_WEBHOOK_SECRET", "")
    r = await client.post(url, content=body, headers=_signed(body))
    assert r.status_code == 503
    monkeypatch.setattr(settings, "RESEND_WEBHOOK_SECRET", SECRET)
    r = await client.post(url, content=body, headers=_signed(body, secret="whsec_" + "d3JvbmctdGVzdC1zZWNyZXQ="))
    assert r.status_code == 401 and r.json()["data"] is None
    r = await client.post(url, content=body, headers=_signed(body, ts=int(datetime.now(timezone.utc).timestamp()) - 600))
    assert r.status_code == 401
    r = await client.post(url, content=body + b" ", headers=_signed(body))
    assert r.status_code == 401
    r = await client.post(url, content=body, headers=_signed(body))
    assert r.status_code == 200 and r.json() == {"data": {"addresses": 0, "requests": 0}, "error": None, "meta": {}}
    bad = b"not json"
    r = await client.post(url, content=bad, headers=_signed(bad))
    assert r.status_code == 400


# ── Signature rules (plain tests last, so async fixtures keep one event loop) ──

def test_signature_matches_the_svix_published_example() -> None:
    """Example from docs.svix.com/receiving/verifying-payloads/how-manual (read 2026-12-01)."""
    secret = "whsec_plJ3nmyCDGBKInavdOK15jsl"
    body = b'{"event_type":"ping","data":{"success":true}}'
    msg_id, ts = "msg_loFOjxBNrRLzqYUf", "1731705121"
    expected = "v1,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD0="
    now = datetime.fromtimestamp(1731705121, tz=timezone.utc)
    hook.verify(secret, msg_id, ts, expected, body, now)
    hook.verify(secret, msg_id, ts, "v1,bm90LXRoaXMtb25l " + expected, body, now)  # any entry may match
    for sig, when in (
        ("v1,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD1=", now),
        ("v2," + expected[3:], now),
        (expected, now + timedelta(seconds=hook.TOLERANCE_SECONDS + 1)),
        (expected, now - timedelta(seconds=hook.TOLERANCE_SECONDS + 1)),
    ):
        with pytest.raises(hook.BadSignature):
            hook.verify(secret, msg_id, ts, sig, body, when)
    for args in (("", msg_id, ts, expected), (secret, "", ts, expected), (secret, msg_id, "x", expected),
                 (secret, msg_id, ts, ""), ("whsec_***", msg_id, ts, expected)):
        with pytest.raises(hook.BadSignature):
            hook.verify(*args, body, now)
