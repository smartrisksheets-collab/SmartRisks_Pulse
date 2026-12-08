# app/services/owner_respond.py
"""Owner answers through the emailed link, and the risk team's review of them.

The link token is the only credential on the public page, so every read and
write starts from its SHA-256 hash and is bound to that one request, record and
workspace. A link works once. Answers that change the record directly go
through the same risk and incident services as the app (scores, audit and
triggers stay consistent); answers the risk team must check change nothing
until approved.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError, ValidationError
from app.models.audit_log import AuditLog
from app.models.incident import Incident
from app.models.notification_pref import NotificationPref
from app.models.owner_request import OwnerEmailBounce, OwnerRequest
from app.models.risk import Risk
from app.models.tenant import Tenant
from app.schemas.incident import IncidentUpdate
from app.schemas.owner_loop import (
    CloseRequest, OwnerAwaitingItem, OwnerBell, OwnerEmailFix, OwnerEmailFixResult, OwnerBellItem, OwnerPendingAnswer, OwnerResponseItem, RespondAnswer,
    RespondField, RespondResult, RespondSubmit, RespondView, ReviewDecision,
)
from app.schemas.risk import RiskUpdate, display_title
from app.services import incident as inc_svc
from app.services import risk as risk_svc
from app.services.clock import local_now
from app.schemas.lookup import LookupPatch
from app.services.lookup import clean_owner_email, get_lookups, patch_lookups
from app.services.owner_loop import (
    ANSWERED_ELSEWHERE, TEAM_STATUSES, TRIGGERS, can_email, close_answered_siblings, has_live_request,
    hash_token, raise_request, record_summary,
)
from app.services.incident_status import STAGES, normalise_status

LIVE_STATUSES = frozenset({'open', 'awaiting'})
MAX_TARGET_YEARS = 3
TEXT_MAX = 200
LONG_MAX = 2000
URL_MAX = 500
MONEY_MAX = Decimal('9999999999999')


class LinkUnavailable(Exception):
    """The link is unknown, used or expired. Carries no record data."""

    def __init__(self, state: str) -> None:
        super().__init__(state)
        self.state = state


LINK_MESSAGES: dict[str, str] = {
    'invalid': 'This link is not valid. Please ask the risk team for a new one.',
    'used': 'This link has already been used to respond. The risk team has your answer.',
    'expired': 'This link has expired. Please ask the risk team for a new one.',
    'paused': 'This workspace is not active at the moment. Your link will work again once it is renewed.',
}


def _f(key: str, label: str, type_: str, required: bool, options: list[str] | None = None,
       help_: str | None = None) -> RespondField:
    return RespondField(key=key, label=label, type=type_, required=required, options=options, help=help_)


# answer key: (label, help, fields, needs risk team review)
ANSWERS: dict[str, dict[str, tuple[str, str, list[RespondField], bool]]] = {
    'risk': {
        'accept_action': (
            'Accept the action', 'You will carry out the action by the date you give.',
            [_f('target_date', 'Target date', 'date', True)], False,
        ),
        'propose_action': (
            'Propose a different action', 'The risk team approves the alternative before it is recorded.',
            [_f('alternative', 'Your alternative action', 'textarea', True),
             _f('reason', 'Why', 'textarea', True),
             _f('target_date', 'Target date', 'date', False)], True,
        ),
        'already_done': (
            'Already done', 'The risk team checks it before the action is closed.',
            [_f('comment', 'What was done', 'textarea', True),
             _f('evidence_link', 'Link to evidence', 'url', False, help_='A link to a document or record, if you have one.')],
            True,
        ),
        'not_mine': (
            'Not my risk', 'The risk team reassigns it.',
            [_f('reason', 'Why it is not yours', 'textarea', True),
             _f('suggested_owner', 'Who should own it', 'text', False)], True,
        ),
    },
    'incident': {
        'acknowledge': (
            'Acknowledge', 'The incident moves to Investigating with your target date.',
            [_f('target_date', 'Target resolution date', 'date', True)], False,
        ),
        'update_progress': (
            'Update progress', 'Your update is saved and the incident stays open.',
            [_f('stage', 'Current stage', 'select', True, options=['Investigating', 'Remediating']),
             _f('root_cause', 'Root cause, if known', 'textarea', False),
             _f('cost', 'Estimated cost', 'money', False),
             _f('note', 'Progress note', 'textarea', False)], False,
        ),
        'resolved': (
            'Resolved', 'The risk team checks it before the incident is marked resolved.',
            [_f('note', 'How it was resolved', 'textarea', True),
             _f('evidence_link', 'Link to evidence', 'url', False)], True,
        ),
        'not_mine': (
            'Not mine', 'The risk team reassigns it.',
            [_f('reason', 'Why it is not yours', 'textarea', True),
             _f('suggested_owner', 'Who should own it', 'text', False)], True,
        ),
    },
}


# ── Field validation ──────────────────────────────────────────────────────────

def _clean_value(field: RespondField, raw: str, today: date) -> str:
    """Validated value as text. Raises ValidationError naming the field."""
    v = raw.strip()
    if field.type == 'date':
        try:
            d = date.fromisoformat(v)
        except ValueError as exc:
            raise ValidationError(f"{field.label}: enter a valid date.") from exc
        if d < today or d > today + timedelta(days=366 * MAX_TARGET_YEARS):
            raise ValidationError(f"{field.label}: choose a date from today up to {MAX_TARGET_YEARS} years ahead.")
        return d.isoformat()
    if field.type == 'url':
        p = urlparse(v)
        if len(v) > URL_MAX or p.scheme not in ('http', 'https') or not p.netloc or any(c.isspace() for c in v):
            raise ValidationError(f"{field.label}: enter a full web link starting with https://.")
        return v
    if field.type == 'select':
        if v not in (field.options or []):
            raise ValidationError(f"{field.label}: choose one of the options.")
        return v
    if field.type == 'money':
        try:
            m = Decimal(v.replace(',', ''))
        except InvalidOperation as exc:
            raise ValidationError(f"{field.label}: enter a number.") from exc
        if not m.is_finite() or m < 0 or m > MONEY_MAX or m.as_tuple().exponent < -2:  # type: ignore[operator]
            raise ValidationError(f"{field.label}: enter an amount of 0 or more, with at most 2 decimals.")
        return str(m)
    limit = TEXT_MAX if field.type == 'text' else LONG_MAX
    if len(v) > limit:
        raise ValidationError(f"{field.label}: keep it under {limit} characters.")
    return v


def clean_fields(record_type: str, answer: str, fields: dict[str, str], today: date) -> dict[str, str]:
    spec = ANSWERS.get(record_type, {}).get(answer)
    if spec is None:
        raise ValidationError("Choose one of the answers.")
    allowed = {f.key: f for f in spec[2]}
    unknown = sorted(k for k in fields if k not in allowed)
    if unknown:
        raise ValidationError("Unexpected fields: " + ", ".join(unknown) + ".")
    out: dict[str, str] = {}
    for key, field in allowed.items():
        raw = str(fields.get(key) or '')
        if not raw.strip():
            if field.required:
                raise ValidationError(f"{field.label} is required.")
            continue
        out[key] = _clean_value(field, raw, today)
    return out


# ── Link lookup ───────────────────────────────────────────────────────────────

async def _by_token(db: AsyncSession, raw: str, lock: bool = False) -> OwnerRequest:
    """The live request for a raw token, or LinkUnavailable. Never leaks which part failed beyond the state."""
    if not 20 <= len(raw) <= 100:
        raise LinkUnavailable('invalid')
    h = hash_token(raw)
    # The reminder's link, or the first email's link (still valid after a reminder).
    q = select(OwnerRequest).where(or_(OwnerRequest.token_hash == h, OwnerRequest.prev_token_hash == h))
    if lock:
        q = q.with_for_update()
    req = (await db.execute(q)).scalar_one_or_none()
    if req is None:
        raise LinkUnavailable('invalid')
    if str(req.status) == 'responded':
        raise LinkUnavailable('used')
    if str(req.status) == 'cancelled' and str(req.review_note or '') == ANSWERED_ELSEWHERE:
        raise LinkUnavailable('used')  # the owner answered this record through another link
    if str(req.status) not in LIVE_STATUSES:
        raise LinkUnavailable('invalid')
    expires: datetime | None = req.expires_at  # type: ignore[assignment]
    if expires is None or expires <= datetime.now(timezone.utc):
        raise LinkUnavailable('expired')
    tenant = await db.get(Tenant, req.tenant_id)
    if not can_email(tenant, datetime.now(timezone.utc).date()):
        # Plan ended: paused, not closed. The link works again after renewal (decision 2026-12-01).
        raise LinkUnavailable('paused')
    return req


async def get_view(db: AsyncSession, raw: str) -> RespondView:
    req = await _by_token(db, raw)
    today = datetime.now(timezone.utc).date()
    ctx = await record_summary(db, req, today)
    if ctx is None:
        raise LinkUnavailable('invalid')
    tenant = await db.get(Tenant, req.tenant_id)
    rtype = str(req.record_type)
    expires: datetime = req.expires_at  # type: ignore[assignment]
    return RespondView(
        workspace=str(tenant.name or '') if tenant is not None else '',
        logo_url=str(tenant.logo_url) if tenant is not None and tenant.logo_url else None,
        record_type=rtype,
        ref=ctx['ref'], title=ctx['title'], rating=ctx['rating'], due=ctx['due'], reason=ctx['reason'],
        owner_name=str(req.owner_name or ''),
        expires_at=f"{expires.day} {expires.strftime('%B %Y')}",
        today=local_now(tenant).date().isoformat(),
        answers=[
            RespondAnswer(key=k, label=s[0], help=s[1], fields=s[2])
            for k, s in ANSWERS[rtype].items()
        ],
    )


def _audit(req: OwnerRequest, actor: str, action: str, summary: str) -> AuditLog:
    return AuditLog(
        tenant_id=req.tenant_id, user_email=actor[:200], action=action,
        module='Risk' if str(req.record_type) == 'risk' else 'Incident',
        record_id=str(req.record_id), summary=summary[:200],
    )


async def _incident(db: AsyncSession, tenant_id: Any, incident_id: str) -> Incident:
    inc = (await db.execute(
        select(Incident).where(Incident.tenant_id == tenant_id).where(Incident.id == incident_id)
        .where(Incident.deleted_at.is_(None))
    )).scalar_one_or_none()
    if inc is None:
        raise LinkUnavailable('invalid')
    return inc


def _later_stage(current: str, wanted: str) -> bool:
    return STAGES.index(wanted) > STAGES.index(current) if current in STAGES else True


async def submit(db: AsyncSession, raw: str, body: RespondSubmit) -> RespondResult:
    req = await _by_token(db, raw, lock=True)
    rtype = str(req.record_type)
    # "Today" is the workspace's own date, the same one the page offers as the earliest choice.
    today = local_now(await db.get(Tenant, req.tenant_id)).date()
    values = clean_fields(rtype, body.answer, body.fields, today)
    try:
        responder_email = clean_owner_email(body.responder_email)
    except ValueError as exc:
        raise ValidationError("Your email: enter a valid email address, or leave it blank.") from exc
    name = body.responder_name.strip()
    if not name:
        raise ValidationError("Your name is required.")
    label, _help, _fields, needs_review = ANSWERS[rtype][body.answer]
    actor = f"{name} via owner link"
    tid: UUID = req.tenant_id  # type: ignore[assignment]
    rid = str(req.record_id)

    if not body.website:
        if rtype == 'risk' and body.answer == 'accept_action':
            await risk_svc.update_risk(db, tid, rid, RiskUpdate(  # type: ignore[call-arg]
                target_date=date.fromisoformat(values['target_date']), mitigation_status='In Progress',
            ), actor)
        elif rtype == 'incident' and body.answer == 'acknowledge':
            inc = await _incident(db, tid, rid)
            patch: dict[str, Any] = {'owner_target_date': date.fromisoformat(values['target_date'])}
            if _later_stage(normalise_status(str(inc.status or '')), 'Investigating'):
                patch['status'] = 'Investigating'
            await inc_svc.update_incident(db, tid, rid, IncidentUpdate(**patch), actor)
        elif rtype == 'incident' and body.answer == 'update_progress':
            inc = await _incident(db, tid, rid)
            upd: dict[str, Any] = {}
            if _later_stage(normalise_status(str(inc.status or '')), values['stage']):
                upd['status'] = values['stage']
            if 'root_cause' in values:
                upd['root_cause'] = values['root_cause']
            if 'cost' in values:
                upd['financial_impact'] = Decimal(values['cost'])
            if upd:
                await inc_svc.update_incident(db, tid, rid, IncidentUpdate(**upd), actor)

        req.status = 'responded'  # type: ignore[assignment]
        req.answer = body.answer  # type: ignore[assignment]
        req.response = values  # type: ignore[assignment]
        req.responder_name = name[:120]  # type: ignore[assignment]
        req.responder_email = responder_email  # type: ignore[assignment]
        req.responded_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        req.responded_by = actor  # type: ignore[assignment]
        req.review_status = 'pending' if needs_review else None  # type: ignore[assignment]
        await close_answered_siblings(db, req, actor)
        who = name if not responder_email else f"{name} ({responder_email})"
        db.add(_audit(req, actor, 'OWNER_RESPONSE',
                      f"{label}, answered by {who}" + (", awaiting risk team review" if needs_review else "")))
        await db.flush()

    message = (
        'Thank you. The risk team will check your answer.' if needs_review
        else 'Thank you. Your answer has been recorded.'
    )
    return RespondResult(message=message, needs_review=needs_review)


# ── Risk team review ──────────────────────────────────────────────────────────

def _can_review(record_type: str, permissions: dict[str, Any]) -> bool:
    key = 'manage_risks' if record_type == 'risk' else 'manage_incidents'
    return bool(permissions.get(key))


def _iso(v: object) -> str | None:
    return v.isoformat() if isinstance(v, datetime) else None


async def _titles(db: AsyncSession, tenant_id: UUID, rows: list[OwnerRequest]) -> dict[tuple[str, str], str]:
    titles: dict[tuple[str, str], str] = {}
    risk_ids = [str(r.record_id) for r in rows if str(r.record_type) == 'risk']
    inc_ids = [str(r.record_id) for r in rows if str(r.record_type) == 'incident']
    if risk_ids:
        for rk in (await db.execute(
            select(Risk.id, Risk.title, Risk.description).where(Risk.tenant_id == tenant_id).where(Risk.id.in_(risk_ids))
        )).all():
            titles[('risk', str(rk.id))] = display_title(rk.title, rk.description, str(rk.id))
    if inc_ids:
        for ik in (await db.execute(
            select(Incident.id, Incident.title, Incident.description)
            .where(Incident.tenant_id == tenant_id).where(Incident.id.in_(inc_ids))
        )).all():
            titles[('incident', str(ik.id))] = display_title(ik.title, ik.description, str(ik.id))
    return titles


async def list_responses(
    db: AsyncSession, tenant_id: UUID, permissions: dict[str, Any], pending_only: bool,
) -> list[OwnerResponseItem]:
    types = [t for t in ('risk', 'incident') if _can_review(t, permissions)]
    if not types:
        raise PermissionDeniedError("Permission denied: manage_risks or manage_incidents required")
    q = (
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.record_type.in_(types))
        .where(OwnerRequest.answer.is_not(None))
        .order_by(OwnerRequest.responded_at.desc())
        .limit(500)
    )
    if pending_only:
        q = q.where(OwnerRequest.review_status == 'pending')
    rows = list((await db.execute(q)).scalars().all())
    titles = await _titles(db, tenant_id, rows)

    out: list[OwnerResponseItem] = []
    for r in rows:
        rtype, rid, ans = str(r.record_type), str(r.record_id), str(r.answer)
        spec = ANSWERS.get(rtype, {}).get(ans)
        values = _values(r)
        out.append(OwnerResponseItem(
            id=str(r.id), record_type=rtype, record_id=rid,
            title=titles.get((rtype, rid), rid),
            trigger_label=TRIGGERS.get(str(r.trigger), ('', str(r.trigger)))[1],
            owner_name=str(r.owner_name or ''),
            answer=ans, answer_label=spec[0] if spec else ans,
            details=_details(rtype, ans, values),
            responder_name=str(r.responder_name or ''),
            responder_email=str(r.responder_email) if r.responder_email is not None else None,
            responded_at=_iso(r.responded_at),
            review_status=str(r.review_status) if r.review_status is not None else None,
            reviewed_by=str(r.reviewed_by) if r.reviewed_by is not None else None,
            reviewed_at=_iso(r.reviewed_at),
            review_note=str(r.review_note) if r.review_note is not None else None,
            suggested_owner=(values.get('suggested_owner') or '').strip() or None if ans == 'not_mine' else None,
        ))
    return out


def _values(r: OwnerRequest) -> dict[str, str]:
    raw = dict(r.response) if isinstance(r.response, dict) else {}  # type: ignore[arg-type]
    return {str(k): str(v) for k, v in raw.items()}


def _details(rtype: str, ans: str, values: dict[str, str]) -> dict[str, str]:
    """Answer fields by their form label, in the form's order (JSONB sorts keys by length)."""
    spec = ANSWERS.get(rtype, {}).get(ans)
    labels = {f.key: f.label for f in spec[2]} if spec else {}
    return {
        **{labels[k]: values[k] for k in labels if k in values},
        **{k: v for k, v in values.items() if k not in labels},
    }


async def pending_answers(db: AsyncSession, tenant_id: UUID, rtype: str, record_id: str) -> list[OwnerPendingAnswer]:
    """Owner answers on one record that wait for the risk team, newest first (record side panels)."""
    rows = (await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.record_type == rtype)
        .where(OwnerRequest.record_id == record_id)
        .where(OwnerRequest.review_status == 'pending')
        .order_by(OwnerRequest.responded_at.desc())
        .limit(10)
    )).scalars().all()
    out: list[OwnerPendingAnswer] = []
    for r in rows:
        ans = str(r.answer)
        spec = ANSWERS.get(rtype, {}).get(ans)
        out.append(OwnerPendingAnswer(
            id=str(r.id), answer=ans, answer_label=spec[0] if spec else ans,
            owner_name=str(r.owner_name or ''), responder_name=str(r.responder_name or ''),
            responded_at=_iso(r.responded_at), details=_details(rtype, ans, _values(r)),
        ))
    return out


async def _pending(db: AsyncSession, tenant_id: UUID, request_id: UUID, permissions: dict[str, Any]) -> OwnerRequest:
    req = (await db.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tenant_id).where(OwnerRequest.id == request_id)
        .with_for_update()
    )).scalar_one_or_none()
    if req is None or req.answer is None:
        raise ResourceNotFoundError("Owner response not found.")
    if not _can_review(str(req.record_type), permissions):
        raise PermissionDeniedError("You cannot review responses for this record type.")
    if str(req.review_status or '') != 'pending':
        raise ValidationError("This response has already been reviewed.")
    return req


async def approve(
    db: AsyncSession, tenant_id: UUID, request_id: UUID, decision: ReviewDecision,
    permissions: dict[str, Any], user_email: str,
) -> None:
    req = await _pending(db, tenant_id, request_id, permissions)
    rtype, rid, ans = str(req.record_type), str(req.record_id), str(req.answer)
    values: dict[str, str] = dict(req.response) if isinstance(req.response, dict) else {}  # type: ignore[arg-type]
    new_owner = (decision.new_owner or '').strip() or None

    if ans == 'not_mine':
        if new_owner is None:
            raise ValidationError("Choose the new owner before approving.")
        if new_owner not in (await get_lookups(db, tenant_id)).risk_owner:
            raise ValidationError("The new owner must be on the Dept/Risk Owner list.")
        if new_owner == str(req.owner_name or ''):
            raise ValidationError("Choose a different owner.")

    if rtype == 'risk':
        if ans == 'propose_action':
            upd: dict[str, Any] = {'mitigation_plan': values.get('alternative', '')}
            if values.get('target_date'):
                upd['target_date'] = date.fromisoformat(values['target_date'])
            await risk_svc.update_risk(db, tenant_id, rid, RiskUpdate(**upd), user_email)
        elif ans == 'already_done':
            await risk_svc.update_risk(db, tenant_id, rid, RiskUpdate(mitigation_status='Closed'), user_email)  # type: ignore[call-arg]
        elif ans == 'not_mine' and new_owner is not None:
            # The old owner's typed email must not follow the risk to the new owner.
            await risk_svc.update_risk(db, tenant_id, rid, RiskUpdate(owner=new_owner, owner_email=None), user_email)  # type: ignore[call-arg]
            # Saving the owner already asks them when the risk is still escalated. Ask once, not twice.
            if not await has_live_request(db, tenant_id, 'risk', rid, new_owner):
                await raise_request(
                    db, tenant_id, record_type='risk', record_id=rid, trigger=str(req.trigger),
                    event_key=f"{req.event_key}|{new_owner}", owner=new_owner, record_email=None,
                    actor=user_email, today=datetime.now(timezone.utc).date(), ignore_cooldown=True,
                )
    else:
        if ans == 'resolved':
            patch: dict[str, Any] = {'status': 'Resolved', 'resolution_summary': values.get('note', '')}
            if values.get('evidence_link'):
                patch['evidence_link'] = values['evidence_link']
            await inc_svc.update_incident(db, tenant_id, rid, IncidentUpdate(**patch), user_email)
        elif ans == 'not_mine' and new_owner is not None:
            # Saving a new owner raises "incident assigned" for them through the normal trigger.
            await inc_svc.update_incident(db, tenant_id, rid, IncidentUpdate(assigned_to=new_owner), user_email)  # type: ignore[call-arg]

    req.review_status = 'approved'  # type: ignore[assignment]
    req.reviewed_by = user_email  # type: ignore[assignment]
    req.reviewed_at = datetime.now(timezone.utc)  # type: ignore[assignment]
    req.review_note = decision.note  # type: ignore[assignment]
    label = ANSWERS[rtype][ans][0]
    extra = f", reassigned to {new_owner}" if new_owner and ans == 'not_mine' else ''
    db.add(_audit(req, user_email, 'OWNER_RESPONSE_APPROVED', f"{label} approved{extra}"))
    await db.flush()


async def reject(
    db: AsyncSession, tenant_id: UUID, request_id: UUID, decision: ReviewDecision,
    permissions: dict[str, Any], user_email: str,
) -> None:
    req = await _pending(db, tenant_id, request_id, permissions)
    req.review_status = 'rejected'  # type: ignore[assignment]
    req.reviewed_by = user_email  # type: ignore[assignment]
    req.reviewed_at = datetime.now(timezone.utc)  # type: ignore[assignment]
    req.review_note = decision.note  # type: ignore[assignment]
    label = ANSWERS[str(req.record_type)][str(req.answer)][0]
    db.add(_audit(req, user_email, 'OWNER_RESPONSE_REJECTED', f"{label} rejected, record unchanged"))
    await db.flush()


# ── Awaiting owner (risk team list) ───────────────────────────────────────────

TEAM_STATUS_LABELS: dict[str, str] = {
    'awaiting': 'No answer after reminder',
    'unreachable': 'Owner has no working email',
    'no_owner': 'No owner set',
}


async def list_awaiting(db: AsyncSession, tenant_id: UUID, permissions: dict[str, Any]) -> list[OwnerAwaitingItem]:
    types = [t for t in ('risk', 'incident') if _can_review(t, permissions)]
    if not types:
        raise PermissionDeniedError("Permission denied: manage_risks or manage_incidents required")
    rows = list((await db.execute(
        select(OwnerRequest)
        .where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.record_type.in_(types))
        .where(OwnerRequest.status.in_(TEAM_STATUSES))
        .order_by(OwnerRequest.created_at.desc())
        .limit(500)
    )).scalars().all())
    titles = await _titles(db, tenant_id, rows)
    out: list[OwnerAwaitingItem] = []
    for r in rows:
        rtype, rid, status = str(r.record_type), str(r.record_id), str(r.status)
        out.append(OwnerAwaitingItem(
            id=str(r.id), record_type=rtype, record_id=rid,
            title=titles.get((rtype, rid), rid),
            trigger_label=TRIGGERS.get(str(r.trigger), ('', str(r.trigger)))[1],
            owner_name=str(r.owner_name or ''),
            status=status, status_label=TEAM_STATUS_LABELS.get(status, status),
            raised_at=_iso(r.created_at), sent_at=_iso(r.sent_at),
            reminded_at=_iso(r.reminded_at), awaiting_at=_iso(r.awaiting_at),
        ))
    return out


async def close_request(
    db: AsyncSession, tenant_id: UUID, request_id: UUID, body: CloseRequest,
    permissions: dict[str, Any], user_email: str,
) -> None:
    """The risk team followed it up another way. Any link for it stops working."""
    req = (await db.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tenant_id).where(OwnerRequest.id == request_id)
        .with_for_update()
    )).scalar_one_or_none()
    if req is None or str(req.status) not in TEAM_STATUSES:
        raise ResourceNotFoundError("Item not found on the Awaiting owner list.")
    if not _can_review(str(req.record_type), permissions):
        raise PermissionDeniedError("Permission denied")
    req.status = 'cancelled'  # type: ignore[assignment]
    req.reviewed_by = user_email  # type: ignore[assignment]
    req.reviewed_at = datetime.now(timezone.utc)  # type: ignore[assignment]
    req.review_note = body.note  # type: ignore[assignment]
    db.add(_audit(req, user_email, 'OWNER_FOLLOWUP_CLOSED', f"Closed by the risk team: {body.note}"))
    await db.flush()


async def set_owner_email(
    db: AsyncSession, tenant_id: UUID, request_id: UUID, body: OwnerEmailFix,
    permissions: dict[str, Any], user_email: str,
) -> OwnerEmailFixResult:
    """Awaiting owner, "no working email": save the owner's email on the owner list, give the
    address another chance after a bounce, and queue that owner's unreachable items again.
    Urgent items go within minutes, the rest in the next 8 AM summary. The route requires
    manage_settings (the owner list is workspace configuration)."""
    req = (await db.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tenant_id).where(OwnerRequest.id == request_id)
        .with_for_update()
    )).scalar_one_or_none()
    if req is None or str(req.status) != 'unreachable':
        raise ResourceNotFoundError("This item no longer needs an owner email. Reload the list.")
    if not _can_review(str(req.record_type), permissions):
        raise PermissionDeniedError("Permission denied")
    owner = str(req.owner_name or '')
    try:
        email = clean_owner_email(body.email)
    except ValueError:
        email = None
    if not email:
        raise ValidationError("Enter a valid email, for example name@company.com.")
    lookups = await get_lookups(db, tenant_id)
    if not owner or owner not in lookups.risk_owner:
        raise ValidationError(f"{owner or 'This owner'} is no longer on the Dept/Risk Owner list. Close this item instead.")

    await patch_lookups(db, tenant_id, LookupPatch(risk_owner_emails={**lookups.risk_owner_emails, owner: email}))
    # Entering it here is a deliberate retry, even when it is the address that bounced.
    await db.execute(delete(OwnerEmailBounce).where(OwnerEmailBounce.tenant_id == tenant_id)
                     .where(OwnerEmailBounce.email == email))

    tenant = await db.get(Tenant, tenant_id)
    paused = not can_email(tenant, local_now(tenant).date())
    rows = [] if paused else list((await db.execute(
        select(OwnerRequest).where(OwnerRequest.tenant_id == tenant_id)
        .where(OwnerRequest.owner_name == owner).where(OwnerRequest.status == 'unreachable')
        .with_for_update()
    )).scalars().all())
    for r in rows:
        if str(r.record_type) == 'risk':
            # A bad email typed on the risk itself would win over the owner list. Drop it.
            risk = (await db.execute(
                select(Risk).where(Risk.tenant_id == tenant_id).where(Risk.id == str(r.record_id))
            )).scalar_one_or_none()
            if risk is not None and str(risk.owner or '') == owner and risk.owner_email is not None \
                    and str(risk.owner_email).strip().lower() != email:
                risk.owner_email = None  # type: ignore[assignment]
        r.status = 'queued'  # type: ignore[assignment]
        r.send_attempts = 0  # type: ignore[assignment]
        r.owner_email = email  # type: ignore[assignment]
    db.add(_audit(req, user_email, 'OWNER_EMAIL_ADDED',
                  f"Email added for {owner} from Awaiting owner"
                  + (", sending paused until the plan is renewed" if paused else f", {len(rows)} item(s) queued again")))
    await db.flush()
    return OwnerEmailFixResult(owner=owner, email=email, resent=len(rows), paused=paused)


# ── Bell: new owner answers for the risk team ─────────────────────────────────

BELL_ITEMS = 20
BELL_FIRST_DAYS = 14  # a user who never opened the bell sees the last 14 days as unread


async def _seen_at(db: AsyncSession, tenant_id: UUID, user_email: str) -> datetime | None:
    got = (await db.execute(
        select(NotificationPref.owner_answers_seen_at)
        .where(NotificationPref.tenant_id == tenant_id)
        .where(NotificationPref.user_email == user_email.strip().lower())
    )).scalar_one_or_none()
    return got if isinstance(got, datetime) else None


async def bell_feed(
    db: AsyncSession, tenant_id: UUID, user_email: str, permissions: dict[str, Any], now: datetime,
) -> OwnerBell:
    """Owner answers this user may review: unread count, waiting-for-review count, newest 20.
    Risk answers need manage_risks, incident answers manage_incidents. Others get an empty bell."""
    types = [t for t in ('risk', 'incident') if _can_review(t, permissions)]
    if not types:
        return OwnerBell(unread=0, needs_review=0, items=[])
    seen = await _seen_at(db, tenant_id, user_email) or now - timedelta(days=BELL_FIRST_DAYS)

    def base() -> Any:
        return (select(OwnerRequest)
                .where(OwnerRequest.tenant_id == tenant_id)
                .where(OwnerRequest.record_type.in_(types))
                .where(OwnerRequest.answer.is_not(None)))

    unread = int((await db.execute(
        select(func.count()).select_from(base().where(OwnerRequest.responded_at > seen).subquery())
    )).scalar_one())
    needs_review = int((await db.execute(
        select(func.count()).select_from(base().where(OwnerRequest.review_status == 'pending').subquery())
    )).scalar_one())
    rows = list((await db.execute(
        base().order_by(OwnerRequest.responded_at.desc()).limit(BELL_ITEMS)
    )).scalars().all())
    titles = await _titles(db, tenant_id, rows)
    items: list[OwnerBellItem] = []
    for r in rows:
        rtype, rid = str(r.record_type), str(r.record_id)
        spec = ANSWERS.get(rtype, {}).get(str(r.answer))
        answered: datetime | None = r.responded_at  # type: ignore[assignment]
        items.append(OwnerBellItem(
            id=str(r.id), record_type=rtype, record_id=rid, title=titles.get((rtype, rid), rid),
            owner_name=str(r.owner_name or ''), answer_label=spec[0] if spec else str(r.answer),
            responded_at=_iso(answered), needs_review=str(r.review_status or '') == 'pending',
            unread=answered is not None and answered > seen,
        ))
    return OwnerBell(unread=unread, needs_review=needs_review, items=items)


async def mark_bell_seen(db: AsyncSession, tenant_id: UUID, user_email: str, now: datetime) -> None:
    """Everything answered up to now counts as read for this user."""
    email = user_email.strip().lower()
    if not email:
        return
    await db.execute(
        pg_insert(NotificationPref)
        .values(tenant_id=tenant_id, user_email=email, owner_answers_seen_at=now)
        .on_conflict_do_update(
            index_elements=[NotificationPref.tenant_id, NotificationPref.user_email],
            set_={"owner_answers_seen_at": now},
        )
    )
    await db.flush()
