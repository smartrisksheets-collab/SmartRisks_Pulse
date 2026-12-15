# app/services/lookup.py

import uuid
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import delete as sa_delete, func, select, update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.models.incident import Incident
from app.models.lookup import Lookup
from app.models.owner_request import OwnerEmailBounce
from app.models.risk import Risk
from app.schemas.lookup import LookupResponse, LookupPatch

# Mirrors GAS LOOKUP_DEFAULTS exactly
_DEFAULTS: dict[str, list[str]] = {
    'category':          ['Strategic', 'Operational', 'Financial', 'Compliance', 'Reputational', 'Technical'],
    'treatment':         ['Mitigate', 'Avoid', 'Transfer', 'Accept'],
    'risk_owner':        [],
    'incident_category': ['Cybersecurity', 'IT Operations', 'Physical Security', 'Data Protection', 'Compliance', 'Other'],
    'incident_severity': ['Low', 'Medium', 'High', 'Very High'],
    'business_unit':     [],
}


async def _get_or_create(db: AsyncSession, tenant_id: UUID) -> Lookup:
    result = await db.execute(
        select(Lookup).where(Lookup.tenant_id == tenant_id)
    )
    row = result.scalar_one_or_none()

    if row is None:
        row = Lookup(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            category=_DEFAULTS['category'],
            treatment=_DEFAULTS['treatment'],
            risk_owner=_DEFAULTS['risk_owner'],
            incident_category=_DEFAULTS['incident_category'],
            incident_severity=_DEFAULTS['incident_severity'],
            business_unit=_DEFAULTS['business_unit'],
        )
        db.add(row)
        await db.flush()
        await db.refresh(row)

    return row


def _effective_list(field: str, val: object) -> list[str]:
    """Stored list, or the default when the stored list is null or empty."""
    if isinstance(val, list) and val:
        return [str(v) for v in val]
    return list(_DEFAULTS.get(field, []))


def _clean_map(
    raw: object,
    incident_categories: list[str],
    risk_categories: list[str],
) -> dict[str, list[str]]:
    """Drop keys and values that no longer exist in the lookup lists."""
    if not isinstance(raw, dict):
        return {}
    inc_set = set(incident_categories)
    risk_set = set(risk_categories)
    cleaned: dict[str, list[str]] = {}
    for key, values in raw.items():
        if key not in inc_set or not isinstance(values, list):
            continue
        kept: list[str] = []
        for v in values:
            if isinstance(v, str) and v in risk_set and v not in kept:
                kept.append(v)
        cleaned[key] = kept
    return cleaned


def _validate_map(
    mapping: dict[str, list[str]],
    incident_categories: list[str],
    risk_categories: list[str],
) -> None:
    unknown_keys = sorted(k for k in mapping if k not in incident_categories)
    unknown_vals = sorted({v for vals in mapping.values() for v in vals if v not in risk_categories})
    if unknown_keys or unknown_vals:
        parts: list[str] = []
        if unknown_keys:
            parts.append(f"unknown incident categories: {', '.join(unknown_keys)}")
        if unknown_vals:
            parts.append(f"unknown risk categories: {', '.join(unknown_vals)}")
        raise ValidationError("Category mapping has " + "; ".join(parts) + ".")


def clean_owner_email(value: str | None) -> str | None:
    """Trimmed, lowercased email, None when blank. Raises ValueError when not a valid address."""
    raw = str(value or '').strip()
    if not raw:
        return None
    try:
        checked = validate_email(raw, check_deliverability=False)
    except EmailNotValidError as exc:
        raise ValueError(str(exc)) from exc
    return str(checked.normalized).lower()


def _clean_emails(raw: object, owners: list[str]) -> dict[str, str]:
    """Keep only emails for owners still on the list. Never raises: stored data is trusted as saved."""
    if not isinstance(raw, dict):
        return {}
    kept = set(owners)
    return {
        str(k): str(v) for k, v in raw.items()
        if k in kept and isinstance(v, str) and v.strip()
    }


def saved_owner_emails(row: Lookup | None) -> dict[str, str]:
    """Owner emails saved for owners still on the list. Setup status reads this."""
    if row is None:
        return {}
    return _clean_emails(row.risk_owner_emails, _effective_list('risk_owner', row.risk_owner))


def _validate_emails(emails: dict[str, str], owners: list[str]) -> dict[str, str]:
    """Normalise a patch of owner emails. Blank drops the email. Unknown owners and bad addresses are rejected."""
    unknown = sorted(k for k in emails if k not in owners)
    if unknown:
        raise ValidationError("Owner emails name owners not on the list: " + ", ".join(unknown) + ".")
    out: dict[str, str] = {}
    bad: list[str] = []
    for owner, value in emails.items():
        try:
            email = clean_owner_email(value)
        except ValueError:
            bad.append(owner)
            continue
        if email is not None:
            out[owner] = email
    if bad:
        raise ValidationError("Enter a valid email for: " + ", ".join(sorted(bad)) + ".")
    return out


def resolve_owner_email(
    record_email: str | None,
    owner: str | None,
    owner_emails: dict[str, str],
) -> str | None:
    """The one place an owner's email is decided for a risk or incident.

    A valid email typed on the record wins. Otherwise the owner list's email
    for that owner name. None when neither exists (owner unreachable).
    """
    try:
        own = clean_owner_email(record_email)
    except ValueError:
        own = None
    if own:
        return own
    name = str(owner or '').strip()
    return owner_emails.get(name) if name else None


async def owner_email_for(
    db: AsyncSession,
    tenant_id: UUID,
    record_email: str | None,
    owner: str | None,
) -> str | None:
    """resolve_owner_email with this workspace's owner list."""
    row = await _get_or_create(db, tenant_id)
    owners = _effective_list('risk_owner', row.risk_owner)
    return resolve_owner_email(record_email, owner, _clean_emails(row.risk_owner_emails, owners))


def covering_risk_categories(
    incident_category: str,
    category_map: dict[str, list[str]],
    risk_categories: list[str],
) -> list[str]:
    """Risk categories that cover an incident category.

    Explicit mapping wins, including an explicit empty list (a real gap).
    With no mapping entry, falls back to a case-insensitive same-name match.
    """
    if incident_category in category_map:
        return list(category_map[incident_category])
    target = incident_category.strip().lower()
    return [c for c in risk_categories if c.strip().lower() == target][:1]


def _merge_defaults(row: Lookup) -> LookupResponse:
    """Return defaults for any array that is null or empty in the DB."""
    risk_cats = _effective_list('category', row.category)
    inc_cats = _effective_list('incident_category', row.incident_category)
    owners = _effective_list('risk_owner', row.risk_owner)

    return LookupResponse(
        category=risk_cats,
        treatment=_effective_list('treatment', row.treatment),
        risk_owner=owners,
        incident_category=inc_cats,
        incident_severity=_effective_list('incident_severity', row.incident_severity),
        business_unit=_effective_list('business_unit', row.business_unit),
        incident_category_map=_clean_map(row.incident_category_map, inc_cats, risk_cats),
        risk_owner_emails=_clean_emails(row.risk_owner_emails, owners),
        updated_at=row.updated_at,                         # type: ignore[arg-type]
    )


_USAGE_MAP: dict[str, tuple[type, str]] = {
    "risk_owner":        (Risk,     "owner"),
    "category":          (Risk,     "category"),
    "treatment":         (Risk,     "treatment"),
    "incident_category": (Incident, "category"),
    "incident_severity": (Incident, "severity"),
}


async def _count_active(db: AsyncSession, tenant_id: UUID, Model: type, col: str, value: str) -> int:
    result = await db.execute(
        select(func.count())
        .where(Model.tenant_id == tenant_id)  # type: ignore[attr-defined]
        .where(getattr(Model, col) == value)
        .where(Model.deleted_at.is_(None))  # type: ignore[attr-defined]
    )
    return result.scalar() or 0


async def lookup_usage(
    db: AsyncSession, tenant_id: UUID, field: str, value: str
) -> dict[str, int]:
    """Active risks and incidents using a lookup value. An owner counts on
    risks (owner) and on incidents (assigned_to), since both lists read
    Dept/Risk Owner."""
    risks = 0
    incidents = 0
    if field in _USAGE_MAP:
        Model, col = _USAGE_MAP[field]
        n = await _count_active(db, tenant_id, Model, col, value)
        if Model is Incident:
            incidents = n
        else:
            risks = n
    if field == "risk_owner":
        incidents = await _count_active(db, tenant_id, Incident, "assigned_to", value)
    return {"count": risks + incidents, "risks": risks, "incidents": incidents}


async def ensure_category(db: AsyncSession, tenant_id: UUID, category: str) -> str:
    """Return the canonical spelling of category, appending it to the lookup
    array when new. Matches case-insensitively against the effective list so
    defaults are kept, not overwritten, when the stored list is empty."""
    normalised = category.strip()
    if not normalised:
        return normalised
    row = await _get_or_create(db, tenant_id)
    existing = _effective_list("category", row.category)
    for e in existing:
        if e.strip().lower() == normalised.lower():
            return e
    existing.append(normalised)
    row.category = existing  # type: ignore[assignment]
    await db.flush()
    return normalised


async def get_lookups(db: AsyncSession, tenant_id: UUID) -> LookupResponse:
    row = await _get_or_create(db, tenant_id)
    return _merge_defaults(row)


async def patch_lookups(
    db: AsyncSession,
    tenant_id: UUID,
    patch: LookupPatch,
) -> LookupResponse:
    row = await _get_or_create(db, tenant_id)

    patch_data = patch.model_dump(exclude_none=True)
    map_patch: dict[str, list[str]] | None = patch_data.pop('incident_category_map', None)
    emails_patch: dict[str, str] | None = patch_data.pop('risk_owner_emails', None)

    # Lists as they will stand after this patch, used to validate and prune the map
    final_inc = _effective_list('incident_category', patch_data.get('incident_category', row.incident_category))
    final_risk = _effective_list('category', patch_data.get('category', row.category))
    if map_patch is not None:
        _validate_map(map_patch, final_inc, final_risk)
    final_owners = _effective_list('risk_owner', patch_data.get('risk_owner', row.risk_owner))
    emails_clean = _validate_emails(emails_patch, final_owners) if emails_patch is not None else None

    # An owner still on an active risk or incident cannot be removed (hard
    # block). Enforced here as well as in Settings, so the API cannot bypass it.
    if 'risk_owner' in patch_data:
        kept = set(patch_data['risk_owner'])
        in_use: list[str] = []
        for val in sorted(set(row.risk_owner or []) - kept):
            usage = await lookup_usage(db, tenant_id, 'risk_owner', val)
            if usage['count'] > 0:
                in_use.append(f"{val} ({usage['risks']} risks, {usage['incidents']} incidents)")
        if in_use:
            raise ValidationError(
                "Reassign these owners before removing them: " + "; ".join(in_use) + "."
            )

    # Capture old values before overwriting
    old: dict[str, set[str]] = {
        f: set(getattr(row, f) or []) for f in _USAGE_MAP
    }

    for field, value in patch_data.items():
        setattr(row, field, value)

    # Cascade: null out removed values on risks and incidents
    for lookup_field, (Model, col) in _USAGE_MAP.items():
        if lookup_field not in patch_data:
            continue
        removed = old[lookup_field] - set(patch_data[lookup_field])
        for val in removed:
            await db.execute(
                sa_update(Model)
                .where(Model.tenant_id == tenant_id)  # type: ignore[arg-type]
                .where(getattr(Model, col) == val)
                .values({col: None})
            )

    map_source = map_patch if map_patch is not None else row.incident_category_map
    row.incident_category_map = _clean_map(map_source, final_inc, final_risk)  # type: ignore[assignment]

    # A patch replaces the whole email map; without one, emails of removed owners drop off.
    old_emails = _clean_emails(row.risk_owner_emails, final_owners)
    emails_source = emails_clean if emails_clean is not None else row.risk_owner_emails
    new_emails = _clean_emails(emails_source, final_owners)
    row.risk_owner_emails = new_emails  # type: ignore[assignment]

    # An address entered again for an owner gets another chance after a bounce report.
    entered = sorted({e for name, e in new_emails.items() if old_emails.get(name) != e})
    if entered:
        await db.execute(
            sa_delete(OwnerEmailBounce)
            .where(OwnerEmailBounce.tenant_id == tenant_id)
            .where(OwnerEmailBounce.email.in_(entered))
        )

    await db.flush()
    await db.refresh(row)
    return _merge_defaults(row)