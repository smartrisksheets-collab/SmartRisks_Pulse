# app/scheduler/jobs.py
# APScheduler job definitions.
# All jobs create their own DB sessions via AsyncSessionLocal (no request context).
# Source schedule mappings from SMARTRISK_V2_SETUP.md job table.

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone, date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from sqlalchemy import select, text

from app.db.session import AsyncSessionLocal
from app.models.tenant import Tenant

logger = logging.getLogger(__name__)


# ── helpers ────────────────────────────────────────────────────────────────

async def _get_all_tenant_ids() -> list:
    """Fetch all tenant UUIDs in a short-lived session."""
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Tenant.id))).scalars().all()
    return list(rows)


# ── jobs: owner response loop ─────────────────────────────────────────────

async def job_owner_loop_scan() -> None:
    """Daily: action due (7 days ahead, then overdue) and incident resolution overdue.
    Each workspace is scanned on its own local date."""
    from app.services import owner_loop
    from app.services.clock import local_now

    for tid in await _get_all_tenant_ids():
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    tenant = await db.get(Tenant, tid)
                    today = local_now(tenant).date()
                    raised = await owner_loop.scan_dates(db, tid, today)
                    if raised:
                        logger.info("owner_loop_scan | tenant=%s | raised=%d", tid, raised)
        except Exception:
            logger.exception("job_owner_loop_scan failed for tenant=%s", tid)


async def job_owner_loop_summary() -> None:
    """Hourly: for each workspace where it is now the 8 AM hour of a working day,
    move silent requests to the Awaiting owner list and send each owner one summary
    email (new non-urgent requests and reminders). One transaction per workspace."""
    from app.services import owner_loop
    from app.services.clock import local_now

    now = datetime.now(timezone.utc)
    for tid in await _get_all_tenant_ids():
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    tenant = await db.get(Tenant, tid)
                    if tenant is None or not owner_loop.summary_due(local_now(tenant, now)):
                        continue
                    counts = await owner_loop.run_daily_summary(db, tenant, now)
                    if any(counts.values()):
                        logger.info("owner_loop_summary | tenant=%s | %s", tid, counts)
        except Exception:
            logger.exception("job_owner_loop_summary failed for tenant=%s", tid)


async def job_owner_loop_send() -> None:
    """Every 2 minutes: email urgent queued owner requests (High and Critical incidents),
    one transaction per request, so one failure never holds back the rest."""
    from app.models.owner_request import OwnerRequest
    from app.services import owner_loop

    async with AsyncSessionLocal() as db:
        ids = await owner_loop.queued_ids(db)
    for rid in ids:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    req = (await db.execute(
                        select(OwnerRequest)
                        .where(OwnerRequest.id == rid)
                        .where(OwnerRequest.status == 'queued')
                        .with_for_update(skip_locked=True)
                    )).scalar_one_or_none()
                    if req is None:
                        continue
                    await owner_loop.send_one(db, req, datetime.now(timezone.utc).date())
        except Exception:
            logger.exception("job_owner_loop_send failed for request=%s", rid)
            try:
                async with AsyncSessionLocal() as db:
                    async with db.begin():
                        await owner_loop.record_send_error(db, rid)
            except Exception:
                logger.exception("job_owner_loop_send could not record the failure for request=%s", rid)


# ── job: daily per-risk snapshot ───────────────────────────────────────────

async def job_daily_snapshot() -> None:
    """
    Capture per-risk state for all tenants into snapshots_daily.
    Runs at 00:00 UTC daily.
    Source: SnapshotService.gs runDailySnapshot trigger chain.
    """
    from app.services.snapshot import write_daily_snapshot

    tenant_ids = await _get_all_tenant_ids()
    for tid in tenant_ids:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    await write_daily_snapshot(db, tid)
        except Exception:
            logger.exception("job_daily_snapshot failed for tenant=%s", tid)


# ── job: monthly aggregate snapshot ───────────────────────────────────────

async def job_monthly_snapshot() -> None:
    """
    Write monthly aggregate snapshot for all tenants.
    Runs at 00:05 UTC on the 1st of each month.
    Source: SnapshotService.gs runMonthlySnapshot.
    """
    from app.services.snapshot import write_monthly_snapshot

    tenant_ids = await _get_all_tenant_ids()
    for tid in tenant_ids:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    await write_monthly_snapshot(db, tid)
        except Exception:
            logger.exception("job_monthly_snapshot failed for tenant=%s", tid)


# ── job: recycle bin purge ────────────────────────────────────────────────

async def job_recycle_purge() -> None:
    """
    Permanently delete recycle bin entries past their purge_at date.
    Runs at 02:00 UTC daily.
    purge_expired operates across all tenants in one pass.
    Source: SMARTRISK_V2_SETUP.md daily purge job.
    """
    from app.services.recycle import purge_expired

    try:
        async with AsyncSessionLocal() as db:
            async with db.begin():
                await purge_expired(db)
    except Exception:
        logger.exception("job_recycle_purge failed")

    from app.services.ask_pulse import HELP_EVENT_RETENTION_DAYS
    try:
        async with AsyncSessionLocal() as db:
            async with db.begin():
                await db.execute(
                    text("DELETE FROM help_events WHERE created_at < now() - make_interval(days => :d)"),
                    {"d": HELP_EVENT_RETENTION_DAYS},
                )
    except Exception:
        logger.exception("job_recycle_purge: help events purge failed")

    await purge_housekeeping_tables()


# Tables that only hold short-lived records. Each delete runs on its own, and a
# table that is not created yet (SQL not run on this database) is skipped.
_HOUSEKEEPING_PURGES: list[tuple[str, str]] = [
    ("api_error_log",          "created_at < now() - interval '30 days'"),
    ("rate_limit_counters",    "window_start < now() - interval '2 days'"),   # longest window is 1 day
    ("revoked_refresh_tokens", "expires_at < now()"),                         # an expired token is refused anyway
    ("scheduler_runs",         "claimed_at < now() - interval '7 days'"),
    ("onboarding_drafts",      "updated_at < now() - interval '30 days'"),  # setup never finished
]


async def purge_housekeeping_tables() -> dict[str, int]:
    removed: dict[str, int] = {}
    for table, condition in _HOUSEKEEPING_PURGES:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    if await db.scalar(text("SELECT to_regclass(:t)"), {"t": table}) is None:
                        continue
                    result = await db.execute(text(f"DELETE FROM {table} WHERE {condition}"))
                    removed[table] = result.rowcount or 0
        except Exception:
            logger.exception("job_recycle_purge: %s purge failed", table)
    if any(removed.values()):
        logger.info("job_recycle_purge: housekeeping removed %s", removed)
    return removed


# ── job: Ask Pulse unanswered questions report ──────────────────────────────

async def job_help_gaps_report() -> None:
    """
    Email the questions Ask Pulse could not answer in the last week.
    Runs Mondays at 07:30 UTC. Skipped when no recipient is set or nothing went unanswered.
    """
    from app.core.config import settings
    from app.services.ask_pulse import unanswered_questions
    from app.services.email import send_help_gaps_email

    if not settings.HELP_REPORT_EMAIL:
        return
    try:
        async with AsyncSessionLocal() as db:
            gaps = await unanswered_questions(db, settings.HELP_REPORT_DAYS)
        if gaps:
            await asyncio.to_thread(send_help_gaps_email, settings.HELP_REPORT_EMAIL, gaps, settings.HELP_REPORT_DAYS)
    except Exception:
        logger.exception("job_help_gaps_report failed")


# ── job: orphaned logo sweep ───────────────────────────────────────────────

_ORPHAN_LOGO_SQL = text(
    """
    SELECT o.name
    FROM storage.objects o
    WHERE o.bucket_id = 'workspace-logos'
      AND o.created_at < now() - interval '1 day'
      AND NOT EXISTS (
          SELECT 1 FROM tenants t
          WHERE t.logo_url LIKE '%' || o.name
      )
      AND NOT EXISTS (
          SELECT 1 FROM accounts a
          WHERE a.avatar_url LIKE '%' || o.name
      )
    ORDER BY o.created_at
    LIMIT 200
    """
)


async def job_orphan_logo_sweep() -> None:
    """
    Delete workspace logo files no tenant references.
    Runs at 03:00 UTC on Sundays.

    Direct DELETE on storage.objects is blocked by Supabase's protect_delete()
    trigger, so removal goes through the Storage API using the same request
    shape as services.settings._delete_logo_from_storage.

    The one-day floor protects files uploaded moments ago: the frontend uploads
    the file and patches tenants.logo_url as two separate calls, so a brand new
    object legitimately has no referencing row for a short window.
    """
    from app.core.config import settings as app_settings

    if not app_settings.SUPABASE_URL or not app_settings.SUPABASE_SERVICE_KEY:
        logger.info("job_orphan_logo_sweep: storage credentials unset, skipped")
        return

    try:
        async with AsyncSessionLocal() as db:
            names = (await db.execute(_ORPHAN_LOGO_SQL)).scalars().all()
    except Exception:
        logger.exception("job_orphan_logo_sweep: orphan query failed")
        return

    if not names:
        logger.info("job_orphan_logo_sweep: nothing to remove")
        return

    headers = {
        "Authorization": f"Bearer {app_settings.SUPABASE_SERVICE_KEY}",
        "apikey": app_settings.SUPABASE_SERVICE_KEY,
    }
    deleted = 0

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            for name in names:
                url = (
                    f"{app_settings.SUPABASE_URL}"
                    f"/storage/v1/object/workspace-logos/{name}"
                )
                try:
                    resp = await client.delete(url, headers=headers)
                    if resp.status_code in (200, 204):
                        deleted += 1
                    else:
                        logger.warning(
                            "job_orphan_logo_sweep: %s returned HTTP %s",
                            name, resp.status_code,
                        )
                except Exception as exc:
                    logger.warning("job_orphan_logo_sweep: %s failed: %s", name, exc)
    except Exception:
        logger.exception("job_orphan_logo_sweep failed")
        return

    logger.info(
        "job_orphan_logo_sweep: removed %d of %d orphaned logo(s)",
        deleted, len(names),
    )


# ── job: daily freshness update ────────────────────────────────────────────

async def job_freshness_update() -> None:
    """
    Recompute freshness labels for all non-deleted risks.
    Runs at 06:00 UTC daily.
    Source: PhaseOne.gs api_dailyFreshnessJob.
    """
    from app.models.risk import Risk as RiskModel
    from app.services.phase_one import compute_freshness

    tenant_ids = await _get_all_tenant_ids()
    for tid in tenant_ids:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    risks = (
                        await db.execute(
                            select(RiskModel).where(
                                RiskModel.tenant_id == tid,
                                RiskModel.deleted_at.is_(None),
                            )
                        )
                    ).scalars().all()
                    for risk in risks:
                        fresh = compute_freshness(
                            risk.last_reviewed_at,  # type: ignore[arg-type]
                            risk.logged_at,         # type: ignore[arg-type]
                        )
                        risk.freshness = fresh  # type: ignore[assignment]
                    await db.flush()
        except Exception:
            logger.exception("job_freshness_update failed for tenant=%s", tid)


# ── job: incident SLA escalation ──────────────────────────────────────────

async def job_incident_escalation() -> None:
    """
    Check SLA breaches and unowned incidents for all tenants.
    Runs hourly. Sends escalation alerts via email.
    Breach detection uses the shared compute_breach function from services.incident_severity.
    """
    from app.models.incident import Incident
    from app.models.incident_escalation_rule import IncidentEscalationRule
    from app.models.workspace_member import WorkspaceMember
    from app.models.account import Account
    from app.services.incident_severity import compute_breach, get_sla_map
    from app.services.incident_status import OPEN_STATUSES
    from app.services.email import send_escalation_alert

    now = datetime.now(timezone.utc)
    open_statuses = set(OPEN_STATUSES)

    tenant_ids = await _get_all_tenant_ids()

    for tid in tenant_ids:
        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    rule = (await db.execute(
                        select(IncidentEscalationRule)
                        .where(IncidentEscalationRule.tenant_id == tid)
                    )).scalar_one_or_none()

                    if rule is None:
                        continue

                    sla_map = await get_sla_map(db, tid)
                    if not sla_map:
                        continue

                    incidents = (await db.execute(
                        select(Incident)
                        .where(Incident.tenant_id == tid)
                        .where(Incident.deleted_at.is_(None))
                        .where(Incident.status.in_(list(open_statuses)))
                    )).scalars().all()

                    tenant = await db.get(Tenant, tid)
                    tenant_name = str(tenant.name or '') if tenant else str(tid)

                    # Get owner email for escalation recipient
                    owner_email_row = (await db.execute(
                        select(Account.email)
                        .join(WorkspaceMember, WorkspaceMember.account_id == Account.id)
                        .where(WorkspaceMember.tenant_id == tid)
                        .where(WorkspaceMember.role == 'Owner')
                        .where(WorkspaceMember.status == 'ACTIVE')
                        .limit(1)
                    )).scalar_one_or_none()

                    # Incidents already alerted. Read with SQL text so the ORM
                    # model stays usable before migration 068 has run.
                    escalated = {
                        str(r[0]) for r in (await db.execute(
                            text("SELECT id FROM incidents WHERE tenant_id = :t AND escalated_at IS NOT NULL"),
                            {"t": str(tid)},
                        )).all()
                    }

                    for inc in incidents:
                        if inc.created_at is None:
                            continue

                        created = inc.created_at
                        if hasattr(created, 'tzinfo') and created.tzinfo is None:
                            created = created.replace(tzinfo=timezone.utc)

                        age_hours = (now - created).total_seconds() / 3600
                        severity_label = str(inc.severity or '')
                        target_h = sla_map.get(severity_label)

                        if (
                            bool(rule.auto_escalate_on_breach)
                            and target_h is not None
                            and compute_breach(age_hours, target_h)
                            and owner_email_row
                            and str(inc.id) not in escalated
                        ):
                            sent = await asyncio.to_thread(
                                send_escalation_alert,
                                to=str(owner_email_row),
                                incident_id=str(inc.id or ''),
                                severity=severity_label,
                                age_hours=age_hours,
                                tenant_name=tenant_name,
                                title=str(inc.title or ''),
                                owner=str(inc.assigned_to or ''),
                                logo_url=str(tenant.logo_url) if tenant is not None and tenant.logo_url else None,
                            )
                            if sent:
                                # Sent once per incident; a failed send retries next hour.
                                await db.execute(
                                    text("UPDATE incidents SET escalated_at = now() "
                                         "WHERE tenant_id = :t AND id = :id"),
                                    {"t": str(tid), "id": str(inc.id)},
                                )

                        flag_hours = rule.flag_unowned_after_hours
                        if (
                            flag_hours is not None
                            and not str(inc.assigned_to or '').strip()
                            and age_hours >= float(flag_hours)  # type: ignore[arg-type]
                        ):
                            logger.info(
                                'Unowned incident past threshold: tenant=%s incident=%s age=%.1fh',
                                tid, inc.id, age_hours,
                            )

        except Exception:
            logger.exception('job_incident_escalation failed for tenant=%s', tid)


# ── job: morning brief dispatch ────────────────────────────────────────────

async def job_trial_cleanup() -> None:
    from app.services.trial_cleanup import run_trial_cleanup
    try:
        async with AsyncSessionLocal() as db:
            await run_trial_cleanup(db)
        logger.info("job_trial_cleanup: complete")
    except Exception:
        logger.exception("job_trial_cleanup failed")


async def job_brief_send() -> None:
    """
    Send the daily brief for all tenants whose configured brief_send_time
    matches the current hour in the workspace's own time zone. Runs hourly.

    Duplicate send guard: if brief_last_sent == today, skip that tenant.
    Weekend guard: skips Saturday and Sunday.
    Source: BriefEmailService.gs runBriefSend + _sendBriefForWorkspace_.
    """
    from app.services.brief import build_brief_payload
    from app.services.email import build_brief_html, build_brief_subject, send_brief_email

    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        tenants = (await db.execute(select(Tenant))).scalars().all()

    for tenant in tenants:
        ws: dict = dict(tenant.workspace_settings or {})  # type: ignore[arg-type]

        if ws.get("brief_enabled", "off") != "on":
            continue

        recipients = str(ws.get("brief_recipients") or "").strip()
        if not recipients:
            continue

        # Local time in the workspace's time zone. An unknown zone falls back to UTC.
        tz_name = str(tenant.timezone) if tenant.timezone is not None else str(ws.get("timezone") or "UTC")
        try:
            local = now.astimezone(ZoneInfo(tz_name))
        except (ZoneInfoNotFoundError, ValueError):
            local = now
        if local.weekday() >= 5:
            continue
        today_str = local.strftime("%Y-%m-%d")

        # Duplicate send guard
        if str(ws.get("brief_last_sent") or "") == today_str:
            continue

        # Hour match, in local time
        send_time   = str(ws.get("brief_send_time") or "08:00")
        config_hour = int(send_time.split(":")[0])
        if local.hour != config_hour:
            continue

        recipient_list = [e.strip() for e in recipients.split(",") if e.strip()]
        if not recipient_list:
            continue

        primary = recipient_list[0]
        bcc     = recipient_list[1:]

        try:
            async with AsyncSessionLocal() as db:
                async with db.begin():
                    payload = await build_brief_payload(db, tenant.id, primary)  # type: ignore[union-attr]

                    if not payload.ok or payload.skip:
                        logger.info("job_brief_send: skipped tenant=%s reason=%s", tenant.id, payload.reason)
                        continue

                    html    = build_brief_html(payload)
                    subject = build_brief_subject(payload)

                    try:
                        await send_brief_email(primary, bcc, subject, html)
                    except Exception as email_exc:
                        logger.warning("job_brief_send email failed for tenant=%s: %s", tenant.id, email_exc)
                        continue

                    # Record send date
                    existing: dict = dict(tenant.workspace_settings or {})  # type: ignore[arg-type]
                    existing["brief_last_sent"] = today_str
                    tenant.workspace_settings = existing  # type: ignore[assignment]

                    logger.info("job_brief_send: sent for tenant=%s to=%d recipients", tenant.id, len(recipient_list))

        except Exception:
            logger.exception("job_brief_send failed for tenant=%s", tenant.id)
