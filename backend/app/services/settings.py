# app/services/settings.py

import asyncio
import time
import uuid
from typing import TypedDict
from uuid import UUID

import httpx

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    PermissionDeniedError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.config import settings
from app.core.security import hash_pin
from app.models.notification_pref import NotificationPref
from app.models.tenant import Tenant
from app.services.brand import resolve_palette
from app.schemas.settings import (
    NotificationPrefResponse,
    NotificationPrefUpdate,
    PINSet,
    SettingsResponse,
    SettingsUpdate,
)

# ── defaults mirror GAS api_getWorkspaceSettings defaults ───────────────
_DEFAULTS: dict = {
    "organization": "",
    "framework": "ISO 31000",
    "timezone": "UTC",
    "date_format": "YYYY-MM-DD",
    "primary_color": "#01b88e",
    "accent_color": "#1F2854",
    "theme_mode": "light",
    "roles_default_role": "Analyst",
    "roles_access_mode": "internal",
    "perm_owner_risks": True,
    "perm_mgr_risks": True,
    "perm_analyst_risks": False,
    "perm_owner_inc": True,
    "perm_mgr_inc": True,
    "perm_analyst_inc": True,
    "perm_owner_ai": True,
    "perm_mgr_ai": True,
    "perm_analyst_ai": False,
    "perm_owner_print": True,
    "perm_mgr_print": True,
    "perm_analyst_print": True,
    "perm_owner_users": True,
    "perm_mgr_users": False,
    "perm_analyst_users": False,
    "ai_enabled": "on",
    "ai_model": "claude-sonnet-4-6",
    "ai_confidence": "balanced",
    "ai_auto_run": "no",
    "ai_policy": "",
    "ai_policy_industry": "",
    "ai_policy_tone": "",
    "ai_policy_sensitivity": "",
    "ai_policy_extra": "",
    "alert_high_threshold": 10,
    "alert_very_high_threshold": 17,
    "alert_incident_notify": "yes",
    "alert_resolved_notify": "no",
    "alert_recipients": "",
    "alert_digest": "off",
    "alert_digest_time": "09:00",
    "brief_enabled": "off",
    "brief_send_time": "08:00",
    "brief_recipients": "",
    "brief_weekly_enabled": True,
    "brief_monthly_enabled": True,
    "brief_quarterly_enabled": True,
    "brief_stale_threshold": 30,
    "brief_testing_interval": 90,
    "brief_outreach_cap": 5,
}


class AIConfig(TypedDict):
    enabled:            bool
    model:              str
    confidence:         str
    policy:             str
    policy_industry:    str
    policy_tone:        str
    policy_sensitivity: str
    policy_extra:       str
    auto_run:           bool
    currency:           str


async def get_ai_config(db: AsyncSession, tenant_id: UUID) -> AIConfig:
    """Read workspace AI settings from JSONB. Never raises. Falls back to defaults."""
    result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = result.scalar_one_or_none()
    ws: dict = dict(tenant.workspace_settings or {}) if tenant else {}  # type: ignore[arg-type]
    return {
        "enabled":            str(ws.get("ai_enabled",             "on"))  == "on",
        "model":              str(ws.get("ai_model",               "claude-sonnet-4-6")),
        "confidence":         str(ws.get("ai_confidence",          "balanced")),
        "policy":             str(ws.get("ai_policy",              "")),
        "policy_industry":    str(ws.get("ai_policy_industry",    "")),
        "policy_tone":        str(ws.get("ai_policy_tone",        "")),
        "policy_sensitivity": str(ws.get("ai_policy_sensitivity", "")),
        "policy_extra":       str(ws.get("ai_policy_extra",       "")),
        "auto_run":           str(ws.get("ai_auto_run",           "no"))  == "yes",
        "currency":           str(tenant.currency_symbol or "₦") if tenant else "₦",
    }


def ai_system(base: str, ai_cfg: AIConfig, policy: str | None = None) -> str:
    """System prompt for every AI call: its own rules, then the workspace currency, then the workspace policy.

    One place, so no AI surface falls back to the model's default of $. `policy` overrides the plain
    workspace policy for callers that combine several policy fields (reports).
    """
    cur = ai_cfg["currency"]
    parts = [
        base,
        f"Currency: every money amount in this workspace is in {cur}. Write amounts with {cur} only "
        f"(for example {cur}1,250,000). Never use $, USD or any other currency, and never convert amounts.",
    ]
    text = ai_cfg["policy"] if policy is None else policy
    if text:
        parts.append(f"Workspace Policy:\n{text}")
    return "\n\n".join(parts)


async def _get_tenant(db: AsyncSession, tenant_id: UUID) -> Tenant:
    result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = result.scalar_one_or_none()
    if tenant is None:
        raise ResourceNotFoundError("Workspace not found")
    return tenant


def _build_response(tenant: Tenant) -> SettingsResponse:
    ws: dict = dict(tenant.workspace_settings or {})  # type: ignore[arg-type]

    def _b(key: str) -> bool:
        return bool(ws.get(key, _DEFAULTS.get(key, False)))

    def _s(key: str) -> str:
        return str(ws.get(key, _DEFAULTS.get(key, "")))

    def _i(key: str) -> int:
        return int(ws.get(key, _DEFAULTS.get(key, 0)))

    return SettingsResponse(
        name=str(tenant.name or "SmartRisk"),
        organization=_s("organization"),
        industry=str(tenant.industry or ""),
        framework=str(tenant.framework) if tenant.framework is not None else _s("framework"),
        timezone=str(tenant.timezone) if tenant.timezone is not None else _s("timezone"),
        date_format=str(tenant.date_format) if tenant.date_format is not None else _s("date_format"),
        currency_symbol=str(tenant.currency_symbol or "₦"),
        logo_url=str(tenant.logo_url) if tenant.logo_url else None, # type: ignore
        primary_color=_s("primary_color"),
        accent_color=_s("accent_color"),
        theme_mode=_s("theme_mode"),
        brand=resolve_palette(ws).to_dict(),
        roles_default_role=_s("roles_default_role"),
        roles_access_mode=_s("roles_access_mode"),
        perm_owner_risks=_b("perm_owner_risks"),
        perm_mgr_risks=_b("perm_mgr_risks"),
        perm_analyst_risks=_b("perm_analyst_risks"),
        perm_owner_inc=_b("perm_owner_inc"),
        perm_mgr_inc=_b("perm_mgr_inc"),
        perm_analyst_inc=_b("perm_analyst_inc"),
        perm_owner_ai=_b("perm_owner_ai"),
        perm_mgr_ai=_b("perm_mgr_ai"),
        perm_analyst_ai=_b("perm_analyst_ai"),
        perm_owner_print=_b("perm_owner_print"),
        perm_mgr_print=_b("perm_mgr_print"),
        perm_analyst_print=_b("perm_analyst_print"),
        perm_owner_users=_b("perm_owner_users"),
        perm_mgr_users=_b("perm_mgr_users"),
        perm_analyst_users=_b("perm_analyst_users"),
        ai_enabled=_s("ai_enabled"),
        ai_model=_s("ai_model"),
        ai_confidence=_s("ai_confidence"),
        ai_auto_run=_s("ai_auto_run"),
        ai_policy=_s("ai_policy"),
        ai_policy_industry=_s("ai_policy_industry"),
        ai_policy_tone=_s("ai_policy_tone"),
        ai_policy_sensitivity=_s("ai_policy_sensitivity"),
        ai_policy_extra=_s("ai_policy_extra"),
        alert_high_threshold=_i("alert_high_threshold"),
        alert_very_high_threshold=_i("alert_very_high_threshold"),
        alert_incident_notify=_s("alert_incident_notify"),
        alert_resolved_notify=_s("alert_resolved_notify"),
        alert_recipients=_s("alert_recipients"),
        alert_digest=_s("alert_digest"),
        alert_digest_time=_s("alert_digest_time"),
        brief_enabled=_s("brief_enabled"),
        brief_send_time=_s("brief_send_time"),
        brief_recipients=_s("brief_recipients"),
        brief_weekly_enabled=_b("brief_weekly_enabled"),
        brief_monthly_enabled=_b("brief_monthly_enabled"),
        brief_quarterly_enabled=_b("brief_quarterly_enabled"),
        brief_stale_threshold=_i("brief_stale_threshold"),
        brief_testing_interval=_i("brief_testing_interval"),
        brief_outreach_cap=_i("brief_outreach_cap"),
        plan=str(tenant.plan),
        plan_expires_at=tenant.plan_expires_at,  # type: ignore[arg-type]
        modules=list(tenant.modules or []),  # type: ignore[arg-type]
        max_risks=int(tenant.max_risks or 1000),  # type: ignore[arg-type]
        max_users=int(tenant.max_users or settings.MAX_USERS),  # type: ignore[arg-type]
        has_pin=bool(tenant.pin_hash),
    )


async def _delete_logo_from_storage(logo_url: str) -> None:
    prefix = f"{settings.SUPABASE_URL}/storage/v1/object/public/workspace-logos/"
    if not logo_url.startswith(prefix):
        return
    path = logo_url[len(prefix):]
    url = f"{settings.SUPABASE_URL}/storage/v1/object/workspace-logos/{path}"
    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_KEY,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.delete(url, headers=headers)
    except Exception:
        pass  # best-effort, never block the upload


LOGO_MAX_BYTES = 2 * 1024 * 1024
_LOGO_EXT: dict[str, str] = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def _sniff_logo_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def upload_logo(file_content: bytes, tenant_id: str) -> str:
    return await upload_image(file_content, f"logos/{tenant_id}", "Logo")


async def upload_image(file_content: bytes, folder: str, what: str) -> str:
    """Upload a PNG, JPEG or WebP (2 MB max) to the workspace-logos bucket
    under folder/ and return its public URL. Used for logos and profile photos."""
    if len(file_content) > LOGO_MAX_BYTES:
        raise ValidationError(f"{what} must be 2 MB or smaller.")
    content_type = _sniff_logo_type(file_content)
    if content_type is None:
        raise ValidationError(f"{what} must be a PNG, JPEG or WebP image.")
    path = f"{folder}/{int(time.time() * 1000)}_{uuid.uuid4().hex}.{_LOGO_EXT[content_type]}"
    url = f"{settings.SUPABASE_URL}/storage/v1/object/workspace-logos/{path}"
    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_KEY,
        "Content-Type": content_type,
        "x-upsert": "true",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, content=file_content, headers=headers)
        resp.raise_for_status()
    return f"{settings.SUPABASE_URL}/storage/v1/object/public/workspace-logos/{path}"


async def get_settings(db: AsyncSession, tenant_id: UUID) -> SettingsResponse:
    tenant = await _get_tenant(db, tenant_id)
    return _build_response(tenant)


async def update_settings(
    db: AsyncSession, tenant_id: UUID, payload: SettingsUpdate
) -> SettingsResponse:
    tenant = await _get_tenant(db, tenant_id)

    # --- update top-level columns if provided ---
    updates = payload.model_dump(exclude_none=True)

    if "name" in updates:
        name = str(updates.pop("name")).strip()
        if not name:
            raise ValidationError("Workspace name is required")
        tenant.name = name  # type: ignore[assignment]

    if "industry" in updates:
        tenant.industry = str(updates.pop("industry"))  # type: ignore[assignment]

    if "framework" in updates:
        tenant.framework = str(updates.pop("framework"))  # type: ignore[assignment]

    if "timezone" in updates:
        tenant.timezone = str(updates.pop("timezone"))  # type: ignore[assignment]

    if "date_format" in updates:
        tenant.date_format = str(updates.pop("date_format"))  # type: ignore[assignment]

    if "currency_symbol" in updates:
        tenant.currency_symbol = str(updates.pop("currency_symbol"))  # type: ignore[assignment]

    old_logo: str | None = None
    if "logo_url" in updates:
        new_logo = updates.pop("logo_url") or None
        current_logo = str(tenant.logo_url) if tenant.logo_url is not None else None
        if current_logo is not None and current_logo != new_logo:
            old_logo = current_logo
        tenant.logo_url = new_logo  # type: ignore[assignment]

    # --- merge remaining fields into workspace_settings JSONB ---
    if updates:
        existing: dict = dict(tenant.workspace_settings or {})  # type: ignore[arg-type]
        existing.update(updates)
        tenant.workspace_settings = existing  # type: ignore[assignment]
        # bump perm_version so the next token refresh picks up the new matrix
        if any(k.startswith("perm_") for k in updates):
            tenant.perm_version = int(tenant.perm_version or 1) + 1  # type: ignore[assignment]

    await db.flush()
    await db.refresh(tenant)
    if old_logo is not None:
        await _delete_logo_from_storage(old_logo)
    return _build_response(tenant)


async def _reset_member_pin_locks(db: AsyncSession, tenant_id: UUID) -> None:
    """A new or removed PIN starts every member's failed-attempt count afresh."""
    await db.execute(
        text("UPDATE workspace_members SET pin_attempts = 0, pin_locked_until = NULL WHERE tenant_id = :t"),
        {"t": str(tenant_id)},
    )


async def set_pin(
    db: AsyncSession, tenant_id: UUID, payload: PINSet
) -> dict:
    tenant = await _get_tenant(db, tenant_id)
    tenant.pin_hash = await asyncio.to_thread(hash_pin, payload.new_pin)  # type: ignore[assignment]
    await _reset_member_pin_locks(db, tenant_id)
    await db.flush()
    return {"has_pin": True}


async def remove_pin(db: AsyncSession, tenant_id: UUID, role: str) -> dict:
    if role != "Owner":
        raise PermissionDeniedError("Only the workspace Owner can remove the PIN")
    tenant = await _get_tenant(db, tenant_id)
    tenant.pin_hash = None  # type: ignore[assignment]
    await _reset_member_pin_locks(db, tenant_id)
    await db.flush()
    return {"has_pin": False}


# ── Notification prefs ───────────────────────────────────────────────────

async def _get_or_create_pref(
    db: AsyncSession, tenant_id: UUID, user_email: str
) -> NotificationPref:
    result = await db.execute(
        select(NotificationPref).where(
            NotificationPref.tenant_id == tenant_id,
            NotificationPref.user_email == user_email.lower(),
        )
    )
    pref = result.scalar_one_or_none()
    if pref is None:
        pref = NotificationPref(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_email=user_email.lower(),
            brief_frequency="daily",
            opted_out=False,
        )
        db.add(pref)
        await db.flush()
        await db.refresh(pref)
    return pref


async def get_notification_prefs(
    db: AsyncSession, tenant_id: UUID, user_email: str
) -> NotificationPrefResponse:
    pref = await _get_or_create_pref(db, tenant_id, user_email)
    return NotificationPrefResponse(
        brief_frequency=str(pref.brief_frequency or "daily"),
        opted_out=bool(pref.opted_out),
    )


async def update_notification_prefs(
    db: AsyncSession,
    tenant_id: UUID,
    user_email: str,
    payload: NotificationPrefUpdate,
) -> NotificationPrefResponse:
    pref = await _get_or_create_pref(db, tenant_id, user_email)
    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(pref, field, value)
    await db.flush()
    await db.refresh(pref)
    return NotificationPrefResponse(
        brief_frequency=str(pref.brief_frequency or "daily"),
        opted_out=bool(pref.opted_out),
    )