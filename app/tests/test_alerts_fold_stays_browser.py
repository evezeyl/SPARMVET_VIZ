"""The Alerts fold stays as the user left it over a visit to another user space and when a new line redraws it, and each user space keeps its own.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_alerts_fold_stays_browser.py -q

# @deps
# provides: test:alerts_fold_stays_browser
# consumes: app/src/www/return_state.js, app/handlers/home_theater.py (_alerts_panel)
# consumed_by: CI
# doc: .claude/rules/ui_implementation_contract.md (Session and panel state rules)
# @end_deps
"""
import re

from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_filters_cleared_on_recipe_change import _stage_sample_filter
from app.tests.test_filters_kept_on_same_table import CAUSE, OTHER_TABLE, _open_plot_tab, _start
from app.tests.test_shiny_session_restore import _open_app, _wait_shiny

HOME = "#notification_log_panel_ui .accordion-button"
GALLERY = "#notification_log_gallery_ui .accordion-button"


def _go(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    _wait_shiny(page, 120_000)


def _visit_and_return(page: Page) -> None:
    _go(page, "Gallery")
    expect(page.locator(GALLERY)).to_have_attribute("aria-expanded", "false", timeout=60_000)      # the Gallery's own fold was never opened
    _go(page, "Home")


def test_the_alerts_fold_stays_as_the_user_left_it_over_a_visit(page: Page, shiny_app: ShinyAppProc):
    _open_app(page, shiny_app.url)
    _wait_shiny(page, 120_000)
    expect(page.locator(HOME)).to_have_attribute("aria-expanded", "false", timeout=60_000)
    page.locator(HOME).click()
    expect(page.locator("#notification_log_panel_ui .accordion-collapse")).to_have_class("accordion-collapse collapse show", timeout=30_000)
    _visit_and_return(page)
    expect(page.locator(HOME)).to_have_attribute("aria-expanded", "true", timeout=60_000)
    expect(page.locator("#notification_log_panel_ui .accordion-collapse")).to_be_visible()

    page.locator(HOME).click()
    expect(page.locator("#notification_log_panel_ui .accordion-collapse")).to_have_class("accordion-collapse collapse", timeout=30_000)
    _visit_and_return(page)
    expect(page.locator(HOME)).to_have_attribute("aria-expanded", "false", timeout=60_000)
    expect(page.locator("#notification_log_panel_ui .accordion-collapse")).to_be_hidden()


def _count(page: Page) -> int:
    return int(re.search(r"Alerts \((\d+)\)", page.locator(HOME).inner_text()).group(1))


def test_the_alerts_fold_stays_open_when_a_new_line_redraws_it(page: Page, shiny_app: ShinyAppProc):
    _start(page, shiny_app.url)
    _stage_sample_filter(page)
    page.locator(HOME).click()
    body = page.locator("#notification_log_panel_ui .accordion-collapse")
    expect(body).to_have_class("accordion-collapse collapse show", timeout=30_000)
    before = _count(page)

    _open_plot_tab(page, OTHER_TABLE)       # the filters are removed, and HOME adds the line that says so
    expect(page.locator("#notification_log_panel_ui")).to_contain_text(CAUSE, timeout=30_000)
    _wait_shiny(page, 30_000)
    assert _count(page) > before, "no new alert line: the panel was not redrawn and the test proves nothing"
    expect(page.locator(HOME)).to_have_attribute("aria-expanded", "true", timeout=10_000)
    expect(body).to_be_visible()
