"""
My profile: the signed-in account's name and photo.

Account level, not workspace level, so it needs a signed-in account only.
Names go through account_name so name, first_name and last_name stay in step.
The photo lives in the workspace-logos bucket under avatars/<account id>/;
the weekly orphan sweep keeps any file an account still points at.

Pulse use notice: one record per account (version, server time, browser).
settings.CURRENT_NOTICE_VERSION is the only definition of the current version.
"""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import DuplicateResourceError, ResourceNotFoundError, ValidationError
from app.models.account import Account
from app.models.audit_log import AuditLog
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.services.account_name import clean_name, set_account_name, split_full_name
from app.services.settings import _delete_logo_from_storage, upload_image


UA_MAX_LENGTH = 512

# Checked in order: Edge, Opera and Samsung also say "Chrome", Chrome also says "Safari".
_BROWSERS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("Edg/", "EdgA/", "EdgiOS/"), "Edge"),
    (("OPR/", "Opera"), "Opera"),
    (("SamsungBrowser/",), "Samsung Internet"),
    (("Firefox/", "FxiOS/"), "Firefox"),
    (("CriOS/", "Chrome/", "Chromium/"), "Chrome"),
    (("Safari/",), "Safari"),
)
# iPhone and iPad before Mac (they say "like Mac OS X"), Android before Linux.
_SYSTEMS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("Windows",), "Windows"),
    (("iPhone", "iPad", "iPod"), "iOS"),
    (("Android",), "Android"),
    (("CrOS",), "ChromeOS"),
    (("Macintosh", "Mac OS X"), "macOS"),
    (("Linux",), "Linux"),
)


def _first_match(ua: str, table: tuple[tuple[tuple[str, ...], str], ...]) -> str | None:
    for marks, label in table:
        if any(m in ua for m in marks):
            return label
    return None


def browser_label(user_agent: str | None) -> str | None:
    """'Chrome on Windows' from a user agent. None when nothing was recorded."""
    ua = (user_agent or "").strip()
    if not ua:
        return None
    browser = _first_match(ua, _BROWSERS)
    system = _first_match(ua, _SYSTEMS)
    if browser and system:
        return f"{browser} on {system}"
    return browser or system or "Unknown browser"


def notice_audit(tenant_id: UUID | str, email: str, acc: Account, before_setup: bool = False) -> AuditLog:
    """The Audit Log row for an accepted notice, written to one workspace."""
    summary = f"Accepted Pulse notice {acc.notice_version}"
    accepted = acc.notice_accepted_at
    if before_setup and accepted is not None:
        at = accepted.astimezone(timezone.utc)
        summary += (f" on {at.day} {at:%b %Y, %H:%M} UTC, before this workspace was set up")
    return AuditLog(
        tenant_id=tenant_id,
        user_email=email,
        action="NOTICE_ACCEPTED",
        module="Account",
        record_id=str(acc.id),
        summary=summary,
    )


async def _account(db: AsyncSession, account_id: UUID, lock: bool = False) -> Account:
    query = select(Account).where(Account.id == account_id)
    if lock:
        query = query.with_for_update()
    acc = (await db.execute(query)).scalar_one_or_none()
    if acc is None:
        raise ResourceNotFoundError("Account not found.")
    return acc


def _response(acc: Account) -> ProfileResponse:
    first = clean_name(acc.first_name)  # type: ignore[arg-type]
    last = clean_name(acc.last_name)  # type: ignore[arg-type]
    if not first and not last:
        # An account the 072 backfill has not reached yet.
        first, last = split_full_name(acc.name)  # type: ignore[arg-type]
    current = settings.CURRENT_NOTICE_VERSION
    accepted = str(acc.notice_version) if acc.notice_version is not None else None
    return ProfileResponse(
        first_name=first,
        last_name=last,
        email=str(acc.email),
        avatar_url=acc.avatar_url or None,  # type: ignore[arg-type]
        notice_version=accepted,
        notice_accepted_at=acc.notice_accepted_at,  # type: ignore[arg-type]
        notice_browser=browser_label(acc.notice_accepted_ua) if accepted else None,  # type: ignore[arg-type]
        current_notice_version=current,
        notice_required=accepted != current,
    )


async def get_profile(db: AsyncSession, account_id: UUID) -> ProfileResponse:
    return _response(await _account(db, account_id))


async def update_profile(db: AsyncSession, account_id: UUID, payload: ProfileUpdate) -> ProfileResponse:
    first = clean_name(payload.first_name)
    last = clean_name(payload.last_name)
    if not first:
        raise ValidationError("Enter your first name.")
    if not last:
        raise ValidationError("Enter your last name.")
    acc = await _account(db, account_id)
    set_account_name(acc, first, last)
    await db.flush()
    return _response(acc)


async def set_photo(db: AsyncSession, account_id: UUID, content: bytes) -> ProfileResponse:
    acc = await _account(db, account_id)
    old = acc.avatar_url
    acc.avatar_url = await upload_image(content, f"avatars/{account_id}", "Photo")  # type: ignore[assignment]
    await db.flush()
    if old:
        await _delete_logo_from_storage(str(old))
    return _response(acc)


async def remove_photo(db: AsyncSession, account_id: UUID) -> ProfileResponse:
    acc = await _account(db, account_id)
    old = acc.avatar_url
    acc.avatar_url = None  # type: ignore[assignment]
    await db.flush()
    if old:
        await _delete_logo_from_storage(str(old))
    return _response(acc)


async def accept_notice(
    db: AsyncSession,
    account_id: UUID,
    email: str,
    version: str,
    user_agent: str | None,
    tenant_id: str | None,
) -> ProfileResponse:
    """Record that the account accepted the current notice.

    An old version (an old open tab) is refused with 409. Accepting the current
    version again changes nothing, so two tabs never write two Audit Log rows
    (the account row is locked while this runs). The time is server time.
    The Audit Log row goes to the active workspace from the signed token; an
    account with no workspace yet gets its row when it creates one
    (onboarding.create_workspace).
    """
    current = settings.CURRENT_NOTICE_VERSION
    if version.strip() != current:
        raise DuplicateResourceError(
            "The Pulse notice has changed since this page opened. Refresh to read the new version."
        )
    acc = await _account(db, account_id, lock=True)
    if acc.notice_version is not None and str(acc.notice_version) == current:
        return _response(acc)
    acc.notice_version = current  # type: ignore[assignment]
    acc.notice_accepted_at = datetime.now(timezone.utc)  # type: ignore[assignment]
    acc.notice_accepted_ua = (user_agent or "").strip()[:UA_MAX_LENGTH] or None  # type: ignore[assignment]
    if tenant_id:
        db.add(notice_audit(tenant_id, email, acc))
    await db.flush()
    return _response(acc)
