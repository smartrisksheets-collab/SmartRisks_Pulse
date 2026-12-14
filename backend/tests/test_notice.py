"""
backend/tests/test_notice.py

Pulse use notice: GET /me reports the account's accepted version and whether
the current one is still needed, POST /me/notice records it once (server time,
browser, Audit Log row in the active workspace), refuses an old version with
409, and an account with no workspace gets its Audit Log row in the first
workspace it creates.
"""

import asyncio
import os
import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import create_access_token
from app.schemas.user import CreateWorkspaceRequest
from app.services import onboarding as onboarding_svc
from app.services.profile import browser_label

CHROME_WIN = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
SAFARI_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
                 "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
EDGE_WIN = CHROME_WIN + " Edg/131.0.0.0"
FIREFOX_MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.5; rv:133.0) Gecko/20100101 Firefox/133.0"
CHROME_ANDROID = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")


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
    await engine.dispose()


async def _account(s: AsyncSession, tenant: str | None = None) -> tuple[uuid.UUID, str, dict]:
    """A fresh account. With tenant: an active member of it, token scoped to it."""
    acc = uuid.uuid4()
    email = f"notice-{acc.hex[:10]}@example.com"
    await s.execute(
        text("""
            INSERT INTO accounts (id, email, name, first_name, last_name, token_version, created_at, updated_at)
            VALUES (:id, :e, 'Ada Obi', 'Ada', 'Obi', 1, now(), now())
        """),
        {"id": str(acc), "e": email},
    )
    claims: dict = {"sub": str(acc), "email": email, "workspaces": []}
    if tenant:
        await s.execute(
            text("""
                INSERT INTO workspace_members (id, account_id, tenant_id, role, status, created_at, updated_at)
                VALUES (gen_random_uuid(), :a, :t, 'Analyst', 'ACTIVE', now(), now())
            """),
            {"a": str(acc), "t": tenant},
        )
        claims["active_tenant_id"] = tenant
    await s.commit()
    return acc, email, {"Authorization": f"Bearer {create_access_token(claims)}"}


async def _audit_rows(s: AsyncSession, acc: uuid.UUID) -> list:
    return list((await s.execute(
        text("SELECT tenant_id, user_email, action, module, summary FROM audit_logs "
             "WHERE record_id = :r AND action = 'NOTICE_ACCEPTED' ORDER BY created_at"),
        {"r": str(acc)},
    )).all())


async def _notice_row(s: AsyncSession, acc: uuid.UUID):
    return (await s.execute(
        text("SELECT notice_version, notice_accepted_at, notice_accepted_ua FROM accounts WHERE id = :id"),
        {"id": str(acc)},
    )).one()


# ── GET /me ───────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_existing_account_must_accept(client: AsyncClient, session: AsyncSession) -> None:
    _, _, h = await _account(session)
    d = (await client.get("/api/v1/me", headers=h)).json()["data"]
    assert d["notice_version"] is None and d["notice_accepted_at"] is None and d["notice_browser"] is None
    assert d["current_notice_version"] == settings.CURRENT_NOTICE_VERSION
    assert d["notice_required"] is True


# ── POST /me/notice ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_accept_records_once_with_audit_in_active_workspace(
    client: AsyncClient, session: AsyncSession, seed: dict,
) -> None:
    acc, email, h = await _account(session, seed["tenant_id"])
    v = settings.CURRENT_NOTICE_VERSION
    r = await client.post("/api/v1/me/notice", headers={**h, "User-Agent": CHROME_WIN}, json={"version": v})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert (d["notice_version"], d["notice_required"], d["notice_browser"]) == (v, False, "Chrome on Windows")
    assert d["notice_accepted_at"]

    row = await _notice_row(session, acc)
    assert row.notice_version == v and row.notice_accepted_ua == CHROME_WIN
    first_time = row.notice_accepted_at
    audit = await _audit_rows(session, acc)
    assert len(audit) == 1
    assert (str(audit[0].tenant_id), audit[0].user_email, audit[0].module) == (seed["tenant_id"], email, "Account")
    assert audit[0].summary == f"Accepted Pulse notice {v}"

    # A second tab accepts again: nothing changes, no second Audit Log row.
    r = await client.post("/api/v1/me/notice", headers={**h, "User-Agent": SAFARI_IPHONE}, json={"version": v})
    assert r.status_code == 200
    assert r.json()["data"]["notice_browser"] == "Chrome on Windows"
    session.expire_all()
    assert (await _notice_row(session, acc)).notice_accepted_at == first_time
    assert len(await _audit_rows(session, acc)) == 1

    # GET /me in the other tab now passes.
    assert (await client.get("/api/v1/me", headers=h)).json()["data"]["notice_required"] is False


@pytest.mark.asyncio
async def test_old_version_is_refused(client: AsyncClient, session: AsyncSession, seed: dict) -> None:
    acc, _, h = await _account(session, seed["tenant_id"])
    r = await client.post("/api/v1/me/notice", headers=h, json={"version": "0.9"})
    assert r.status_code == 409
    assert r.json()["data"] is None and "changed" in r.json()["error"]
    assert (await _notice_row(session, acc)).notice_version is None
    assert await _audit_rows(session, acc) == []


@pytest.mark.asyncio
async def test_version_bump_asks_again(
    client: AsyncClient, session: AsyncSession, seed: dict, monkeypatch: pytest.MonkeyPatch,
) -> None:
    acc, _, h = await _account(session, seed["tenant_id"])
    assert (await client.post("/api/v1/me/notice", headers=h, json={"version": "1.0"})).status_code == 200
    monkeypatch.setattr(settings, "CURRENT_NOTICE_VERSION", "1.1")
    d = (await client.get("/api/v1/me", headers=h)).json()["data"]
    assert (d["notice_version"], d["current_notice_version"], d["notice_required"]) == ("1.0", "1.1", True)
    assert (await client.post("/api/v1/me/notice", headers=h, json={"version": "1.0"})).status_code == 409
    r = await client.post("/api/v1/me/notice", headers=h, json={"version": "1.1"})
    assert r.status_code == 200 and r.json()["data"]["notice_required"] is False
    audit = await _audit_rows(session, acc)
    assert [a.summary for a in audit] == ["Accepted Pulse notice 1.0", "Accepted Pulse notice 1.1"]


@pytest.mark.asyncio
async def test_accept_needs_sign_in_and_a_valid_body(client: AsyncClient, session: AsyncSession) -> None:
    _, _, h = await _account(session)
    assert (await client.post("/api/v1/me/notice", json={"version": "1.0"})).status_code in (401, 403)
    assert (await client.post("/api/v1/me/notice", headers=h, json={})).status_code == 422
    assert (await client.post("/api/v1/me/notice", headers=h, json={"version": "x" * 17})).status_code == 422


@pytest.mark.asyncio
async def test_long_user_agent_is_cut(client: AsyncClient, session: AsyncSession) -> None:
    acc, _, h = await _account(session)
    r = await client.post("/api/v1/me/notice", headers={**h, "User-Agent": "A" * 2000},
                          json={"version": settings.CURRENT_NOTICE_VERSION})
    assert r.status_code == 200
    assert r.json()["data"]["notice_browser"] == "Unknown browser"
    assert len((await _notice_row(session, acc)).notice_accepted_ua) == 512


# ── Accepted before the first workspace ───────────────────────────────────────

@pytest.mark.asyncio
async def test_no_workspace_audit_goes_to_first_workspace_only(
    client: AsyncClient, session: AsyncSession,
) -> None:
    acc, email, h = await _account(session)
    r = await client.post("/api/v1/me/notice", headers=h, json={"version": settings.CURRENT_NOTICE_VERSION})
    assert r.status_code == 200
    assert await _audit_rows(session, acc) == []

    await session.execute(text("UPDATE accounts SET max_workspaces = 2 WHERE id = :id"), {"id": str(acc)})
    await session.commit()
    first = await onboarding_svc.create_workspace(session, acc, email, CreateWorkspaceRequest(name="First"))
    await session.commit()
    second = await onboarding_svc.create_workspace(session, acc, email, CreateWorkspaceRequest(name="Second"))
    await session.commit()

    audit = await _audit_rows(session, acc)
    assert len(audit) == 1 and str(audit[0].tenant_id) == str(first.id) != str(second.id)
    assert audit[0].summary.startswith(f"Accepted Pulse notice {settings.CURRENT_NOTICE_VERSION} on ")
    assert audit[0].summary.endswith("UTC, before this workspace was set up")


@pytest.mark.asyncio
async def test_first_workspace_without_acceptance_writes_no_notice_row(session: AsyncSession) -> None:
    acc, email, _ = await _account(session)
    await onboarding_svc.create_workspace(session, acc, email, CreateWorkspaceRequest(name="Plain"))
    await session.commit()
    assert await _audit_rows(session, acc) == []


# ── Browser label (plain tests after the async ones, D8) ──────────────────────

@pytest.mark.parametrize("ua,label", [
    (CHROME_WIN, "Chrome on Windows"),
    (EDGE_WIN, "Edge on Windows"),
    (SAFARI_IPHONE, "Safari on iOS"),
    (FIREFOX_MAC, "Firefox on macOS"),
    (CHROME_ANDROID, "Chrome on Android"),
    ("curl/8.5.0", "Unknown browser"),
    ("", None),
    (None, None),
])
def test_browser_label(ua: str | None, label: str | None) -> None:
    assert browser_label(ua) == label
