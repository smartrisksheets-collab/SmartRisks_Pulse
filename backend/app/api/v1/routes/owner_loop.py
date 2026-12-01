# app/api/v1/routes/owner_loop.py

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_active_tenant, get_db, require_permission
from app.core.rate_limit import limiter
from app.schemas.owner_loop import OwnerLoopSettingsPatch
from app.services import owner_loop as svc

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
