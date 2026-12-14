# app/services/report.py
"""
Block compute engine for the Report Builder.
Translates Reportservice.gs logic to Python.

Source: Reportservice.gs — api_getReportData, REPORT_BLOCK_REGISTRY,
        and all compute* functions.

All compute functions receive a ReportContext dataclass and return a dict.
No database access inside compute functions — data is fetched once by
get_report_data() and passed through context.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.risk import Risk
from app.models.incident import Incident
from app.models.snapshot import SnapshotMonthly
from app.models.risk_history import RiskHistory
from app.models.appetite_threshold import AppetiteThreshold
from app.models.matrix_config import MatrixConfig
from app.models.tenant import Tenant
from app.services.snapshot import RATED_BASIS
from app.services.risk_status import (
    ce_avg_pct, appetite_status, threshold_for, high_control_text,
    band_labels, elevated_phrase, residual_max, round_avg_residual,
    rated_band, band_count, is_elevated_index,
)
from typing import Any

logger = logging.getLogger(__name__)

# ── Risk level helpers ─────────────────────────────────────────────────────────

_LEVEL_INDEX_COLORS = {4: "#dc2626", 3: "#ef4444", 2: "#f59e0b", 1: "#10b981"}


def _is_high(r: 'RiskRow') -> bool:  # type: ignore[return]
    return r.is_elevated


def _band_labels(mc: MatrixConfig | None) -> list[str]:
    """Band labels for this workspace, trimmed to the configured band count."""
    return band_labels(mc)


def _residual_max(mc: MatrixConfig | None) -> int:
    """Max possible residual score for this workspace's matrix.
    Defaults to 25 (5x5) when matrix config is absent."""
    return residual_max(mc)


def _elevated_phrase(mc: MatrixConfig | None) -> str:
    """Human phrase naming the bands counted as elevated, e.g. 'High or Critical'.

    Delegates to risk_status.elevated_phrase, the same rule risk._score uses.
    """
    return elevated_phrase(mc)


def _level_color(level: str | None) -> str:
    # kept for callers that pass raw strings; prefer _level_index_color
    l = (level or "").lower()
    if l in ("very high", "critical"): return "#dc2626"
    if l == "high":                    return "#ef4444"
    if l == "medium":                  return "#f59e0b"
    return "#10b981"


def _level_index_color(level_index: int) -> str:
    return _LEVEL_INDEX_COLORS.get(level_index, "#10b981")


# ── Appetite status helper ─────────────────────────────────────────────────────

_APPETITE_LABELS: dict[str, str] = {"exceeds": "Exceeds", "near": "Near", "within": "Within"}


def _compute_appetite_status(residual: float | None, threshold: float | None) -> str | None:
    """Report casing of risk_status.appetite_status, the single definition."""
    status = appetite_status(residual, threshold)
    return _APPETITE_LABELS[status] if status is not None else None


def _normalize_category(raw: str | None) -> str:
    if not raw:
        return "Uncategorised"
    import re
    c = re.sub(r"\s+risks?$", "", str(raw).strip(), flags=re.IGNORECASE).strip()
    return c or "Uncategorised"


def _to_float(v: object) -> float:
    try:
        return float(v or 0)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


def _parse_date(v: object) -> date | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return datetime.fromisoformat(str(v)).date()
    except (ValueError, TypeError):
        return None


def _days_since(d: date | datetime | None) -> int:
    if d is None:
        return 9999
    ref = d.date() if isinstance(d, datetime) else d
    return (date.today() - ref).days


# ── Data transfer objects ──────────────────────────────────────────────────────

@dataclass
class RiskRow:
    # ── Core fields ───────────────────────────────────────────────────────────
    # level, level_index and is_elevated hold the reported rating from
    # risk_status.rated_band: residual band when controls are applied, else inherent.
    id:               str
    category:         str
    desc:             str
    owner:            str
    level:            str
    level_index:      int
    is_elevated:      bool
    treatment:        str
    residual:         float
    movement:         str
    score_delta:           float
    control_effectiveness: int | None
    logged_at:             date | None
    last_reviewed_at:      date | None
    # ── Scoring inputs (needed by facts layer for Pulse engine) ───────────────
    likelihood:   int
    impact_score: int
    severity_raw: float
    controls:     str
    # ── Governance fields ─────────────────────────────────────────────────────
    appetite_status:      str | None   # computed: Exceeds / Near / Within / None
    linked_decision:      str
    linked_decision_at:   date | None  # migration 029
    financial_exposure:   str
    # ── Assurance fields ──────────────────────────────────────────────────────
    control_last_tested:      date | None
    control_assertion_source: str
    mitigation_plan:          str
    # ── Correlation (matches the dashboard's category keys exactly) ──────────
    raw_category:             str = ""
    # ── Pulse UI report sections (UI step 7) ─────────────────────────────────
    title:                    str = ""          # migration 063, blank on older risks
    mitigation_status:        str = "Open"
    threshold:                float | None = None  # appetite threshold for this risk's category
    has_evidence_doc:         bool = False         # evidence document on file (migration 066)
    # ── Inherent band as stored on the risk, before controls ─────────────────
    inherent_level:           str = ""
    inherent_level_index:     int = 1
    inherent_elevated:        bool = False


@dataclass
class IncidentRow:
    id:             str
    category:       str
    severity:       str
    status:         str
    desc:           str
    reported_at:    date | None
    resolved_at:    date | None
    financial_impact: float
    linked_risk_id: str = ""
    title:          str = ""


@dataclass
class ReportContext:
    tenant_id:     UUID
    risks:         list[RiskRow]        # filtered by date range, category normalized
    all_risks:     list[RiskRow]        # unfiltered
    incidents:     list[IncidentRow]    # filtered by date range
    all_incidents: list[IncidentRow]    # unfiltered
    date_from:     date | None
    date_to:       date
    snapshots:         list[SnapshotMonthly]  = field(default_factory=list)
    matrix_config:     MatrixConfig | None    = field(default=None)
    incidents_enabled: bool                   = field(default=True)
    # Lookups for risk/incident correlation (same sources as the dashboard)
    incident_category_map: Any                = field(default=None)
    risk_category_lookup:  Any                = field(default=None)
    severity_ranks:        dict[str, int]     = field(default_factory=dict)


# ── DB data fetch ──────────────────────────────────────────────────────────────

async def _fetch_risks(
    db: AsyncSession, tenant_id: UUID, mc: MatrixConfig | None,
) -> list[RiskRow]:
    _bands = band_count(mc)
    _thresh_result = await db.execute(
        select(AppetiteThreshold).where(AppetiteThreshold.tenant_id == tenant_id)
    )
    _thresholds: dict[str, float] = {
        str(row.category): float(row.threshold)  # type: ignore[arg-type]
        for row in _thresh_result.scalars()
        if row.category is not None and row.threshold is not None
    }

    result = await db.execute(
        select(Risk).where(Risk.tenant_id == tenant_id, Risk.deleted_at.is_(None))
    )
    rows = []
    for r in result.scalars():
        _category = _normalize_category(str(r.category or "") or None)
        _residual  = _to_float(r.residual)  # type: ignore[arg-type]
        _threshold = threshold_for(str(r.category) if r.category is not None else None, _thresholds)
        _ce        = int(r.control_effectiveness) if r.control_effectiveness is not None else None  # type: ignore[arg-type]
        _inh_ix    = int(r.level_index or 1)  # type: ignore[arg-type]
        _inh_lv    = str(r.level or "")
        _rated_ix, _rated_lv = rated_band(
            level_index=_inh_ix,
            level=_inh_lv,
            residual=float(r.residual) if r.residual is not None else None,  # type: ignore[arg-type]
            control_effectiveness=_ce,
            cfg=mc,
        )
        rows.append(RiskRow(
            id=str(r.id or ""),
            category=_category,
            desc=str(r.description or "")[:200],
            owner=str(r.owner or ""),
            level=_rated_lv,
            level_index=_rated_ix,
            is_elevated=is_elevated_index(_rated_ix, _bands),
            treatment=str(r.treatment or ""),
            residual=_residual,
            movement=str(r.movement or "Stable"),
            score_delta=_to_float(r.score_delta),                         # type: ignore[arg-type]
            control_effectiveness=_ce,
            logged_at=_parse_date(r.logged_at),                           # type: ignore[arg-type]
            last_reviewed_at=_parse_date(r.last_reviewed_at),             # type: ignore[arg-type]
            # scoring inputs
            likelihood=int(r.likelihood or 0),                            # type: ignore[arg-type]
            impact_score=int(r.impact_score or 0),                        # type: ignore[arg-type]
            severity_raw=_to_float(r.severity),                           # type: ignore[arg-type]
            controls=str(r.controls or ""),
            # governance
            appetite_status=_compute_appetite_status(
                float(r.residual) if r.residual is not None else None,  # type: ignore[arg-type]
                _threshold,
            ),
            linked_decision=str(r.linked_decision or ""),
            linked_decision_at=_parse_date(r.linked_decision_at),         # type: ignore[arg-type]
            financial_exposure=str(r.financial_exposure or ""),
            # assurance
            control_last_tested=_parse_date(r.control_last_tested),       # type: ignore[arg-type]
            control_assertion_source=str(r.control_assertion_source or ""),
            mitigation_plan=str(r.mitigation_plan or ""),
            raw_category=str(r.category or "Uncategorised"),
            title=str(r.title or "").strip(),
            mitigation_status=str(r.mitigation_status or "Open"),
            threshold=_threshold,
            has_evidence_doc=r.evidence_path is not None,
            inherent_level=_inh_lv,
            inherent_level_index=_inh_ix,
            inherent_elevated=bool(r.is_elevated or False),
        ))
    return rows


async def _fetch_incidents(db: AsyncSession, tenant_id: UUID) -> list[IncidentRow]:
    result = await db.execute(
        select(Incident).where(Incident.tenant_id == tenant_id, Incident.deleted_at.is_(None))
    )
    rows = []
    for i in result.scalars():
        rows.append(IncidentRow(
            id=str(i.id or ""),
            category=str(i.category or ""),
            severity=str(i.severity or ""),
            status=str(i.status or ""),
            desc=str(i.description or "")[:200],
            reported_at=_parse_date(i.reported_at),  # type: ignore[arg-type]
            resolved_at=_parse_date(i.resolved_at),  # type: ignore[arg-type]
            financial_impact=_to_float(i.financial_impact),  # type: ignore[arg-type]
            linked_risk_id=str(i.linked_risk_id or "").strip(),
            title=str(i.title or ""),
        ))
    return rows


async def _fetch_snapshots(db: AsyncSession, tenant_id: UUID) -> list[SnapshotMonthly]:
    result = await db.execute(
        select(SnapshotMonthly)
        .where(SnapshotMonthly.tenant_id == tenant_id)
        .order_by(SnapshotMonthly.month_key.asc())
    )
    return list(result.scalars())


def _apply_date_filter_risks(
    risks: list[RiskRow], date_from: date | None, date_to: date
) -> list[RiskRow]:
    if not date_from:
        return risks
    return [r for r in risks if r.logged_at is None or (date_from <= r.logged_at <= date_to)]


def _apply_date_filter_incidents(
    incidents: list[IncidentRow], date_from: date | None, date_to: date
) -> list[IncidentRow]:
    if not date_from:
        return incidents
    return [
        i for i in incidents
        if i.reported_at and date_from <= i.reported_at <= date_to
    ]


async def build_context(
    db: AsyncSession,
    tenant_id: UUID,
    date_from: date | None,
    date_to: date,
) -> ReportContext:
    _mc_row = await db.execute(
        select(MatrixConfig).where(MatrixConfig.tenant_id == tenant_id)
    )
    matrix_config = _mc_row.scalars().first()

    all_risks     = await _fetch_risks(db, tenant_id, matrix_config)
    all_incidents = await _fetch_incidents(db, tenant_id)
    snapshots     = await _fetch_snapshots(db, tenant_id)

    _tenant = await db.get(Tenant, tenant_id)
    _modules: list[str] = list(_tenant.modules or []) if _tenant else ["risk", "incident"]
    incidents_enabled = "incident" in _modules

    risks     = _apply_date_filter_risks(all_risks, date_from, date_to)
    incidents = _apply_date_filter_incidents(all_incidents, date_from, date_to)

    # Correlation lookups: the same sources the dashboard uses, so a report and
    # the dashboard classify an incident the same way. A lookup failure degrades
    # the correlation block only, never the whole report.
    incident_category_map = None
    risk_category_lookup  = None
    severity_ranks: dict[str, int] = {}
    if incidents_enabled:
        try:
            from app.services.lookup import get_lookups
            from app.services.incident_severity import get_severity_ranks
            _lk = await get_lookups(db, tenant_id)
            incident_category_map = _lk.incident_category_map
            risk_category_lookup  = _lk.category
            severity_ranks        = await get_severity_ranks(db, tenant_id)
        except Exception as exc:
            logger.error("correlation lookups failed | tenant=%s | %s", tenant_id, exc, exc_info=True)

    return ReportContext(
        tenant_id=tenant_id,
        risks=risks,
        all_risks=all_risks,
        incidents=incidents,
        all_incidents=all_incidents,
        date_from=date_from,
        date_to=date_to,
        snapshots=snapshots,
        matrix_config=matrix_config,
        incidents_enabled=incidents_enabled,
        incident_category_map=incident_category_map,
        risk_category_lookup=risk_category_lookup,
        severity_ranks=severity_ranks,
    )


# ── Incident suppressed sentinel ───────────────────────────────────────────────

_INCIDENT_SUPPRESSED: dict = {
    "status":      "suppressed",
    "reason":      "Incident module not enabled for this workspace.",
    "requirement": "Upgrade to a plan that includes the Incidents module.",
}


_TREND_SUPPRESSED: dict = {
    "status":      "suppressed",
    "reason":      "Trend analysis requires at least two reporting snapshots. This report contains one snapshot.",
    "requirement": "A second reporting snapshot. Trend indicators are suppressed throughout until prior snapshot data exists.",
}


def _allow_trends(ctx: ReportContext) -> bool:
    """Central trend guard. Mirrors ReportFacts.allow_trends."""
    return len(ctx.snapshots) >= 2


def _allow_percentages(ctx: ReportContext) -> bool:
    """Central percentage guard. Mirrors ReportFacts.allow_percentages."""
    return len(ctx.all_risks) >= 5


# ── Month bucket helper ────────────────────────────────────────────────────────

def _build_month_buckets(
    date_from: date | None, date_to: date
) -> list[dict]:
    from dateutil.relativedelta import relativedelta

    start = date_from or (date_to - relativedelta(months=5)).replace(day=1)
    start = start.replace(day=1)

    buckets = []
    cursor = start
    while cursor <= date_to:
        next_month = cursor + relativedelta(months=1)
        bucket_to  = next_month.replace(day=1) - relativedelta(days=1)
        buckets.append({
            "label": cursor.strftime("%b %y"),
            "from":  cursor,
            "to":    min(bucket_to, date_to),
        })
        cursor = next_month

    return buckets


# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK COMPUTE FUNCTIONS
# Source: Reportservice.gs REPORT_BLOCK_REGISTRY + compute* functions
# ═══════════════════════════════════════════════════════════════════════════════

def compute_exposure_index(ctx: ReportContext) -> dict:
    risks = ctx.all_risks
    if not risks:
        return {
            "score": 0, "label": "Low", "health": 100,
            "health_label": "Healthy", "health_color": "#10b981",
            "narrative": "", "no_data": True,
        }

    residuals = [r.residual for r in risks if r.residual > 0]
    avg = sum(residuals) / len(residuals) if residuals else 0.0
    score = min(100, round((avg / _residual_max(ctx.matrix_config)) * 100))

    label = (
        "Critical" if score >= 75 else
        "High"     if score >= 55 else
        "Moderate" if score >= 30 else
        "Low"
    )
    health = max(0, 100 - score)
    health_label = (
        "Healthy"    if health >= 76 else
        "Monitoring" if health >= 51 else
        "At Risk"    if health >= 26 else
        "Critical"
    )
    health_color = (
        "#10b981" if health >= 76 else
        "#14b8a6" if health >= 51 else
        "#f59e0b" if health >= 26 else
        "#ef4444"
    )
    crit_note = (
        " This level of exposure requires immediate attention to prevent potential "
        "operational or financial impact." if label == "Critical" else ""
    )
    narrative = (
        f"The organization's overall exposure index is {score}/100, "
        f"indicating a {label} risk environment.{crit_note}"
    )
    return {
        "score": score, "label": label, "health": health,
        "health_label": health_label, "health_color": health_color,
        "narrative": narrative,
    }


def compute_risk_snapshot(ctx: ReportContext) -> dict:
    risks = ctx.all_risks
    residuals = [r.residual for r in risks if r.residual > 0]
    avg_residual = round_avg_residual(sum(residuals) / len(residuals)) if residuals else 0

    by_level: dict[str, int] = {}
    by_treatment: dict[str, int] = {}
    for r in risks:
        lv = r.level or "Unknown"
        by_level[lv] = by_level.get(lv, 0) + 1
        tr = r.treatment or "Unknown"
        by_treatment[tr] = by_treatment.get(tr, 0) + 1

    high_count = sum(1 for r in risks if _is_high(r))

    dominant_entry = sorted(by_level.items(), key=lambda x: x[1], reverse=True)
    dominant = dominant_entry[0][0] if dominant_entry else "Mixed"

    cat_map: dict[str, int] = {}
    for r in risks:
        cat_map[r.category] = cat_map.get(r.category, 0) + 1
    top_cat_entry = sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
    top_cat = top_cat_entry[0][0] if top_cat_entry else "multiple categories"

    med = sum(1 for r in risks if r.level_index == 2)
    low = sum(1 for r in risks if r.level_index == 1)
    _mc_snap = ctx.matrix_config
    _low_lbl = str(_mc_snap.band_1_label or "Low") if _mc_snap else "Low"
    _mid_lbl = str(_mc_snap.band_2_label or "Medium") if _mc_snap else "Medium"
    _l_scale = int(_mc_snap.likelihood_scale) if _mc_snap else 5  # type: ignore[arg-type]
    _i_scale = int(_mc_snap.impact_scale)     if _mc_snap else 5  # type: ignore[arg-type]
    residual_max = _l_scale * _i_scale
    narrative = (
        f"A total of {len(risks)} risks are currently being tracked across the organization. "
        f"This includes {high_count} elevated, {med} {_mid_lbl.lower()}-risk, "
        f"and {low} {_low_lbl.lower()}-risk items. "
        f"Concentration is highest in {top_cat}."
    )
    return {
        "total": len(risks), "high_count": high_count,
        "avg_residual": avg_residual, "residual_max": residual_max,
        "by_treatment": by_treatment,
        "by_level": by_level, "narrative": narrative,
    }


def compute_key_risk_changes(ctx: ReportContext) -> dict:
    if not ctx.date_from:
        return {
            "increased": 0, "decreased": 0, "new_high_risks": 0,
            "note": "Set a date range for change tracking",
        }

    window = (ctx.date_to - ctx.date_from).days
    prior_to   = ctx.date_from
    prior_from = ctx.date_from - __import__("datetime").timedelta(days=window)

    def in_window(r: RiskRow, frm: date, to: date) -> bool:
        return r.logged_at is not None and frm <= r.logged_at <= to

    current = [r for r in ctx.all_risks if in_window(r, ctx.date_from, ctx.date_to)]
    prior   = [r for r in ctx.all_risks if in_window(r, prior_from, prior_to)]

    prior_map = {r.id: r.residual for r in prior}
    increased = decreased = new_high = 0
    for r in current:
        prev = prior_map.get(r.id)
        if prev is None:
            if _is_high(r):
                new_high += 1
        elif r.residual > prev:
            increased += 1
        elif r.residual < prev:
            decreased += 1

    direction = (
        "increased" if increased > decreased else
        "decreased" if increased < decreased else
        "remained stable"
    )
    narrative = (
        f"Risk levels have {direction} during the reporting period. "
        f"A total of {increased} risks increased in severity, while {decreased} decreased. "
        f"Additionally, {new_high} new high-risk item{'s were' if new_high != 1 else ' was'} identified."
    )
    if increased > decreased:
        narrative += " This indicates a net upward shift in exposure that may require reassessment of controls."
    if new_high > 0:
        narrative += " Newly identified high-risk items highlight emerging vulnerabilities."

    return {"increased": increased, "decreased": decreased, "new_high_risks": new_high, "narrative": narrative}


def compute_incident_stability(ctx: ReportContext) -> dict:
    if not ctx.incidents_enabled:
        return _INCIDENT_SUPPRESSED
    incidents = ctx.incidents
    if not incidents:
        return {"total": 0, "open": 0, "closed": 0, "mttr_days": None, "by_severity": {}}

    def is_closed(i: IncidentRow) -> bool:
        return i.status.lower().strip() in ("resolved", "closed")

    open_   = [i for i in incidents if not is_closed(i)]
    closed_ = [i for i in incidents if is_closed(i)]

    total_days = mttr_count = 0
    for i in closed_:
        reported = _parse_date(i.reported_at)
        resolved = _parse_date(i.resolved_at)
        if reported is not None and resolved is not None:
            delta = (resolved - reported).days
            if delta > 0:
                total_days += delta
                mttr_count += 1

    mttr_days = round(total_days / mttr_count, 1) if mttr_count else None

    by_severity: dict[str, int] = {}
    for i in incidents:
        s = i.severity or "Unknown"
        by_severity[s] = by_severity.get(s, 0) + 1

    top_sev = sorted(by_severity.items(), key=lambda x: x[1], reverse=True)
    area = top_sev[0][0] if top_sev else "General"

    mttr_note = f" Average resolution time is {mttr_days} days." if mttr_days else ""
    narrative = (
        f"A total of {len(incidents)} incidents were recorded during the reporting period. "
        f"Incident activity was most concentrated in {area}.{mttr_note}"
    )
    return {
        "total": len(incidents), "open": len(open_), "closed": len(closed_),
        "mttr_days": mttr_days, "by_severity": by_severity, "narrative": narrative,
    }


def compute_ai_exec_summary(ctx: ReportContext) -> dict:
    snapshot  = compute_risk_snapshot(ctx)
    stability = compute_incident_stability(ctx)
    exposure  = compute_exposure_index(ctx)

    lines = [
        f"Risk exposure is currently {exposure['label']} (score: {exposure['score']}/100) "
        f"with {snapshot['total']} active risks across the register."
    ]
    if snapshot["high_count"] > 0:
        s = "s are" if snapshot["high_count"] > 1 else " is"
        lines.append(
            f"{snapshot['high_count']} risk{s} rated {_elevated_phrase(ctx.matrix_config)}, "
            "requiring priority management attention."
        )
    top_treatment = sorted(snapshot["by_treatment"].items(), key=lambda x: x[1], reverse=True)
    if top_treatment:
        name, count = top_treatment[0]
        s = "s" if count > 1 else ""
        lines.append(f'The most common treatment strategy is "{name}" (applied to {count} risk{s}).')

    return {"paragraphs": lines}


def compute_executive_commentary(_ctx: ReportContext) -> dict:
    return {"placeholder": True, "text": ""}


def compute_exposure_trend(ctx: ReportContext) -> dict:
    if not _allow_trends(ctx):
        return _TREND_SUPPRESSED
    buckets = _build_month_buckets(ctx.date_from, ctx.date_to)
    points = []
    for b in buckets:
        slice_ = [r for r in ctx.all_risks if r.logged_at is None or r.logged_at <= b["to"]]
        residuals = [r.residual for r in slice_ if r.residual > 0]
        avg = sum(residuals) / len(residuals) if residuals else 0.0
        score = min(100, round((avg / _residual_max(ctx.matrix_config)) * 100))
        points.append({"label": b["label"], "score": score})

    first = points[0]["score"] if points else 0
    last  = points[-1]["score"] if points else 0
    trend_dir = "upward" if last > first else "downward" if last < first else "stable"

    cat_map: dict[str, int] = {}
    for r in ctx.all_risks:
        cat_map[r.category] = cat_map.get(r.category, 0) + 1
    top_cat = sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
    key_driver = top_cat[0][0] if top_cat else "risk activity"

    narrative = (
        f"The exposure trend over the reporting period shows a {trend_dir} movement, "
        f"shifting from {first} to {last}. This trend reflects changes in {key_driver}."
    )
    return {"points": points, "narrative": narrative}


def compute_residual_risk_trend(ctx: ReportContext) -> dict:
    if not _allow_trends(ctx):
        return _TREND_SUPPRESSED
    buckets = _build_month_buckets(ctx.date_from, ctx.date_to)
    points = []
    for b in buckets:
        slice_ = [r for r in ctx.all_risks if r.logged_at is None or r.logged_at <= b["to"]]
        residuals = [r.residual for r in slice_ if r.residual > 0]
        avg = round_avg_residual(sum(residuals) / len(residuals)) if residuals else 0
        points.append({"label": b["label"], "avg": avg})

    first = points[0]["avg"] if points else 0
    last  = points[-1]["avg"] if points else 0
    trend_dir = "increased" if last > first else "decreased" if last < first else "remained stable"
    ctrl_stmt = (
        "controls are contributing to a gradual reduction in residual risk levels"
        if last <= first else
        "current controls may not be sufficiently reducing risk levels"
    )
    narrative = (
        f"Average residual risk has {trend_dir}, moving from {first} to {last}. "
        f"This suggests that {ctrl_stmt}."
    )
    return {"points": points, "narrative": narrative}


def compute_risk_distribution(ctx: ReportContext) -> dict:
    by_level: dict[str, int]    = {}
    by_category: dict[str, int] = {}
    for r in ctx.all_risks:
        lv = r.level or "Unknown"
        by_level[lv] = by_level.get(lv, 0) + 1
        by_category[r.category] = by_category.get(r.category, 0) + 1

    tot   = len(ctx.all_risks) or 1
    _bands   = _band_labels(ctx.matrix_config)
    _elev_ix = max(len(_bands) - 1, 2)
    hi_ct = sum(1 for r in ctx.all_risks if r.level_index >= _elev_ix)
    lo_ct = sum(1 for r in ctx.all_risks if r.level_index == 1)
    me_ct = max(0, tot - hi_ct - lo_ct)
    hi_pct = round(hi_ct / tot * 100)
    me_pct = round(me_ct / tot * 100)
    lo_pct = round(lo_ct / tot * 100)
    profile = (
        "high-concentration" if hi_pct > 50 else
        "elevated"           if hi_pct > 25 else
        "balanced"
    )
    mc = ctx.matrix_config
    if mc:
        count = int(mc.band_count or 4)  # type: ignore[arg-type]
        band_labels = [
            str(mc.band_1_label or "Low"),
            str(mc.band_2_label or "Medium"),
            str(mc.band_3_label or "High"),
            str(mc.band_4_label or "Critical"),
        ]
        if count >= 5:
            band_labels.append(str(mc.band_5_label or "Extreme"))
        _low_lbl = band_labels[0]
        _mid_lbl = band_labels[1]
    else:
        band_labels = ["Low", "Medium", "High", "Critical"]
        _low_lbl, _mid_lbl = "Low", "Medium"
    if _allow_percentages(ctx):
        narrative = (
            f"The current risk distribution shows {hi_pct}% elevated, {me_pct}% {_mid_lbl.lower()}-risk, "
            f"and {lo_pct}% {_low_lbl.lower()}-risk items. This indicates a {profile} exposure profile."
        )
        if hi_pct > 25:
            narrative += " The proportion of elevated-risk items is high and increases overall exposure."
    else:
        narrative = (
            f"The current risk distribution shows {hi_ct} elevated, {me_ct} {_mid_lbl.lower()}-risk, "
            f"and {lo_ct} {_low_lbl.lower()}-risk items across {tot} total. "
            f"This indicates a {profile} exposure profile."
        )

    return {
        "by_level":    by_level,
        "by_category": by_category,
        "narrative":   narrative,
        "band_labels": band_labels,
    }


def compute_incident_trend(ctx: ReportContext) -> dict:
    if not ctx.incidents_enabled:
        return _INCIDENT_SUPPRESSED
    buckets = _build_month_buckets(ctx.date_from, ctx.date_to)
    points = []
    for b in buckets:
        count = sum(
            1 for i in ctx.all_incidents
            if i.reported_at and b["from"] <= i.reported_at <= b["to"]
        )
        points.append({"label": b["label"], "count": count})

    first = points[0]["count"] if points else 0
    last  = points[-1]["count"] if points else 0
    trend_dir = "upward" if last > first else "downward" if last < first else "stable"

    peak = max(points, key=lambda p: p["count"]) if points else {"label": "—", "count": 0}
    interp = (
        "increasing pressure on incident response capacity" if trend_dir == "upward" else
        "improving operational stability"                   if trend_dir == "downward" else
        "consistent incident activity with no notable change"
    )
    narrative = (
        f"Incident activity shows a {trend_dir} trend over time, "
        f"with peak occurrences recorded in {peak['label']}. "
        f"The pattern suggests {interp}."
    )
    return {"points": points, "narrative": narrative}


def compute_top_risks(ctx: ReportContext) -> dict:
    bc   = band_count(ctx.matrix_config)  # 4 without config, same default as band_for_score
    # 3-band: show top 1 band only. 4 or 5-band: show top 2 bands.
    top_n     = 1 if bc <= 3 else 2
    threshold = bc - top_n + 1          # 5-band->4, 4-band->3, 3-band->3

    _appetite_order = {"Exceeds": 0, "Near": 1, "Within": 2, None: 3}
    filtered = [r for r in ctx.all_risks if r.level_index >= threshold]
    risks = sorted(
        filtered,
        key=lambda r: (_appetite_order.get(r.appetite_status, 3), -r.level_index, -r.residual),
    )[:10]
    return {
        "risks": [
            {
                "id":              r.id,
                "category":        r.category,
                "desc":            r.desc,
                "owner":           r.owner or None,
                "level":           r.level,
                "level_index":     r.level_index,
                "residual":        round(r.residual),
                "treatment":       r.treatment,
                "movement":        r.movement,
                "score_delta":     r.score_delta,
                "appetite_status":  r.appetite_status,
                "controls":         r.controls,
                "mitigation_plan":  r.mitigation_plan,
            }
            for r in risks
        ],
        "intro": "The following represent the highest-priority risks requiring immediate attention.",
    }


def compute_top_emerging_risks(ctx: ReportContext) -> dict:
    risks = [
        r for r in ctx.all_risks
        if _is_high(r)
        and (not ctx.date_from or (r.logged_at and ctx.date_from <= r.logged_at <= ctx.date_to))
    ]
    risks = sorted(risks, key=lambda r: (r.level_index, r.residual), reverse=True)[:10]
    return {
        "risks": [
            {
                "id":          r.id,
                "category":    r.category,
                "desc":        r.desc,
                "owner":       r.owner,
                "level":       r.level,
                "level_index": r.level_index,
                "residual":    round(r.residual),
                "logged":      r.logged_at.isoformat() if r.logged_at else None,
                "movement":    r.movement,
                "score_delta":     r.score_delta,
                "controls":        r.controls,
                "mitigation_plan": r.mitigation_plan,
            }
            for r in risks
        ],
        "intro": "Several risks have emerged or escalated significantly during the reporting period.",
    }


def compute_major_incidents(ctx: ReportContext) -> dict:
    if not ctx.incidents_enabled:
        return _INCIDENT_SUPPRESSED
    major = [
        i for i in ctx.incidents
        if i.severity.lower().strip() in ("high", "critical", "very high")
    ][:10]
    return {
        "incidents": [
            {
                "id":           i.id,
                "date_reported": i.reported_at.isoformat() if i.reported_at else None,
                "category":     i.category,
                "severity":     i.severity,
                "status":       i.status,
                "desc":         i.desc,
            }
            for i in major
        ],
        "intro": "The following high-impact incidents were recorded during the reporting period.",
    }


def compute_findings(ctx: ReportContext) -> dict:
    risks     = ctx.all_risks
    incidents = ctx.incidents
    allow_pct = _allow_percentages(ctx)

    high_count   = sum(1 for r in risks if _is_high(r))
    total_risks  = len(risks)
    residuals    = [r.residual for r in risks if r.residual > 0]
    avg_residual = round_avg_residual(sum(residuals) / len(residuals)) if residuals else 0
    open_inc     = [i for i in incidents if i.status.lower().strip() not in ("resolved", "closed")]

    positive:        list[str] = []
    key_risks:       list[str] = []
    attention:       list[str] = []
    assurance_gaps:  list[str] = []
    governance_gaps: list[str] = []

    exposure = compute_exposure_index(ctx)

    # ── Positive signals ──────────────────────────────────────────────────────
    if exposure["score"] < 35:
        positive.append(
            f"Exposure index is {exposure['score']}/100 — indicating a well-managed, low-risk environment."
        )
    if ctx.incidents_enabled and not open_inc and incidents:
        positive.append("All recorded incidents are resolved — incident response and containment appear effective.")
    if total_risks > 0 and high_count == 0:
        positive.append("No elevated risks in the register — all risks are within acceptable bands.")
    elif total_risks > 0 and allow_pct and (high_count / total_risks) < 0.2:
        pct = round((high_count / total_risks) * 100)
        positive.append(
            f"Elevated-risk concentration is within acceptable levels at {pct}% of the total risk register."
        )
    elif total_risks > 0 and not allow_pct and high_count < total_risks:
        positive.append(
            f"Elevated-risk items ({high_count} of {total_risks}) represent a minority of the register."
        )
    if 0 < avg_residual < 6:
        positive.append(
            f"Average residual risk is low at {avg_residual}, suggesting controls are operating effectively."
        )

    # ── Key risks ─────────────────────────────────────────────────────────────
    breaches = [r for r in risks if r.appetite_status == "Exceeds"]
    if breaches:
        s = "s" if len(breaches) > 1 else ""
        breach_ids = ", ".join(r.id for r in breaches[:3])
        key_risks.append(
            f"{len(breaches)} risk{s} outside configured appetite threshold{s}: {breach_ids}."
        )
    if total_risks > 0 and allow_pct and (high_count / total_risks) > 0.3:
        pct = round((high_count / total_risks) * 100)
        key_risks.append(
            f"Elevated-risk concentration is high: {high_count} of {total_risks} tracked risks "
            f"({pct}%) are rated {_elevated_phrase(ctx.matrix_config)}."
        )
    elif total_risks > 0 and not allow_pct and high_count > 0 and high_count >= total_risks // 2:
        key_risks.append(
            f"Elevated risks ({high_count} of {total_risks}) make up half or more of the register."
        )
    if avg_residual > 12:
        key_risks.append(
            f"Average residual risk of {avg_residual} indicates current controls may not be reducing exposure sufficiently."
        )
    cat_map: dict[str, int] = {}
    for r in [x for x in risks if _is_high(x)]:
        cat_map[r.category] = cat_map.get(r.category, 0) + 1
    top_cat = sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
    if top_cat and top_cat[0][1] >= 3:
        name, cnt = top_cat[0]
        key_risks.append(
            f"{name} represents the highest risk concentration with {cnt} elevated items."
        )

    # ── Areas for attention ───────────────────────────────────────────────────
    if ctx.incidents_enabled and open_inc:
        s = "s remain" if len(open_inc) > 1 else " remains"
        attention.append(
            f"{len(open_inc)} open incident{s} unresolved — timely closure is required."
        )
    if ctx.incidents_enabled and len(incidents) >= 2:
        sorted_inc = sorted(incidents, key=lambda i: i.reported_at or date.min)
        half = len(sorted_inc) // 2
        if len(sorted_inc[half:]) > len(sorted_inc[:half]):
            attention.append(
                "The second half of the reporting period recorded more incidents than the first half."
            )
    if ctx.date_from:
        new_high = [
            r for r in risks
            if _is_high(r) and r.logged_at and r.logged_at >= ctx.date_from
        ]
        if len(new_high) >= 3:
            attention.append(
                f"{len(new_high)} new elevated-risk items were identified this period."
            )

    # ── Assurance gaps ────────────────────────────────────────────────────────
    untested = [r for r in risks if not r.control_last_tested]
    if untested:
        s = "s" if len(untested) > 1 else ""
        assurance_gaps.append(
            f"{len(untested)} control{s} carry no test date. "
            "Control effectiveness ratings are unverified self-assessments."
        )
    unasserted = [r for r in risks if not r.control_assertion_source]
    if unasserted:
        s = "s" if len(unasserted) > 1 else ""
        assurance_gaps.append(
            f"{len(unasserted)} risk{s} carry no assertion source for their control rating."
        )
    unquantified = [r for r in risks if not r.financial_exposure]
    if unquantified:
        assurance_gaps.append(
            f"{len(unquantified)} of {total_risks} risks carry no financial exposure estimate."
        )

    # ── Governance gaps ───────────────────────────────────────────────────────
    no_appetite = [r for r in risks if r.appetite_status is None]
    if no_appetite and len(no_appetite) == total_risks:
        governance_gaps.append(
            "No risk appetite thresholds are configured. "
            "No breach can be identified and risks cannot be assessed against tolerance."
        )
    elif no_appetite:
        governance_gaps.append(
            f"Appetite thresholds are not configured for {len(no_appetite)} of {total_risks} risks."
        )
    if not ctx.incidents_enabled:
        governance_gaps.append(
            "Incident module not enabled. Incident stability is unmeasured — this is not a nil return."
        )

    if not positive and not key_risks and not attention and not assurance_gaps and not governance_gaps:
        positive.append("No critical findings identified for this period. Overall risk posture appears stable.")

    findings = key_risks + attention or ["No critical findings identified for this period."]

    return {
        "positive_signals":    positive,
        "key_risks":           key_risks,
        "areas_for_attention": attention,
        "assurance_gaps":      assurance_gaps,
        "governance_gaps":     governance_gaps,
        "findings":            findings,
        "narrative":           " ".join(findings),
    }


def compute_recommendations(ctx: ReportContext) -> dict:
    fn = compute_findings(ctx)

    # Owner must come from the register. Never invent a role.
    owner_map: dict[str, int] = {}
    for r in [x for x in ctx.all_risks if _is_high(x)]:
        o = r.owner or "Unassigned"
        owner_map[o] = owner_map.get(o, 0) + 1
    top_owner_entry = sorted(owner_map.items(), key=lambda x: x[1], reverse=True)
    top_owner_name  = top_owner_entry[0][0] if top_owner_entry else "Not specified"

    has_critical = any(r.level_index >= 4 for r in ctx.all_risks)
    has_high     = any(_is_high(r) for r in ctx.all_risks)
    priority     = "Critical" if has_critical else "High" if has_high else "Medium"
    due          = "7 days"   if priority == "Critical" else "14 days" if priority == "High" else "30 days"

    recs: list[dict] = []

    # Appetite breaches — highest priority finding
    breaches = [r for r in ctx.all_risks if r.appetite_status == "Exceeds"]
    if breaches:
        breach_ids = ", ".join(r.id for r in breaches[:3])
        s          = "s" if len(breaches) > 1 else ""
        recs.append({
            "title":                f"Resolve appetite breach{s} ({breach_ids})",
            "priority":             "Critical",
            "owner":                top_owner_name,
            "due":                  "7 days",
            "trigger":              f"{len(breaches)} risk{s} exceed configured appetite thresholds.",
            "body": (
                "Review each breaching risk with the risk owner and risk committee. "
                "Either reduce exposure below the threshold or obtain board-level approval to revise appetite."
            ),
            "completion_criterion": (
                "Breaching risks return to Within or Near status, "
                "or revised thresholds are board-approved and documented."
            ),
        })

    # Elevated risk controls
    if any("concentration is high" in f or "make up half" in f for f in fn["key_risks"]):
        recs.append({
            "title":                "Strengthen controls for elevated-risk areas",
            "priority":             priority,
            "owner":                top_owner_name,
            "due":                  due,
            "trigger":              fn["key_risks"][0] if fn["key_risks"] else "Elevated risk concentration.",
            "body": (
                "Schedule an immediate review with risk owners to assess existing controls and identify gaps. "
                "Prioritise remediation for risks with the highest residual exposure."
            ),
            "completion_criterion": "Control owner confirms remediation and supporting evidence is recorded in the register.",
        })

    # Emerging risks within period
    if ctx.date_from:
        emerging = [
            r for r in ctx.all_risks
            if _is_high(r) and r.logged_at and r.logged_at >= ctx.date_from
        ]
        if emerging:
            s = "s" if len(emerging) > 1 else ""
            recs.append({
                "title":                f"Address {len(emerging)} newly elevated risk{s}",
                "priority":             "High",
                "owner":                top_owner_name,
                "due":                  "14 days",
                "trigger":              f"{len(emerging)} elevated-risk item{s} newly logged during the reporting period.",
                "body": (
                    "Assign owners and define control actions for each newly identified elevated risk. "
                    "Early intervention reduces the likelihood of further escalation."
                ),
                "completion_criterion": "Each new elevated risk has an assigned owner and a documented treatment action.",
            })

    # Open incidents
    if ctx.incidents_enabled and fn.get("areas_for_attention") and any(
        "unresolved" in f for f in fn["areas_for_attention"]
    ):
        recs.append({
            "title":                "Close outstanding incidents",
            "priority":             "High",
            "owner":                "Not specified",
            "due":                  "14 days",
            "trigger":              next(f for f in fn["areas_for_attention"] if "unresolved" in f),
            "body": (
                "Review all open incidents and drive to resolution. "
                "Document root cause and lessons learned before closure."
            ),
            "completion_criterion": "All open incidents reach resolved status with root cause recorded.",
        })

    # Assurance gaps
    if fn.get("assurance_gaps"):
        _ce_scale = int(ctx.matrix_config.ce_scale) if ctx.matrix_config is not None else 5  # type: ignore[arg-type]
        _hc = high_control_text(_ce_scale)
        recs.append({
            "title":                "Evidence control effectiveness ratings",
            "priority":             "High",
            "owner":                top_owner_name,
            "due":                  "30 days",
            "trigger":              fn["assurance_gaps"][0],
            "body": (
                "Obtain test dates and assertion sources for all unverified control ratings. "
                f"Ratings of {_hc} should be evidenced first."
            ),
            "completion_criterion": (
                f"Every control rated {_hc} carries a test dated within the last 12 months "
                "that was independently tested or externally audited."
            ),
        })

    if not recs:
        recs.append({
            "title":                "Maintain current risk management practices",
            "priority":             "Medium",
            "owner":                top_owner_name,
            "due":                  "30 days",
            "trigger":              "No critical findings identified this period.",
            "body": (
                "Continue the current risk review cadence and ensure all risk owners update their "
                "assessments on schedule."
            ),
            "completion_criterion": "All risk owners confirm assessments are current at the next scheduled review.",
        })

    return {
        "recommendations": recs,
        "intro": "Based on the current risk profile, the following actions are recommended:",
    }


def compute_conclusion(ctx: ReportContext) -> dict:
    exposure  = compute_exposure_index(ctx)
    snapshot  = compute_risk_snapshot(ctx)
    focus = []
    if snapshot["high_count"] > 0:
        focus.append("high-risk item management")
    if ctx.incidents:
        focus.append("incident response")
    focus_text = " and ".join(focus) if focus else "ongoing risk monitoring"
    text = (
        f"Overall, the organization's risk posture remains {exposure['label']}, "
        f"with key areas requiring attention in {focus_text}. "
        "Continued focus on control effectiveness and risk monitoring will be "
        "critical in maintaining stability."
    )
    return {"status": exposure["label"], "focus_text": focus_text, "text": text}


def compute_risk_ownership(ctx: ReportContext) -> dict:
    risks = ctx.all_risks
    if not risks:
        return {"top_owners": [], "concentration": 0, "all_high_count": 0, "narrative": ""}

    owner_map: dict[str, dict] = {}
    for r in risks:
        o = r.owner or "Unassigned"
        if o not in owner_map:
            owner_map[o] = {"owner": o, "total": 0, "high": 0, "residuals": [], "categories": {}}
        owner_map[o]["total"] += 1
        if _is_high(r):
                owner_map[o]["high"] += 1
        if r.residual > 0:
            owner_map[o]["residuals"].append(r.residual)
        owner_map[o]["categories"][r.category] = owner_map[o]["categories"].get(r.category, 0) + 1

    all_high = sum(1 for r in risks if _is_high(r))
    sorted_owners = sorted(
        owner_map.values(), key=lambda x: (-x["high"], -x["total"])
    )[:8]

    top_owners = []
    for o in sorted_owners:
        res = o["residuals"]
        avg_res = round_avg_residual(sum(res) / len(res)) if res else 0
        top_cat_e = sorted(o["categories"].items(), key=lambda x: x[1], reverse=True)
        top_owners.append({
            "owner":       o["owner"],
            "high_count":  o["high"],
            "total_count": o["total"],
            "avg_residual": avg_res,
            "top_category": top_cat_e[0][0] if top_cat_e else "",
        })

    top3_high     = sum(o["high_count"] for o in top_owners[:3])
    concentration = round((top3_high / all_high) * 100) if all_high else 0

    narrative = ""
    if top_owners:
        top = top_owners[0]
        s = "s" if top["high_count"] != 1 else ""
        narrative = f"{top['owner']} carries the highest risk load with {top['high_count']} high-level item{s}."
        if concentration > 50 and len(top_owners) >= 3:
            n = min(3, len(top_owners))
            narrative += (
                f" The top {n} owners account for {concentration}% of all high-risk items, "
                "indicating ownership concentration that may require redistribution or additional support."
            )

    return {
        "top_owners": top_owners,
        "concentration": concentration,
        "all_high_count": all_high,
        "narrative": narrative,
    }


def compute_incident_analytics(ctx: ReportContext) -> dict:
    if not ctx.incidents_enabled:
        return _INCIDENT_SUPPRESSED
    incidents = ctx.incidents
    if not incidents:
        return {
            "total": 0, "open": 0, "closed": 0, "mttr_days": None,
            "by_category": {}, "by_severity": {}, "total_financial": 0,
            "critical_count": 0, "narrative": "No incidents recorded during this period.",
        }

    def is_open(i: IncidentRow) -> bool:
        return i.status.lower().strip() not in ("resolved", "closed")

    open_  = [i for i in incidents if is_open(i)]
    closed = [i for i in incidents if not is_open(i)]

    total_days = mttr_count = 0
    for i in closed:
        reported = _parse_date(i.reported_at)
        resolved = _parse_date(i.resolved_at)
        if reported is not None and resolved is not None:
            delta = (resolved - reported).days
            if delta > 0:
                total_days += delta
                mttr_count += 1

    mttr_days = round(total_days / mttr_count, 1) if mttr_count else None

    by_cat: dict[str, int] = {}
    by_sev: dict[str, int] = {}
    for i in incidents:
        c = i.category or "Uncategorised"
        s = i.severity  or "Unknown"
        by_cat[c] = by_cat.get(c, 0) + 1
        by_sev[s] = by_sev.get(s, 0) + 1

    total_fin    = sum(i.financial_impact for i in incidents)
    crit_count   = sum(1 for i in incidents if i.severity.lower().strip() in ("high", "critical"))
    top_cat      = sorted(by_cat.items(), key=lambda x: x[1], reverse=True)

    narrative = f"{len(incidents)} incidents recorded during the period."
    if top_cat:
        name, cnt = top_cat[0]
        s = "s" if cnt > 1 else ""
        narrative += f" {name} is the leading category with {cnt} incident{s}."
    if crit_count:
        s = "s require" if crit_count > 1 else " requires"
        narrative += f" {crit_count} high or critical incident{s} priority attention."
    if mttr_days:
        narrative += f" Average resolution time is {mttr_days} days."
    if not open_ and incidents:
        narrative += " All incidents are resolved."
    elif open_:
        s = "s" if len(open_) > 1 else ""
        narrative += f" {len(open_)} remain{'' if len(open_) > 1 else 's'} open."

    return {
        "total": len(incidents), "open": len(open_), "closed": len(closed),
        "mttr_days": mttr_days, "by_category": by_cat, "by_severity": by_sev,
        "total_financial": float(total_fin), "critical_count": crit_count,
        "narrative": narrative,
    }


def compute_executive_dashboard(ctx: ReportContext) -> dict:
    risks = ctx.all_risks
    if not risks:
        return {
            "no_data": True, "kpis": [],
            "posture": {"status": "No Data", "trend": "Stable", "confidence": "Low"},
            "bullets": [
                "No risks were found for the selected date range. "
                "Try widening the filter or verify that risks have been added to the register."
            ],
        }

    exposure = compute_exposure_index(ctx)
    snapshot = compute_risk_snapshot(ctx)
    krc      = compute_key_risk_changes(ctx)

    # Snapshot delta from stored monthly snapshots
    prev_exposure: int | None = None
    prev_high:     int | None = None
    has_snapshot = False

    if len(ctx.snapshots) >= 2:
        prev_snap    = ctx.snapshots[-2]
        prev_avg_res  = _to_float(prev_snap.avg_residual)  # type: ignore[arg-type]
        prev_exposure = min(100, round((prev_avg_res / _residual_max(ctx.matrix_config)) * 100))
        # Compare only against a snapshot counted on the rated band (migration 085).
        # Older rows counted on the inherent band and would show a false drop.
        _hrc          = prev_snap.high_risk_count
        if str(prev_snap.high_risk_basis or "") == RATED_BASIS and _hrc is not None:
            prev_high = int(_hrc)  # type: ignore[arg-type]
        has_snapshot  = True

    dir_score: str | None = None
    dir_high:  str | None = None
    if prev_exposure is not None:
        dir_score = "down" if exposure["score"] < prev_exposure else "up" if exposure["score"] > prev_exposure else "stable"
    if prev_high is not None:
        dir_high = "down" if snapshot["high_count"] < prev_high else "up" if snapshot["high_count"] > prev_high else "stable"

    # Health direction is inverted (down score = up health)
    dir_health: str | None = None
    if dir_score == "down":
        dir_health = "up"
    elif dir_score == "up":
        dir_health = "down"
    elif dir_score == "stable":
        dir_health = "stable"

    # Control Strength: average rated control effectiveness on the workspace scale,
    # as 0 to 100 via ce_avg_pct. Not assessed (null) is excluded; 0 is included.
    _ce_scale      = int(ctx.matrix_config.ce_scale) if ctx.matrix_config is not None else 5  # type: ignore[arg-type]
    _ctrl_vals     = [r.control_effectiveness for r in risks if r.control_effectiveness is not None]
    _ctrl_strength = round(ce_avg_pct(sum(_ctrl_vals) / len(_ctrl_vals), _ce_scale)) if _ctrl_vals else 0
    _ctrl_color    = (
        "#10b981" if _ctrl_strength >= 75 else
        "#f59e0b" if _ctrl_strength >= 50 else
        "#ef4444"
    )

    kpis = [
        {"label": "Risk Health",      "value": exposure["health"],       "unit": "/100", "color": exposure["health_color"], "direction": dir_health, "prev": None},
        {"label": "Exposure Index",   "value": exposure["score"],        "unit": "/100", "color": "#1F2854",                "direction": dir_score,  "prev": prev_exposure},
        {"label": "Total Risks",      "value": snapshot["total"],        "unit": "",     "color": "#1F2854",                "direction": None,       "prev": None},
        {"label": "High Risks",       "value": snapshot["high_count"],   "unit": "",     "color": "#ef4444",                "direction": dir_high,   "prev": prev_high},
        {"label": "Control Strength", "value": _ctrl_strength,           "unit": "%",    "color": _ctrl_color,              "direction": None,       "prev": None},
        {"label": "Avg Residual",     "value": snapshot["avg_residual"], "unit": f"/{snapshot['residual_max']}",     "color": "#64748b",                "direction": None,       "prev": None},
    ]

    trend_dir = (
        "Improving" if dir_score == "down" else
        "Worsening" if dir_score == "up"   else
        "Stable"
    )
    posture = {
        "status":     exposure["label"],
        "trend":      trend_dir,
        "confidence": "High" if has_snapshot else "Medium",
    }

    bullets: list[str] = []
    if prev_exposure is not None:
        if exposure["score"] < prev_exposure:
            bullets.append(
                "Risk controls are demonstrating measurable effectiveness this period, "
                "creating a window to consolidate gains and raise the baseline before the next review cycle."
            )
        elif exposure["score"] > prev_exposure:
            bullets.append(
                "The organisation's risk exposure has worsened this period, indicating that current controls "
                "are not keeping pace with emerging threats. Leadership intervention is needed to prevent further deterioration."
            )

    if (krc.get("new_high_risks") or 0) > 0:
        bullets.append(
            "Risks have escalated into elevated risk bands this period. Without prompt owner engagement "
            "and control reinforcement, these exposures risk becoming board-level concerns."
        )

    cat_map: dict[str, int] = {}
    for r in risks:
        cat_map[r.category] = cat_map.get(r.category, 0) + 1
    top_cat = sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
    if top_cat:
        name = top_cat[0][0]
        bullets.append(
            f"{name} carries the deepest concentration of risk in the register. "
            "A systemic weakness in this area could amplify losses across multiple strategic objectives "
            "if not structurally addressed."
        )

    if snapshot["high_count"] > 0 and snapshot["total"] > 0 and (snapshot["high_count"] / snapshot["total"]) > 0.3:
        bullets.append(
            f"A significant share of active risks are rated {_elevated_phrase(ctx.matrix_config)}, signalling that existing controls "
            "are insufficient to protect the organisation's strategic objectives. Structured remediation is required this period."
        )

    if not bullets:
        bullets.append(
            "Risk posture is stable this period. Leadership should use this window to stress-test existing "
            "controls against forward-looking scenarios before conditions change."
        )

    return {
        "kpis":          kpis,
        "posture":       posture,
        "bullets":       bullets,
        "prev_exposure": prev_exposure,
        "has_snapshot":  has_snapshot,
    }


def compute_key_risk_movements(ctx: ReportContext) -> dict:
    empty = {
        "has_data": False,
        "escalations": [], "reductions": [], "new_risks": [], "removed_risks": [],
        "prev_month_label": "", "curr_month_label": "",
        "narrative": (
            "Risk movement data is not yet available. "
            "Capture the risk history snapshot for at least two months to enable movement tracking."
        ),
    }

    snaps = ctx.snapshots
    if len(snaps) < 2:
        return empty

    # Key risk movements require level history storage that extends beyond the current
    # risk_history schema (residual_score only). Return has_data: False until a dedicated
    # level-change history table is added in a future phase.
    return empty


def compute_methodology(ctx: ReportContext) -> dict:
    """Residual model evidence and report evidence basis for the methodology block."""
    from app.services.report_facts import build_facts
    facts = build_facts(ctx)
    return {
        "snapshot_count":          facts.snapshot_count,
        "allow_trends":            facts.allow_trends,
        "allow_percentages":       facts.allow_percentages,
        "incidents_enabled":       facts.incidents_enabled,
        "active_risks":            facts.counts["active"],
        "residual_matches_engine": facts.residual_model_matches_engine(),
        "supplied_is_subtractive": facts.supplied_model_is_subtractive(),
        "avg_residual":            facts.scores["avg_residual"],
        "avg_residual_pulse":      facts.scores["avg_residual_pulse"],
        "ce_scale":                facts.scores["ce_scale"],
        "pulse_residuals":         facts.pulse_residuals(),
        "controls_untested":       facts.assurance["controls_untested"],
        "unasserted":              facts.assurance["unasserted"],
    }


def compute_risk_heat_map(ctx: ReportContext) -> dict:
    """Likelihood × Impact heat map with actual risk placements.
    Risks without both likelihood and impact_score are counted as unplaced."""
    mc      = ctx.matrix_config
    l_scale = int(mc.likelihood_scale) if mc else 5  # type: ignore[arg-type]
    i_scale = int(mc.impact_scale)     if mc else 5  # type: ignore[arg-type]

    def _band_index(sev: int) -> int:
        if mc:
            if sev >= int(mc.band_extreme_min  or 21): return 5  # type: ignore[arg-type]
            if sev >= int(mc.band_critical_min or 17): return 4  # type: ignore[arg-type]
            if sev >= int(mc.band_high_min     or 10): return 3  # type: ignore[arg-type]
            if sev >= int(mc.band_medium_min   or  5): return 2  # type: ignore[arg-type]
            return 1
        if sev >= 21: return 5
        if sev >= 17: return 4
        if sev >= 10: return 3
        if sev >= 5:  return 2
        return 1

    cell_risks: dict[tuple[int, int], list[dict]] = {}
    unplaced = 0
    for r in ctx.all_risks:
        l, i = r.likelihood, r.impact_score
        if l < 1 or i < 1 or l > l_scale or i > i_scale:
            unplaced += 1
            continue
        key = (l, i)
        if key not in cell_risks:
            cell_risks[key] = []
        cell_risks[key].append({
            "id":       r.id,
            "short_id": r.id[:8] if len(r.id) > 8 else r.id,
            "category": r.category,
        })

    # Grid rows: highest likelihood at top
    grid: list[list[dict]] = []
    for l in range(l_scale, 0, -1):
        row: list[dict] = []
        for i in range(1, i_scale + 1):
            sev = l * i
            row.append({
                "likelihood": l,
                "impact":     i,
                "severity":   sev,
                "band_index": _band_index(sev),
                "risks":      cell_risks.get((l, i), []),
            })
        grid.append(row)

    return {
        "grid":             grid,
        "likelihood_scale": l_scale,
        "impact_scale":     i_scale,
        "band_labels":      _band_labels(mc),
        "total_placed":     sum(len(v) for v in cell_risks.values()),
        "unplaced":         unplaced,
        "active_risks":     len(ctx.all_risks),
    }


# ── Risk & incident correlation ───────────────────────────────────────────────
# Mirrors dashboard._intel rule for rule, so the PDF and the dashboard classify
# the same way:
#   - an incident is linked when linked_risk_id names a live risk;
#   - a link to a risk that no longer exists is neither linked nor unlinked;
#   - an incident category is covered when covering_risk_categories() maps it to
#     a risk category that holds at least one risk;
#   - a materialised risk is contradicted per risk_status.is_contradicted().
# Difference by design: the report counts incidents reported in the report
# period; the dashboard counts all incidents. Risks are always the full register.

CORRELATION_SMALL_N = 5    # below this many incidents the block is marked Indicative
CORRELATION_ROW_CAP = 15   # rows per PDF table; counts are always complete


def compute_risk_incident_correlation(ctx: ReportContext) -> dict:
    if not ctx.incidents_enabled:
        return _INCIDENT_SUPPRESSED

    from collections import defaultdict
    from app.services.lookup import covering_risk_categories
    from app.services.risk_status import is_contradicted, is_evidenced

    today     = date.today()
    risks     = ctx.all_risks
    incidents = ctx.incidents
    ce_scale  = int(ctx.matrix_config.ce_scale) if ctx.matrix_config is not None else 5  # type: ignore[arg-type]
    sev_rank  = ctx.severity_ranks or {}

    period = {
        "from": ctx.date_from.isoformat() if ctx.date_from else None,
        "to":   ctx.date_to.isoformat(),
    }
    base = {
        "period":          period,
        "risks_total":     len(risks),
        "incidents_total": len(incidents),
        "indicative":      len(incidents) < CORRELATION_SMALL_N,
    }
    if not incidents:
        return {
            **base,
            "no_data":   True,
            "narrative": "No incidents were reported in this period, so there is nothing to correlate "
                         "against the register.",
        }

    risk_by_id      = {r.id: r for r in risks}
    risk_categories = {r.raw_category or "Uncategorised" for r in risks}

    def _covering(inc_cat: str) -> list[str]:
        if ctx.incident_category_map is None:
            return []
        return [
            c for c in covering_risk_categories(inc_cat, ctx.incident_category_map, ctx.risk_category_lookup)
            if c in risk_categories
        ]

    # ── Linkage ──────────────────────────────────────────────────────────────
    linked_by_risk: dict[str, list[IncidentRow]] = defaultdict(list)
    unlinked: list[IncidentRow] = []
    for inc in incidents:
        link = (inc.linked_risk_id or "").strip()
        if not link:
            unlinked.append(inc)
        elif link in risk_by_id:
            linked_by_risk[link].append(inc)

    # ── Category coverage ────────────────────────────────────────────────────
    inc_cat_counts: dict[str, int] = defaultdict(int)
    for inc in incidents:
        inc_cat_counts[inc.category or "Other"] += 1
    # Without the category map, coverage is unknown. Report no blind spots
    # rather than flag every category as uncovered.
    uncovered = sorted(
        ((c, n) for c, n in inc_cat_counts.items() if not _covering(c)),
        key=lambda x: -x[1],
    ) if ctx.incident_category_map is not None else []

    # ── Materialised risks ───────────────────────────────────────────────────
    mat_rows: list[dict] = []
    for rid, incs in linked_by_risk.items():
        r = risk_by_id[rid]
        rating = r.control_effectiveness
        latest = max(incs, key=lambda i: i.reported_at or date.min)
        mat_rows.append({
            "risk_id":                  rid,
            "category":                 r.raw_category or r.category,
            "owner":                    r.owner or None,
            "residual":                 round(r.residual, 1),
            "control_rating":           rating,
            "contradicted":             bool(is_contradicted(rating, ce_scale, True)),
            "incident_count":           len(incs),
            "latest_incident_id":       latest.id,
            "latest_incident_severity": latest.severity or None,
        })
    mat_rows.sort(key=lambda m: (not m["contradicted"], -(m["residual"] or 0.0)))
    contradicted = sum(1 for m in mat_rows if m["contradicted"])

    # ── Unlinked incidents ───────────────────────────────────────────────────
    unl_rows: list[dict] = []
    for inc in unlinked:
        cov = _covering(inc.category or "Other")
        unl_rows.append({
            "incident_id": inc.id,
            "title":       inc.title or (inc.desc[:80] if inc.desc else None),
            "category":    inc.category or "Other",
            "severity":    inc.severity or None,
            "reported_at": inc.reported_at.isoformat() if inc.reported_at else None,
            "covered":     bool(cov) if ctx.incident_category_map is not None else None,
        })
    # Two stable sorts: newest first, then uncovered before covered and by severity rank.
    unl_rows.sort(key=lambda x: x["reported_at"] or "", reverse=True)
    unl_rows.sort(key=lambda x: (bool(x["covered"]), sev_rank.get(x["severity"] or "", len(sev_rank))))

    # ── Control evidence (register-wide, as on the dashboard card) ───────────
    rated = [r for r in risks if r.control_effectiveness is not None]
    evidenced = sum(
        1 for r in rated
        if is_evidenced(
            control_last_tested=r.control_last_tested,
            control_assertion_source=r.control_assertion_source,
            has_document=r.has_evidence_doc,
            today=today,
        )
    )

    # ── Deterministic narrative: association language only, never cause ────
    n_mat, n_inc, n_unl = len(mat_rows), len(incidents), len(unlinked)
    parts = [
        f"{n_mat} of {len(risks)} register risks had at least one incident linked to them in this period."
    ]
    if n_unl:
        parts.append(f"{n_unl} of {n_inc} incidents carry no link to a register risk.")
    if uncovered:
        k = len(uncovered)
        parts.append(
            f"Across all {n_inc} incidents, {k} incident {'category has' if k == 1 else 'categories have'} "
            "no covering risk category on the register."
        )
    if n_mat:
        parts.append(
            f"{contradicted} of {n_mat} materialised risks carry a high control-effectiveness rating, "
            "which the linked incidents call into question."
        )

    return {
        **base,
        "no_data": False,
        "materialised": {
            "count":          n_mat,
            "incident_count": sum(len(v) for v in linked_by_risk.values()),
            "ids":            [m["risk_id"] for m in mat_rows],
        },
        "unlinked": {
            "count":                n_unl,
            "uncovered_categories": [c for c, _ in uncovered],
            "uncovered_incidents":  sum(n for _, n in uncovered),
        },
        "controls": {
            "materialised": n_mat,
            "contradicted": contradicted,
            "rated":        len(rated),
            "evidenced":    evidenced,
        },
        "mapping_configured": ctx.incident_category_map is not None,
        "materialised_rows":  mat_rows[:CORRELATION_ROW_CAP],
        "unlinked_rows":      unl_rows[:CORRELATION_ROW_CAP],
        "rows_truncated":     len(mat_rows) > CORRELATION_ROW_CAP or len(unl_rows) > CORRELATION_ROW_CAP,
        "narrative":          " ".join(parts),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# PULSE UI SECTIONS (UI step 7): appetite breaches, decisions needed, control evidence
# Each reads the single definitions in services/risk_status.py, the same ones the
# register, Home and the brief use, so a report cannot disagree with them.
# ═══════════════════════════════════════════════════════════════════════════════

SECTION_ROW_CAP = 25


def _whole(v: float) -> int:
    """Whole-number display, half away from zero (Python round() rounds half to even)."""
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def _risk_name(r: RiskRow) -> str:
    """Short title, or the start of the description for risks logged before titles existed."""
    return r.title or r.desc[:80]


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def compute_appetite_breaches(ctx: ReportContext) -> dict:
    """Risks whose residual is above their category's appetite threshold, largest gap first."""
    risks = ctx.all_risks
    thresholds_configured = any(r.threshold is not None for r in risks)
    breaches = sorted(
        (r for r in risks if r.appetite_status == "Exceeds" and r.threshold is not None),
        key=lambda r: (-(r.residual - (r.threshold or 0.0)), -r.residual, r.id),
    )
    near = sum(1 for r in risks if r.appetite_status == "Near")
    rows = [
        {
            "id":          r.id,
            "title":       _risk_name(r),
            "category":    r.category,
            "owner":       r.owner or None,
            "level":       r.level,
            "level_index": r.level_index,
            "residual":    _whole(r.residual),
            "threshold":   _whole(r.threshold or 0.0),
            "over_by":     _whole(r.residual - (r.threshold or 0.0)),
        }
        for r in breaches[:SECTION_ROW_CAP]
    ]
    if not risks:
        narrative = "The register holds no active risks."
    elif not thresholds_configured:
        narrative = ("No appetite thresholds are set, so no risk can be measured against appetite. "
                     "Set them in Settings, Risk Appetite.")
    elif not breaches:
        narrative = "No risk is outside appetite."
        if near:
            narrative += f" {_plural(near, 'risk is', 'risks are')} near its threshold."
    else:
        narrative = (f"{_plural(len(breaches), 'risk sits', 'risks sit')} above the appetite threshold "
                     f"for its category.")
        if near:
            narrative += f" {_plural(near, 'more is', 'more are')} near the threshold."
    return {
        "thresholds_configured": thresholds_configured,
        "count":          len(breaches),
        "near_count":     near,
        "risks_total":    len(risks),
        "risks":          rows,
        "rows_truncated": len(breaches) > SECTION_ROW_CAP,
        "narrative":      narrative,
    }


def compute_decisions_needed(ctx: ReportContext) -> dict:
    """Risks that matter (elevated or outside appetite) with no recorded decision."""
    from app.services.risk_status import is_undecided

    undecided = [
        r for r in ctx.all_risks
        if is_undecided(
            is_elevated=r.is_elevated,
            appetite=(r.appetite_status or "").lower() or None,
            linked_decision=r.linked_decision,
            mitigation_status=r.mitigation_status,
        )
    ]
    undecided.sort(key=lambda r: (r.appetite_status != "Exceeds", -r.level_index, -r.residual, r.id))
    rows = [
        {
            "id":          r.id,
            "title":       _risk_name(r),
            "owner":       r.owner or None,
            "level":       r.level,
            "level_index": r.level_index,
            "residual":    _whole(r.residual),
            "reason":      "Outside appetite" if r.appetite_status == "Exceeds" else f"{r.level or 'Elevated'} band",
        }
        for r in undecided[:SECTION_ROW_CAP]
    ]
    if not ctx.all_risks:
        narrative = "The register holds no active risks."
    elif not undecided:
        narrative = "Every elevated or out-of-appetite risk has a recorded decision."
    else:
        narrative = (f"{_plural(len(undecided), 'risk that is', 'risks that are')} elevated or outside appetite "
                     f"{'has' if len(undecided) == 1 else 'have'} no recorded decision: no linked decision "
                     f"and not accepted.")
    return {
        "count":          len(undecided),
        "risks_total":    len(ctx.all_risks),
        "risks":          rows,
        "rows_truncated": len(undecided) > SECTION_ROW_CAP,
        "narrative":      narrative,
    }


def compute_control_evidence(ctx: ReportContext) -> dict:
    """How many rated controls are evidenced, and which are not and why."""
    from app.services.risk_status import (
        ce_label, has_recent_test, is_contradicted, is_evidenced, is_independent,
    )

    today    = date.today()
    mc       = ctx.matrix_config
    ce_scale = int(mc.ce_scale) if mc is not None else 5  # type: ignore[arg-type]
    labels: dict[str, str] = dict(mc.ce_labels or {}) if mc is not None else {}  # type: ignore[arg-type]

    # Materialised: linked to an incident reported in the period (same rule as the correlation block).
    latest_inc: dict[str, IncidentRow] = {}
    if ctx.incidents_enabled:
        for inc in ctx.incidents:
            link = (inc.linked_risk_id or "").strip()
            if not link:
                continue
            prev = latest_inc.get(link)
            if prev is None or (inc.reported_at or date.min) > (prev.reported_at or date.min):
                latest_inc[link] = inc

    rated = [r for r in ctx.all_risks if r.control_effectiveness is not None]
    evidenced = 0
    contradicted = 0
    gaps: list[dict] = []
    for r in rated:
        ok  = is_evidenced(control_last_tested=r.control_last_tested,
                           control_assertion_source=r.control_assertion_source,
                           has_document=r.has_evidence_doc, today=today)
        inc = latest_inc.get(r.id)
        bad = is_contradicted(r.control_effectiveness, ce_scale, inc is not None)
        evidenced += 1 if ok else 0
        contradicted += 1 if bad else 0
        if ok and not bad:
            continue
        reasons: list[str] = []
        if bad and inc is not None:
            reasons.append(f"Contradicted by {inc.id}")
        if not has_recent_test(r.control_last_tested, today):
            reasons.append("No test date" if r.control_last_tested is None else "Not tested in the last 12 months")
        if not is_independent(r.control_assertion_source):
            reasons.append("Self-assessed" if r.control_assertion_source.strip() else "No assertion source")
        if not r.has_evidence_doc:
            reasons.append("No evidence document")
        gaps.append({
            "id":           r.id,
            "title":        _risk_name(r),
            "owner":        r.owner or None,
            "rating":       ce_label(r.control_effectiveness, labels),
            "rating_level": r.control_effectiveness,
            "residual":     _whole(r.residual),
            "contradicted": bad,
            "reasons":      reasons,
        })
    gaps.sort(key=lambda g: (not g["contradicted"], -g["residual"], g["id"]))

    n = len(rated)
    if not ctx.all_risks:
        narrative = "The register holds no active risks."
    elif not n:
        narrative = "No control has been rated yet, so there is no control evidence to report."
    else:
        narrative = (f"{evidenced} of {n} rated controls are evidenced: tested in the last 12 months, "
                     f"asserted by someone other than the risk owner, and backed by a document on file.")
        if contradicted:
            narrative += (f" {_plural(contradicted, 'rating was', 'ratings were')} contradicted by an incident "
                          f"in the period.")
    return {
        "rated":          n,
        "unrated":        len(ctx.all_risks) - n,
        "evidenced":      evidenced,
        "contradicted":   contradicted,
        "ce_scale":       ce_scale,
        "gaps":           gaps[:SECTION_ROW_CAP],
        "rows_truncated": len(gaps) > SECTION_ROW_CAP,
        "narrative":      narrative,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK REGISTRY
# ═══════════════════════════════════════════════════════════════════════════════

BLOCK_REGISTRY: dict[str, Any] = {
    "exposure-index":      compute_exposure_index,
    "risk-snapshot":       compute_risk_snapshot,
    "key-risk-changes":    compute_key_risk_changes,
    "incident-stability":  compute_incident_stability,
    "ai-exec-summary":     compute_ai_exec_summary,
    "executive-commentary": compute_executive_commentary,
    "exposure-trend":      compute_exposure_trend,
    "residual-risk-trend": compute_residual_risk_trend,
    "risk-distribution":   compute_risk_distribution,
    "incident-trend":      compute_incident_trend,
    "top-risks":           compute_top_risks,
    "top-emerging-risks":  compute_top_emerging_risks,
    "major-incidents":     compute_major_incidents,
    "findings":            compute_findings,
    "recommendations":     compute_recommendations,
    "conclusion":          compute_conclusion,
    "risk-ownership":      compute_risk_ownership,
    "incident-analytics":  compute_incident_analytics,
    "executive-dashboard": compute_executive_dashboard,
    "methodology":         compute_methodology,
    "risk-heat-map":       compute_risk_heat_map,
    "risk-incident-correlation": compute_risk_incident_correlation,
    "appetite-breaches":   compute_appetite_breaches,
    "decisions-needed":    compute_decisions_needed,
    "control-evidence":    compute_control_evidence,
}


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

async def get_report_data(
    db: AsyncSession,
    tenant_id: UUID,
    blocks: list[str],
    date_from: date | None,
    date_to: date,
) -> dict:
    from app.services.report_facts import build_facts

    ctx   = await build_context(db, tenant_id, date_from, date_to)
    facts = build_facts(ctx)

    requested = blocks or list(BLOCK_REGISTRY.keys())
    block_data: dict[str, object] = {}
    errors:     dict[str, str]    = {}

    for key in requested:
        fn = BLOCK_REGISTRY.get(key)
        if not fn:
            errors[key] = f"Unknown block: {key}"
            continue
        try:
            block_data[key] = fn(ctx)
        except Exception as exc:
            logger.error("Block compute error [%s]: %s", key, exc, exc_info=True)
            errors[key] = str(exc)

    return {
        "block_data":  block_data,
        "errors":      errors,
        "facts_slice": facts.build_fact_slice(),
        "meta": {
            "generated_at":       datetime.now(timezone.utc).isoformat(),
            "date_from":          date_from.isoformat() if date_from else None,
            "date_to":            date_to.isoformat(),
            "risk_count":         len(ctx.risks),
            "incident_count":     len(ctx.incidents),
            "incidents_enabled":  ctx.incidents_enabled,
            "snapshot_count":     len(ctx.snapshots),
            "allow_trends":       facts.allow_trends,
            "allow_percentages":  facts.allow_percentages,
        },
    }


# ── Template helpers ──────────────────────────────────────────────────────────

async def list_templates(db: AsyncSession, tenant_id: UUID) -> list[dict]:
    from app.models.report_template import ReportTemplate
    result = await db.execute(
        select(ReportTemplate)
        .where(ReportTemplate.tenant_id == tenant_id)
        .order_by(ReportTemplate.updated_at.desc())
    )
    return [
        {
            "template_id": str(t.id),
            "name":        t.name,
            "description": t.description or "",
            "report_type": t.report_type or "",
            "blocks":      t.blocks or [],
            "settings":    t.settings or {},
            "is_default":  t.is_default,
            "created_by":  t.created_by or "",
            "updated_at":  t.updated_at.isoformat() if t.updated_at is not None else "",  # type: ignore[union-attr]
        }
        for t in result.scalars()
    ]


async def save_template(
    db: AsyncSession,
    tenant_id: UUID,
    payload: dict,
    created_by: str,
) -> dict:
    from app.models.report_template import ReportTemplate
    from datetime import datetime as dt

    tmpl = ReportTemplate(
        tenant_id=tenant_id,
        name=payload["name"],
        description=payload.get("description", ""),
        report_type=payload.get("report_type", ""),
        blocks=payload.get("blocks", []),
        settings=payload.get("settings", {}),
        is_default=False,
        created_by=created_by,
        updated_at=dt.now(timezone.utc),
    )
    db.add(tmpl)
    await db.flush()
    return {"template_id": str(tmpl.id)}


async def get_template(db: AsyncSession, tenant_id: UUID, template_id: str) -> dict | None:
    from app.models.report_template import ReportTemplate
    import uuid as uuid_mod
    try:
        uid = uuid_mod.UUID(template_id)
    except ValueError:
        return None
    result = await db.get(ReportTemplate, uid)
    if result is None or str(result.tenant_id) != str(tenant_id):
        return None
    return {
        "template_id": str(result.id),
        "name":        result.name,
        "description": result.description or "",
        "report_type": result.report_type or "",
        "blocks":      result.blocks or [],
        "settings":    result.settings or {},
        "is_default":  result.is_default,
        "created_by":  result.created_by or "",
        "updated_at":  result.updated_at.isoformat() if result.updated_at is not None else "",  # type: ignore[union-attr]
    }


async def delete_template(db: AsyncSession, tenant_id: UUID, template_id: str) -> bool:
    from app.models.report_template import ReportTemplate
    import uuid as uuid_mod
    try:
        uid = uuid_mod.UUID(template_id)
    except ValueError:
        return False
    tmpl = await db.get(ReportTemplate, uid)
    if tmpl is None or str(tmpl.tenant_id) != str(tenant_id):
        return False
    await db.delete(tmpl)
    await db.flush()
    return True


async def set_default_template(
    db: AsyncSession, tenant_id: UUID, template_id: str, report_type: str
) -> bool:
    from app.models.report_template import ReportTemplate
    import uuid as uuid_mod
    try:
        uid = uuid_mod.UUID(template_id)
    except ValueError:
        return False

    # Clear existing defaults of this report_type for this tenant
    existing = await db.execute(
        select(ReportTemplate).where(
            ReportTemplate.tenant_id == tenant_id,
            ReportTemplate.report_type == report_type,
            ReportTemplate.is_default.is_(True),
        )
    )
    for t in existing.scalars():
        t.is_default = False  # type: ignore[assignment]

    target = await db.get(ReportTemplate, uid)
    if target is None or str(target.tenant_id) != str(tenant_id):
        return False
    target.is_default = True  # type: ignore[assignment]
    await db.flush()
    return True


async def get_report_settings(db: AsyncSession, tenant_id: UUID) -> dict:
    from app.models.report_template import ReportSettings
    result = await db.execute(
        select(ReportSettings).where(ReportSettings.tenant_id == tenant_id)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return {}
    return dict(row.settings) if row.settings else {}  # type: ignore[arg-type]


async def save_report_settings(db: AsyncSession, tenant_id: UUID, settings: dict) -> None:
    from app.models.report_template import ReportSettings
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    stmt = (
        pg_insert(ReportSettings)
        .values(tenant_id=tenant_id, settings=settings)
        .on_conflict_do_update(
            index_elements=["tenant_id"],
            set_={"settings": settings},
        )
    )
    await db.execute(stmt)
    await db.flush()


# ── Draft helpers (UI step 7, migration 065) ──────────────────────────────────

def _clean_draft(payload: dict) -> dict:
    """Keep only known sections, once each, and AI text and review marks for those sections."""
    blocks = list(dict.fromkeys(b for b in payload.get("blocks", []) if b in BLOCK_REGISTRY))
    kept = set(blocks)
    ai_data = {k: v for k, v in (payload.get("ai_data") or {}).items() if k in kept and v}
    reviewed = [k for k in dict.fromkeys(payload.get("ai_reviewed") or []) if k in ai_data]
    return {**payload, "blocks": blocks, "ai_data": ai_data, "ai_reviewed": reviewed}


async def get_draft(db: AsyncSession, tenant_id: UUID, account_id: UUID) -> dict | None:
    from app.models.report_draft import ReportDraft
    result = await db.execute(
        select(ReportDraft).where(
            ReportDraft.tenant_id == tenant_id,
            ReportDraft.account_id == account_id,
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return {
        **_clean_draft(dict(row.payload or {})),  # type: ignore[arg-type]
        "updated_at": row.updated_at.isoformat() if row.updated_at is not None else "",  # type: ignore[union-attr]
    }


async def save_draft(db: AsyncSession, tenant_id: UUID, account_id: UUID, payload: dict) -> dict:
    """Upsert the caller's draft. A repeat save overwrites; it never creates a second row."""
    from app.models.report_draft import ReportDraft
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    clean = _clean_draft(payload)
    now = datetime.now(timezone.utc)
    stmt = (
        pg_insert(ReportDraft)
        .values(tenant_id=tenant_id, account_id=account_id, payload=clean, updated_at=now)
        .on_conflict_do_update(
            constraint="uq_report_drafts_tenant_account",
            set_={"payload": clean, "updated_at": now},
        )
    )
    await db.execute(stmt)
    await db.flush()
    return {**clean, "updated_at": now.isoformat()}


async def delete_draft(db: AsyncSession, tenant_id: UUID, account_id: UUID) -> bool:
    from app.models.report_draft import ReportDraft
    from sqlalchemy import delete
    result = await db.execute(
        delete(ReportDraft).where(
            ReportDraft.tenant_id == tenant_id,
            ReportDraft.account_id == account_id,
        )
    )
    await db.flush()
    return bool(result.rowcount)  # type: ignore[attr-defined]
