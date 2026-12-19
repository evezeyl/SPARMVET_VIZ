"""The new BLUEPRINT screen replaces the old one in the real app (slice BP-S18; Eve's answer to question 233: no tab, no flag), in a browser (qa app features).

What is tested: choosing the user space BLUEPRINT shows the new screen and not the old Wrangle Studio; the screen stays as it was after a visit to HOME (it is mounted once, never
swapped, so no output shows an old value); in another user space the screen is not shown; a recipe imported there gets its tree and its check line.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_screen_wired_browser.py -q

# @deps
# consumes: app/src/ui.py (_blueprint_screen), app/src/server.py, app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 13), .claude/design/current_limits.md
# @end_deps
"""
import re
import pytest
from pathlib import Path

from playwright.sync_api import Page, expect

from app.tests.conftest import shiny_app  # noqa: F401 - the fixture of the real app
from app.tests.test_shiny_smoke import _open_app, _wait_shiny

DEMO = Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"


def _to(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    _wait_shiny(page, 60_000)


def test_the_new_screen_is_the_blueprint_space_and_the_old_one_is_not_mounted(shiny_app, page: Page):
    _open_app(page, shiny_app.url)
    expect(page.locator("#bp-start_new")).to_be_hidden()          # not in HOME
    _to(page, "Blueprint Architect")
    expect(page.locator("#bp-start_new")).to_be_visible(timeout=30000)
    assert page.locator("#wrangle_sidebar_accordion").count() == 0       # the old sidebar of the Wrangle Studio
    assert page.locator("#central_theater_tabs").count() == 0            # the old centre


def test_the_screen_comes_back_as_it_was_after_a_visit_to_home(shiny_app, page: Page):
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    _to(page, "Home")
    expect(page.locator("#bp-check_line")).to_be_hidden()
    _to(page, "Blueprint Architect")
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality")
    expect(page.locator("#bp-check_line")).to_contain_text("errors")


@pytest.mark.xfail(strict=True, reason="S4: it opens a shipped recipe, still in the old form until slice S4 rewrites it")
def test_an_alerts_line_of_blueprint_is_in_blueprints_alerts_only_and_a_button(shiny_app, page: Page):
    _open_app(page, shiny_app.url)
    _to(page, "Blueprint Architect")
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    # one error: a text edit that names an action nobody registered (as test_blueprint_map_browser.py does)
    page.locator(".spv-bp-map .spv-lin-dot[data-id='T1:Summary']").dispatch_event("click")
    _wait_shiny(page, 60_000)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait_shiny(page, 60_000)
    box = page.locator("#bp-text_edit")
    expect(box).to_be_visible(timeout=15000)
    page.locator("#bp-text_edit").fill(re.sub(r"action: \S+", "action: polars_no_such_action", box.input_value(), count=1))
    page.click("#bp-text_apply")
    _wait_shiny(page, 60_000)
    expect(page.locator("#bp-check_line")).to_contain_text("1 error", timeout=60000)
    header = page.locator("#notification_log_accordion .accordion-button")
    lines = page.locator("#notification_log_accordion .spv-tag-row", has_text="BLUEPRINT, error:")

    def _open_alerts():
        if header.get_attribute("aria-expanded") != "true":
            header.click()

    _open_alerts()
    expect(lines.first).to_be_visible(timeout=30000)
    assert page.locator("#notification_log_accordion button.spv-alert-link").count() >= 1   # BLUEPRINT's own Alerts: a button
    _to(page, "Home")
    _wait_shiny(page, 60_000)
    page.wait_for_selector("#notification_log_accordion", timeout=30000)
    assert lines.count() == 0       # D-1412: HOME's Alerts never shows a BLUEPRINT line

