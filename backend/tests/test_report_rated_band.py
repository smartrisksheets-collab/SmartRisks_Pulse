"""
backend/tests/test_report_rated_band.py

Report Builder rates a risk on its residual band when controls are applied,
and on its stored inherent band otherwise (decision 2026-12-12). Each DB test
uses its own tenant, no matrix config (default 4-band 5x5).
"""

import os
import uuid

import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.services.report import (
    build_context, compute_ai_exec_summary, compute_decisions_needed,
    compute_risk_distribution, compute_risk_snapshot, compute_top_risks,
)
from app.services.report_facts import build_facts
from app.services.risk_status import has_controls_applied, rated_band
from datetime import date


# ── Pure rule ───────────────────────────────────────────────────────────────

def test_controls_applied_uses_residual_band() -> None:
    assert rated_band(level_index=3, level="High", residual=6.0, control_effectiveness=3, cfg=None) == (2, "Medium")
    assert rated_band(level_index=4, level="Critical", residual=4.0, control_effectiveness=4, cfg=None) == (1, "Low")


def test_no_controls_keeps_inherent() -> None:
    # Not assessed and 0 both leave the stored inherent band, even if residual disagrees.
    assert rated_band(level_index=3, level="High", residual=15.0, control_effectiveness=None, cfg=None) == (3, "High")
    assert rated_band(level_index=3, level="High", residual=15.0, control_effectiveness=0, cfg=None) == (3, "High")


def test_missing_residual_keeps_inherent() -> None:
    assert rated_band(level_index=4, level="Critical", residual=None, control_effectiveness=4, cfg=None) == (4, "Critical")


def test_missing_level_index_defaults_to_band_one() -> None:
    assert rated_band(level_index=None, level="", residual=None, control_effectiveness=None, cfg=None) == (1, "")


def test_has_controls_applied() -> None:
    assert has_controls_applied(None) is False
    assert has_controls_applied(0) is False
    assert has_controls_applied(1) is True


def test_residual_on_band_boundary() -> None:
    # Default bands: Medium starts at 5, High at 10. Fractional residual below a boundary stays below.
    assert rated_band(level_index=3, level="High", residual=4.99, control_effectiveness=2, cfg=None) == (1, "Low")
    assert rated_band(level_index=3, level="High", residual=10.0, control_effectiveness=1, cfg=None) == (3, "High")


# ── Report surfaces over a real register ────────────────────────────────────

@pytest_asyncio.fixture
async def session(seed):
    engine = create_async_engine(os.environ["DATABASE_URL"], echo=False)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        yield s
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
                :id, 'Rated Band Test', 'Technology', 'TRIAL', CURRENT_DATE, false,
                1000, 25, ARRAY['risk'], '$', :created_by, now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    return tid


async def _risk(s: AsyncSession, tid: uuid.UUID, rid: str, sev: int, lvl: str, idx: int,
                elev: bool, ce: int | None, residual: float) -> None:
    await s.execute(
        text("""
            INSERT INTO risks (id, tenant_id, description, category, owner, severity, level,
                               level_index, is_elevated, control_effectiveness, residual)
            VALUES (:id, :t, 'd', 'Compliance', 'Owner', :sev, :lvl, :idx, :elev, :ce, :res)
        """),
        {"id": rid, "t": str(tid), "sev": sev, "lvl": lvl, "idx": idx, "elev": elev, "ce": ce, "res": residual},
    )


async def test_controlled_high_risks_not_reported_as_high(session: AsyncSession, seed: dict) -> None:
    # Mirrors the partner screenshot: inherent High/Critical, controls bring residual to 3 to 6.
    tid = await _tenant(session, seed)
    await _risk(session, tid, "R-1", 15, "High", 3, True, 3, 6.0)
    await _risk(session, tid, "R-2", 20, "Critical", 4, True, 4, 4.0)
    await _risk(session, tid, "R-3", 15, "High", 3, True, 4, 3.0)
    # No controls assessed: stays High on inherent.
    await _risk(session, tid, "R-4", 12, "High", 3, True, None, 12.0)
    await session.commit()

    ctx = await build_context(session, tid, None, date.today())
    rows = {r.id: r for r in ctx.all_risks}
    assert (rows["R-1"].level, rows["R-1"].level_index, rows["R-1"].is_elevated) == ("Medium", 2, False)
    assert (rows["R-2"].level, rows["R-2"].is_elevated) == ("Low", False)
    assert (rows["R-4"].level, rows["R-4"].is_elevated) == ("High", True)
    assert (rows["R-2"].inherent_level, rows["R-2"].inherent_level_index, rows["R-2"].inherent_elevated) == ("Critical", 4, True)

    snap = compute_risk_snapshot(ctx)
    assert snap["high_count"] == 1

    summary = " ".join(compute_ai_exec_summary(ctx)["paragraphs"])
    assert "1 risk is rated High or Critical" in summary

    dist = compute_risk_distribution(ctx)
    assert dist["by_level"] == {"Medium": 1, "Low": 2, "High": 1}

    assert [r["id"] for r in compute_top_risks(ctx)["risks"]] == ["R-4"]
    assert [r["id"] for r in compute_decisions_needed(ctx)["risks"]] == ["R-4"]

    facts = build_facts(ctx).build_fact_slice()
    assert facts["counts"]["elevated"] == 1
    assert facts["counts"]["inherent_elevated"] == 4


async def test_empty_register(session: AsyncSession, seed: dict) -> None:
    tid = await _tenant(session, seed)
    await session.commit()
    ctx = await build_context(session, tid, None, date.today())
    assert ctx.all_risks == []
    assert compute_risk_snapshot(ctx)["high_count"] == 0


# ── Dashboard KPIs and monthly snapshots (decision 2026-12-12) ──────────────

async def test_dashboard_and_snapshot_count_on_rated_band(session: AsyncSession, seed: dict) -> None:
    from app.services.snapshot import RATED_BASIS, compute_live_kpis, count_rated_elevated

    tid = await _tenant(session, seed)
    await _risk(session, tid, "R-1", 15, "High", 3, True, 3, 6.0)
    await _risk(session, tid, "R-2", 12, "High", 3, True, None, 12.0)
    await session.commit()

    assert await count_rated_elevated(session, tid) == 1
    kpis = await compute_live_kpis(session, tid)
    assert (kpis["high_risk_count"], kpis["high_risk_basis"]) == (1, RATED_BASIS)


def test_snapshot_delta_skips_high_count_across_rules() -> None:
    from app.services.snapshot import _build_delta_obj

    old  = {"month_key": "2026-11", "high_risk_count": 7, "high_risk_basis": "inherent", "total_risks": 13}
    prev = {"month_key": "2026-11", "high_risk_count": 2, "high_risk_basis": "rated", "total_risks": 13}
    curr = {"month_key": "2026-12", "high_risk_count": 1, "high_risk_basis": "rated", "total_risks": 13}
    assert _build_delta_obj(old, curr).high_risk_count is None
    assert _build_delta_obj(prev, curr).high_risk_count == -50.0
