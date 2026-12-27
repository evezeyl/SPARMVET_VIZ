"""Browser test of the ticks of a proposal of the Claude helper (D-1970): a box for the changes to the recipe and one for each text, Apply off with nothing ticked, the ticks
kept when the panel is drawn again, only what is ticked written, one Undo. The FAKE backend of `blueprint_helper_app.py` answers; no real Claude call.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_ticks_browser.py -q

# @deps
# consumes: app/blueprint/helper_tab.py, app/tests/blueprint_helper_app.py, app/tests/test_blueprint_helper_browser.py
# @end_deps
"""
from playwright.sync_api import Page, expect

from app.tests.test_blueprint_helper_browser import _ask, _claude_on, _expect_rows, _wait, helper  # noqa: F401 - `helper` is the fixture


def test_the_ticks_say_what_is_applied(helper: Page):  # noqa: F811
    page = helper
    _claude_on(page)
    _ask(page, "keep a few rows with a reason")
    boxes = page.locator("#bp-helper_ticks input[type=checkbox]")
    expect(boxes).to_have_count(2, timeout=20000)
    apply = page.locator("#bp-helper_apply")
    expect(apply).to_be_enabled()
    for n in range(2):
        boxes.nth(n).uncheck()
    _wait(page)
    expect(apply).to_be_disabled()
    expect(page.locator("#bp-helper_left_over")).to_contain_text("Nothing is ticked")
    boxes.nth(1).check()                                   # the reason only
    _wait(page)
    expect(boxes.nth(0)).not_to_be_checked()
    expect(apply).to_be_enabled()
    apply.click()
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Applied", timeout=30000)
    _expect_rows(page, "20 rows")                          # the step was not ticked
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=30000)
