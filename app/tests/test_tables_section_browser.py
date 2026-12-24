"""The Tables section of HOME's left panel, in the browser, end to end (D-1397, D-1398, D-1399, D-1400; qa app features).

# @deps
# consumes: app/handlers/home_theater.py (tables_list_ui, _track_table_pick, _clear_pick_on_tab, _mark_the_list, the plot cell holder, the greyed T3), app/modules/tables_list.py
# doc: .claude/knowledge/decision_ledger.md (D-1397, D-1398, D-1399, D-1400), .claude/design/spaces/HOME.md (the Tables section)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy`:
- the Tables section lists every table, the metadata included, and no plot; the table the open plot reads is marked;
- she picks `Quality_metrics` (no plot reads it): the plot area says "No plot for this table", the data preview names the table and shows its rows, T3 is greyed and cannot be chosen;
- she clicks a plot tab: the plot's own table is marked and the plot is drawn again (the pick does not stay under another plot); she can pick the same table again afterwards;
- she picks the metadata: its rows are shown; she picks a table that a plot reads (another plot's tab open): the plot area draws no plot, it lists the plots built from the table as buttons, a click opens that
  plot's tab with its own table (D-1413, D-1416); a click on the tab of the plot already open ends the pick (D-1415);
- T3 is not greyed for a table (D-1410, D-1420): T3 shows T2;
- Source with a table picked names the source tables that feed it (D-1414);
- in Audit mode the section only says where tables are chosen, and the metadata is not a place of the lineage (D-1400); back in Exploration the pick is still there until a plot tab is clicked.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_tables_section_browser.py -q
MUTATION (seen failing, then restored): `_clear_pick_on_tab` does nothing (the pick stays under the other plot); `_pick_holder` returns None (no holder, no buttons); `_open_plot_from_pick` does nothing (a click opens no plot); `tab_reclick.js` does not send (the pick stays).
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
NAMED_BOTH = "ST22_Anchor"           # holds exactly one named T2 and one named T3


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
    wait_shiny(page)
    # the list must show the table of the open plot before a click is made on it: a mark still on its way would put the click back
    page.wait_for_function("() => { const c = document.querySelector('#tables_pick input:checked'); return !!c; }", timeout=30_000)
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
def test_picking_an_unread_table_shows_the_empty_plot_area_its_data_and_an_open_t3(ready: Page):
    page = ready
    _pick(page, UNREAD)
    expect(page.locator(".spv-no-plot-holder:visible")).to_contain_text("No plot for this table", timeout=30_000)
    expect(page.locator("#home_data_preview_title, .accordion-title:has-text('Data Preview')").first).to_contain_text(UNREAD.replace("_", " "), timeout=30_000)
    wait_shiny(page)
    assert _preview_headers(page), "the data of the picked table is shown below"
    # D-1410, D-1420: a table has a T3 only when steps are written at that place; with none, T3 equals T2 and there is NO empty entry (so none is offered, and none is greyed). The choices of a table
    # picked with no plot are Source, T1 and the named T2 and T3 of the table (`place_path.table_choices`): the unread table has no named place.
    values = page.eval_on_selector_all("#data_view input", "els => els.map(e => e.value)")
    assert values == ["SRC", "T1"], values
    expect(page.locator("#data_view input[value='T1']")).to_be_enabled()
    set_view(page, "T1")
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
    # the metadata is read by plots through the joins: the plot area lists them (it says "no plot" only for a table nothing reads)
    expect(page.locator(".spv-pick-plots:visible")).to_be_visible(timeout=30_000)
    expect(page.locator(".spv-no-plot-holder:visible", has_text="No plot for this table")).to_have_count(0)
    open_plot(page, "qc_reads_horizontal_barplot")


@NEEDS_AUDIT
def test_a_table_a_plot_reads_lists_its_plots_as_buttons_and_a_click_opens_the_plot(ready: Page):
    page = ready
    open_plot(page, "qc_reads_horizontal_barplot")
    _pick(page, READ_BY_OTHER)
    holder = page.locator(".spv-pick-plots:visible")
    expect(holder).to_be_visible(timeout=30_000)
    buttons = holder.get_by_role("button")
    expect(buttons.nth(1)).to_be_visible(timeout=30_000)      # wait for the second button: the list is filled after the holder shows
    assert buttons.count() >= 2, "ResFinder is read by several plots, also through joins"
    names = [t.strip() for t in buttons.all_inner_texts()]
    assert all(names), "every button has a name"
    expect(page.locator(".spv-no-plot-holder:visible", has_text="No plot for this table")).to_have_count(0)
    # no plot opened without a click: the open tab is still the one that was open, and no figure is drawn in the area
    expect(page.locator("a.nav-link.active[data-value='subtab_qc_reads_horizontal_barplot']")).to_have_count(1, timeout=30_000)
    holder.get_by_role("button", name=names[0], exact=True).click()
    wait_shiny(page)
    expect(page.locator(".spv-pick-plots:visible")).to_have_count(0, timeout=30_000)
    expect(page.locator("#tables_pick input:checked")).not_to_have_attribute("value", READ_BY_OTHER, timeout=30_000)
    open_plot(page, "qc_reads_horizontal_barplot")


@NEEDS_AUDIT
def test_a_click_on_the_open_plot_tab_ends_the_pick(ready: Page):
    page = ready
    open_plot(page, "mlst_bar")
    _pick(page, UNREAD)
    expect(page.locator(".spv-no-plot-holder:visible")).to_be_visible(timeout=30_000)
    page.locator("a.nav-link.active[data-value='subtab_mlst_bar']").click()
    wait_shiny(page)
    expect(page.locator(".spv-no-plot-holder:visible")).to_have_count(0, timeout=30_000)
    expect(page.locator("#tables_pick input[value='MLST_with_metadata']")).to_be_checked(timeout=30_000)
    open_plot(page, "qc_reads_horizontal_barplot")


@NEEDS_AUDIT
def test_source_lists_the_source_files_that_feed_a_picked_join(ready: Page):
    page = ready
    _pick(page, "MLST_with_metadata")
    set_view(page, "SRC")
    expect(page.locator("#source_table")).to_be_attached(timeout=30_000)
    options = page.locator("#source_table option").evaluate_all("els => els.map(e => e.value)")
    assert len(options) >= 2 and "MLST_with_metadata" not in options, options
    set_view(page, "T2")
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


@NEEDS_AUDIT
def test_a_choice_that_is_not_offered_any_more_is_read_as_the_radio_shows_it_through_pick_tab_and_pick_again(ready: Page):
    """The round trip of the data choice: pick a table and choose T2, pick the metadata, click a plot tab (the pick ends), pick again, click the tab again. After each step the radio
    holds exactly ONE checked choice, the preview shows rows and no error row ('is not a place'); the data choice in force is the one the radio shows."""
    page = ready

    def consistent() -> None:
        wait_shiny(page)
        assert page.locator("#data_view input:checked").count() == 1, "the radio shows one choice"
        assert _preview_headers(page), "the preview shows a table"
        assert "is not a place" not in page.locator("#home_data_preview").inner_text()

    def offered() -> list:
        wait_shiny(page)
        return page.locator("#data_view input").evaluate_all("els => els.map(e => e.value)")

    # walk the list until a table offers a named T2 (the demo recipe has some), choose it, then pick a table that offers none
    tables = page.locator("#tables_pick input").evaluate_all("els => els.map(e => e.value)")
    carried = None
    for table in tables:
        if page.locator("#tables_pick input:checked").get_attribute("value") != table:
            _pick(page, table)
        here = [v for v in offered() if v.startswith("T2:")]
        if carried is None and here:
            carried = here[0]
            page.locator(f"#data_view input[value='{carried}']").check(force=True)
            consistent()
        elif carried is not None and not here:
            assert carried not in offered()
            consistent()           # the carried choice is not offered here: the radio shows another, the rows are this table, no error row
            break
    assert carried is not None, "no table of the demo recipe offers a named T2: the test cannot run"
    open_plot(page, "mlst_bar")
    consistent()
    open_plot(page, "qc_reads_horizontal_barplot")
    consistent()
    _pick(page, UNREAD)
    consistent()


@NEEDS_AUDIT
def test_a_table_with_a_named_t2_and_a_named_t3_offers_each_of_its_places_and_none_is_greyed(ready: Page):
    """D-1410, D-1420: the data choice of a table picked with no plot is Source, T1 and every named T2 and named T3 of that table (`place_path.table_choices`), each one a place that can be
    viewed. ST22_Anchor holds the named T2 `hits_by_virulence_count` and the named T3 `virulence_genes_per_sample`: all four are offered and enabled, and each shows a table."""
    page = ready
    _pick(page, NAMED_BOTH)
    wait_shiny(page)
    values = page.eval_on_selector_all("#data_view input", "els => els.map(e => e.value)")
    assert values[:2] == ["SRC", "T1"] and set(values[2:]) == {"T2:hits_by_virulence_count", "T3:virulence_genes_per_sample"} and len(values) == 4, values
    for value in values:
        expect(page.locator(f'#data_view input[value="{value}"]')).to_be_enabled()
    for value in values[1:]:
        set_view(page, value)
        assert _preview_headers(page), value


@NEEDS_AUDIT
def test_a_carried_t3_goes_to_the_only_named_t3_of_the_picked_table(ready: Page):
    """D-1699: a plot is open with "T3" chosen and ST22_Anchor, which holds one named T3, is picked: the radio marks that T3 and the preview shows its table."""
    page = ready
    open_plot(page, "qc_reads_horizontal_barplot")
    set_view(page, "T3")
    _pick(page, NAMED_BOTH)
    expect(page.locator('#data_view input[value="T3:virulence_genes_per_sample"]')).to_be_checked(timeout=30_000)
    wait_shiny(page)
    assert _preview_headers(page)


_COUNT_JS = """() => {
  if (!window.__tp) { window.__tp = {n: 0};
    $(document).on('shiny:inputchanged', e => { if (e.name === 'tables_pick') window.__tp.n++; });
    $(document).on('shiny:message', e => { if (JSON.stringify(e.message || {}).includes('tables_pick')) window.__tp.n++; }); }
  return window.__tp.n; }"""


@NEEDS_AUDIT
def test_a_click_in_the_list_right_after_a_plot_tab_does_not_start_an_endless_exchange(ready: Page):
    """FLAKY-TABLES-SECTION: the app sent the mark of the open plot to the page, Shiny reports every such update back as a choice, and when it crossed a click of the user the two sides sent each
    other the other value for ever (about 3 messages a second, the radio flipping, the plots drawn each time, the app growing by about 6 MB a second). The exchange must end by itself: the number
    of messages stays the same for a while, and the radio, the data preview and the holder agree.
    MUTATION (seen failing, then restored): `_mark_the_list` sends the mark without asking `tables_list.mark_to_send`."""
    page = ready
    open_plot(page, "qc_reads_horizontal_barplot")
    expect(page.locator("#tables_pick input[value='QC_Reads_Anchor']")).to_be_checked(timeout=30_000)
    group = page.evaluate("(v) => { const t = document.querySelector(`a.nav-link[data-value='${v}']`); const p = t && t.closest('.tab-pane'); return p ? p.getAttribute('data-value') : null; }", "subtab_mlst_bar")
    page.locator(f"a.nav-link[data-value='{group}']").first.click()
    wait_shiny(page)
    page.evaluate(_COUNT_JS)
    page.locator("a.nav-link[data-value='subtab_mlst_bar']").click()
    page.locator(f"#tables_pick input[value='{UNREAD}']").click(force=True)          # no wait: the click crosses the answer to the tab
    wait_shiny(page)
    first = page.evaluate(_COUNT_JS)
    settled = page.wait_for_function("""([n0]) => { const w = window.__tp; if (w.seen !== w.n) { w.seen = w.n; w.at = Date.now(); return false; } return Date.now() - w.at > 1500; }""", arg=[first], timeout=20_000, polling=250)
    assert settled
    last = page.evaluate(_COUNT_JS)
    assert last < first + 6, f"the page and the app kept sending the mark to each other: {first} -> {last} messages"
    chosen = _marked(page)
    assert chosen in (UNREAD, "MLST_with_metadata"), chosen
    holder = page.locator(".spv-no-plot-holder:visible")
    if chosen == UNREAD:
        expect(holder).to_be_visible(timeout=30_000)
    else:
        expect(holder).to_have_count(0, timeout=30_000)
    open_plot(page, "qc_reads_horizontal_barplot")


LONG = "A very long invented name of a table or plot that goes on and on: " + "resistance_genes_of_all_isolates_of_the_year " * 6

# How many lines the element shows, and whether part of its text is cut away (the full text stays in the page: it is what a screen reader reads).
_SHOWN_LINES = """([el, text]) => { const old = el.textContent; if (text) el.textContent = text;
    const lh = parseFloat(getComputedStyle(el).lineHeight); const out = {lines: Math.round(el.clientHeight / lh), cut: el.scrollHeight > el.clientHeight + 1};
    el.textContent = old; return out; }"""


@NEEDS_AUDIT
def test_a_long_name_is_cut_after_two_lines_and_read_in_full_on_hover(ready: Page):
    """D-1700, at 1100 px: the list of tables (Exploration) and the title above the plot (Audit). A short name looks as before: one line, nothing cut."""
    page = ready
    size = page.viewport_size
    page.set_viewport_size({"width": 1100, "height": 800})
    try:
        wait_shiny(page)
        name = page.locator("#tables_pick .spv-table-name", has_text="ResFinder").first
        assert name.get_attribute("title") == name.inner_text().strip()
        assert page.evaluate(_SHOWN_LINES, [name.element_handle(), ""]) == {"lines": 1, "cut": False}
        assert page.evaluate(_SHOWN_LINES, [name.element_handle(), LONG]) == {"lines": 2, "cut": True}
        open_plot(page, "amr_heatmap")
        set_mode(page, "audit")
        title = page.locator(".spv-audit-plot-area .card-header span.spv-view-note").first
        expect(title).to_contain_text("Plot shown:", timeout=30_000)
        assert title.get_attribute("title") == title.inner_text().strip()
        assert page.evaluate(_SHOWN_LINES, [title.element_handle(), ""]) == {"lines": 1, "cut": False}
        assert page.evaluate(_SHOWN_LINES, [title.element_handle(), LONG]) == {"lines": 2, "cut": True}
    finally:
        set_mode(page, "exploration")
        page.set_viewport_size(size)
