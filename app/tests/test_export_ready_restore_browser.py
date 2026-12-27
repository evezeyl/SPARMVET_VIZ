"""A successful Restore of another session in the browser: the Export fields are locked until that session is on the page, then hold its values, and the export is of that session
(D-0050, D-1799, D-0288).

Session A has a plot width of 11, the quality "publication" and one audit step (so it has a save). The user starts session B on the same data and sets width 8, then presses the
real Restore button on A's card. The announcement of A's session is delivered late, so that "the Restore has run, its session is not yet on the page" lasts for seconds on every
machine. The app is its own, under the developer app features (a step is saved), with an empty user folder.

Mutation index: without `onclick` on the card's Restore button (`session_handlers`) the fields stay open in the held window and the test fails.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_ready_restore_browser.py -q
"""
import re

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import RECORD_NOTICES, open_export_panel, open_plot, set_mode, show_place, wait_preview_rows, wait_shiny
from app.tests.test_audit_add_browser import ADD, ADD_NOTICE, REASON, reason_box
from app.tests.test_audit_try_browser import PANEL, RECIPE, build_condition, enter_audit, press_try, tables, world  # noqa: F401
from app.tests.test_home_no_recipe_at_start_browser import _App, _deployment
from app.tests.test_shiny_export_fields_per_session import _LATE_SESSION, BTN, _download, _readme, _set
from app.tests.test_shiny_smoke import _choose_recipe, _open_app, _open_filters_panel, _wait_shiny

ANSWERS_THE_SESSION_LIST = True      # the test clicks the session buttons itself

WIDTH = "#export_plot_width"
NOT_KEPT = "was not kept"


@pytest.fixture(scope="module")
def dev_app(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("restore_fields_app")
    dep, user = _deployment(tmp_path, "testing/recipes/")
    app = _App(dep, tmp_path)
    app.env["SPARMVET_APP_FEATURES"] = "developer"          # ghost save on: the step of session A is saved
    with app:
        app.user = user
        yield app


def _sessions(app) -> set:
    return {p.parent.name for p in (app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json")}


def _ready(page: Page) -> None:
    wait_shiny(page, 120_000)
    expect(page.locator(BTN)).not_to_have_class(re.compile("export-not-ready"), timeout=90_000)


def _restore_from_card(page: Page, session_id: str) -> None:
    button = page.locator(f"button#session_restore_{session_id}")
    if button.count() == 0 or not button.is_visible():
        page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
        wait_shiny(page)
    expect(button).to_have_count(1, timeout=30_000)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=button).first.locator(".accordion-button")
    if group.get_attribute("aria-expanded") != "true":
        group.click()
    button.click()


def _quality(page: Page) -> str:
    return page.locator("input[name=export_preset]:checked").get_attribute("value")


def test_restore_from_a_card_locks_the_fields_and_puts_that_sessions_values_back(page: Page, dev_app, tables):  # noqa: F811
    page.add_init_script("document.addEventListener('DOMContentLoaded', " + RECORD_NOTICES + ");")
    _open_app(page, dev_app.url)
    _choose_recipe(page, RECIPE)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=180_000)
    _wait_shiny(page, 120_000)
    open_export_panel(page)
    _set(page, width="11", preset="publication", height="5")
    # one audit step in session A
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
    _wait_shiny(page)
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    page.locator(ADD).click()
    expect(page.locator("#shiny-notification-panel")).to_contain_text(ADD_NOTICE, timeout=90_000)
    wait_shiny(page, 60_000)
    set_mode(page, "exploration")
    [a] = _sessions(dev_app)

    # session B on the same data, with its own width
    page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
    wait_shiny(page)
    page.locator("#session_panel_new").click()
    page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Your earlier session is still in the list'))", timeout=180_000)
    open_export_panel(page)
    _ready(page)
    expect(page.locator(WIDTH)).to_have_value("8", timeout=60_000)
    [b] = _sessions(dev_app) - {a}
    assert _quality(page) == "web"

    page.evaluate(_LATE_SESSION, {"recipe": RECIPE, "ms": 3000})
    page.evaluate("() => { window.__seenNotices.length = 0; }")
    _restore_from_card(page, a)
    page.wait_for_function("() => window.__late === 'held'", timeout=60_000)
    expect(page.locator(WIDTH)).to_be_disabled(timeout=1_000)
    expect(page.locator("#export_user_name")).to_be_disabled(timeout=1_000)
    expect(page.locator(BTN)).to_have_class(re.compile("export-not-ready"))
    assert page.evaluate("() => window.__late") == "held", "the fields were looked at after the session had arrived"

    page.wait_for_function("() => window.__late === 'delivered'", timeout=30_000)
    _ready(page)
    open_export_panel(page)
    expect(page.locator(WIDTH)).to_be_enabled()
    expect(page.locator(WIDTH)).to_have_value("11")
    assert _quality(page) == "publication" and page.locator("#export_user_name").input_value() == ""
    assert not [t for t in page.evaluate("() => window.__seenNotices") if NOT_KEPT in t]
    bundle = _download(page)
    assert any(f"session/{a}/" in n for n in bundle.namelist()) and not any(b in n for n in bundle.namelist())
    assert "11.0×5.0 in" in _readme(bundle) and "DPI=600" in _readme(bundle)

    # a value set after the Restore belongs to A, not to B
    _ready(page)
    page.locator(WIDTH).fill("12")
    _ready(page)
    _restore_from_card(page, b)
    open_export_panel(page)
    expect(page.locator(WIDTH)).to_have_value("8", timeout=120_000)
    _ready(page)
    _restore_from_card(page, a)
    open_export_panel(page)
    expect(page.locator(WIDTH)).to_have_value("12", timeout=120_000)
