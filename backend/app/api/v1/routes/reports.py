# app/api/v1/routes/reports.py

import asyncio
import logging
from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.exceptions import ValidationError, ResourceNotFoundError, ServerError
from app.core.rate_limit import limiter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_active_tenant, require_permission
from app.models.tenant import Tenant
from app.schemas.report import (
    ReportPreviewRequest,
    AIReportRequest,
    ReportExportRequest,
    ReportEmailRequest,
    TemplateSaveRequest,
    ReportSettingsSaveRequest,
    ReportDraftSaveRequest,
)
from app.services import report as report_service
from app.services import ai_report as ai_report_service
from app.services import pdf_report
from app.services import pptx_report
from app.services import email as email_service
from app.services.brand import BrandPalette, resolve_palette

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["reports"])


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return datetime.fromisoformat(val).date()
    except (ValueError, TypeError):
        return None


async def _get_tenant_name(db: AsyncSession, tenant_id: UUID) -> tuple[str, str]:
    """Returns (org_name, industry) from the Tenant row.
    Prefers workspace_settings.organization over the workspace name field."""
    result = await db.get(Tenant, tenant_id)
    if not result:
        return "the organization", ""
    ws: dict = dict(result.workspace_settings or {})  # type: ignore[arg-type]
    org      = ws.get("organization") or str(result.name or "") or "the organization"
    industry = str(result.industry or "")              # type: ignore[union-attr]
    return org, industry


async def _get_palette(db: AsyncSession, tenant_id: UUID) -> BrandPalette:
    """The workspace's resolved brand palette for the PDF and PPTX exports."""
    tenant = await db.get(Tenant, tenant_id)
    ws: dict = dict(tenant.workspace_settings or {}) if tenant else {}  # type: ignore[arg-type]
    return resolve_palette(ws)


async def _logo_url(db: AsyncSession, tenant_id: UUID) -> str | None:
    """The workspace logo address, for the report email header."""
    tenant = await db.get(Tenant, tenant_id)
    return str(tenant.logo_url) if tenant is not None and tenant.logo_url else None


async def _fetch_logo_bytes(db: AsyncSession, tenant_id: UUID) -> bytes | None:
    import httpx
    result = await db.get(Tenant, tenant_id)
    if not result or not result.logo_url:
        return None
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(str(result.logo_url))
            return resp.content if resp.status_code == 200 else None
    except Exception:
        return None


# ── Preview ────────────────────────────────────────────────────────────────────

@router.post("/preview")
async def preview_report(
    payload: ReportPreviewRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(get_active_tenant),
):
    tenant_id = UUID(claims["active_tenant_id"])
    date_from = _parse_date(payload.date_from)
    date_to   = _parse_date(payload.date_to) or date.today()

    try:
        result = await report_service.get_report_data(
            db, tenant_id, payload.blocks, date_from, date_to
        )
        return {"data": result, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("preview_report failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Report preview failed. Please try again.")


# ── AI narrative ───────────────────────────────────────────────────────────────

@router.post("/ai-narrative")
@limiter.limit("5/minute")
async def generate_ai_narrative(
    request: Request,
    payload: AIReportRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("generate_ai")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    date_from = _parse_date(payload.date_from)
    date_to   = _parse_date(payload.date_to) or date.today()

    # Fetch supporting block data needed by AI prompts
    supporting = [
        "exposure-index", "risk-snapshot", "key-risk-changes", "incident-stability",
        "top-risks", "top-emerging-risks", "major-incidents", "recommendations",
    ]
    all_blocks = list({*supporting, *payload.blocks})

    try:
        data_result = await report_service.get_report_data(
            db, tenant_id, all_blocks, date_from, date_to
        )
        org_name, industry = await _get_tenant_name(db, tenant_id)
        ai_data = await ai_report_service.generate_report_narrative(
            db=db,
            tenant_id=tenant_id,
            block_data=data_result["block_data"],
            blocks=payload.blocks,
            org_name=org_name,
            industry=industry,
            facts_slice=data_result.get("facts_slice", {}),
        )
        return {"data": {"ai_data": ai_data}, "error": None, "meta": {}}
    except ValueError as exc:
        raise ValidationError(str(exc))
    except Exception as exc:
        logger.error("generate_ai_narrative failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("AI narrative generation failed. Please try again.")


# ── Export PDF / PPTX ──────────────────────────────────────────────────────────

_MIME = {
    "pdf":  "application/pdf",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


@router.post("/export")
@limiter.limit("10/minute")
async def export_report(
    request: Request,
    payload: ReportExportRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    fmt = payload.format

    try:
        settings_dict = payload.settings.model_dump()
        _org, _ = await _get_tenant_name(db, tenant_id)
        _logo   = await _fetch_logo_bytes(db, tenant_id)
        _pal    = await _get_palette(db, tenant_id)
        builder = pptx_report.build_pptx if fmt == "pptx" else pdf_report.build_pdf
        # PDF and PPTX building is CPU work; a worker thread keeps the server
        # answering other users meanwhile. The palette ContextVar is copied in.
        file_bytes = await asyncio.to_thread(
            builder,
            blocks=payload.blocks,
            block_data=payload.block_data,
            ai_data=payload.ai_data,
            settings_p=settings_dict,
            date_from=payload.date_from,
            date_to=payload.date_to,
            orientation=payload.orientation,
            org_name=_org,
            logo_bytes=_logo,
            palette=_pal,
        )
        import base64
        title    = payload.settings.report_title or "SmartRisk_Report"
        filename = title.replace(" ", "_") + f".{fmt}"
        encoded  = base64.b64encode(file_bytes).decode()
        data: dict[str, str] = {
            "file_base64": encoded,
            "file_name":   filename,
            "mime_type":   _MIME[fmt],
        }
        if fmt == "pdf":
            data["pdf_base64"] = encoded   # kept for clients and tests that still read this key
        return {"data": data, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("export_report failed | tenant=%s | format=%s | %s", tenant_id, fmt, exc, exc_info=True)
        raise ServerError(f"{'PowerPoint' if fmt == 'pptx' else 'PDF'} export failed. Please try again.")


# ── Email report ───────────────────────────────────────────────────────────────

@router.post("/email")
@limiter.limit("5/minute")
async def email_report(
    request: Request,
    payload: ReportEmailRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    if not payload.to:
        raise ValidationError("Recipient email is required.")

    try:
        settings_dict = payload.settings.model_dump()
        title    = payload.settings.report_title or "SmartRisk Report"
        filename = title.replace(" ", "_") + ".pdf"

        _org, _ = await _get_tenant_name(db, tenant_id)
        _logo   = await _fetch_logo_bytes(db, tenant_id)
        _pal    = await _get_palette(db, tenant_id)
        pdf_bytes = await asyncio.to_thread(
            pdf_report.build_pdf,
            blocks=payload.blocks,
            block_data=payload.block_data,
            ai_data=payload.ai_data,
            settings_p=settings_dict,
            date_from=payload.date_from,
            date_to=payload.date_to,
            org_name=_org,
            logo_bytes=_logo,
            palette=_pal,
        )
        to_addr = payload.to.strip()
        cc_list = [e for e in payload.cc if e != to_addr.lower()]
        await email_service.send_report_email(
            to=to_addr,
            cc=cc_list,
            subject=payload.subject or "SmartRisk Report",
            title=title,
            block_data=payload.block_data,
            ai_data=payload.ai_data,
            org_name=_org,
            pdf_bytes=pdf_bytes,
            file_name=filename,
            logo_url=await _logo_url(db, tenant_id),
        )
        return {"data": {"sent": True}, "error": None, "meta": {}}
    except ValueError as exc:
        logger.error("email_report ValueError | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ValidationError(str(exc))
    except Exception as exc:
        logger.error("email_report failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to send report email. Please try again.")


# ── Templates ──────────────────────────────────────────────────────────────────

@router.get("/templates")
async def list_templates(
    db:     AsyncSession = Depends(get_db),
    claims: dict         = Depends(get_active_tenant),
):
    tenant_id = UUID(claims["active_tenant_id"])
    try:
        templates = await report_service.list_templates(db, tenant_id)
        return {"data": {"templates": templates}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("list_templates failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to load templates.")


@router.post("/templates")
async def save_template(
    payload: TemplateSaveRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    try:
        result = await report_service.save_template(
            db, tenant_id, payload.model_dump(), claims["email"]
        )
        return {"data": result, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("save_template failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to save template.")


@router.get("/templates/{template_id}")
async def get_template(
    template_id: str,
    db:          AsyncSession = Depends(get_db),
    claims:      dict         = Depends(get_active_tenant),
):
    tenant_id = UUID(claims["active_tenant_id"])
    template  = await report_service.get_template(db, tenant_id, template_id)
    if not template:
        raise ResourceNotFoundError(f"Template {template_id} not found.")
    return {"data": {"template": template}, "error": None, "meta": {}}


@router.delete("/templates/{template_id}")
async def delete_template(
    template_id: str,
    db:          AsyncSession = Depends(get_db),
    claims:      dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    deleted   = await report_service.delete_template(db, tenant_id, template_id)
    if not deleted:
        raise ResourceNotFoundError(f"Template {template_id} not found.")
    return {"data": {"deleted": True}, "error": None, "meta": {}}


@router.post("/templates/{template_id}/default")
async def set_default_template(
    template_id: str,
    report_type: str = "",
    db:          AsyncSession = Depends(get_db),
    claims:      dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    ok = await report_service.set_default_template(db, tenant_id, template_id, report_type)
    if not ok:
        raise ResourceNotFoundError(f"Template {template_id} not found.")
    return {"data": {"updated": True}, "error": None, "meta": {}}


# ── Report settings ────────────────────────────────────────────────────────────

@router.get("/settings")
async def get_report_settings(
    db:     AsyncSession = Depends(get_db),
    claims: dict         = Depends(get_active_tenant),
):
    tenant_id = UUID(claims["active_tenant_id"])
    try:
        settings = await report_service.get_report_settings(db, tenant_id)
        return {"data": {"settings": settings}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("get_report_settings failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to load report settings.")


@router.post("/settings")
async def save_report_settings_route(
    payload: ReportSettingsSaveRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(require_permission("print_reports")),
):
    tenant_id = UUID(claims["active_tenant_id"])
    try:
        await report_service.save_report_settings(
            db, tenant_id, payload.settings.model_dump()
        )
        return {"data": {"saved": True}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("save_report_settings failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to save report settings.")


# ── Draft (UI step 7, migration 065) ───────────────────────────────────────────
# One draft per person per workspace. Any member may keep their own draft;
# exporting it still needs print_reports.

@router.get("/draft")
async def get_draft(
    db:     AsyncSession = Depends(get_db),
    claims: dict         = Depends(get_active_tenant),
):
    tenant_id  = UUID(claims["active_tenant_id"])
    account_id = UUID(claims["sub"])
    try:
        draft = await report_service.get_draft(db, tenant_id, account_id)
        return {"data": {"draft": draft}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("get_draft failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to load your saved draft.")


@router.put("/draft")
async def save_draft(
    payload: ReportDraftSaveRequest,
    db:      AsyncSession = Depends(get_db),
    claims:  dict         = Depends(get_active_tenant),
):
    tenant_id  = UUID(claims["active_tenant_id"])
    account_id = UUID(claims["sub"])
    try:
        draft = await report_service.save_draft(db, tenant_id, account_id, payload.draft.model_dump())
        return {"data": {"draft": draft}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("save_draft failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to save your draft.")


@router.delete("/draft")
async def delete_draft(
    db:     AsyncSession = Depends(get_db),
    claims: dict         = Depends(get_active_tenant),
):
    tenant_id  = UUID(claims["active_tenant_id"])
    account_id = UUID(claims["sub"])
    try:
        deleted = await report_service.delete_draft(db, tenant_id, account_id)
        return {"data": {"deleted": deleted}, "error": None, "meta": {}}
    except Exception as exc:
        logger.error("delete_draft failed | tenant=%s | %s", tenant_id, exc, exc_info=True)
        raise ServerError("Failed to discard your draft.")
