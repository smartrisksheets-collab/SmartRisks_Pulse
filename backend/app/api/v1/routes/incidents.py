# app/api/v1/routes/incidents.py

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from app.core.rate_limit import limiter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_active_tenant, require_module, require_permission
from app.schemas.incident import (
    IncidentCreate,
    IncidentUpdate,
    AIIncidentRequest,
    AIIncidentSuggestRequest,
    TargetPreviewRequest,
)
from app.services import incident as incident_service
from app.services import owner_respond as owner_respond_service
from app.services import ai_incident as ai_incident_service
from app.services import ai_incident_page as ai_incident_page_service

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    stats = await incident_service.get_stats(db, tenant_id)
    return {"data": stats, "error": None, "meta": {}}


@router.get("/views")
async def get_view_counts(
    category: str | None = Query(None),
    severity: str | None = Query(None),
    owner:    str | None = Query(None),
    search:   str | None = Query(None),
    db: AsyncSession     = Depends(get_db),
    claims: dict         = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    counts = await incident_service.get_view_counts(
        db, tenant_id, category=category, severity=severity, owner=owner, search=search,
    )
    return {"data": counts, "error": None, "meta": {}}


@router.post("/target-preview")
@limiter.limit("120/minute")
async def target_preview(
    request: Request,
    payload: TargetPreviewRequest,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await incident_service.target_preview(db, tenant_id, payload)
    return {"data": result, "error": None, "meta": {}}


@router.get("")
async def list_incidents(
    page: int               = Query(1, ge=1),
    page_size: int          = Query(10, ge=1, le=200),
    incident_id: str | None = Query(None),
    category: str | None    = Query(None),
    severity: str | None    = Query(None),
    status: str | None      = Query(None),
    business_unit: str | None = Query(None),
    search: str | None      = Query(None),
    view: str | None        = Query(None),
    owner: str | None       = Query(None),
    db: AsyncSession        = Depends(get_db),
    claims: dict            = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await incident_service.list_incidents(
        db, tenant_id, page, page_size,
        incident_id, category, severity, status, business_unit, search,
        view=view, owner=owner,
    )
    return {
        "data": result.items,
        "error": None,
        "meta": {
            "total":     result.total,
            "page":      result.page,
            "page_size": result.page_size,
        },
    }


@router.post("")
@limiter.limit("60/minute")
async def create_incident(
    request: Request,
    payload: IncidentCreate,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_permission("manage_incidents")),
    _:       dict    = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    inc = await incident_service.create_incident(
        db, tenant_id, payload, claims["email"]
    )
    return {"data": inc, "error": None, "meta": {}}


@router.get("/{incident_id}/context")
async def get_incident_context(
    incident_id: str,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    ctx = await incident_service.get_incident_context(db, tenant_id, incident_id)
    ctx.owner_answers = await owner_respond_service.pending_answers(db, tenant_id, 'incident', incident_id)
    return {"data": ctx, "error": None, "meta": {}}


@router.get("/{incident_id}")
async def get_incident(
    incident_id: str,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await incident_service.get_incident(db, tenant_id, incident_id)
    return {"data": result, "error": None, "meta": {}}


@router.patch("/{incident_id}")
@limiter.limit("60/minute")
async def update_incident(
    request: Request,
    incident_id: str,
    payload: IncidentUpdate,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_permission("manage_incidents")),
    _:       dict    = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    inc = await incident_service.update_incident(
        db, tenant_id, incident_id, payload, claims["email"]
    )
    return {"data": inc, "error": None, "meta": {}}


@router.delete("/{incident_id}")
@limiter.limit("60/minute")
async def delete_incident(
    request: Request,
    incident_id: str,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_permission("manage_incidents")),
    _:       dict    = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    await incident_service.delete_incident(
        db, tenant_id, incident_id, claims["email"]
    )
    return {
        "data": {"message": f"Incident {incident_id} moved to recycle bin"},
        "error": None,
        "meta": {},
    }


@router.post("/{incident_id}/ai/impact")
@limiter.limit("10/minute")
async def generate_impact(
    request: Request,
    incident_id: str,
    payload: AIIncidentRequest,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_permission("generate_ai")),
    _:       dict    = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await ai_incident_service.generate_impact(
        db, tenant_id, incident_id, payload.force
    )
    return {"data": result, "error": None, "meta": {}}


@router.post("/{incident_id}/ai/actions")
@limiter.limit("10/minute")
async def generate_actions(
    request: Request,
    incident_id: str,
    payload: AIIncidentRequest,
    db: AsyncSession = Depends(get_db),
    claims: dict     = Depends(require_permission("generate_ai")),
    _:       dict    = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await ai_incident_service.generate_actions(
        db, tenant_id, incident_id, payload.force
    )
    return {"data": result, "error": None, "meta": {}}


@router.post("/ai/suggest-category")
@limiter.limit("10/minute")
async def suggest_category(
    request: Request,
    payload: AIIncidentSuggestRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("generate_ai")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await ai_incident_service.suggest_category(db, tenant_id, payload.description)
    return {"data": result, "error": None, "meta": {}}


@router.post("/ai/suggest-severity")
@limiter.limit("10/minute")
async def suggest_severity(
    request: Request,
    payload: AIIncidentSuggestRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("generate_ai")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await ai_incident_service.suggest_severity(db, tenant_id, payload.description)
    return {"data": result, "error": None, "meta": {}}


@router.post("/ai/page-insights")
@limiter.limit("10/minute")
async def get_page_insights(
    request: Request,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("generate_ai")),
    _:       dict         = Depends(require_module("incident")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    result = await ai_incident_page_service.generate_page_insights(db, tenant_id)
    return {"data": result, "error": None, "meta": {}}