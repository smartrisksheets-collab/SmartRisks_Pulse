# app/services/feedback.py
import logging
from uuid import UUID

from html import escape as _esc
import resend  # type: ignore
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import email_layout as L
from app.services.offload import run_in_background

from app.core.config import settings
from app.models.feedback import Feedback
from app.models.tenant import Tenant

logger = logging.getLogger(__name__)

_EVENT_LABELS: dict[str, str] = {
    "add_risk":      "Added First Risk",
    "import_risk":   "Imported Risks",
    "print_pdf":     "Generated PDF Report",
    "ai_insights":   "Used AI Risk Insights",
    "ai_dashboard":  "Used AI Dashboard Summary",
    "log_incident":  "Logged First Incident",
    "invite_user":   "Invited a User",
}


async def save_feedback(
    db: AsyncSession,
    tenant_id: UUID,
    account_id: UUID,
    email: str,
    event_key: str,
    rating: int,
    comment: str | None,
) -> None:
    row = Feedback(
        tenant_id=tenant_id,
        account_id=account_id,
        event_key=event_key,
        rating=rating,
        comment=comment,
    )
    db.add(row)
    await db.flush()

    # Best-effort workspace name lookup for the email
    workspace_name = ""
    try:
        ws_name = await db.scalar(select(Tenant.name).where(Tenant.id == tenant_id))
        workspace_name = str(ws_name or "")
    except Exception:
        pass

    # Email is non-blocking: failure never rolls back the DB write
    try:
        _send_founder_email(email, workspace_name, event_key, rating, comment)
    except Exception as exc:
        logger.warning("feedback email failed | event=%s | %s", event_key, exc)


def _send_founder_email(
    user_email: str,
    workspace_name: str,
    event_key: str,
    rating: int,
    comment: str | None,
) -> None:
    if not settings.RESEND_API_KEY or not settings.RESEND_FROM_EMAIL:
        return
    resend.api_key = settings.RESEND_API_KEY

    label = _EVENT_LABELS.get(event_key, event_key)
    stars = "\u2605" * rating + "\u2606" * (5 - rating)
    tone = "Positive" if rating >= 4 else "Neutral" if rating == 3 else "Low"
    colour = "#047857" if rating >= 4 else "#b45309" if rating == 3 else "#be123c"
    body = (
        L.eyebrow("In-app feedback")
        + L.h1(f"{rating} out of 5 after \u201c{label}\u201d")
        + L.para(f'<span style="font-size:22px;letter-spacing:3px;color:{L.TEAL};">{stars}</span>&nbsp; '
                 f'<strong style="color:{colour};">{rating}/5 \u00b7 {tone}</strong>')
        + (L.quote("Comment", comment) if comment else "")
        + L.details([("Workspace", _esc(workspace_name or "Not known")), ("User", _esc(user_email)),
                     ("Moment", _esc(label))])
        + L.para("Low ratings (1 or 2) are worth a personal reply within a day.", small=True, bottom=0)
    )
    html = L.card(
        body,
        preheader=(f"\u201c{comment}\u201d " if comment else "") + f"{user_email}, {workspace_name}.",
        reason="Internal feedback log for the SmartRisk team. Reply to the user from your own inbox.",
        badge="Internal", not_read=False, title="In-app feedback",
    )

    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      ["info@smartrisksheets.com"],
        "subject": f"SmartRisk Feedback \u2014 {rating}/5 \u2605 ({label})",
        "html":    html,
    }
    run_in_background(resend.Emails.send, params)