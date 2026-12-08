# app/services/owner_loop.py
"""Owner response loop: triggers, owner requests and the send queue.

A trigger that fires adds one owner_requests row per record, trigger and event
(event_key). The unique key stops a second email for the same event, and a
7-day cool-down stops a rating that moves back and forth from emailing again.
Rows start 'queued' and are emailed only after the save has committed, so a
rolled-back save never sends anything. Urgent rows (High and Critical incidents)
go within 2 minutes. The rest, and all reminders, go in one summary email per
owner at 8 AM workspace time on working days (decision 2026-12-01).

Clock: no answer after 3 working days (1 for urgent) sends one reminder; no
answer after the same again moves the request to 'awaiting' for the risk team.

Plan ended: open links and the clock pause until renewal (decision 2026-12-01).
Requests raised or still queued while the plan is ended are not emailed.

Bounces: Resend reports bounced, complained and suppressed addresses to
/api/v1/webhooks/resend. Those addresses get no more owner emails until they are
entered again on the owner list, and their requests go to the risk team.
"""

import asyncio
import hashlib
import logging
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.models.appetite_threshold import AppetiteThreshold
from app.models.audit_log import AuditLog
from app.models.incident import Incident
from app.models.matrix_config import MatrixConfig
from app.models.owner_request import OwnerEmailBounce, OwnerLoopSettings, OwnerRequest
from app.models.risk import Risk
from app.models.tenant import Tenant
from app.schemas.risk import display_title
from app.schemas.owner_loop import OwnerLoopSettingsPatch, OwnerLoopSettingsResponse, OwnerLoopTrigger
from app.services.incident_severity import get_severity_ranks, get_sla_map, high_severity_labels
from app.services.incident_status import (
    OPEN_STATUSES, normalise_status, resolve_by, target_hours_for, effective_sla,
)
from app.services.clock import zone_name
from app.services.lookup import owner_email_for
from app.services.risk_status import OPEN_MITIGATION, ai_status, appetite_status, threshold_for
from app.services.working_days import is_working_day, working_days_between

logger = logging.getLogger(__name__)

LINK_DAYS = 14
COOLDOWN_DAYS = 7
DUE_SOON_DAYS = 7
MAX_SEND_ATTEMPTS = 5
SYSTEM_ACTOR = "system"
REMINDER_DAYS = 3
URGENT_REMINDER_DAYS = 1
SUMMARY_HOUR = 8
# Requests the risk team has to pick up: no answer after the reminder, no owner, no email.
TEAM_STATUSES = ('awaiting', 'unreachable', 'no_owner')

# key: (record_type, label, description, default on)
TRIGGERS: dict[str, tuple[str, str, str, bool]] = {
    "risk_escalated": (
        "risk", "Risk escalated or over appetite",
        "The residual rating reaches the escalate band, or exceeds the category's appetite threshold.", True,
    ),
    "risk_action_due": (
        "risk", "Action due",
        "The risk's target date is 7 days away, and again when it is overdue.", True,
    ),
    "incident_assigned": (
        "incident", "Incident assigned",
        "An incident is logged or promoted from the external link with an owner, or its owner changes.", True,
    ),
    "incident_high_severity": (
        "incident", "High severity",
        "An incident is logged or re-rated at a high severity level.", True,
    ),
    "incident_overdue": (
        "incident", "Resolution overdue",
        "An open incident passes its target resolution date.", True,
    ),
    "incident_closure_incomplete": (
        "incident", "Closure incomplete",
        "An incident is closed without a root cause or a cost figure.", False,
    ),
}

COOLDOWN_TRIGGERS = frozenset({"risk_escalated", "incident_high_severity"})

# Why the owner is receiving the email, by trigger and event.
REASONS: dict[str, str] = {
    "risk_escalated": "This risk has reached the escalate level or is over the workspace's risk appetite.",
    "risk_action_due:soon": "The action on this risk is due within 7 days.",
    "risk_action_due:overdue": "The action on this risk is overdue.",
    "incident_assigned": "This incident has been assigned to you.",
    "incident_high_severity": "This incident has been rated at a high severity level.",
    "incident_overdue": "This incident has passed its target resolution date.",
    "incident_closure_incomplete": "This incident was closed without a root cause or a cost figure.",
}


# ── Settings ──────────────────────────────────────────────────────────────────

async def _settings_row(db: AsyncSession, tenant_id: UUID) -> OwnerLoopSettings | None:
    return (await db.execute(
        select(OwnerLoopSettings).where(OwnerLoopSettings.tenant_id == tenant_id)
    )).scalar_one_or_none()


def _effective(stored: object) -> dict[str, bool]:
    saved = dict(stored) if isinstance(stored, dict) else {}  # type: ignore[arg-type]
    return {
        key: bool(saved[key]) if isinstance(saved.get(key), bool) else spec[3]
        for key, spec in TRIGGERS.items()
    }


async def enabled_triggers(db: AsyncSession, tenant_id: UUID) -> dict[str, bool]:
    row = await _settings_row(db, tenant_id)
    return _effective(row.triggers if row is not None else None)


def _settings_response(enabled: dict[str, bool]) -> OwnerLoopSettingsResponse:
    return OwnerLoopSettingsResponse(triggers=[
        OwnerLoopTrigger(key=k, record_type=s[0], label=s[1], description=s[2], enabled=enabled[k])
        for k, s in TRIGGERS.items()
    ])


async def get_settings(db: AsyncSession, tenant_id: UUID) -> OwnerLoopSettingsResponse:
    return _settings_response(await enabled_triggers(db, tenant_id))


async def update_settings(
    db: AsyncSession, tenant_id: UUID, patch: OwnerLoopSettingsPatch, user_email: str,
) -> OwnerLoopSettingsResponse:
    unknown = sorted(k for k in patch.triggers if k not in TRIGGERS)
    if unknown:
        raise ValidationError("Unknown owner follow-up triggers: " + ", ".join(unknown) + ".")
    current = await enabled_triggers(db, tenant_id)
    changed = {k: v for k, v in patch.triggers.items() if current[k] != v}
    merged = {**current, **patch.triggers}
    row = await _settings_row(db, tenant_id)
    if row is None:
        db.add(OwnerLoopSettings(tenant_id=tenant_id, triggers=merged, updated_by=user_email))
    else:
        row.triggers = merged  # type: ignore[assignment]
        row.updated_by = user_email  # type: ignore[assignment]
    if changed:
        words = ", ".join(f"{TRIGGERS[k][1]} {'on' if v else 'off'}" for k, v in sorted(changed.items()))
        db.add(AuditLog(
            tenant_id=tenant_id, user_email=user_email, action='UPDATE', module='Settings',
            record_id='owner_loop', summary=f'Owner follow-up: {words}'[:200],
        ))
    await db.flush()
    return _settings_response(merged)


# ── Shared rules ──────────────────────────────────────────────────────────────

def can_email(tenant: Tenant | None, today: date) -> bool:
    """False when the workspace's plan or trial has ended, or it is not active."""
    if tenant is None or str(tenant.status or '') != 'ACTIVE':
        return False
    plan = str(tenant.plan or '')
    if plan == 'EXPIRED':
        return False
    if plan == 'TRIAL':
        ends: date | None = tenant.trial_ends_at  # type: ignore[assignment]
        return ends is None or ends >= today
    expires: date | None = tenant.plan_expires_at  # type: ignore[assignment]
    return expires is None or expires >= today


async def is_bounced(db: AsyncSession, tenant_id: UUID, email: str) -> bool:
    """True when Resend reported this address as bounced, complained or suppressed."""
    row = (await db.execute(
        select(OwnerEmailBounce.id)
        .where(OwnerEmailBounce.tenant_id == tenant_id)
        .where(OwnerEmailBounce.email == email.strip().lower())
        .limit(1)
    )).scalar_one_or_none()
    return row is not None


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def raise_request(
    db: AsyncSession,
    tenant_id: UUID,
    *,
    record_type: str,
    record_id: str,
    trigger: str,
    event_key: str,
    owner: str | None,
    record_email: str | None,
    actor: str,
    today: date,
    enabled: dict[str, bool] | None = None,
    ignore_cooldown: bool = False,
    urgent: bool = False,
) -> OwnerRequest | None:
    """Record one owner request for a trigger event. None when off, a duplicate, or cooling down."""
    flags = enabled if enabled is not None else await enabled_triggers(db, tenant_id)
    if not flags.get(trigger, False):
        return None

    if trigger in COOLDOWN_TRIGGERS and not ignore_cooldown:
        since = datetime.now(timezone.utc) - timedelta(days=COOLDOWN_DAYS)
        recent = (await db.execute(
            select(OwnerRequest.id)
            .where(OwnerRequest.tenant_id == tenant_id)
            .where(OwnerRequest.record_type == record_type)
            .where(OwnerRequest.record_id == record_id)
            .where(OwnerRequest.trigger == trigger)
            .where(OwnerRequest.created_at >= since)
            .limit(1)
        )).scalar_one_or_none()
        if recent is not None:
            return None

    name = str(owner or '').strip() or None
    email = await owner_email_for(db, tenant_id, record_email, name) if name else None
    tenant = await db.get(Tenant, tenant_id)
    if name is None:
        status, note = 'no_owner', 'no owner set, risk team to assign'
    elif email is None:
        status, note = 'unreachable', f'{name} has no email, risk team to follow up'
    elif email == actor.strip().lower():
        status, note = 'skipped_self', f'{name} made the change, no email sent'
    elif await is_bounced(db, tenant_id, email):
        status, note = 'unreachable', f'email to {name} bounced before, risk team to follow up'
    elif not can_email(tenant, today):
        status, note = 'blocked_plan', 'workspace plan has ended, no email sent'
    else:
        status, note = 'queued', f'email to {name} queued'

    stmt = (
        pg_insert(OwnerRequest)
        .values(
            tenant_id=tenant_id, record_type=record_type, record_id=record_id,
            trigger=trigger, event_key=event_key, owner_name=name, owner_email=email,
            status=status, created_by=actor, urgent=urgent,
        )
        .on_conflict_do_nothing(constraint="uq_owner_requests_event")
        .returning(OwnerRequest.id)
    )
    new_id = (await db.execute(stmt)).scalar_one_or_none()
    if new_id is None:
        return None

    db.add(AuditLog(
        tenant_id=tenant_id, user_email=actor, action='OWNER_REQUEST',
        module='Risk' if record_type == 'risk' else 'Incident', record_id=record_id,
        summary=f'{TRIGGERS[trigger][1]}: {note}'[:200],
    ))
    await db.flush()
    return await db.get(OwnerRequest, new_id)


# ── Risk triggers ─────────────────────────────────────────────────────────────

async def _thresholds(db: AsyncSession, tenant_id: UUID) -> dict[str, float]:
    return {
        str(t.category): float(t.threshold)  # type: ignore[arg-type]
        for t in (await db.execute(
            select(AppetiteThreshold.category, AppetiteThreshold.threshold)
            .where(AppetiteThreshold.tenant_id == tenant_id)
        )).all()
        if t.category is not None and t.threshold is not None
    }


def is_escalated(
    level_index: int | None,
    residual: float | None,
    level: str | None,
    category: str | None,
    cfg: MatrixConfig | None,
    thresholds: dict[str, float],
) -> bool:
    """Escalate on the workspace matrix, or residual over the category's appetite."""
    if ai_status(level_index, residual, cfg, level) == "Escalate":
        return True
    return appetite_status(residual, threshold_for(category, thresholds)) == "exceeds"


def risk_snapshot(risk: Risk) -> dict[str, Any]:
    """The fields the risk triggers compare before and after a save."""
    return {
        "level_index": int(risk.level_index) if risk.level_index is not None else None,  # type: ignore[arg-type]
        "residual": float(risk.residual) if risk.residual is not None else None,  # type: ignore[arg-type]
        "level": str(risk.level) if risk.level is not None else None,
        "category": str(risk.category) if risk.category is not None else None,
        "owner": str(risk.owner or '').strip(),
    }


async def on_risk_saved(
    db: AsyncSession,
    tenant_id: UUID,
    risk: Risk,
    actor: str,
    cfg: MatrixConfig | None,
    before: dict[str, Any] | None,
) -> None:
    """Fire risk_escalated when a save moves the risk into escalation (or creates it there).

    A new owner on a risk that is still escalated is asked too, and links sent to
    the previous owner stop working.
    """
    now = risk_snapshot(risk)
    owner_changed = before is not None and before.get("owner", now["owner"]) != now["owner"]
    if owner_changed:
        await close_other_owners(db, tenant_id, 'risk', str(risk.id), now["owner"] or None, actor)
    thresholds = await _thresholds(db, tenant_id)
    if not is_escalated(now["level_index"], now["residual"], now["level"], now["category"], cfg, thresholds):
        return
    if before is not None and not owner_changed and is_escalated(
        before["level_index"], before["residual"], before["level"], before["category"], cfg, thresholds,
    ):
        return
    today = datetime.now(timezone.utc).date()
    await raise_request(
        db, tenant_id, record_type='risk', record_id=str(risk.id), trigger='risk_escalated',
        event_key=f"{today.isoformat()}|{now['owner']}" if owner_changed else today.isoformat(),
        owner=now["owner"],
        record_email=str(risk.owner_email) if risk.owner_email is not None else None,
        actor=actor, today=today, ignore_cooldown=owner_changed,
    )


LIVE_REQUEST_STATUSES = ('queued', 'open', 'awaiting')


async def close_other_owners(
    db: AsyncSession, tenant_id: UUID, record_type: str, record_id: str, owner: str | None, actor: str,
) -> int:
    """The record's owner changed: queued emails and open links for anyone else are cancelled."""
    rows = (await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.record_type == record_type)
        .where(OwnerRequest.record_id == record_id)
        .where(OwnerRequest.status.in_(LIVE_REQUEST_STATUSES))
        .with_for_update()
    )).scalars().all()
    closed = 0
    for r in rows:
        if str(r.owner_name or '') == (owner or ''):
            continue
        r.status = 'cancelled'  # type: ignore[assignment]
        db.add(AuditLog(
            tenant_id=tenant_id, user_email=actor[:200], action='OWNER_REQUEST',
            module='Risk' if record_type == 'risk' else 'Incident', record_id=record_id,
            summary=f'{TRIGGERS.get(str(r.trigger), ("", str(r.trigger)))[1]}: owner changed, request to {r.owner_name} closed'[:200],
        ))
        closed += 1
    if closed:
        await db.flush()
    return closed


ANSWERED_ELSEWHERE = 'Answered through another link'


async def close_answered_siblings(db: AsyncSession, req: OwnerRequest, actor: str) -> int:
    """The owner answered one request: their other live requests for the same record close,
    so no reminder or awaiting item asks again about a record they have answered."""
    rows = (await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == req.tenant_id)
        .where(OwnerRequest.record_type == req.record_type)
        .where(OwnerRequest.record_id == req.record_id)
        .where(OwnerRequest.owner_name == req.owner_name)
        .where(OwnerRequest.id != req.id)
        .where(OwnerRequest.status.in_(LIVE_REQUEST_STATUSES))
        .with_for_update()
    )).scalars().all()
    for r in rows:
        r.status = 'cancelled'  # type: ignore[assignment]
        r.review_note = ANSWERED_ELSEWHERE  # type: ignore[assignment]
        db.add(AuditLog(
            tenant_id=r.tenant_id, user_email=actor[:200], action='OWNER_REQUEST',
            module='Risk' if str(r.record_type) == 'risk' else 'Incident', record_id=str(r.record_id),
            summary=f'{TRIGGERS.get(str(r.trigger), ("", str(r.trigger)))[1]}: answered through another link, closed'[:200],
        ))
    return len(rows)


async def has_live_request(db: AsyncSession, tenant_id: UUID, record_type: str, record_id: str, owner: str) -> bool:
    found = (await db.execute(
        select(OwnerRequest.id)
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.record_type == record_type)
        .where(OwnerRequest.record_id == record_id)
        .where(OwnerRequest.owner_name == owner)
        .where(OwnerRequest.status.in_(LIVE_REQUEST_STATUSES))
        .limit(1)
    )).scalar_one_or_none()
    return found is not None


# ── Incident triggers ─────────────────────────────────────────────────────────

def incident_snapshot(inc: Incident) -> dict[str, Any]:
    return {
        "assigned_to": str(inc.assigned_to or '').strip(),
        "severity": str(inc.severity or ''),
        "status": normalise_status(str(inc.status or '')),
    }


async def on_incident_saved(
    db: AsyncSession,
    tenant_id: UUID,
    inc: Incident,
    actor: str,
    before: dict[str, Any] | None,
) -> None:
    """Fire assigned, high severity and closure incomplete on the save that causes them."""
    today = datetime.now(timezone.utc).date()
    now = incident_snapshot(inc)
    flags = await enabled_triggers(db, tenant_id)
    owner = now["assigned_to"] or None
    high = set(high_severity_labels(await get_severity_ranks(db, tenant_id)))
    common: dict[str, Any] = dict(
        record_type='incident', record_id=str(inc.id), owner=owner, record_email=None,
        actor=actor, today=today, enabled=flags, urgent=now["severity"] in high,
    )

    if before is not None and before["assigned_to"] != now["assigned_to"]:
        await close_other_owners(db, tenant_id, 'incident', str(inc.id), owner, actor)
    # One save, one email: a new high severity incident asks once (high severity), not
    # also as "assigned". Assigned still fires when high severity is off or not new.
    high_req = None
    if now["severity"] in high and (before is None or before["severity"] not in high):
        high_req = await raise_request(
            db, tenant_id, trigger='incident_high_severity', event_key=today.isoformat(), **common,
        )
    if owner and (before is None or before["assigned_to"] != owner) and high_req is None:
        await raise_request(db, tenant_id, trigger='incident_assigned', event_key=owner, **common)

    closed_now = now["status"] == 'Closed' and (before is None or before["status"] != 'Closed')
    if closed_now and (not str(inc.root_cause or '').strip() or inc.financial_impact is None):
        await raise_request(
            db, tenant_id, trigger='incident_closure_incomplete', event_key='', **common,
        )


# ── Daily scan: date triggers ─────────────────────────────────────────────────

async def scan_dates(db: AsyncSession, tenant_id: UUID, today: date) -> int:
    """Action due (7 days ahead, then overdue) on risks; resolution overdue on incidents."""
    flags = await enabled_triggers(db, tenant_id)
    raised = 0

    if flags.get('risk_action_due'):
        risks = (await db.execute(
            select(Risk)
            .where(Risk.tenant_id == tenant_id)
            .where(Risk.deleted_at.is_(None))
            .where(Risk.target_date.is_not(None))
            .where(Risk.target_date <= today + timedelta(days=DUE_SOON_DAYS))
        )).scalars().all()
        for r in risks:
            if str(r.mitigation_status or 'Open') not in OPEN_MITIGATION:
                continue
            target: date = r.target_date  # type: ignore[assignment]
            phase = 'overdue' if target < today else 'soon'
            req = await raise_request(
                db, tenant_id, record_type='risk', record_id=str(r.id), trigger='risk_action_due',
                event_key=f'{phase}:{target.isoformat()}', owner=str(r.owner or ''),
                record_email=str(r.owner_email) if r.owner_email is not None else None,
                actor=SYSTEM_ACTOR, today=today, enabled=flags,
            )
            raised += 1 if req is not None else 0

    if flags.get('incident_overdue'):
        sla = effective_sla(await get_sla_map(db, tenant_id))
        high = set(high_severity_labels(await get_severity_ranks(db, tenant_id)))
        incidents = (await db.execute(
            select(Incident)
            .where(Incident.tenant_id == tenant_id)
            .where(Incident.deleted_at.is_(None))
            .where(Incident.status.in_(list(OPEN_STATUSES)))
            .where(Incident.reported_at.is_not(None))
        )).scalars().all()
        for inc in incidents:
            reported: date = inc.reported_at  # type: ignore[assignment]
            due = resolve_by(reported, target_hours_for(str(inc.severity or ''), sla))
            if due >= today:
                continue
            req = await raise_request(
                db, tenant_id, record_type='incident', record_id=str(inc.id), trigger='incident_overdue',
                event_key='', owner=str(inc.assigned_to or ''), record_email=None,
                actor=SYSTEM_ACTOR, today=today, enabled=flags, urgent=str(inc.severity or '') in high,
            )
            raised += 1 if req is not None else 0

    return raised


# ── Send queue ────────────────────────────────────────────────────────────────

def respond_url(raw_token: str) -> str:
    from app.core.config import settings
    base = next((u.strip() for u in settings.FRONTEND_URL.split(",") if u.strip()), "")
    return f"{base.rstrip('/')}/respond/{raw_token}"


async def record_summary(db: AsyncSession, req: OwnerRequest, today: date) -> dict[str, str] | None:
    """Reference, title, rating and due date for the email. None when the record is gone."""
    rid = str(req.record_id)
    trig = str(req.trigger)
    reason_key = f"{trig}:{str(req.event_key).split(':', 1)[0]}" if trig == 'risk_action_due' else trig
    if str(req.record_type) == 'risk':
        r = (await db.execute(
            select(Risk).where(Risk.tenant_id == req.tenant_id).where(Risk.id == rid)
            .where(Risk.deleted_at.is_(None))
        )).scalar_one_or_none()
        if r is None:
            return None
        due: date | None = r.target_date  # type: ignore[assignment]
        return {
            "ref": rid,
            "title": display_title(
                str(r.title) if r.title is not None else None,
                str(r.description) if r.description is not None else None, rid,
            )[:120],
            "rating": str(r.level or ''),
            "due": f"{due.day} {due.strftime('%B %Y')}" if due is not None else 'Not set',
            "ask": 'Confirm the action and a target date, or tell the risk team it is not yours.',
            "reason": REASONS.get(reason_key, ''),
            "owner": str(r.owner or '').strip(),
            "owner_email": str(r.owner_email or '').strip(),
        }
    inc = (await db.execute(
        select(Incident).where(Incident.tenant_id == req.tenant_id).where(Incident.id == rid)
        .where(Incident.deleted_at.is_(None))
    )).scalar_one_or_none()
    if inc is None:
        return None
    sla = effective_sla(await get_sla_map(db, req.tenant_id))  # type: ignore[arg-type]
    reported: date | None = inc.reported_at  # type: ignore[assignment]
    due_i = resolve_by(reported, target_hours_for(str(inc.severity or ''), sla)) if reported is not None else None
    return {
        "ref": rid,
        "title": display_title(
            str(inc.title) if inc.title is not None else None,
            str(inc.description) if inc.description is not None else None, rid,
        )[:120],
        "rating": str(inc.severity or ''),
        "due": f"{due_i.day} {due_i.strftime('%B %Y')}" if due_i is not None else 'Not set',
        "ask": 'Acknowledge it with a target date, update progress, or tell the risk team it is not yours.',
        "reason": REASONS.get(reason_key, ''),
        "owner": str(inc.assigned_to or '').strip(),
        "owner_email": '',
    }


def _audit(req: OwnerRequest, action: str, summary: str) -> AuditLog:
    return AuditLog(
        tenant_id=req.tenant_id, user_email=SYSTEM_ACTOR, action=action,
        module='Risk' if str(req.record_type) == 'risk' else 'Incident', record_id=str(req.record_id),
        summary=f'{TRIGGERS.get(str(req.trigger), ("", str(req.trigger)))[1]}: {summary}'[:200],
    )


async def _prepare(db: AsyncSession, req: OwnerRequest, tenant: Tenant | None, today: date) -> dict[str, str] | None:
    """The email summary for a request, or None when it must not be emailed now.

    Plan ended: a queued request is closed as blocked_plan, an open one (a reminder) is
    left as it is until renewal. Record deleted or owner changed: cancelled. No working
    email (none on the list now, or it bounced): unreachable, for the risk team.
    Otherwise the request takes the owner's current email from the owner list."""
    if not can_email(tenant, today):
        if str(req.status) == 'queued':
            req.status = 'blocked_plan'  # type: ignore[assignment]
        return None
    ctx = await record_summary(db, req, today)
    if ctx is None:
        req.status = 'cancelled'  # type: ignore[assignment]
        return None
    current_owner = ctx.pop("owner")
    record_email = ctx.pop("owner_email") or None
    if current_owner != str(req.owner_name or ''):
        # Reassigned after this was raised: the new owner gets their own request.
        req.status = 'cancelled'  # type: ignore[assignment]
        db.add(_audit(req, 'OWNER_REQUEST', 'owner changed before sending, cancelled'))
        return None
    email = await owner_email_for(db, req.tenant_id, record_email, current_owner)  # type: ignore[arg-type]
    if email is None or await is_bounced(db, req.tenant_id, email):  # type: ignore[arg-type]
        req.status = 'unreachable'  # type: ignore[assignment]
        db.add(_audit(req, 'OWNER_REQUEST', f'{req.owner_name} has no working email, risk team to follow up'))
        return None
    if email != str(req.owner_email or ''):
        req.owner_email = email  # type: ignore[assignment]
    return ctx


def _count_failure(req: OwnerRequest) -> None:
    req.send_attempts = int(req.send_attempts or 0) + 1  # type: ignore[assignment]
    if int(req.send_attempts) >= MAX_SEND_ATTEMPTS:  # type: ignore[arg-type]
        req.status = 'unreachable'  # type: ignore[assignment]


def _mark_sent(req: OwnerRequest, raw: str, reminder: bool, now: datetime, email_id: str) -> None:
    if reminder:
        # The first link keeps working; either link works once (both live on this one row).
        req.prev_token_hash = req.token_hash  # type: ignore[assignment]
        req.reminded_at = now  # type: ignore[assignment]
    else:
        req.sent_at = now  # type: ignore[assignment]
        req.status = 'open'  # type: ignore[assignment]
    req.token_hash = hash_token(raw)  # type: ignore[assignment]
    req.expires_at = now + timedelta(days=LINK_DAYS)  # type: ignore[assignment]
    req.send_attempts = 0  # type: ignore[assignment]
    req.email_id = email_id or None  # type: ignore[assignment]


async def send_one(db: AsyncSession, req: OwnerRequest, today: date) -> str:
    """Send one urgent queued request at once. Returns the new status. The caller commits."""
    from app.services.email import send_owner_request_email
    tenant = await db.get(Tenant, req.tenant_id)
    ctx = await _prepare(db, req, tenant, today)
    if ctx is None:
        return str(req.status)
    raw = secrets.token_urlsafe(32)
    sent = await asyncio.to_thread(
        send_owner_request_email,
        to=str(req.owner_email or ''),
        workspace=str(tenant.name or '') if tenant is not None else '',
        record_type=str(req.record_type),
        url=respond_url(raw),
        days=LINK_DAYS,
        logo_url=str(tenant.logo_url) if tenant is not None and tenant.logo_url else None,
        **ctx,
    )
    if sent is None:
        _count_failure(req)
        return str(req.status)
    _mark_sent(req, raw, False, datetime.now(timezone.utc), sent)
    db.add(_audit(req, 'OWNER_EMAIL_SENT', f'email sent to {req.owner_name}'))
    return 'open'


async def record_send_error(db: AsyncSession, request_id: UUID) -> None:
    """Count a send that raised, so one bad row cannot sit at the head of the queue forever."""
    req = (await db.execute(
        select(OwnerRequest).where(OwnerRequest.id == request_id).with_for_update(skip_locked=True)
    )).scalar_one_or_none()
    if req is None or str(req.status) != 'queued':
        return
    _count_failure(req)


async def queued_ids(db: AsyncSession, limit: int = 50) -> list[UUID]:
    """Urgent queued requests, oldest first. The rest wait for the daily summary."""
    rows = (await db.execute(
        select(OwnerRequest.id)
        .where(OwnerRequest.status == 'queued')
        .where(OwnerRequest.urgent.is_(True))
        .order_by(OwnerRequest.created_at)
        .limit(limit)
    )).scalars().all()
    return [UUID(str(r)) for r in rows]


# ── Daily summary, reminders and the awaiting list ────────────────────────────

def summary_due(local: datetime) -> bool:
    """The summary goes in the 8 AM hour of a working day, workspace time."""
    return local.hour == SUMMARY_HOUR and is_working_day(local.date())


def _local_date(ts: object, zone: ZoneInfo) -> date | None:
    return ts.astimezone(zone).date() if isinstance(ts, datetime) else None


async def run_daily_summary(db: AsyncSession, tenant: Tenant, now: datetime) -> dict[str, int]:
    """For one workspace: move silent requests to 'awaiting', then send one email per owner
    holding their new non-urgent requests and their reminders. The caller commits.

    Safe to run twice in the same hour: sent rows are no longer queued, reminded rows
    carry reminded_at, and awaiting rows are no longer open.
    """
    from app.services.email import send_owner_summary_email

    zone = ZoneInfo(zone_name(tenant))
    today = now.astimezone(zone).date()
    tid: UUID = tenant.id  # type: ignore[assignment]
    counts = {"emails": 0, "new": 0, "reminders": 0, "awaiting": 0, "failed": 0}
    # Plan ended: no reminders and no moves to awaiting until renewal (decision 2026-12-01).
    # Queued rows still go through _prepare below, which closes them as blocked_plan.
    paused = not can_email(tenant, today)

    open_rows: list[OwnerRequest] = [] if paused else list((await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tid)
        .where(OwnerRequest.status == 'open')
        .order_by(OwnerRequest.sent_at)
        .with_for_update(skip_locked=True)
    )).scalars().all())
    reminders: list[OwnerRequest] = []
    for r in open_rows:
        clock = URGENT_REMINDER_DAYS if bool(r.urgent) else REMINDER_DAYS
        reminded = _local_date(r.reminded_at, zone)
        sent = _local_date(r.sent_at, zone)
        if reminded is not None:
            if working_days_between(reminded, today) >= clock:
                r.status = 'awaiting'  # type: ignore[assignment]
                r.awaiting_at = now  # type: ignore[assignment]
                db.add(_audit(r, 'OWNER_AWAITING', f'no answer from {r.owner_name} after the reminder, moved to Awaiting owner'))
                counts["awaiting"] += 1
        elif sent is not None and working_days_between(sent, today) >= clock:
            reminders.append(r)

    queued = (await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tid)
        .where(OwnerRequest.status == 'queued')
        .where(OwnerRequest.urgent.is_(False))
        .order_by(OwnerRequest.created_at)
        .with_for_update(skip_locked=True)
    )).scalars().all()

    groups: dict[str, list[tuple[OwnerRequest, dict[str, str], bool]]] = {}
    for req, is_reminder in [(q, False) for q in queued] + [(r, True) for r in reminders]:
        ctx = await _prepare(db, req, tenant, today)
        if ctx is None:
            continue
        groups.setdefault(str(req.owner_email or ''), []).append((req, ctx, is_reminder))

    workspace = str(tenant.name or '')
    logo_url = str(tenant.logo_url) if tenant.logo_url else None
    for to, items in groups.items():
        raws = [secrets.token_urlsafe(32) for _ in items]
        payload = [
            {**ctx, "record_type": str(req.record_type), "url": respond_url(raw), "reminder": rem}
            for (req, ctx, rem), raw in zip(items, raws)
        ]
        email_id = await asyncio.to_thread(send_owner_summary_email, to=to, workspace=workspace, items=payload,
                                           days=LINK_DAYS, logo_url=logo_url)
        for (req, _ctx, rem), raw in zip(items, raws):
            if email_id is None:
                _count_failure(req)
                counts["failed"] += 1
                continue
            _mark_sent(req, raw, rem, now, email_id)
            db.add(_audit(req, 'OWNER_REMINDER_SENT' if rem else 'OWNER_EMAIL_SENT',
                          f'{"reminder" if rem else "email"} sent to {req.owner_name} in the daily summary'))
            counts["reminders" if rem else "new"] += 1
        counts["emails"] += 0 if email_id is None else 1
    await db.flush()
    return counts


async def team_counts(db: AsyncSession, tenant_id: UUID) -> dict[str, int]:
    """Requests the risk team has to pick up, and owner answers waiting for review, by record type (Home)."""
    rows = (await db.execute(
        select(OwnerRequest.record_type, func.count(OwnerRequest.id))
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.status.in_(TEAM_STATUSES))
        .group_by(OwnerRequest.record_type)
    )).all()
    got = {str(t): int(n) for t, n in rows}
    review = {str(t): int(n) for t, n in (await db.execute(
        select(OwnerRequest.record_type, func.count(OwnerRequest.id))
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.review_status == 'pending')
        .group_by(OwnerRequest.record_type)
    )).all()}
    return {
        "risks": got.get('risk', 0), "incidents": got.get('incident', 0),
        "review_risks": review.get('risk', 0), "review_incidents": review.get('incident', 0),
    }
