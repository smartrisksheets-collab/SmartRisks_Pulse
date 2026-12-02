"""
backend/tests/test_ai_currency.py

Every AI prompt carries the workspace currency (2026-12-02). The incident panel
showed $ in a naira workspace because no prompt named the currency.
"""

import os
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.services import ai_incident
from app.services.settings import ai_system, get_ai_config


@pytest_asyncio.fixture
async def session(seed):
    engine = create_async_engine(os.environ["DATABASE_URL"], echo=False)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        yield s
    await engine.dispose()


def _fake_client(captured: list[str]) -> MagicMock:
    async def create(**kwargs):  # type: ignore[no-untyped-def]
        captured.append(kwargs["system"])
        return SimpleNamespace(content=[SimpleNamespace(text="Losses of ₦2,000,000 hit the credit book.")])
    client = MagicMock()
    client.messages.create = AsyncMock(side_effect=create)
    return client


async def _set_currency(s: AsyncSession, tenant_id: str, symbol: str) -> None:
    await s.execute(text("UPDATE tenants SET currency_symbol = :c WHERE id = :t"), {"c": symbol, "t": tenant_id})
    await s.commit()


async def test_config_reads_workspace_currency(session: AsyncSession, seed: dict) -> None:
    await _set_currency(session, seed["tenant_id"], "GH₵")
    try:
        cfg = await get_ai_config(session, uuid.UUID(seed["tenant_id"]))
        assert cfg["currency"] == "GH₵"
    finally:
        await _set_currency(session, seed["tenant_id"], "₦")


async def test_config_missing_tenant_falls_back_to_naira(session: AsyncSession) -> None:
    cfg = await get_ai_config(session, uuid.uuid4())
    assert cfg["currency"] == "₦"


async def test_incident_impact_prompt_uses_workspace_currency(session: AsyncSession, seed: dict) -> None:
    tid = seed["tenant_id"]
    inc_id = f"INC-CUR-{uuid.uuid4().hex[:6]}"
    await session.execute(text(
        "INSERT INTO incidents (id, tenant_id, description, category, severity, financial_impact) "
        "VALUES (:id, :t, 'Three loan customers defaulted', 'Credit', 'High', 5000000)"
    ), {"id": inc_id, "t": tid})
    await session.commit()
    captured: list[str] = []
    with patch.object(ai_incident, "get_client", return_value=_fake_client(captured)), \
         patch.object(ai_incident.settings, "ANTHROPIC_API_KEY", "sk-test"):
        res = await ai_incident.generate_impact(session, uuid.UUID(tid), inc_id, force=True)
        await session.commit()
    assert "₦" in captured[0]
    assert "Never use $" in captured[0]
    # Saved on the incident, so the panel shows it again on reopen.
    saved = (await session.execute(text("SELECT ai_impact FROM incidents WHERE id = :id"), {"id": inc_id})).scalar()
    assert saved == res.text


def test_ai_system_adds_currency_then_policy() -> None:
    cfg = {"currency": "₦", "policy": "Do not name people."}
    out = ai_system("BASE", cfg)  # type: ignore[arg-type]
    assert out.startswith("BASE")
    assert out.index("₦") < out.index("Workspace Policy:\nDo not name people.")


def test_ai_system_policy_override_and_blank() -> None:
    cfg = {"currency": "₦", "policy": "plain"}
    assert "Workspace Policy:\ncombined" in ai_system("B", cfg, "combined")  # type: ignore[arg-type]
    assert "Workspace Policy" not in ai_system("B", {"currency": "₦", "policy": ""})  # type: ignore[arg-type]
