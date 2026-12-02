"""
backend/tests/test_email_escape.py

Text typed by people outside the workspace (public form, submission links) and
names typed inside it are escaped before they go into an email's HTML
(2026-12-02). Before, a public submitter name like <a href=...> was sent as live
HTML to any address the submitter typed.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.services import email as E
from app.services import feedback as F
from app.services import submission as S

BAD = '<a href="https://evil.example">Click</a>'
SAFE = "&lt;a href=&quot;https://evil.example&quot;&gt;Click&lt;/a&gt;"


def _capture(fn, *args, **kwargs) -> str:  # type: ignore[no-untyped-def]
    sent: list[dict] = []
    with patch("resend.Emails.send", side_effect=lambda p: sent.append(p) or {"id": "x"}), \
         patch.object(E.settings, "RESEND_FROM_EMAIL", "noreply@test.com"), \
         patch.object(E.settings, "RESEND_API_KEY", "re_test"):
        fn(*args, **kwargs)
    assert sent, "no email was sent"
    return str(sent[-1]["html"])


@pytest.mark.parametrize("fn,kwargs", [
    (E.send_submission_confirmation, dict(submission_id="S-1", submission_type="risk")),
    (E.send_approval_email, dict(created_id="R-1")),
    (E.send_return_email, dict(return_message=BAD)),
])
def test_public_form_emails_escape_submitter_text(fn, kwargs) -> None:  # type: ignore[no-untyped-def]
    html = _capture(fn, to="x@example.com", submitter_name=BAD, category=BAD, description=BAD, org_name=BAD, **kwargs)
    assert BAD not in html
    assert SAFE in html


def test_invite_escapes_names() -> None:
    html = _capture(E.send_invite_email, to="x@example.com", invitee_name=BAD, invited_by=BAD,
                    workspace_name=BAD, role="Manager", invite_link="https://app.example.com/i")
    assert BAD not in html


def test_submission_link_emails_escape() -> None:
    sub = SimpleNamespace(submitter_name=BAD, submitter_email="x@example.com", reference="SUB-1", department=BAD)
    assert BAD not in _capture(S._send_acknowledgement, sub)
    assert BAD not in _capture(S._send_outcome_email, sub, "Not taken forward", BAD)


def test_feedback_email_escapes_comment() -> None:
    html = _capture(F._send_founder_email, user_email="u@example.com", workspace_name=BAD,
                    event_key="x", rating=3, comment=BAD)
    assert BAD not in html
