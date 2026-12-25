"""The browser helper that adds an audit step (`browser_view.add_to_pipeline`) closes its own "Step added" lines only, and fails on an error notice: an error must not vanish unseen.

The page here is a small made-up copy of Shiny's notification panel, so no app is started.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_browser_view_notices.py -q
"""
import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import ADD_NOTICE, close_added_lines, refuse_error_notices


def _panel(page: Page, notices: list[tuple[str, str]]) -> None:
    lines = "".join(f'<div class="shiny-notification shiny-notification-{kind}"><button class="shiny-notification-close" onclick="this.parentElement.remove()">x</button>'
                    f"<div>{text}</div></div>" for kind, text in notices)
    page.set_content(f'<div id="shiny-notification-panel">{lines}</div>')


def test_only_the_step_added_lines_are_closed(page: Page):
    _panel(page, [("message", f"{ADD_NOTICE} T1."), ("warning", "Nothing was tried."), ("message", "A source data file changed.")])
    close_added_lines(page)
    expect(page.locator(".shiny-notification")).to_have_count(2)
    expect(page.locator("#shiny-notification-panel")).not_to_contain_text(ADD_NOTICE)


def test_an_error_notice_stops_the_helper_and_stays(page: Page):
    _panel(page, [("error", "The trial could not be computed."), ("message", f"{ADD_NOTICE} T1.")])
    with pytest.raises(AssertionError, match="The trial could not be computed"):
        close_added_lines(page)
    with pytest.raises(AssertionError, match="error notice"):
        refuse_error_notices(page)
    expect(page.locator(".shiny-notification")).to_have_count(2)
