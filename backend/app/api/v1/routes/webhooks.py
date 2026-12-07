# app/api/v1/routes/webhooks.py
"""Webhooks from outside services. No login: each call proves itself with a signature."""

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_db
from app.core.rate_limit import limiter
from app.services import resend_webhook as svc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

MAX_BODY_BYTES = 256 * 1024


@router.post("/resend", response_model=dict)
@limiter.limit("300/minute")
async def resend_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not settings.RESEND_WEBHOOK_SECRET.strip():
        raise HTTPException(status_code=503, detail="Webhook is not set up.")
    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="Request too large.")
    try:
        svc.verify(
            settings.RESEND_WEBHOOK_SECRET,
            request.headers.get("svix-id", ""),
            request.headers.get("svix-timestamp", ""),
            request.headers.get("svix-signature", ""),
            body,
            datetime.now(timezone.utc),
        )
    except svc.BadSignature as exc:
        logger.warning("resend webhook rejected | %s", exc)
        raise HTTPException(status_code=401, detail="Invalid signature.")
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON.")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid JSON.")
    result = await svc.handle_event(db, payload)
    return {"data": result, "error": None, "meta": {}}
