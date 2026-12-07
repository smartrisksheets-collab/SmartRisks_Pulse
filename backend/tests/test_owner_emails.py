"""
backend/tests/test_owner_emails.py

Owner emails sit beside the Dept/Risk Owner names (lookups.risk_owner_emails).
Covers validation, normalising, pruning when an owner leaves the list, tenant
isolation, the resolver every owner email goes through, the PATCH envelope,
and the migration 078 backfill from existing risks.
"""

import os
import uuid
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import ValidationError
from app.db.migration_sql import split_sql
from app.schemas.lookup import LookupPatch
from app.schemas.risk import RiskCreate
from app.services import lookup as svc
from app.services import risk as risk_svc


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
                :id, 'Owner Email Test', 'Technology', 'TRIAL', CURRENT_DATE, false,
                1000, 5, ARRAY['risk','incident'], '$', :created_by, now(), now()
            )
        """),
        {"id": str(tid), "created_by": seed["account_id"]},
    )
    return tid


async def _with_owners(s: AsyncSession, seed: dict) -> uuid.UUID:
    tid = await _tenant(s, seed)
    await svc.patch_lookups(s, tid, LookupPatch(risk_owner=["Ada", "Head Credit", "Unused"]))
    return tid


@pytest.mark.asyncio
async def test_emails_saved_trimmed_and_lowercased(session: AsyncSession, seed: dict) -> None:
    tid = await _with_owners(session, seed)
    out = await svc.patch_lookups(session, tid, LookupPatch(
        risk_owner_emails={"Ada": "  Ada.Obi@Bank.NG ", "Head Credit": "", "Unused": "ada.obi@bank.ng"},
    ))
    # Blank drops the email; two owners may share one address.
    assert out.risk_owner_emails == {"Ada": "ada.obi@bank.ng", "Unused": "ada.obi@bank.ng"}
    again = await svc.get_lookups(session, tid)
    assert again.risk_owner_emails == out.risk_owner_emails
    await session.rollback()


@pytest.mark.asyncio
async def test_invalid_email_and_unknown_owner_rejected(session: AsyncSession, seed: dict) -> None:
    tid = await _with_owners(session, seed)
    with pytest.raises(ValidationError) as err:
        await svc.patch_lookups(session, tid, LookupPatch(risk_owner_emails={"Ada": "not-an-email"}))
    assert "Enter a valid email for: Ada." in str(err.value)
    with pytest.raises(ValidationError) as err:
        await svc.patch_lookups(session, tid, LookupPatch(risk_owner_emails={"Ghost": "g@x.com"}))
    assert "Ghost" in str(err.value)
    await session.rollback()


@pytest.mark.asyncio
async def test_removed_owner_loses_email(session: AsyncSession, seed: dict) -> None:
    tid = await _with_owners(session, seed)
    await svc.patch_lookups(session, tid, LookupPatch(
        risk_owner_emails={"Ada": "ada@x.com", "Unused": "u@x.com"},
    ))
    out = await svc.patch_lookups(session, tid, LookupPatch(risk_owner=["Ada", "Head Credit"]))
    assert out.risk_owner_emails == {"Ada": "ada@x.com"}
    # Lists and emails sent together: emails are checked against the new list.
    out = await svc.patch_lookups(session, tid, LookupPatch(
        risk_owner=["Ada", "Head Credit", "New Owner"],
        risk_owner_emails={"Ada": "ada@x.com", "New Owner": "new@x.com"},
    ))
    assert out.risk_owner_emails == {"Ada": "ada@x.com", "New Owner": "new@x.com"}
    # A patch without emails leaves them alone.
    out = await svc.patch_lookups(session, tid, LookupPatch(treatment=["Mitigate"]))
    assert out.risk_owner_emails == {"Ada": "ada@x.com", "New Owner": "new@x.com"}
    await session.rollback()


@pytest.mark.asyncio
async def test_emails_are_per_tenant(session: AsyncSession, seed: dict) -> None:
    a = await _with_owners(session, seed)
    b = await _with_owners(session, seed)
    await svc.patch_lookups(session, a, LookupPatch(risk_owner_emails={"Ada": "ada@a.com"}))
    assert (await svc.get_lookups(session, b)).risk_owner_emails == {}
    assert await svc.owner_email_for(session, b, None, "Ada") is None
    assert await svc.owner_email_for(session, a, None, "Ada") == "ada@a.com"
    await session.rollback()


def test_resolver_order() -> None:
    emails = {"Ada": "ada@x.com"}
    assert svc.resolve_owner_email("Own@X.com", "Ada", emails) == "own@x.com"
    assert svc.resolve_owner_email("broken", "Ada", emails) == "ada@x.com"
    assert svc.resolve_owner_email(None, " Ada ", emails) == "ada@x.com"
    assert svc.resolve_owner_email("", "Nobody", emails) is None
    assert svc.resolve_owner_email(None, None, emails) is None


@pytest.mark.asyncio
async def test_patch_endpoint_envelope(client: AsyncClient, owner_headers: dict) -> None:
    r = await client.patch(
        "/api/v1/lookups", json={"risk_owner_emails": {"Nobody listed": "x@y.com"}}, headers=owner_headers,
    )
    body = r.json()
    assert r.status_code in (400, 422)
    assert body["data"] is None and body["error"]
    r = await client.get("/api/v1/lookups", headers=owner_headers)
    assert r.status_code == 200
    assert isinstance(r.json()["data"]["risk_owner_emails"], dict)


@pytest.mark.asyncio
async def test_migration_backfill(session: AsyncSession, seed: dict) -> None:
    tid = await _with_owners(session, seed)
    for owner, email in (("Ada", "OLD@x.com"), ("Ada", "Ada.New@x.com"), ("Head Credit", "bad"), ("Unused", None)):
        await risk_svc.create_risk(session, tid, RiskCreate(
            category="Compliance", description="Late filings", owner=owner,
            treatment="Mitigate", likelihood=3, impact_score=3, owner_email=email,
        ), "a@x.com")
    # Latest risk for Ada wins; an email set by hand is never overwritten on rerun.
    await session.execute(text("UPDATE risks SET updated_at = now() + interval '1 hour' WHERE tenant_id = :t AND owner_email = 'Ada.New@x.com'"), {"t": str(tid)})
    sql = (Path(__file__).resolve().parents[1] / "alembic" / "versions" / "sql" / "078_owner_emails.sql").read_text()
    for stmt in split_sql(sql):
        if stmt.strip().upper() in ("BEGIN", "COMMIT"):
            continue
        await session.execute(text(stmt))
    got = (await svc.get_lookups(session, tid)).risk_owner_emails
    assert got == {"Ada": "ada.new@x.com"}
    await svc.patch_lookups(session, tid, LookupPatch(risk_owner_emails={"Ada": "chosen@x.com"}))
    for stmt in split_sql(sql):
        if stmt.strip().upper() in ("BEGIN", "COMMIT"):
            continue
        await session.execute(text(stmt))
    assert (await svc.get_lookups(session, tid)).risk_owner_emails == {"Ada": "chosen@x.com"}
    await session.rollback()
