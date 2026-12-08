"""
backend/tests/test_workspace_logo.py

The workspace list carries each workspace's logo, so the PIN page can show it
(2026-12-08). Before, the PIN page showed a fixed "SR" badge.
"""

import os

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def _set_logo(tenant_id: str, url: str | None) -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        await conn.execute(text("UPDATE tenants SET logo_url = :u WHERE id = :t"), {"u": url, "t": tenant_id})
    await engine.dispose()


@pytest.mark.asyncio
async def test_workspace_list_has_logo(client: AsyncClient, owner_headers: dict, seed: dict) -> None:
    await _set_logo(seed["tenant_id"], "https://cdn.example.com/l.png")
    try:
        r = await client.get("/api/v1/workspaces", headers=owner_headers)
        assert r.status_code == 200
        row = next(w for w in r.json()["data"] if w["id"] == seed["tenant_id"])
        assert row["logo_url"] == "https://cdn.example.com/l.png"
    finally:
        await _set_logo(seed["tenant_id"], None)
