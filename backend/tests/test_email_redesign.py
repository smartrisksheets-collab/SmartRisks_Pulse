"""
backend/tests/test_email_redesign.py

Partner email redesign (2026-12-08): every email is built on services/email_layout.py.
- Workspace emails lead with the workspace logo (or its first letter) and name.
- Public form submissions get an EXT-YYYY-NNNN reference (migration 084), in order per workspace.
- A returned submission links back to the same public form ("Submit again").
- The report email shows only figures the report holds, never sample values.
- The brief button uses the configured app address, not a fixed domain.
"""

import os
import re
import uuid
from unittest.mock import patch

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.schemas.external import ExternalRiskSubmit
from app.services import email as E
from app.services import email_layout as L
from app.services import external as ext_svc

LOGO = "https://cdn.example.com/logo.png"


@pytest_asyncio.fixture
async def session(seed):  # type: ignore[no-untyped-def]
    engine = create_async_engine(os.environ["DATABASE_URL"], echo=False)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        yield s
    await engine.dispose()


def _capture(fn, *args, **kwargs) -> str:  # type: ignore[no-untyped-def]
    sent: list[dict] = []
    with patch("resend.Emails.send", side_effect=lambda p: sent.append(p) or {"id": "x"}), \
         patch.object(E.settings, "RESEND_FROM_EMAIL", "noreply@test.com"), \
         patch.object(E.settings, "RESEND_API_KEY", "re_test"):
        fn(*args, **kwargs)
    assert sent, "no email was sent"
    return str(sent[-1]["html"])


def test_workspace_header_uses_logo_and_name() -> None:
    html = L.card("x", preheader="p", reason="r", workspace="Demo Bank", logo_url=LOGO)
    assert f'src="{LOGO}"' in html
    assert "Demo Bank" in html
    assert L.SMARTRISK_LOGO not in html
    assert "Sent with SmartRisk Pulse." in html


def test_workspace_header_without_logo_shows_first_letter() -> None:
    html = L.card("x", preheader="p", reason="r", workspace="demo bank")
    assert ">D</td>" in html
    assert L.SMARTRISK_LOGO not in html


def test_smartrisk_header_for_account_emails() -> None:
    html = _capture(E.send_reset_email, "x@example.com", "https://app.example.com/reset?t=1")
    assert L.SMARTRISK_LOGO in html
    assert "15 minutes" in html


def test_report_colour_from_request_cannot_break_style() -> None:
    assert L.safe_colour('red;background:url(x)') == L.NAVY
    assert L.safe_colour("#01b88e") == "#01b88e"


def test_report_email_has_no_sample_figures() -> None:
    html = E._build_email_html("Q4 Risk Report", {}, {}, "Demo Bank", "8 December 2026", "q4.pdf", LOGO)
    assert "Status" not in html and "Trend" not in html
    assert "59" not in html
    assert f'src="{LOGO}"' in html
    assert "q4.pdf" in html


def test_report_email_uses_dashboard_kpis() -> None:
    data = {"executive-dashboard": {"kpis": [{"value": 41, "label": "Health score", "color": "#1F2854"}],
                                    "posture": {"status": "At Risk"}}}
    html = E._build_email_html("Q4", data, {}, "Demo Bank", "8 December 2026")
    assert ">41<" in html and "Health score" in html
    assert "At Risk" in html
    assert "Confidence" not in html


def test_return_email_links_back_to_public_form() -> None:
    url = ext_svc._form_url("abc", "incident")
    assert url.endswith("/external/incident?workspace_id=abc")
    html = _capture(E.send_return_email, to="x@example.com", submitter_name="Tunde", category="Credit",
                    description="d", return_message="Which branch?", org_name="Demo Bank", form_url=url,
                    reference="EXT-2026-0001")
    assert "Submit again" in html
    assert "/external/incident?workspace_id=abc" in html
    assert "EXT-2026-0001" in html


def test_brief_button_uses_app_address() -> None:
    from app.schemas.brief import BriefMeta, BriefPayload
    meta = BriefMeta(cadence_sections=[], workspace_name="Demo Bank", is_warming_up=False,
                     generated_at="2026-12-08", logo_url=LOGO)
    html = E.build_brief_html(BriefPayload(ok=True, meta=meta, critical_count=2))
    assert "app.smartrisksheets.com" not in html
    assert L.app_url("/risks") in html
    assert f'src="{LOGO}"' in html
    assert ">2</div>" in html and "Critical risks" in html


@pytest.mark.asyncio
async def test_public_submissions_get_ordered_ext_reference(session: AsyncSession, seed: dict) -> None:
    tid = uuid.UUID(seed["tenant_id"])
    await session.execute(text("UPDATE tenants SET logo_url = :u WHERE id = :t"), {"u": LOGO, "t": str(tid)})
    sent: list[dict] = []
    payload = ExternalRiskSubmit(submitter_name="Ada", submitter_email="ada@example.com",
                                 category="Operational", description="Vendor outage", likelihood=3, impact_score=3)
    with patch("app.services.email.send_submission_confirmation", side_effect=lambda **kw: sent.append(kw)):
        a = await ext_svc.submit_risk(session, tid, payload)
        b = await ext_svc.submit_risk(session, tid, payload)
    await session.rollback()

    pat = re.compile(r"^EXT-\d{4}-(\d{4,})$")
    ma, mb = pat.match(a.reference or ""), pat.match(b.reference or "")
    assert ma and mb
    assert int(mb.group(1)) == int(ma.group(1)) + 1
    assert [s["reference"] for s in sent] == [a.reference, b.reference]
    assert sent[0]["logo_url"] == LOGO


@pytest.mark.asyncio
async def test_ext_reference_is_per_workspace(session: AsyncSession, seed: dict) -> None:
    tid = uuid.UUID(seed["tenant_id"])
    other = uuid.uuid4()
    await session.execute(
        text("INSERT INTO tenants (id, name, created_by) SELECT :o, 'Other', created_by FROM tenants WHERE id = :t"),
        {"o": str(other), "t": str(tid)},
    )
    payload = ExternalRiskSubmit(submitter_name="Ada", submitter_email="", category="Operational",
                                 description="Vendor outage", likelihood=3, impact_score=3)
    first = await ext_svc.submit_risk(session, other, payload)
    await session.rollback()
    assert (first.reference or "").endswith("-0001")
