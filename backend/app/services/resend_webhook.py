# app/services/resend_webhook.py
"""Resend webhook: check the signature, then act on bounce reports for owner emails.

Signature (Svix, used by Resend; docs.svix.com/receiving/verifying-payloads/how-manual,
read 2026-12-01): HMAC-SHA256 over "{svix-id}.{svix-timestamp}.{raw body}", keyed with
the base64 part of the secret after "whsec_", base64 encoded, and compared in constant
time with each "v1,<signature>" entry of the space-separated svix-signature header.
The timestamp must be within TOLERANCE_SECONDS of now, so an old request cannot be replayed.

Events (resend.com/docs/webhooks/event-types): email.bounced (permanent bounces only),
email.complained and email.suppressed mark the address as not working for owner emails.
Every other event, and any email that did not carry an owner request, is ignored.
Handling is idempotent: the same report twice changes nothing the second time.
"""

import base64
import binascii
import hashlib
import hmac
import logging
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.owner_request import OwnerEmailBounce, OwnerRequest

logger = logging.getLogger(__name__)

TOLERANCE_SECONDS = 300
SECRET_PREFIX = 'whsec_'
REASONS: dict[str, str] = {
    'email.bounced': 'bounced',
    'email.complained': 'complained',
    'email.suppressed': 'suppressed',
}
REASON_TEXT: dict[str, str] = {
    'bounced': 'bounced',
    'complained': 'was marked as spam',
    'suppressed': 'is on the do-not-send list',
}
# Statuses that may still send or accept an email. They move to the risk team.
ACTIVE_STATUSES = ('queued', 'open', 'awaiting')
# email.bounced bounce.type values that are not permanent: ignored, Resend retries those.
TEMPORARY_BOUNCES = frozenset({'temporary', 'transient', 'undetermined'})


class BadSignature(Exception):
    """The request is not a genuine, fresh Resend webhook call."""


def _key(secret: str) -> bytes:
    raw = secret.strip()
    if raw.startswith(SECRET_PREFIX):
        raw = raw[len(SECRET_PREFIX):]
    try:
        return base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise BadSignature('secret is not valid base64') from exc


def sign(secret: str, msg_id: str, timestamp: str, body: bytes) -> str:
    """The v1 signature Resend sends for this message. Used to check calls and in tests."""
    signed = f'{msg_id}.{timestamp}.'.encode() + body
    return base64.b64encode(hmac.new(_key(secret), signed, hashlib.sha256).digest()).decode()


def verify(secret: str, msg_id: str, timestamp: str, signatures: str, body: bytes, now: datetime) -> None:
    """Raises BadSignature unless one v1 signature matches and the timestamp is fresh."""
    if not secret.strip():
        raise BadSignature('webhook secret not set')
    if not msg_id or not timestamp or not signatures:
        raise BadSignature('missing signature headers')
    try:
        sent_at = int(timestamp)
    except ValueError as exc:
        raise BadSignature('bad timestamp') from exc
    if abs(now.timestamp() - sent_at) > TOLERANCE_SECONDS:
        raise BadSignature('timestamp outside tolerance')
    expected = sign(secret, msg_id, timestamp, body)
    for entry in signatures.split(' '):
        version, _, value = entry.partition(',')
        if version == 'v1' and hmac.compare_digest(value.encode(), expected.encode()):
            return
    raise BadSignature('no matching signature')


def _reason(payload: dict[str, Any]) -> tuple[str, str] | None:
    """(reason, detail) when the event marks an address as not working, else None."""
    reason = REASONS.get(str(payload.get('type') or ''))
    if reason is None:
        return None
    data = payload.get('data')
    bounce = data.get('bounce') if isinstance(data, dict) else None
    if reason != 'bounced' or not isinstance(bounce, dict):
        return reason, ''
    if str(bounce.get('type') or '').strip().lower() in TEMPORARY_BOUNCES:
        return None
    detail = ' '.join(str(bounce.get(k) or '') for k in ('type', 'subType')).strip()
    return reason, detail[:200]


async def handle_event(db: AsyncSession, payload: dict[str, Any]) -> dict[str, int]:
    """Apply one webhook event. Returns how many addresses and requests changed. The caller commits."""
    result = {'addresses': 0, 'requests': 0}
    got = _reason(payload)
    data = payload.get('data')
    if got is None or not isinstance(data, dict):
        return result
    reason, detail = got
    email_id = str(data.get('email_id') or '').strip()
    if not email_id:
        return result

    carried = (await db.execute(
        select(OwnerRequest.tenant_id, OwnerRequest.owner_email)
        .where(OwnerRequest.email_id == email_id)
    )).all()
    if not carried:
        return result  # not an owner email (invites, reports and so on)

    to_raw = data.get('to')
    reported = {str(a).strip().lower() for a in to_raw} if isinstance(to_raw, list) else set()
    pairs = {
        (t, str(e).strip().lower()) for t, e in carried
        if e is not None and (not reported or str(e).strip().lower() in reported)
    }

    for tenant_id, address in sorted(pairs, key=lambda p: (str(p[0]), p[1])):
        added = (await db.execute(
            pg_insert(OwnerEmailBounce)
            .values(tenant_id=tenant_id, email=address, reason=reason, detail=detail or None, email_id=email_id)
            .on_conflict_do_nothing(constraint='uq_owner_email_bounces')
            .returning(OwnerEmailBounce.id)
        )).scalar_one_or_none()
        result['addresses'] += 0 if added is None else 1

        rows = (await db.execute(
            select(OwnerRequest)
            .where(OwnerRequest.tenant_id == tenant_id)
            .where(func.lower(OwnerRequest.owner_email) == address)
            .where(OwnerRequest.status.in_(ACTIVE_STATUSES))
            .with_for_update()
        )).scalars().all()
        for req in rows:
            req.status = 'unreachable'  # type: ignore[assignment]
            db.add(AuditLog(
                tenant_id=req.tenant_id, user_email='system', action='OWNER_EMAIL_BOUNCED',
                module='Risk' if str(req.record_type) == 'risk' else 'Incident', record_id=str(req.record_id),
                summary=f'Email to {req.owner_name} {REASON_TEXT[reason]}, moved to Awaiting owner'[:200],
            ))
            result['requests'] += 1

    await db.flush()
    logger.info("resend webhook | type=%s addresses=%d requests=%d",
                payload.get('type'), result['addresses'], result['requests'])
    return result
