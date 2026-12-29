"""The answer "yes" to the question before a Restore, and the Export panel (D-1706, D-0288, D-0296, D-1799).

Session A has one audit step, a plot width of 11 and the quality "publication". In session B, on the same data, the user sets width 9, types a label, and writes a trial at one
of two places. Restore on A's card asks "1 place has no step. Leave it out?"; at "Leave them out" the Export fields cannot be edited until A is on the page, then they hold
A's values (the label is empty: it is never remembered, D-0296). Width 9 did not go to A, and it is there again when B is restored.

A's announcement is delivered late, so that "the Restore has run, its session is not yet on the page" lasts for seconds on every machine. The app is its own, under the
developer app features (a step is saved), with an empty user folder.

Mutation index: without "leave_pending_yes" in `EXPORT_SESSION_CHANGE_INPUTS` (`export_handlers`) the fields stay open in the held window and the test fails.

Run (through the runner): PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py --memory-max 4G -- ./.venv/bin/python -m pytest app/tests/test_export_restore_yes_browser.py -q

# @deps
# consumes: app/tests/test_export_ready_restore_browser.py, app/tests/test_restore_half_written_trial_browser.py (their fixtures and helpers), app/handlers/session_handlers.py, app/handlers/trial_handlers.py, app/handlers/export_handlers.py
# doc: .claude/knowledge/decision_ledger.md (D-1706, D-0288, D-0296, D-1799)
# @end_deps
"""
import re

from playwright.sync_api import Page, expect

from app.tests.browser_view import RECORD_NOTICES, confirm_and_add, open_export_panel, open_plot, set_mode, wait_shiny
from app.tests.test_audit_try_browser import PANEL, RECIPE, tables, world  # noqa: F401
from app.tests.test_export_ready_restore_browser import NOT_KEPT, WIDTH, _quality, _ready, _restore_from_card, _sessions, dev_app  # noqa: F401
from app.tests.test_restore_half_written_trial_browser import QUESTION, _try_at_two_places, _write_one_place
from app.tests.test_shiny_export_fields_per_session import _LATE_SESSION, BTN, _set
from app.tests.test_shiny_smoke import _choose_recipe, _open_app, _open_filters_panel, _wait_shiny

ANSWERS_THE_SESSION_LIST = True      # the test clicks the session buttons itself

LABEL = "#export_user_name"
TYPED_LABEL = "Ola_Nordmann"


def _trial_at_two_places(page: Page, tables) -> None:
    """The shared helper needs the AMR heatmap open, with the Filters panel."""
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
    _wait_shiny(page)
    _try_at_two_places(page, tables)


def test_leave_them_out_locks_the_export_fields_and_what_was_typed_stays_with_its_session(page: Page, dev_app, tables):  # noqa: F811
    page.add_init_script("document.addEventListener('DOMContentLoaded', " + RECORD_NOTICES + ");")
    _open_app(page, dev_app.url)
    _choose_recipe(page, RECIPE)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=180_000)
    _wait_shiny(page, 120_000)
    open_export_panel(page)
    _set(page, width="11", preset="publication", height="5")
    # session A gets one audit step, written at both places (so it has a save and no trial is left)
    _trial_at_two_places(page, tables)
    _write_one_place(page)
    confirm_and_add(page, page.locator("[id^='place_add_']").first)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    set_mode(page, "exploration")
    [a] = _sessions(dev_app)

    # session B on the same data
    page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
    wait_shiny(page)
    page.locator("#session_panel_new").click()
    page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Your earlier session is still in the list'))", timeout=180_000)
    open_export_panel(page)
    _ready(page)
    expect(page.locator(WIDTH)).to_have_value("8", timeout=60_000)
    [b] = _sessions(dev_app) - {a}
    _trial_at_two_places(page, tables)
    _write_one_place(page)      # the other place stays pending
    open_export_panel(page)
    _ready(page)
    page.locator(WIDTH).fill("9")
    page.locator(LABEL).fill(TYPED_LABEL)
    _ready(page)

    _restore_from_card(page, a)
    modal = page.locator(".modal-dialog")
    expect(modal).to_contain_text(QUESTION, timeout=30_000)
    # nothing is restored yet: the panel still holds what was typed
    expect(page.locator(WIDTH)).to_have_value("9")
    expect(page.locator(LABEL)).to_have_value(TYPED_LABEL)

    page.evaluate(_LATE_SESSION, {"recipe": RECIPE, "ms": 3000})
    page.evaluate("() => { window.__seenNotices.length = 0; }")
    page.locator("#leave_pending_yes").click()
    page.wait_for_function("() => window.__late === 'held'", timeout=60_000)
    expect(page.locator(WIDTH)).to_be_disabled(timeout=1_000)
    expect(page.locator(LABEL)).to_be_disabled(timeout=1_000)
    expect(page.locator(BTN)).to_have_class(re.compile("export-not-ready"))
    assert page.evaluate("() => window.__late") == "held", "the fields were looked at after the session had arrived"

    page.wait_for_function("() => window.__late === 'delivered'", timeout=30_000)
    _ready(page)
    open_export_panel(page)
    expect(page.locator(WIDTH)).to_be_enabled()
    expect(page.locator(WIDTH)).to_have_value("11")
    assert _quality(page) == "publication"
    expect(page.locator(LABEL)).to_have_value("")
    assert not [t for t in page.evaluate("() => window.__seenNotices") if NOT_KEPT in t]      # nothing typed was replaced unheard

    _restore_from_card(page, b)
    open_export_panel(page)
    expect(page.locator(WIDTH)).to_have_value("9", timeout=120_000)
