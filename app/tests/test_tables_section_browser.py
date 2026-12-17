"""The Tables section of HOME's left panel, in the browser, end to end (D-1397, D-1398, D-1399, D-1400; qa app features).

# @deps
# consumes: app/handlers/home_theater.py (tables_list_ui, _track_table_pick, _clear_pick_on_tab, _mark_the_list, the plot cell holder, the greyed T3), app/modules/tables_list.py
# doc: .claude/knowledge/decision_ledger.md (D-1397, D-1398, D-1399, D-1400), .claude/design/spaces/HOME.md (the Tables section)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy`:
- the Tables section lists every table, the metadata included, and no plot; the table the open plot reads is marked;
- she picks `Quality_metrics` (no plot reads it): the plot area says "No plot for this table", the data preview names the table and shows its rows, T3 is greyed and cannot be chosen;
- she clicks a plot tab: the plot's own table is marked and the plot is drawn again (the pick does not stay under another plot); she can pick the same table again afterwards;
- she picks the metadata: its rows are shown; she picks a table that a plot reads: the open plot stays and the data below is that table;
- Source with a table picked names the source tables that feed it;
- in Audit mode the section only says where tables are chosen, and the metadata is not a place of the lineage (D-1400); back in Exploration the pick is still there until a plot tab is clicked.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_tables_section_browser.py -q
MUTATION (seen failing, then restored): `_clear_pick_on_tab` does nothing (the pick stays under the other plot); `_unread_pick` returns False (no holder).
"""
import os

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_plot, set_mode, set_view, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
UNREAD = "Quality_metrics"
READ_BY_OTHER = "ResFinder"          # read by amr_heatmap and others


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    open_plot(page, "qc_reads_horizontal_barplot")      # reads QC_Reads_Anchor
    _open_tables_panel(page)
    yield page


def _open_tables_panel(page: Page) -> None:
    header = page.locator("#nav_accordion .accordion-item:has(.accordion-title:text-is('Tables')) button.accordion-button").first
    expect(header).to_be_attached(timeout=30_000)
    if header.get_attribute("aria-expanded") != "true":
        header.click()
    expect(page.locator("#tables_pick")).to_be_visible(timeout=30_000)


def _pick(page: Page, table: str) -> None:
    page.locator(f"#tables_pick input[value='{table}']").check(force=True)
    wait_shiny(page)
    expect(page.locator(f"#tables_pick input[value='{table}']")).to_be_checked()


def _marked(page: Page) -> str:
    return page.locator("#tables_pick input:checked").get_attribute("value")


def _plot_ids(page: Page) -> set:
    return set(page.evaluate("() => Array.from(document.querySelectorAll('a.nav-link[data-value^=\"subtab_\"]')).map(a => a.dataset.value.slice(7))"))


def _preview_headers(page: Page) -> list:
    return [t.strip() for t in page.locator("#home_data_preview thead th").all_inner_texts()]


@NEEDS_AUDIT
def test_the_list_holds_every_table_and_the_metadata_and_no_plot(ready: Page):
    page = ready
    values = page.locator("#tables_pick input").evaluate_all("els => els.map(e => e.value)")
    assert UNREAD in values and READ_BY_OTHER in values and "metadata_schema" in values
    assert not set(values) & _plot_ids(page), "a plot is listed among the tables"
    assert len(values) == len(set(values)) > 25
    expect(page.locator("#tables_pick")).to_contain_text("no plot reads it")
    assert _marked(page) == "QC_Reads_Anchor", "the table the open plot reads is marked"


@NEEDS_AUDIT
def test_picking_an_unread_table_shows_the_empty_plot_area_its_data_and_a_greyed_t3(ready: Page):
    page = ready
    _pick(page, UNREAD)
    expect(page.locator(".spv-no-plot-holder:visible")).to_contain_text("No plot for this table", timeout=30_000)
    expect(page.locator("#home_data_preview_title, .accordion-title:has-text('Data Preview')").first).to_contain_text(UNREAD.replace("_", " "), timeout=30_000)
    wait_shiny(page)
    assert _preview_headers(page), "the data of the picked table is shown below"
    expect(page.locator("#data_view input[value='T3']")).to_be_disabled()
    expect(page.locator("#data_view input[value='T1']")).to_be_enabled()
    set_view(page, "T1")
    set_view(page, "T2")
    assert _preview_headers(page)


@NEEDS_AUDIT
def test_a_plot_tab_shows_its_own_table_and_the_pick_does_not_stay(ready: Page):
    page = ready
    _pick(page, UNREAD)
    expect(page.locator(".spv-no-plot-holder:visible")).to_be_visible(timeout=30_000)
    open_plot(page, "mlst_bar")          # reads MLST_with_metadata
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0, timeout=30_000)
    expect(page.locator("#tables_pick input[value='MLST_with_metadata']")).to_be_checked(timeout=30_000)
    expect(page.locator("#data_view input[value='T3']")).to_be_enabled()
    # the same table can be picked again after the tab changed (the radio must report the click)
    _pick(page, UNREAD)
    expect(page.locator(".spv-no-plot-holder:visible")).to_be_visible(timeout=30_000)
    open_plot(page, "qc_reads_horizontal_barplot")
    expect(page.locator("#tables_pick input[value='QC_Reads_Anchor']")).to_be_checked(timeout=30_000)
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0)


@NEEDS_AUDIT
def test_the_metadata_can_be_viewed_in_exploration(ready: Page):
    page = ready
    _pick(page, "metadata_schema")
    wait_shiny(page)
    assert _preview_headers(page), "the metadata rows are shown"
    # the metadata is read by plots through the joins: the open plot stays (the empty holder says "no plot" only for a table nothing reads)
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0)
    open_plot(page, "qc_reads_horizontal_barplot")


@NEEDS_AUDIT
def test_a_table_a_plot_reads_keeps_the_open_plot_and_source_names_its_source_tables(ready: Page):
    page = ready
    _pick(page, READ_BY_OTHER)
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0)
    set_view(page, "SRC")
    expect(page.locator("#source_table")).to_be_attached(timeout=30_000)
    options = page.locator("#source_table option").evaluate_all("els => els.map(e => e.value)")
    assert options == ["ResFinder"], options
    set_view(page, "T2")
    open_plot(page, "mlst_bar")
    open_plot(page, "qc_reads_horizontal_barplot")


@NEEDS_AUDIT
def test_in_audit_mode_the_section_says_where_tables_are_chosen_and_the_metadata_is_no_place(ready: Page):
    page = ready
    _pick(page, UNREAD)
    set_mode(page, "audit")
    try:
        expect(page.locator("#tables_pick")).to_have_count(0, timeout=30_000)
        expect(page.locator("#nav_accordion")).to_contain_text("Path of the data", timeout=30_000)
        expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0)      # no pick in Audit mode: the plot of the lineage is shown
        assert page.locator("#lineage_root .spv-lin-line[data-id*='metadata_schema']").count() == 0, "the metadata is not viewable in Audit mode (D-1400)"
    finally:
        set_mode(page, "exploration")
    _open_tables_panel(page)
    # Exploration keeps its choice while Audit mode is open (as the data choice does, HOM-08): the pick is still there, and a plot tab ends it
    expect(page.locator(".spv-no-plot-holder:visible")).to_be_visible(timeout=30_000)
    assert _marked(page) == UNREAD
    open_plot(page, "mlst_bar")
    open_plot(page, "qc_reads_horizontal_barplot")
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0, timeout=30_000)
    assert _marked(page) == "QC_Reads_Anchor"
