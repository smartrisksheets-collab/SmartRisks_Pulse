# app/api/v1/routes/owner_respond.py
"""Public owner response page API. The link token is the only credential."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db
from app.core.rate_limit import limiter
from app.schemas.owner_loop import RespondSubmit
from app.services import owner_respond as svc

router = APIRouter(prefix="/respond", tags=["owner-respond"])

# 410 for every unavailable link, with a message that never includes record data.
_GONE = 410


@router.get("/{token}", response_model=dict)
@limiter.limit("30/minute")
async def get_response_page(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        view = await svc.get_view(db, token)
    except svc.LinkUnavailable as exc:
        raise HTTPException(status_code=_GONE, detail=svc.LINK_MESSAGES[exc.state])
    return {"data": view.model_dump(), "error": None, "meta": {}}


@router.post("/{token}", response_model=dict)
@limiter.limit("10/minute")
async def submit_response(
    request: Request,
    token: str,
    payload: RespondSubmit,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await svc.submit(db, token, payload)
    except svc.LinkUnavailable as exc:
        raise HTTPException(status_code=_GONE, detail=svc.LINK_MESSAGES[exc.state])
    return {"data": result.model_dump(), "error": None, "meta": {}}
