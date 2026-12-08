# app/services/email.py
"""
Resend email delivery: every email the app sends.
Each one is built on app/services/email_layout.py (partner redesign, December 2026).
Workspace emails lead with the workspace logo and name; SmartRisk ones with SmartRisk.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from datetime import date
from html import escape as _esc
from urllib.parse import quote as _url_quote

import resend

from app.services import email_layout as L
from app.services.offload import run_in_background

from app.core.config import settings
from app.core.exceptions import ServerError

logger = logging.getLogger(__name__)



def _init() -> None:
    if not settings.RESEND_API_KEY:
        raise ServerError("Email sending is not set up on the server.")
    resend.api_key = settings.RESEND_API_KEY


def _derive_bullets(ei: dict, rs: dict, krc: dict, is_: dict) -> list[str]:
    """Fallback bullet derivation when no executive-dashboard or AI text is present.
    Source: Reportservice.gs buildEmailBullets_() lines 1568-1583."""
    bullets: list[str] = []
    score      = ei.get("score", 0)
    high_count = rs.get("high_count") or rs.get("highCount", 0)
    new_high   = krc.get("new_high_risks") or krc.get("newHighRisks", 0)
    open_inc   = is_.get("open", 0)
    if score:
        bullets.append(f"Exposure index is {score}/100 ({ei.get('label', '')}).")
    if high_count:
        s = "s" if high_count > 1 else ""
        bullets.append(f"{high_count} risk{s} rated High or Critical are currently active.")
    if new_high:
        s = "s" if new_high > 1 else ""
        bullets.append(f"{new_high} new high-risk item{s} identified this period.")
    if open_inc == 0 and is_.get("total", 0) > 0:
        bullets.append("No open incidents — all incidents resolved.")
    elif open_inc:
        s = "s" if open_inc > 1 else ""
        bullets.append(f"{open_inc} open incident{s} requiring resolution.")
    if not bullets:
        bullets.append("Risk posture is stable. See the attached report for details.")
    return bullets



def _first(name: str | None) -> str:
    """Greeting name: what the person typed, trimmed. Empty stays empty."""
    return (name or "").strip()


def _thanks(name: str) -> str:
    n = _first(name)
    return f"Thank you, {_esc(n)}." if n else "Thank you."


def _team(org_name: str) -> str:
    org = (org_name or "").strip()
    return f"{org} Risk Team" if org else "The risk team"


def _desc(text: str | None) -> str:
    """Typed text for a details value: escaped, line breaks kept."""
    return _esc(text or "").replace("\n", "<br>") or "Not given"


def _send(params: resend.Emails.SendParams) -> None:
    run_in_background(resend.Emails.send, params)


# ── Report by email ───────────────────────────────────────────────────────────

def _report_kpis(ed: dict, ei: dict, rs: dict, krc: dict) -> list[tuple[str, str, str]]:
    """Headline tiles. Executive-dashboard figures when the report has them; otherwise
    only the figures the report blocks actually hold. Never sample values."""
    kpis: list[dict] = [k for k in (ed.get("kpis") or []) if isinstance(k, dict)]
    if kpis:
        return [
            (f'{k.get("value", "")}{k.get("unit", "") or ""}', str(k.get("label", "")), L.safe_colour(k.get("color")))
            for k in kpis[:6]
        ]
    tiles: list[tuple[str, str, str]] = []
    if "score" in ei:
        tiles.append((f'{ei.get("score")}/100', "Exposure index", L.NAVY))
    high = rs.get("high_count") if rs.get("high_count") is not None else rs.get("highCount")
    if high is not None:
        tiles.append((str(high), "High or above", "#c2410c"))
    new_high = krc.get("new_high_risks") if krc.get("new_high_risks") is not None else krc.get("newHighRisks")
    if new_high is not None:
        tiles.append((str(new_high), "New high risks", "#b45309"))
    return tiles


def _build_email_html(
    title:      str,
    block_data: dict,
    ai_data:    dict,
    org_name:   str,
    today_str:  str,
    file_name:  str = "",
    logo_url:   str | None = None,
) -> str:
    """Report summary email (design 18). Headline tiles, posture and summary come from the
    report data only. Bullet priority: AI narrative, then executive-dashboard bullets, then derived."""
    ed  = block_data.get("executive-dashboard") or {}
    ei  = block_data.get("exposure-index")      or block_data.get("exposure_index")  or {}
    rs  = block_data.get("risk-snapshot")       or block_data.get("risk_snapshot")   or {}
    krc = block_data.get("key-risk-changes")    or block_data.get("key_risk_changes") or {}
    is_ = block_data.get("incident-stability")  or block_data.get("incident_stability") or {}

    tiles = _report_kpis(ed, ei, rs, krc)

    posture = ed.get("posture") or {}
    facts: list[tuple[str, str, str]] = []
    if posture.get("status"):
        facts.append(("Status", str(posture["status"]), L.NAVY))
    if posture.get("trend"):
        trend = str(posture["trend"])
        colour = "#047857" if trend == "Improving" else "#be123c" if trend == "Worsening" else "#b45309"
        facts.append(("Trend", trend, colour))
    if posture.get("confidence"):
        facts.append(("Confidence", str(posture["confidence"]), L.NAVY))

    ai_text = str((ai_data or {}).get("executive-dashboard") or "")
    if ai_text.strip():
        items = [b.strip().lstrip("•-* ").strip() for b in ai_text.split("\n") if b.strip()]
    elif ed.get("bullets"):
        items = [str(b) for b in ed["bullets"] if b]
    else:
        items = _derive_bullets(ei, rs, krc, is_)

    org = (org_name or "").strip()
    first_line = items[0] if items else ""
    body = (
        L.eyebrow("Risk report")
        + L.h1(title or "Risk report")
        + L.lead(
            (f"{_esc(org)} · " if org else "")
            + f"generated {_esc(today_str)}. The full report is attached as a PDF. Here are the headlines."
        )
        + L.stats(tiles)
        + L.facts(facts)
        + (L.section("Summary") + L.bullets(items) if items else "")
        + (L.attachment(file_name, "The full report, with charts and the detail behind these figures.") if file_name else "")
        + L.para("This report contains confidential risk information. Please don't forward it outside your organisation.",
                 small=True, bottom=0)
    )
    sender = f"a member of {org}" if org else "a colleague"
    return L.card(
        body,
        preheader=f"{first_line} Full PDF attached." if first_line else "Full PDF attached.",
        reason=(f"You received this because {sender} sent you this report from SmartRisk Pulse. "
                "To discuss it, reply to the person who sent it, not to this address."),
        workspace=org,
        logo_url=logo_url,
        not_read=False,
        title=title or "Risk report",
    )


async def send_report_email(
    to:         str,
    subject:    str,
    title:      str,
    block_data: dict,
    ai_data:    dict,
    org_name:   str,
    pdf_bytes:  bytes,
    file_name:  str,
    cc:         list[str] | None = None,
    logo_url:   str | None = None,
) -> None:
    """
    Emails the PDF report as an attachment with an HTML summary body.
    Raises on failure — caller handles the exception.
    """
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    today_str  = f"{date.today().day} {date.today().strftime('%B %Y')}"
    html_body  = _build_email_html(title, block_data, ai_data, org_name, today_str, file_name, logo_url)

    import base64
    pdf_b64 = base64.b64encode(pdf_bytes).decode()

    params: resend.Emails.SendParams = {
        "from":        settings.RESEND_FROM_EMAIL,
        "to":          [to],
        "subject":     subject,
        "html":        html_body,
        "attachments": [
            {
                "filename": file_name,
                "content":  pdf_b64,
            }
        ],
    }

    if cc:
        params["cc"] = cc  # type: ignore[typeddict-unknown-key]

    await asyncio.to_thread(resend.Emails.send, params)
    logger.info("Report email sent | to=%s | cc=%d | subject=%s", to, len(cc or []), subject)


# ── Public form emails (designs 01 to 03) ────────────────────────────────────

def _public_reason(org_name: str) -> str:
    org = (org_name or "").strip() or "the risk team"
    return f"You received this because you submitted a report to {org} through SmartRisk Pulse."


def _submission_rows(reference: str, kind: str, category: str, description: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if reference:
        rows.append(("Reference", L.mono(reference)))
    if kind:
        rows.append(("Type", _esc(kind)))
    rows.append(("Category", _esc(category or "Not given")))
    rows.append(("What you told us", _desc(description)))
    return rows


def send_submission_confirmation(
    to:              str,
    submitter_name:  str,
    submission_id:   str,
    submission_type: str,
    category:        str,
    description:     str,
    org_name:        str,
    reference:       str = "",
    logo_url:        str | None = None,
) -> None:
    """Sent to the submitter right after a public form submission (design 01)."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    label = "Risk" if submission_type == "risk" else "Incident"
    ref = reference or submission_id
    org = (org_name or "").strip()
    body = (
        L.eyebrow("Submission received")
        + L.h1(f"Your {label.lower()} report is in")
        + L.lead(f"{_thanks(submitter_name)} The {_esc(org) + ' ' if org else ''}risk team has your report and "
                 "will review it. You'll get another email when there is an outcome.")
        + L.steps(["Received", "In review", "Outcome"], 1)
        + L.details(_submission_rows(ref, label, category, description), title="Your submission")
        + L.para("Keep the reference number. Quote it if you contact the risk team about this report.", small=True)
        + L.signoff(_team(org))
    )
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": f"{label} Submission Confirmed — {ref}",
        "html":    L.card(body, preheader=f"Reference {ref}. The risk team will review it and email you the outcome.",
                          reason=_public_reason(org), workspace=org, logo_url=logo_url),
    }
    _send(params)
    logger.info("Submission confirmation sent | to=%s | id=%s", to, ref)


def send_approval_email(
    to:             str,
    submitter_name: str,
    created_id:     str,
    category:       str,
    description:    str,
    org_name:       str,
    submission_type: str = "risk",
    reference:      str = "",
    logo_url:       str | None = None,
) -> None:
    """Sent when a public submission is approved and added to the register (design 02)."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    org = (org_name or "").strip()
    where = "incident log" if submission_type == "incident" else "risk register"
    body = (
        L.eyebrow("Submission approved")
        + L.h1(f"Your report is now on the {where}")
        + L.lead(f"{_thanks(submitter_name)} The {_esc(org) + ' ' if org else ''}risk team reviewed your "
                 f"submission and added it to the {where}.")
        + L.steps(["Received", "In review", "Approved", f"Added as {created_id}"], 4)
        + L.para("The risk team will track it from here, with an owner and a review date.")
        + L.details(_submission_rows(reference, "", category, description), title="Your submission")
        + L.para("Reports like yours are how risks get caught early. If you spot something else, "
                 "you can submit again at any time.")
        + L.signoff(_team(org))
    )
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": f"Submission Approved — {org_name}",
        "html":    L.card(body, preheader=f"Added to the {where} as {created_id}. Thank you for reporting it.",
                          reason=_public_reason(org), workspace=org, logo_url=logo_url),
    }
    _send(params)
    logger.info("Approval email sent | to=%s | created_id=%s", to, created_id)


def send_return_email(
    to:             str,
    submitter_name: str,
    category:       str,
    description:    str,
    return_message: str,
    org_name:       str,
    form_url:       str = "",
    reference:      str = "",
    logo_url:       str | None = None,
) -> None:
    """Sent when a reviewer returns a public submission for more detail (design 03).
    The button opens the same public form, so the submitter can submit again."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    org = (org_name or "").strip()
    body = (
        L.eyebrow("More information needed", "amber")
        + L.h1("Can you add a little more detail?")
        + L.lead(f"{_thanks(submitter_name)} Before the {_esc(org) + ' ' if org else ''}risk team can approve "
                 "your report, they need a bit more information.")
        + L.steps(["Received", "In review", "Waiting for you"], 2)
        + L.quote("Message from the reviewer", return_message or "")
        + L.details(_submission_rows(reference, "", category, description), title="Your submission")
        + (L.button(form_url, "Submit again") if form_url else "")
        + L.para("Use the same form and include the details above.", small=True)
        + L.signoff(_team(org))
    )
    first = (return_message or "").strip().splitlines()[0] if (return_message or "").strip() else ""
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": f"Submission Returned — {org_name}",
        "html":    L.card(body, preheader=f"The reviewer asked: {first}" if first else "The reviewer asked for more detail.",
                          reason=_public_reason(org), workspace=org, logo_url=logo_url),
    }
    _send(params)
    logger.info("Return email sent | to=%s", to)


# ── Brief email (Phase 10) ────────────────────────────────────────────────
# Source: BriefEmailService.gs _buildEmailHtml_ + daily-risk-brief.html template.

def _signal_icon(stype: str) -> str:
    icons = {"exposure_up": "↑", "exposure_down": "↓", "band_crossing": "▲",
             "control_fail": "ℹ", "control_overdue": "⏰", "incident": "⚠",
             "net_new_critical": "●", "score_change": "⇄"}
    return icons.get(stype, "•")


def _signal_color(stype: str) -> str:
    colors = {"exposure_up": "#f5a623", "exposure_down": "#01b88e",
              "band_crossing": "#d1364a", "control_fail": "#d1364a",
              "control_overdue": "#f5a623", "incident": "#f5a623",
              "net_new_critical": "#d1364a", "score_change": "#01b88e"}
    return colors.get(stype, "#5a6b8c")


def _signal_text(row: object) -> str:
    from app.schemas.brief import SignalRow
    if not isinstance(row, SignalRow):
        return ""
    t = row.type
    if t == "exposure_up":
        return (f'<strong style="color:#1f2854;">Risk exposure increased overnight</strong> — '
                f'{_esc(row.exposure_driver or "controls may need strengthening")}. '
                f'Review impacted risks in the register.')
    if t == "exposure_down":
        return (f'<strong style="color:#1f2854;">Risk exposure improved overnight</strong> — '
                f'{_esc(row.exposure_driver or "control measures are showing effect")}. '
                f'Keep monitoring to sustain progress.')
    if t == "band_crossing":
        n = int(row.exposure_delta or 1)
        return (f'<strong style="color:#1f2854;">{n} risk{"s" if n != 1 else ""} escalated '
                f'to a higher severity band</strong> — '
                f'{_esc(row.exposure_driver or "confirm mitigation plans are active")}.')
    if t == "control_fail":
        n = int(row.failed_controls or 0)
        return (f'<strong style="color:#1f2854;">{n} control{"s" if n != 1 else ""} failed '
                f'effectiveness checks overnight</strong> — remediation action is required before the next review cycle.')
    if t == "control_overdue":
        n = int(row.failed_controls or 0)
        return (f'<strong style="color:#1f2854;">{n} control test{"s" if n != 1 else ""} are '
                f'past their scheduled date</strong> — schedule retesting to avoid gaps in assurance coverage.')
    if t == "incident":
        n = int(row.incident_count or 0)
        return (f'<strong style="color:#1f2854;">{n} new incident{"s" if n != 1 else ""} logged '
                f'in {_esc(row.incident_area or "General")}</strong> — '
                f'SLA clock is running. Open the register to assign response ownership.')
    return _esc(str(row.exposure_driver or ""))


def _cadence_word(sections: list[str]) -> str:
    if "quarterly_board_summary" in sections:
        return "Quarterly"
    if "monthly_posture" in sections:
        return "Monthly"
    if "weekly_digest" in sections:
        return "Weekly"
    return "Daily"


def build_brief_html(payload: object) -> str:
    """Brief email (design 17) from the BriefPayload. Every figure comes from the payload."""
    from datetime import date as _date

    from app.schemas.brief import BriefPayload
    if not isinstance(payload, BriefPayload):
        return ""

    meta = payload.meta
    ws = (meta.workspace_name if meta else "") or ""
    first = (payload.reader.first_name if payload.reader else "") or ""
    cadence = _cadence_word(meta.cadence_sections if meta else [])
    try:
        d = _date.fromisoformat(meta.generated_at) if meta else None
    except ValueError:
        d = None
    when = f" · {d.strftime('%A')} {d.day} {d.strftime('%B')}" if d is not None else ""
    greet = (payload.greeting or "Good morning").strip()

    # Headline tiles: only counts the payload holds.
    signals = payload.signal_rows or []
    n_updates = len(signals)
    n_incidents = sum(int(r.incident_count or 0) for r in signals if r.type == "incident")
    crit = int(payload.critical_count or 0)
    top = payload.top_band_label or "Top band"
    tiles = [
        (str(n_updates), f'Update{"s" if n_updates != 1 else ""} overnight', L.NAVY),
        (str(crit), f'{top} risk{"s" if crit != 1 else ""}', "#be123c" if crit else L.NAVY),
        (str(n_incidents), f'New incident{"s" if n_incidents != 1 else ""}', "#b45309" if n_incidents else L.NAVY),
    ]

    if signals:
        signal_html = L.icon_rows([(_signal_icon(r.type), _signal_color(r.type), _signal_text(r)) for r in signals])
    else:
        signal_html = L.icon_rows([("&#10003;", L.TEAL, f'<strong style="color:{L.NAVY};">No material movement overnight.</strong>')])

    daily_ex = payload.daily_exception
    if daily_ex and daily_ex.is_empty and daily_ex.empty_message:
        callout = L.callout("All clear", _esc(daily_ex.empty_message), "good")
    else:
        callout = L.callout("Recommended today", _esc(payload.recommended_action or "No immediate actions required."), "good")

    tables = payload.tables
    blocks = ""
    # The brief tone is high, medium or low (services/brief.py); high is the top band.
    tone = {"high": "critical", "medium": "medium", "low": "neutral"}
    if tables and tables.high_critical:
        blocks += L.section(f"{payload.elevated_label} risks", "&#9679;", "#be123c")
        blocks += L.record_rows([(r.id, r.description, r.level or "", tone.get(r.tone or "", "neutral"), r.action or "")
                                    for r in tables.high_critical])
    if tables and tables.volatile:
        blocks += L.section("Volatile or increasing risks", "&#9650;", "#b45309")
        blocks += L.record_rows([(r.id, r.description, r.level or "", tone.get(r.tone or "", "neutral"), "")
                                    for r in tables.volatile])
    if tables and tables.stale:
        blocks += L.section("Stale risks (30+ days without review)", "&#9203;", L.MUTED)
        blocks += L.record_rows([(r.id, r.description, r.level or "", tone.get(r.tone or "", "neutral"), "")
                                    for r in tables.stale])
    if payload.outreach:
        blocks += L.section("Suggested outreach", "&#9993;", L.TEAL)
        blocks += L.icon_rows([
            ("&#8594;", L.TEAL,
             f'<strong style="color:{L.INK};">{_esc(o.owner_name)}</strong>'
             + (f' on {L.mono(o.risk_id)}' if o.risk_id else "") + f': {_esc(o.message)}')
            for o in payload.outreach
        ])

    body = (
        L.eyebrow(f"{ws} · {cadence} Risk Brief{when}" if ws else f"{cadence} Risk Brief{when}")
        + L.h1(f"{greet}, {first}." if first else f"{greet}.")
        + L.lead("Here's what changed overnight, and what to look at first.")
        + L.stats(tiles)
        + signal_html
        + callout
        + blocks
        + L.button(L.app_url("/risks"), "Open the risk register")
        + L.para("You can change the time and recipients of this brief in Settings.", small=True, bottom=0)
    )
    pre = (payload.residual_change_summary or "").strip()
    owner = f"{ws}'s" if ws else "your"
    return L.card(
        body,
        preheader=pre or f"{n_updates} update{'s' if n_updates != 1 else ''} since the last brief.",
        reason=f"You received this because {cadence.lower()} briefs are turned on for you in {owner} SmartRisk Pulse workspace.",
        workspace=ws,
        logo_url=meta.logo_url if meta else None,
        title=f"{cadence} Risk Brief",
    )


def build_brief_subject(payload: object) -> str:
    """Source: BriefEmailService.gs _buildSubject_."""
    from app.schemas.brief import BriefPayload
    if not isinstance(payload, BriefPayload):
        return "SmartRisk · Daily Risk Brief"
    sections = payload.meta.cadence_sections if payload.meta else []
    ws       = payload.meta.workspace_name if payload.meta else "SmartRisk"
    prefix   = ""
    if "quarterly_board_summary" in sections:
        prefix = "[Quarterly] "
    elif "monthly_posture" in sections:
        prefix = "[Monthly] "
    elif "weekly_digest" in sections:
        prefix = "[Weekly] "

    daily = payload.daily_exception
    if daily and daily.is_empty:
        return f"{prefix}{ws} Brief — No material movement today"

    if payload.critical_count:
        n = payload.critical_count
        return f'{prefix}{ws} Brief — {n} {payload.top_band_label} risk{"s" if n != 1 else ""} require attention'

    if payload.signal_rows:
        n = len(payload.signal_rows)
        return f'{prefix}{ws} Brief — {n} update{"s" if n != 1 else ""} since last brief'

    return f"{prefix}{ws} · Daily Risk Brief"


def send_invite_email(
    to:             str,
    invitee_name:   str,
    invited_by:     str,
    workspace_name: str,
    role:           str,
    invite_link:    str = "",
    logo_url:       str | None = None,
) -> None:
    """Sent to a newly added workspace member (design 06)."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    name = invitee_name.strip() or "there"
    role_display = "Admin" if role == "Owner" else role
    ws = (workspace_name or "").strip()
    body = (
        L.eyebrow("You're invited")
        + L.h1(f"Join {ws} on SmartRisk Pulse")
        + L.lead(f"Hi {_esc(name)}, {L.strong(invited_by)} has added you to the {L.strong(ws)} workspace.")
        + L.details([("Workspace", _esc(ws)), ("Your role", _esc(role_display)), ("Added by", _esc(invited_by))])
        + (L.button(invite_link, "Set up your account") if invite_link else "")
        + L.section("What you'll find in Pulse")
        + L.bullets([
            "The risk register and incident log in one place",
            "Follow-ups asking you about the risks and incidents you own",
            "Reports for management and the board",
        ])
        + L.para("Sign in with this email address. If you weren't expecting this invitation, you can ignore it.", small=True)
        + L.signoff("The SmartRisk Pulse team")
    )
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": f"You've been added to {workspace_name} on SmartRisk",
        "html":    L.card(body, preheader=f"{invited_by} added you as {role_display}. Set up your account to get started.",
                          reason=f"You received this because an admin of {ws} added this email address to their workspace.",
                          workspace=ws, logo_url=logo_url),
    }
    _send(params)
    logger.info("Invite email sent | to=%s | workspace=%s", to, workspace_name)


def send_reset_email(to: str, reset_link: str, set_password: bool = False) -> None:
    """Password reset email (designs 07 and 08). Link expires in 15 minutes.
    set_password=True words it for accounts with no password yet (Google sign-up or unaccepted invite)."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")
    if set_password:
        heading = "Set a password for your account"
        intro = ("Your SmartRisk Pulse account doesn't have a password yet. If you signed up with Google, you can "
                 f"keep using {L.strong('Continue with Google')}. To also sign in with your email address and a "
                 "password, set one now.")
        label, subject = "Set password", "Set your SmartRisk Pulse password"
        ignore = "Didn't ask for this? You can ignore this email. Nothing changes on your account."
        why = "someone asked to set a password for this email address"
        pre = "Add a password so you can sign in with your email address. Link valid for 15 minutes."
    else:
        heading = "Reset your password"
        intro = ("We received a request to reset your SmartRisk Pulse password. "
                 "Use the button below to choose a new one.")
        label, subject = "Reset password", "Reset your SmartRisk Pulse password"
        ignore = ("Didn't ask for this? You can ignore this email. Your password stays the same, "
                  "and nobody can change it without this link.")
        why = "someone asked to reset the password for this email address"
        pre = "Use this link within 15 minutes to choose a new password."
    body = (
        L.eyebrow("Account security")
        + L.h1(heading)
        + L.lead(intro)
        + L.button(reset_link, label)
        + L.callout("This link expires in 15 minutes", "If it has expired, ask for a new one from the sign-in page.", "warn")
        + L.para(ignore, small=True)
        + L.signoff("The SmartRisk Pulse team")
    )
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": subject,
        "html":    L.card(body, preheader=pre, reason=f"You received this because {why}."),
    }
    _send(params)
    logger.info("Reset email sent | to=%s", to)


def _age_text(age_hours: float) -> str:
    if age_hours < 24:
        h = int(age_hours)
        return f"{h} hour{'s' if h != 1 else ''}"
    return f"{round(age_hours / 24, 1)} days"


def send_escalation_alert(
    to: str,
    incident_id: str,
    severity: str,
    age_hours: float,
    tenant_name: str,
    title: str = "",
    owner: str = "",
    logo_url: str | None = None,
) -> bool:
    """SLA breach escalation to the workspace owner (design 09). True when sent."""
    _init()
    age = _age_text(age_hours)
    ws = (tenant_name or "").strip()
    rows: list[tuple[str, str]] = [("Incident", L.mono(incident_id))]
    if title:
        rows.append(("Title", _esc(title)))
    rows.append(("Severity", L.pill(severity or "Not set", L.tone_for(severity))))
    rows.append(("Open for", _esc(age)))
    rows.append(("Owner", _esc(owner) if owner else "Not assigned"))
    body = (
        L.eyebrow("Escalation", "red")
        + L.h1(f"{incident_id} has passed its resolution target")
        + L.lead(f"An open incident in {L.strong(ws)} is overdue. As workspace owner, you're receiving this escalation.")
        + L.callout(f"Open for {age}, past its target",
                    "Check in with the owner today." if owner else "Assign an owner today.", "alert")
        + L.details(rows)
        + L.button(L.app_url(f"/incidents?incident={_url_quote(incident_id)}"), "Open the incident")
        + L.para("Update the incident once you know where it stands, or agree a new target date with the owner.")
        + L.signoff("SmartRisk Pulse")
    )
    html = L.card(
        body,
        preheader=f"{incident_id}, {severity} severity, open for {age} and past its target.",
        reason=f"You received this because you are an owner of the {ws} workspace and auto-escalation is on.",
        workspace=ws, logo_url=logo_url,
    )
    try:
        resend.Emails.send({
            "from": settings.RESEND_FROM_EMAIL or "SmartRisk Pulse <noreply@smartrisksheets.com>",
            "to": [to],
            "subject": f"[SmartRisk] SLA Breach — {incident_id} ({severity})",
            "html": html,
        })
    except Exception:
        logger.warning("send_escalation_alert failed for incident=%s to=%s", incident_id, to)
        return False
    return True


def _email_id(sent: object) -> str:
    """Resend's id for an accepted email, so a later bounce report can find it."""
    got = sent.get("id") if isinstance(sent, dict) else None
    return str(got) if got else ''


def _owner_reason(workspace: str, many: bool) -> str:
    ws = (workspace or "").strip() or "Your organisation"
    return (f"You received this because {ws} named you as the owner of "
            f"{'these records' if many else 'this record'} in SmartRisk Pulse.")


def send_owner_request_email(
    *,
    to: str,
    workspace: str,
    record_type: str,
    url: str,
    days: int,
    ref: str,
    title: str,
    rating: str,
    due: str,
    ask: str,
    reason: str,
    logo_url: str | None = None,
) -> str | None:
    """Owner follow-up email (design 10): reference, title, why, rating, due date and one Respond button.

    No description, notes or figures, because the owner may be outside the organisation.
    Returns Resend's email id ('' if Resend gave none) when accepted, None when not sent.
    """
    if not settings.RESEND_API_KEY or not settings.RESEND_FROM_EMAIL or not to:
        return None
    _init()
    noun = 'risk' if record_type == 'risk' else 'incident'
    rating_label = 'Rating' if record_type == 'risk' else 'Severity'
    due_label = 'Target date' if record_type == 'risk' else 'Resolve by'
    body = (
        L.eyebrow("Action needed")
        + L.h1(f"Action needed on {noun} {ref}")
        + L.lead(_esc(ask))
        + L.details([
            ("Reference", L.mono(ref)),
            ("Title", _esc(title)),
            (rating_label, L.pill(rating, L.tone_for(rating)) if rating else "Not set"),
            (due_label, _esc(due or "Not set")),
            ("Why you", _esc(reason)),
        ])
        + L.button(url, "Respond now")
        + L.para(f"It takes about a minute. The link works for {days} days and only for this {noun}. "
                 "The full record is behind the link.", small=True)
        + L.signoff(_team(workspace))
    )
    try:
        sent = resend.Emails.send({
            "from": settings.RESEND_FROM_EMAIL,
            "to": [to],
            "subject": f"[{workspace}] Action needed: {ref}",
            "html": L.card(body, preheader=f"{title}: {reason}" if reason else title,
                           reason=_owner_reason(workspace, False), workspace=workspace, logo_url=logo_url),
        })
    except Exception:
        logger.warning("send_owner_request_email failed | ref=%s", ref)
        return None
    return _email_id(sent)


def send_owner_summary_email(
    *, to: str, workspace: str, items: list[dict[str, Any]], days: int, logo_url: str | None = None,
) -> str | None:
    """One daily email per owner (designs 11 and 12): each item with its reference, title, why,
    rating, due date and its own Respond button. Reminders are marked. Same minimal content rule
    as send_owner_request_email. Returns Resend's email id ('' if none given), None when not sent.
    """
    if not settings.RESEND_API_KEY or not settings.RESEND_FROM_EMAIL or not to or not items:
        return None
    _init()
    cards: list[str] = []
    for it in items:
        is_risk = it.get('record_type') == 'risk'
        rating = str(it.get('rating') or '')
        tag = (L.pill("Reminder", "medium") + "&nbsp; " if it.get('reminder') else "") + _esc(str(it.get("reason", "")))
        meta = (
            f"{'Rating' if is_risk else 'Severity'}: {_esc(rating or 'Not set')} · "
            f"{'Target date' if is_risk else 'Resolve by'}: {_esc(str(it.get('due') or 'Not set'))}"
        )
        cards.append(L.item_card('Risk' if is_risk else 'Incident', str(it.get("ref", "")), str(it.get("title", "")),
                                 tag, meta, str(it.get("url", "")), "Respond"))
    n = len(items)
    reminders = sum(1 for it in items if it.get('reminder'))
    all_reminders = reminders == n
    if all_reminders:
        head = f'{n} item{"s are" if n != 1 else " is"} still waiting for your response'
        intro = "We asked about this earlier and have not had an answer yet. A quick answer keeps the register accurate."
        tail = "If someone else owns this now, say so in your response and the risk team will reassign it."
    else:
        head = (f'{n} item{"s" if n != 1 else ""} need{"" if n != 1 else "s"} your response'
                + (f', including {reminders} reminder{"s" if reminders != 1 else ""}' if reminders else ''))
        intro = "Each answer takes about a minute." + (" Start with the one at the top." if n > 1 else "")
        tail = (f"Each link works for {days} days and only for its own item. "
                "A link from an earlier email for the same item still works.")
    body = (
        L.eyebrow("Reminder" if all_reminders else "Your follow-ups for today")
        + L.h1(head)
        + L.lead(_esc(intro))
        + "".join(cards)
        + L.para(_esc(tail), small=True)
        + L.signoff(_team(workspace))
    )
    first = str(items[0].get('ref', ''))
    subject = f"[{workspace}] Action needed: {first}" if n == 1 else f"[{workspace}] Action needed: {n} items"
    if all_reminders:
        subject = f"[{workspace}] Reminder: " + (first if n == 1 else f"{n} items need your response")
    pre = "; ".join(f'{it.get("title", "")}: {it.get("reason", "")}' for it in items[:2])
    try:
        sent = resend.Emails.send({
            "from": settings.RESEND_FROM_EMAIL,
            "to": [to],
            "subject": subject,
            "html": L.card(body, preheader=pre, reason=_owner_reason(workspace, n > 1),
                           workspace=workspace, logo_url=logo_url),
        })
    except Exception:
        logger.warning("send_owner_summary_email failed | items=%d", n)
        return None
    return _email_id(sent)


async def send_brief_email(
    to: str,
    bcc: list[str],
    subject: str,
    html: str,
) -> None:
    """
    Send the brief via Resend. Non-blocking: caller wraps in try/except.
    Source: BriefEmailService.gs GmailApp.sendEmail pattern.
    """
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": subject,
        "html":    html,
    }
    if bcc:
        params["bcc"] = bcc  # type: ignore[typeddict-unknown-key]

    await asyncio.to_thread(resend.Emails.send, params)
    logger.info("Brief email sent | to=%s | subject=%s", to, subject)


def send_payment_receipt_email(
    to: str,
    workspace_name: str,
    amount: float,
    currency: str,
    paid_at: str,
    receipt_no: str,
    pdf_bytes: bytes,
) -> None:
    """Payment receipt with the PDF attached (design 13). SmartRisk-branded, workspace badge."""
    import base64
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    amount_str = f"{currency} {amount:,.2f}"
    file_name = f"receipt-{receipt_no.lower()}.pdf"
    body = (
        L.eyebrow("Payment receipt")
        + L.h1("Thank you for your payment")
        + L.lead(f"This confirms the payment recorded for the {L.strong(workspace_name)} workspace.")
        + L.money_box("Amount paid", amount_str)
        + L.details([("Receipt number", L.mono(receipt_no)), ("Workspace", _esc(workspace_name)),
                     ("Payment date", _esc(paid_at))])
        + L.attachment(file_name, "Your full receipt is attached. Keep it for your records.")
        + L.para(f"Questions about this payment? Email {L.link('mailto:info@smartrisksheets.com', 'info@smartrisksheets.com')}.",
                 small=True)
        + L.signoff("The SmartRisk Pulse team")
    )
    html_body = L.card(
        body,
        preheader=f"Receipt {receipt_no} for {amount_str}. PDF attached.",
        reason="You received this receipt because a payment was recorded for this workspace. "
               "Replies to this address are not read.",
        badge=workspace_name, not_read=False, title="Payment receipt",
    )

    pdf_b64 = base64.b64encode(pdf_bytes).decode()
    params: resend.Emails.SendParams = {
        "from":        settings.RESEND_FROM_EMAIL,
        "to":          [to],
        "subject":     f"Payment Receipt — {workspace_name} ({amount_str})",
        "html":        html_body,
        "attachments": [
            {
                "filename": file_name,
                "content":  pdf_b64,
            }
        ],
    }
    _send(params)
    logger.info("Receipt email sent | to=%s | workspace=%s", to, workspace_name)


def send_trial_expiry_reminder(
    to: str,
    workspace_name: str,
    days_remaining: int,
    reminder_num: int,
) -> None:
    """Trial ended notice to the workspace owner (design 14). SmartRisk-branded, workspace badge."""
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")

    day_word = "day" if days_remaining == 1 else "days"
    left = f"{days_remaining} {day_word} left"
    subject = f"Action required: your SmartRisk trial for {workspace_name} has expired"
    mailto = f"mailto:info@smartrisksheets.com?subject=Upgrade%20request%3A%20{_url_quote(workspace_name)}"
    body = (
        L.eyebrow("Trial ended", "red" if days_remaining <= 2 else "amber")
        + L.h1(f"Keep {workspace_name}'s risk data: {left}")
        + L.lead(f"Your SmartRisk Pulse trial for {L.strong(workspace_name)} has ended. Your data is safe for now.")
        + L.callout(left, "If the workspace isn't upgraded in time, it may be permanently deleted, with all its "
                          "risks, incidents, reports and audit logs.", "alert" if days_remaining <= 2 else "warn")
        + L.button(mailto, "Upgrade my workspace")
        + L.para("The button opens an email to our team. We'll reply and take it from there.", small=True)
        + L.para(f"This is reminder {int(reminder_num)} of 4. If you think this is a mistake, email "
                 f"{L.link('mailto:info@smartrisksheets.com', 'info@smartrisksheets.com')}.", small=True)
        + L.signoff("The SmartRisk Pulse team")
    )
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": subject,
        "html":    L.card(body, preheader=f"Upgrade within {days_remaining} {day_word} to keep your risks, incidents and reports.",
                          reason="You received this because you own this workspace.", badge=workspace_name,
                          title="Trial ended"),
    }
    _send(params)
    logger.info(
        "Trial expiry reminder sent | to=%s | workspace=%s | reminder=%d | days_remaining=%d",
        to, workspace_name, reminder_num, days_remaining,
    )

# ── Ask Pulse content backlog ─────────────────────────────────────────────────

def build_help_gaps_html(gaps: list, days: int) -> str:
    """Weekly list of questions Ask Pulse could not answer (design 15). Query text is escaped."""
    n = len(gaps)
    total = sum(int(g.searches) for g in gaps)
    body = (
        L.eyebrow("Ask Pulse · weekly")
        + L.h1(f"{n} question{'s' if n != 1 else ''} Ask Pulse couldn't answer")
        + L.lead(f"The last {int(days)} days, across all workspaces, most asked first. Each one is a help entry "
                 "to write, or a keyword to add to an existing entry.")
        + L.stats([(str(n), "Unanswered questions", L.NAVY), (str(total), "Searches in total", L.TEAL_TEXT)])
        + L.grid([("Question", "left"), ("Searches", "right"), ("Emailed", "right"), ("Workspaces", "right")],
                 [[f"“{g.query}”", str(g.searches), str(g.emailed), str(g.workspaces)] for g in gaps])
        + L.para("“Emailed” counts how many times a user sent the question to the SmartRisk team from Ask Pulse.",
                 small=True, bottom=0)
    )
    top = ", ".join(f"{g.query} ({g.searches})" for g in gaps[:2])
    return L.card(body, preheader=top, reason="Internal report for the SmartRisk team. Sent automatically every Monday.",
                  badge="Internal", not_read=False, title="Ask Pulse weekly")


def send_help_gaps_email(to: str, gaps: list, days: int) -> None:
    _init()
    if not settings.RESEND_FROM_EMAIL:
        raise ServerError("Email sending is not set up on the server.")
    params: resend.Emails.SendParams = {
        "from":    settings.RESEND_FROM_EMAIL,
        "to":      [to],
        "subject": f"Ask Pulse: {len(gaps)} unanswered question{'s' if len(gaps) != 1 else ''} this week",
        "html":    build_help_gaps_html(gaps, days),
    }
    _send(params)
    logger.info("Help gaps email sent | to=%s | gaps=%d", to, len(gaps))
