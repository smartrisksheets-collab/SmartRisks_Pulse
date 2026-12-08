"""Shared layout for every email the app sends (partner redesign, December 2026).

One card: a header, the body built from the parts below, and a footer.
- Workspace emails (owners, submitters, invites, the brief, reports, escalations) lead
  with the workspace logo and name; SmartRisk appears only in the footer.
- SmartRisk emails (password, trial, receipt, internal reports) lead with SmartRisk.

Every part escapes the text it is given. Parts marked "html" take markup that the
caller already built from escaped parts; never pass typed text to them.
Inline styles and tables only, so Outlook and Gmail render the same.
"""

import re
from html import escape as _esc

from app.core.config import settings

NAVY = "#1F2854"
TEAL = "#01b88e"
TEAL_TEXT = "#00805f"
INK = "#1e293b"
BODY = "#334155"
MUTED = "#5a6b8c"
LINE = "#dde3f0"
SOFT = "#f6f8fc"
FONT = "font-family:Inter,'Segoe UI',Helvetica,Arial,sans-serif;"
MONO = "font-family:Consolas,Menlo,monospace;"
_T = 'role="presentation" cellpadding="0" cellspacing="0" border="0"'
_TW = 'role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"'

SMARTRISK_LOGO = "https://smartrisksheets.com/wp-content/uploads/2025/09/cropped-Smartrisksheets-favicon-v2.png"
COMPANY_LINE = (
    "SmartRisk Pulse is a product of SmartRisk Sheets Technologies Limited · "
    "RC 9170218 · NDPC/DCP/12625 · Lagos, Nigeria"
)
NOT_READ = "This is an automated message. Replies to this address are not read."

# Pill colours by tone. Band and severity names differ per workspace, so callers map to a tone.
_PILL = {
    "critical": ("#ffe4e6", "#9f1239"),
    "high": ("#ffedd5", "#9a3412"),
    "medium": ("#fef3c7", "#854d0e"),
    "low": ("#dcfce7", "#166534"),
    "info": ("#e0e7ff", NAVY),
    "neutral": ("#eef1f6", MUTED),
}
_EYEBROW = {"teal": TEAL_TEXT, "red": "#9f1239", "amber": "#9a3412", "muted": MUTED}


def app_url(path: str = "") -> str:
    """A link into the app, built from the configured frontend address, never the request."""
    base = next((u.strip() for u in settings.FRONTEND_URL.split(",") if u.strip()), "").rstrip("/")
    return f"{base}{path}"


def safe_colour(value: object, default: str = NAVY) -> str:
    """A #hex colour for a style attribute. Anything else (report data comes from the request) gets the default."""
    v = str(value or "").strip()
    return v if re.fullmatch(r"#[0-9a-fA-F]{3,8}", v) else default


def tone_for(label: str | None) -> str:
    """Pill tone for a rating or severity word (Critical, Very High, High, Medium, Low)."""
    t = (label or "").strip().lower()
    if t in ("critical", "extreme", "very high", "severe"):
        return "critical"
    if t in ("high", "major"):
        return "high"
    if t in ("medium", "moderate"):
        return "medium"
    if t in ("low", "minor", "very low", "negligible"):
        return "low"
    return "neutral"


# ── Text parts ──────────────────────────────────────────────────────────────

def eyebrow(text: str, colour: str = "teal") -> str:
    c = _EYEBROW.get(colour, TEAL_TEXT)
    return (f'<p style="margin:0 0 8px;{FONT}font-size:12px;font-weight:700;letter-spacing:1.4px;'
            f'text-transform:uppercase;color:{c};">{_esc(text)}</p>')


def h1(text: str) -> str:
    return (f'<h1 style="margin:0 0 12px;{FONT}font-size:26px;line-height:1.25;font-weight:800;'
            f'color:{NAVY};">{_esc(text)}</h1>')


def lead(html: str, colour: str = BODY) -> str:
    """Opening paragraph. html: escaped by the caller."""
    return f'<p style="margin:0 0 22px;{FONT}font-size:16px;line-height:1.6;color:{colour};">{html}</p>'


def para(html: str, small: bool = False, bottom: int = 22) -> str:
    """A paragraph. html: escaped by the caller."""
    size, colour = ("13px", MUTED) if small else ("15px", BODY)
    return f'<p style="margin:0 0 {bottom}px;{FONT}font-size:{size};line-height:1.6;color:{colour};">{html}</p>'


def strong(text: str) -> str:
    return f'<strong style="color:{INK};">{_esc(text)}</strong>'


def mono(text: str) -> str:
    return f'<span style="{MONO}white-space:nowrap;">{_esc(text)}</span>'


def pill(text: str, tone: str = "neutral") -> str:
    bg, fg = _PILL.get(tone, _PILL["neutral"])
    return (f'<span style="display:inline-block;background:{bg};color:{fg};font-size:11px;font-weight:700;'
            f'{FONT}line-height:16px;padding:3px 9px;border-radius:999px;white-space:nowrap;">{_esc(text)}</span>')


def signoff(team: str) -> str:
    return para(f'Best regards,<br><strong style="color:{INK};">{_esc(team)}</strong>', bottom=0)


def link(url: str, text: str) -> str:
    return f'<a href="{_esc(url)}" style="color:{TEAL_TEXT};font-weight:700;">{_esc(text)}</a>'


# ── Blocks ──────────────────────────────────────────────────────────────────

def button(url: str, text: str, small: bool = False) -> str:
    pad, size, radius = ("10px 20px", "14px", "9px") if small else ("13px 26px", "15px", "10px")
    margin = "0" if small else "0 0 20px"
    return (f'<table {_T} style="margin:{margin};border-collapse:separate;"><tr><td align="center" bgcolor="{TEAL}" '
            f'style="border-radius:{radius};">'
            f'<a href="{_esc(url)}" target="_blank" style="display:inline-block;padding:{pad};{FONT}'
            f'font-size:{size};font-weight:700;color:#ffffff;text-decoration:none;border-radius:{radius};">'
            f'{_esc(text)}</a></td></tr></table>')


def details(rows: list[tuple[str, str]], title: str | None = None) -> str:
    """Label and value rows in a soft box. Values are html (use mono, pill, or escape)."""
    head = (f'<tr><td colspan="2" style="padding:0 0 8px;{FONT}font-size:11px;font-weight:700;'
            f'letter-spacing:1.2px;text-transform:uppercase;color:{MUTED};">{_esc(title)}</td></tr>'
            if title else "")
    body = "".join(
        f'<tr><td valign="top" style="padding:9px 14px 9px 0;border-top:1px solid {LINE};{FONT}font-size:13px;'
        f'color:{MUTED};width:34%;">{_esc(label)}</td>'
        f'<td valign="top" style="padding:9px 0;border-top:1px solid {LINE};{FONT}font-size:14px;color:{INK};'
        f'font-weight:600;line-height:1.5;">{value}</td></tr>'
        for label, value in rows
    )
    return (f'<table {_TW} style="background:{SOFT};border:1px solid {LINE};border-radius:12px;margin:0 0 22px;">'
            f'<tr><td style="padding:16px 18px 8px;"><table {_TW}>{head}{body}</table></td></tr></table>')


def quote(label: str, text: str) -> str:
    """A message from a person (reviewer, risk team), with a teal bar."""
    body = _esc(text).replace("\n", "<br>")
    return (f'<table {_TW} style="margin:0 0 22px;"><tr><td width="4" bgcolor="{TEAL}" '
            f'style="width:4px;border-radius:2px;"></td><td style="padding:4px 0 4px 16px;">'
            f'<div style="{FONT}font-size:11px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;'
            f'color:{MUTED};margin-bottom:6px;">{_esc(label)}</div>'
            f'<div style="{FONT}font-size:16px;line-height:1.6;color:{INK};">{body}</div></td></tr></table>')


def callout(title: str, text_html: str, kind: str = "good") -> str:
    """A tinted box with an icon. kind: good (teal tick), alert (red !), warn (amber clock).
    text_html: escaped by the caller."""
    bg, border, fg, icon = {
        "good": ("#ecfbf5", "#a7e6cf", "#00664d", "&#10003;"),
        "alert": ("#fff1f2", "#fecdd3", "#9f1239", "!"),
        "warn": ("#fffbeb", "#fde68a", "#854d0e", "&#9201;"),
    }[kind]
    return (f'<table {_TW} style="background:{bg};border:1px solid {border};border-radius:12px;margin:0 0 20px;">'
            f'<tr><td style="padding:16px 18px;"><table {_TW}><tr>'
            f'<td valign="top" width="30" style="width:30px;padding:0 10px 0 0;font-family:Arial,sans-serif;'
            f'font-size:18px;line-height:22px;color:{fg};font-weight:700;">{icon}</td>'
            f'<td valign="top"><div style="{FONT}font-size:15px;font-weight:700;color:{fg};line-height:22px;">'
            f'{_esc(title)}</div>'
            + (f'<div style="{FONT}font-size:14px;color:{BODY};line-height:1.55;margin-top:4px;">{text_html}</div>'
               if text_html else "")
            + '</td></tr></table></td></tr></table>')


def steps(labels: list[str], done: int) -> str:
    """Progress tracker: the first `done` steps get a tick, the rest their number."""
    cells = []
    w = f"{100 // max(len(labels), 1)}%"
    for i, label in enumerate(labels):
        ok = i < done
        dot = "&#10003;" if ok else str(i + 1)
        bg = TEAL if ok else NAVY if i == done else "#cbd5e1"
        cells.append(
            f'<td align="center" valign="top" style="width:{w};"><table {_T} align="center"><tr>'
            f'<td width="28" height="28" align="center" valign="middle" bgcolor="{bg}" style="width:28px;height:28px;'
            f'border-radius:14px;font-family:Arial,sans-serif;font-size:13px;font-weight:700;color:#ffffff;">{dot}</td>'
            f'</tr></table><div style="{FONT}font-size:12px;font-weight:700;color:{NAVY};margin-top:6px;'
            f'line-height:1.3;">{_esc(label)}</div></td>'
        )
    return (f'<table {_TW} style="margin:0 0 24px;border-top:1px solid {LINE};border-bottom:1px solid {LINE};">'
            f'<tr><td style="padding:16px 0;"><table {_TW}><tr>{"".join(cells)}</tr></table></td></tr></table>')


def stats(items: list[tuple[str, str, str]]) -> str:
    """Number tiles: (value, label, colour)."""
    n = len(items)
    if not n:
        return ""
    w = f"{100 // n}%"
    cells = "".join(
        f'<td align="center" valign="top" style="width:{w};padding:14px 6px;'
        f'{"" if i == n - 1 else f"border-right:1px solid {LINE};"}">'
        f'<div style="{FONT}font-size:24px;font-weight:800;color:{colour};line-height:1.1;">{_esc(value)}</div>'
        f'<div style="{FONT}font-size:12px;color:{MUTED};margin-top:5px;line-height:1.3;">{_esc(label)}</div></td>'
        for i, (value, label, colour) in enumerate(items)
    )
    return (f'<table {_TW} style="background:#ffffff;border:1px solid {LINE};border-radius:12px;margin:0 0 22px;">'
            f'<tr>{cells}</tr></table>')


def facts(items: list[tuple[str, str, str]]) -> str:
    """A row of small label and value cells: (label, value, colour). Report posture."""
    n = len(items)
    if not n:
        return ""
    w = f"{100 // n}%"
    cells = "".join(
        f'<td align="center" valign="top" style="width:{w};padding:10px 6px;'
        f'{"" if i == n - 1 else f"border-right:1px solid {LINE};"}">'
        f'<div style="{FONT}font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;'
        f'color:{MUTED};">{_esc(label)}</div>'
        f'<div style="{FONT}font-size:15px;font-weight:700;color:{colour};margin-top:4px;">{_esc(value)}</div></td>'
        for i, (label, value, colour) in enumerate(items)
    )
    return (f'<table {_TW} style="background:{SOFT};border:1px solid {LINE};border-radius:12px;margin:0 0 22px;">'
            f'<tr>{cells}</tr></table>')


def section(title: str, icon: str = "", icon_colour: str = MUTED) -> str:
    """A small heading inside the body. icon: an html entity."""
    mark = f'<span style="color:{icon_colour};">{icon}</span>&nbsp; ' if icon else ""
    return f'<p style="margin:8px 0 10px;{FONT}font-size:16px;font-weight:800;color:{NAVY};">{mark}{_esc(title)}</p>'


def record_rows(rows: list[tuple[str, str, str, str, str]]) -> str:
    """Reference, title, pill text, pill tone, note (may be empty). Lists of risks in the brief."""
    if not rows:
        return ""
    body = "".join(
        f'<tr><td valign="top" style="padding:10px 0;border-bottom:1px solid #eef1f6;{MONO}font-size:13px;font-weight:700;'
        f'color:{NAVY};width:110px;white-space:nowrap;">{_esc(ref)}</td>'
        f'<td style="padding:10px 8px;border-bottom:1px solid #eef1f6;{FONT}font-size:14px;color:{BODY};">{_esc(title)}'
        + (f'<div style="font-size:12.5px;color:{TEAL_TEXT};margin-top:3px;">&#8594; {_esc(note)}</div>' if note else "")
        + f'</td><td align="right" valign="top" style="padding:10px 0;border-bottom:1px solid #eef1f6;">'
        f'{pill(label, tone) if label else ""}</td></tr>'
        for ref, title, label, tone, note in rows
    )
    return f'<table {_TW} style="margin:0 0 16px;">{body}</table>'


def icon_rows(rows: list[tuple[str, str, str]]) -> str:
    """Icon, colour, text html (escaped by the caller). Signals in the brief."""
    if not rows:
        return ""
    body = "".join(
        f'<tr><td valign="top" width="40" style="width:40px;padding:14px 0;"><table {_T}><tr>'
        f'<td width="30" height="30" align="center" valign="middle" style="width:30px;height:30px;border-radius:15px;'
        f'background:{colour}1f;font-family:Arial,sans-serif;font-size:15px;font-weight:700;color:{colour};">{icon}</td>'
        f'</tr></table></td><td valign="middle" style="padding:14px 0;border-bottom:1px solid #eef1f6;{FONT}'
        f'font-size:15px;line-height:1.55;color:{BODY};">{text}</td></tr>'
        for icon, colour, text in rows
    )
    return f'<table {_TW} style="margin:0 0 18px;">{body}</table>'


def bullets(items: list[str], colour: str = TEAL) -> str:
    """Plain bullet list; items are plain text and get escaped."""
    if not items:
        return ""
    body = "".join(
        f'<tr><td valign="top" width="18" style="width:18px;padding:5px 0;{FONT}font-size:14px;color:{colour};">'
        f'&#9679;</td><td style="padding:5px 0;{FONT}font-size:14px;line-height:1.55;color:{BODY};">{_esc(b)}</td></tr>'
        for b in items
    )
    return f'<table {_TW} style="margin:0 0 20px;">{body}</table>'


def item_card(kind: str, ref: str, title: str, tag_html: str, meta_html: str, url: str, button_text: str) -> str:
    """One record with its own button (owner follow-up summary). tag_html, meta_html: built from parts."""
    return (f'<table {_TW} style="border:1px solid {LINE};border-radius:12px;margin:0 0 14px;"><tr>'
            f'<td style="padding:16px 18px;"><div style="margin-bottom:8px;">{pill(kind, "info")}&nbsp;'
            f'<span style="{MONO}font-size:13px;color:{MUTED};">{_esc(ref)}</span></div>'
            f'<div style="{FONT}font-size:16px;font-weight:800;color:{NAVY};margin-bottom:4px;">{_esc(title)}</div>'
            + (f'<div style="{FONT}font-size:14px;color:{BODY};margin-bottom:8px;">{tag_html}</div>' if tag_html else "")
            + f'<div style="{FONT}font-size:12.5px;color:{MUTED};margin-bottom:14px;">{meta_html}</div>'
            + button(url, button_text, small=True) + '</td></tr></table>')


def money_box(label: str, amount: str) -> str:
    return (f'<table {_TW} style="background:{NAVY};border-radius:12px;margin:0 0 20px;"><tr>'
            f'<td style="padding:20px 22px;"><div style="{FONT}font-size:11px;font-weight:700;letter-spacing:1.4px;'
            f'text-transform:uppercase;color:#a7dccb;">{_esc(label)}</div>'
            f'<div style="{FONT}font-size:32px;font-weight:800;color:#ffffff;margin-top:6px;">{_esc(amount)}</div>'
            f'</td></tr></table>')


def attachment(file_name: str, note: str) -> str:
    return (f'<table {_TW} style="border:1px solid {LINE};border-radius:12px;margin:0 0 20px;"><tr>'
            f'<td width="48" style="width:48px;padding:14px 0 14px 16px;"><table {_T}><tr>'
            f'<td width="36" height="44" align="center" valign="bottom" bgcolor="#be123c" style="width:36px;height:44px;'
            f'border-radius:5px;font-family:Arial,sans-serif;font-size:10px;font-weight:800;color:#ffffff;'
            f'padding-bottom:6px;">PDF</td></tr></table></td><td style="padding:14px 16px;">'
            f'<div style="{FONT}font-size:14px;font-weight:700;color:{NAVY};">{_esc(file_name)}</div>'
            f'<div style="{FONT}font-size:12px;color:{MUTED};margin-top:3px;">{_esc(note)}</div></td></tr></table>')


def grid(headers: list[tuple[str, str]], rows: list[list[str]]) -> str:
    """A small data table. headers: (text, align). rows: plain text cells, escaped here."""
    head = "".join(
        f'<td align="{a}" style="padding:8px 10px;background:{NAVY};{FONT}font-size:12px;font-weight:700;'
        f'color:#ffffff;">{_esc(t)}</td>' for t, a in headers
    )
    body = "".join(
        "<tr>" + "".join(
            f'<td align="{headers[i][1]}" style="padding:9px 10px;border-top:1px solid {LINE};{FONT}font-size:13px;'
            f'color:{INK};">{_esc(c)}</td>' for i, c in enumerate(r)
        ) + "</tr>"
        for r in rows
    )
    return (f'<table {_TW} style="border:1px solid {LINE};border-radius:10px;overflow:hidden;margin:0 0 20px;">'
            f'<tr>{head}</tr>{body}</table>')


# ── Card ────────────────────────────────────────────────────────────────────

def _brand_header(workspace: str | None, logo_url: str | None, badge: str | None) -> str:
    """workspace set: workspace logo (or first letter) and name. Otherwise SmartRisk with an optional badge."""
    cell = f'{FONT}font-size:17px;font-weight:800;color:#ffffff;'
    if workspace is not None:
        name = workspace.strip() or "Risk team"
        if logo_url:
            mark = (f'<td valign="middle" style="padding-right:12px;"><table {_T}><tr>'
                    f'<td bgcolor="#ffffff" style="background:#ffffff;border-radius:8px;padding:4px 6px;">'
                    f'<img src="{_esc(logo_url)}" height="28" alt="{_esc(name)}" '
                    f'style="height:28px;width:auto;max-width:120px;display:block;"></td></tr></table></td>')
        else:
            mark = (f'<td valign="middle" width="44" style="width:44px;"><table {_T}><tr>'
                    f'<td width="32" height="32" align="center" valign="middle" bgcolor="{TEAL}" style="width:32px;'
                    f'height:32px;border-radius:8px;font-family:Arial,sans-serif;font-size:15px;font-weight:800;'
                    f'color:#ffffff;">{_esc(name[:1].upper())}</td></tr></table></td>')
        title = f'<td valign="middle" width="100%" style="{cell}">{_esc(name)}</td>'
        right = ""
    else:
        mark = (f'<td valign="middle" width="40" style="width:40px;"><img src="{SMARTRISK_LOGO}" width="30" '
                f'height="30" alt="SmartRisk" style="width:30px;height:30px;border-radius:6px;"></td>')
        title = f'<td valign="middle" style="{cell}">SmartRisk Pulse</td>'
        right = (f'<td align="right" valign="middle" style="{FONT}font-size:13px;"><span style="display:inline-block;'
                 f'border:1px solid #3b4675;border-radius:999px;padding:5px 12px;color:#ffffff;font-weight:600;">'
                 f'{_esc(badge)}</span></td>') if badge else ""
    return (f'<tr><td class="sr-pad" style="background:{NAVY};padding:20px 36px;"><table {_TW}><tr>'
            f'{mark}{title}{right}</tr></table></td></tr>'
            f'<tr><td height="4" bgcolor="{TEAL}" style="height:4px;line-height:4px;font-size:0;">&nbsp;</td></tr>')


def card(
    body: str,
    *,
    preheader: str,
    reason: str,
    workspace: str | None = None,
    logo_url: str | None = None,
    badge: str | None = None,
    not_read: bool = True,
    title: str = "SmartRisk Pulse",
) -> str:
    """The whole email. body: html built from the parts above.
    workspace: a workspace email (its logo and name lead). None: a SmartRisk email.
    reason: plain text, why the reader got this email."""
    foot_reason = _esc(reason) + (f" {NOT_READ}" if not_read else "")
    company = COMPANY_LINE if workspace is None else f"Sent with SmartRisk Pulse. {COMPANY_LINE}"
    return (
        '<!DOCTYPE html><html lang="en" xmlns="http://www.w3.org/1999/xhtml"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">'
        f'<title>{_esc(title)}</title>'
        f'<style>body{{margin:0;padding:0;background:{SOFT};}} table{{border-collapse:collapse;}} '
        f'img{{border:0;display:block;}} a{{color:{TEAL_TEXT};}}'
        '@media only screen and (max-width:660px){.sr-card{width:100%!important;border-radius:0!important;}'
        '.sr-pad{padding-left:22px!important;padding-right:22px!important;}h1{font-size:23px!important;}}'
        '</style></head>'
        f'<body style="margin:0;padding:0;background:{SOFT};">'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;'
        f'color:{SOFT};">{_esc(preheader)}</div>'
        f'<table {_TW} style="background:{SOFT};"><tr><td align="center" style="padding:28px 12px;">'
        f'<table {_T} class="sr-card" width="640" style="width:640px;max-width:640px;background:#ffffff;'
        f'border:1px solid {LINE};border-radius:16px;overflow:hidden;">'
        + _brand_header(workspace, logo_url, badge)
        + f'<tr><td class="sr-pad" style="padding:34px 36px 30px;">{body}</td></tr>'
        + f'<tr><td class="sr-pad" style="background:{SOFT};border-top:1px solid {LINE};padding:20px 36px 24px;">'
        f'<p style="margin:0 0 6px;{FONT}font-size:12px;line-height:1.6;color:{MUTED};">{foot_reason}</p>'
        f'<p style="margin:0;{FONT}font-size:11px;line-height:1.6;color:#8a96ad;">{_esc(company)}</p>'
        '</td></tr></table></td></tr></table></body></html>'
    )
