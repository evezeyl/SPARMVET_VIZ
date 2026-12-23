"""Exploration filters follow the TABLE, not the plot (D-0505, D-0506; cleared when the table changes, D-0311) - the real app.

# @deps
# consumes: app/handlers/filter_and_audit_handlers.py (_clear_filters_on_view_change), app/handlers/home_theater.py (_current_view_key), app/modules/t3_audit_engine.py (viewed_table, view_key), app/tests/test_filters_cleared_on_recipe_change.py (the helpers), app/tests/browser_view.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

The demo recipe: `mlst_bar` ("MLST Bar") and `year_distribution` ("Year Distribution") both read `MLST_with_metadata`; `virulence_bar`
("Virulence Bar") reads `ST22_Anchor`. On the table of the first, the user stages a row, picks a value in the form, applies a filter; opening the
second plot keeps all of it and tells nothing; opening the third clears all of it and says why.

On `dev` before this change the first part fails (opening another plot cleared the staged row).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_filters_kept_on_same_table.py -q
"""
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_plot, set_view
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_filters_cleared_on_recipe_change import (
    A, _choose_column_firmly, _choose_operator, _count_settled, _count_settled_below, _row_count, _stage_sample_filter)
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_filters_panel, _wait_shiny

SAME_TABLE_A, SAME_TABLE_B, OTHER_TABLE = "mlst_bar", "year_distribution", "virulence_bar"   # plot ids ("MLST Bar", "Year Distribution", "Virulence Bar")
CAUSE = "The filters were removed because"      # any removal notice: the tests of "nothing was removed" look for this, so a notice of any cause fails them
# `virulence_bar` reads a NAMED T3, so opening it changes the data choice itself ("T3" of the first plot -> "T3:virulence_genes_per_sample"); the notice names the first cause in the
# order recipe, mode, data, source table, plot (`t3_audit_engine.view_change_notice`), so it says the data changed, not "a plot that reads another table" (evidence: probe of 2026-12-20).
CAUSE_OTHER_TABLE = "you changed the data you view"


def _open_plot_tab(page: Page, plot_id: str) -> None:
    open_plot(page, plot_id)       # the group is found from the page: the order of the groups of the demo recipe is not assumed
    _wait_shiny(page, 30_000)


def _open_and_choose(page: Page, url: str) -> None:
    """Open the app and choose the recipe, with the waits of an OPENING (D-0326) on both steps.

    The app opens the named default recipe by itself (every table built, every plot drawn once) before the selector and the tabs are usable; the 20 s of the shared
    `_fresh` were too short when the machine was busy (nightly run of 2026-11-29: the selector was not visible after 20 s, in both tests of this file)."""
    page.goto(url)
    page.wait_for_selector("#data_analysis_recipe_id", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    _choose_recipe(page, A)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _start(page: Page, url: str) -> None:
    _open_and_choose(page, url)
    _open_plot_tab(page, SAME_TABLE_A)
    _open_filters_panel(page)
    set_view(page, "T3")
    _wait_shiny(page, 30_000)


def _notice(page: Page):
    return page.locator(f".shiny-notification:has-text('{CAUSE}')")


def _pick_value_in_the_form(page: Page) -> str:
    """Choose sample_id, `in`, and pick one value in the box WITHOUT adding the row: what the user is in the middle of typing."""
    _choose_column_firmly(page, "sample_id")
    _choose_operator(page, "in")
    page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length > 1; }", timeout=10_000)
    value = page.evaluate("() => { const s = document.getElementById('fb_value').selectize; const v = Object.keys(s.options)[1]; s.addItem(v); return v; }")
    page.wait_for_function("(v) => document.getElementById('fb_value').selectize.items.includes(v)", arg=value, timeout=5_000)
    _wait_shiny(page)
    return value


def test_a_plot_on_the_same_table_keeps_the_staged_row_the_typed_value_and_says_nothing(page: Page, shiny_app: ShinyAppProc):
    _start(page, shiny_app.url)
    _stage_sample_filter(page)
    typed = _pick_value_in_the_form(page)
    _open_plot_tab(page, SAME_TABLE_B)
    expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)          # the staged row is still there
    items = page.evaluate("() => document.getElementById('fb_value').selectize.items")
    assert typed in items, "the value picked in the form is still in the box"
    expect(page.locator("#fb_col")).to_have_value("sample_id")
    assert _notice(page).count() == 0, "no notice: nothing was removed"


def test_an_applied_filter_still_filters_a_plot_on_the_same_table_and_a_plot_on_another_table_clears_it(page: Page, shiny_app: ShinyAppProc):
    _start(page, shiny_app.url)
    unfiltered = _row_count(page)
    _stage_sample_filter(page)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    filtered = _count_settled_below(page, unfiltered)
    assert 1 <= filtered < unfiltered, "the filter did not change the table: the scenario proves nothing"
    _open_plot_tab(page, SAME_TABLE_B)
    assert _count_settled(page, filtered) == filtered, "the same table, so the same filter"
    assert _notice(page).count() == 0
    _open_plot_tab(page, OTHER_TABLE)
    expect(_notice(page).first).to_be_visible(timeout=10_000)
    expect(_notice(page).first).to_contain_text(CAUSE_OTHER_TABLE)
    expect(page.locator("#filter_remove_0")).to_have_count(0)
    _open_plot_tab(page, SAME_TABLE_A)
    assert _count_settled(page, unfiltered) == unfiltered, "back on the first table: the cleared filter does not come back"
