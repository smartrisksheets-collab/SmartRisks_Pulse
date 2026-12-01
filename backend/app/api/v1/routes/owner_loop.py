# app/api/v1/routes/owner_loop.py

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_active_tenant, get_db, require_permission
from app.core.rate_limit import limiter
from app.schemas.owner_loop import CloseRequest, OwnerEmailFix, OwnerLoopSettingsPatch, ReviewDecision
from app.services import owner_loop as svc
from app.services import owner_respond as respond_svc

router = APIRouter(prefix="/owner-loop", tags=["owner-loop"])


@router.get("/settings", response_model=dict)
@limiter.limit("60/minute")
async def get_owner_loop_settings(
    request: Request,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    data = await svc.get_settings(db, tenant_id)
    return {"data": data.model_dump(), "error": None, "meta": {}}


@router.patch("/settings", response_model=dict)
@limiter.limit("20/minute")
async def patch_owner_loop_settings(
    request: Request,
    payload: OwnerLoopSettingsPatch,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("manage_settings")),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    user_email = str(claims.get("email", ""))
    data = await svc.update_settings(db, tenant_id, payload, user_email)
    return {"data": data.model_dump(), "error": None, "meta": {}}


@router.get("/responses", response_model=dict)
@limiter.limit("60/minute")
async def list_owner_responses(
    request: Request,
    pending: bool = True,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    items = await respond_svc.list_responses(db, tenant_id, dict(claims.get("permissions") or {}), pending)
    return {"data": [i.model_dump() for i in items], "error": None, "meta": {"total": len(items)}}


@router.post("/responses/{request_id}/approve", response_model=dict)
@limiter.limit("30/minute")
async def approve_owner_response(
    request: Request,
    request_id: UUID,
    payload: ReviewDecision,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    await respond_svc.approve(db, tenant_id, request_id, payload,
                              dict(claims.get("permissions") or {}), str(claims.get("email", "")))
    return {"data": {"review_status": "approved"}, "error": None, "meta": {}}


@router.post("/responses/{request_id}/reject", response_model=dict)
@limiter.limit("30/minute")
async def reject_owner_response(
    request: Request,
    request_id: UUID,
    payload: ReviewDecision,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    await respond_svc.reject(db, tenant_id, request_id, payload,
                             dict(claims.get("permissions") or {}), str(claims.get("email", "")))
    return {"data": {"review_status": "rejected"}, "error": None, "meta": {}}


@router.get("/awaiting", response_model=dict)
@limiter.limit("60/minute")
async def list_awaiting_owner(
    request: Request,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    items = await respond_svc.list_awaiting(db, tenant_id, dict(claims.get("permissions") or {}))
    return {"data": [i.model_dump() for i in items], "error": None, "meta": {"total": len(items)}}


@router.post("/requests/{request_id}/close", response_model=dict)
@limiter.limit("30/minute")
async def close_owner_request(
    request: Request,
    request_id: UUID,
    payload: CloseRequest,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    await respond_svc.close_request(db, tenant_id, request_id, payload,
                                    dict(claims.get("permissions") or {}), str(claims.get("email", "")))
    return {"data": {"status": "cancelled"}, "error": None, "meta": {}}


@router.post("/requests/{request_id}/owner-email", response_model=dict)
@limiter.limit("20/minute")
async def set_owner_email(
    request: Request,
    request_id: UUID,
    payload: OwnerEmailFix,
    claims: dict = Depends(require_permission("manage_settings")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    result = await respond_svc.set_owner_email(db, tenant_id, request_id, payload,
                                               dict(claims.get("permissions") or {}), str(claims.get("email", "")))
    return {"data": result.model_dump(), "error": None, "meta": {}}


@router.get("/bell", response_model=dict)
@limiter.limit("120/minute")
async def get_owner_bell(
    request: Request,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    bell = await respond_svc.bell_feed(db, tenant_id, str(claims.get("email", "")),
                                       dict(claims.get("permissions") or {}), datetime.now(timezone.utc))
    return {"data": bell.model_dump(), "error": None, "meta": {}}


@router.post("/bell/seen", response_model=dict)
@limiter.limit("60/minute")
async def mark_owner_bell_seen(
    request: Request,
    claims: dict = Depends(get_active_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tenant_id = UUID(claims["active_tenant_id"])
    await respond_svc.mark_bell_seen(db, tenant_id, str(claims.get("email", "")), datetime.now(timezone.utc))
    return {"data": {"seen": True}, "error": None, "meta": {}}
