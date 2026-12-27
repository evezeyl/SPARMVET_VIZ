"""A double click on a node of HOME's lineage map (or list) shows that table or plot, in the browser (HOME-MAP-DOUBLE-CLICK-SHOW; D-1421, D-1422, D-1423).

Run (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_map_double_click_browser.py -q

# @deps
# consumes: app/src/www/lineage_view.js (the double click, Shift+Enter, the shown mark), app/handlers/home_theater.py (the plot kept above, `_track_held_plot`), app/modules/audit_shown.py (plot_kept_above, plot_and_table_line), config/ui/theme.css section 44
# doc: .claude/design/spaces/HOME.md section on the lineage panel, .claude/knowledge/decision_ledger.md (D-1421, D-1422, D-1423)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy` (default plot AMR Heatmap, built from ResFinder; MLST Bar is built from MLST):
- a double click on a node shows it, as its "Show" button does; a single click still chooses and shows nothing; the double click leaves the choice as it was (D-1421);
- the shown one is a filled green mark with the word "shown" and a tick (D-1422);
- with a plot open, a double click on a table of ITS lineage keeps the plot above and a line says which is which; a table outside its lineage shows that table's own plots (D-1423).

Mutation index (each seen failing): MUTATION D1 the double click handler does not put the choice back (the choice test); MUTATION D2 `plot_kept_above` returns None (the plot-stays test).
"""
import json
import os
import re

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_plot, set_mode, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_lineage_view_browser import _clear_choice, _dot, _line, _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
AREA = ".spv-audit-plot-area"


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    open_plot(page, "amr_heatmap")      # the tab Exploration had is the plot of Audit mode
    _wait_shiny(page)
    yield page


@pytest.fixture(autouse=True)
def back_to_exploration(request):
    yield
    if "ready" in request.fixturenames:
        try:
            set_mode(request.getfixturevalue("ready"), "exploration")
        except Exception:
            pass


def _enter_audit(page: Page) -> None:
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    wait_shiny(page)
    _zoom_out(page)


def _zoom_out(page: Page) -> None:
    """The demo's map is taller than its box: a dot below the box is out of the view (nothing covers it). As a person does, zoom out until the dots of these tests are in view."""
    for _ in range(2):
        page.locator("#lineage_root .spv-lin-zoom[aria-label^='Zoom out']").click()


def _settle(page: Page) -> None:
    """A single click, then a pause longer than a double click's interval, so that the next double click is its own gesture (a click and a double click on the same node within half a second is a triple click)."""
    wait_shiny(page)
    page.wait_for_timeout(700)


def _chosen(page: Page) -> list:
    return json.loads(page.locator("#lineage_root").get_attribute("data-chosen") or "[]")


def _shown_ok(page: Page, place: str) -> None:
    expect(_line(page, place)).to_have_class(re.compile(r"\bshown\b"), timeout=30_000)
    wait_shiny(page)


@NEEDS_AUDIT
def test_a_single_click_chooses_and_shows_nothing_and_a_double_click_shows_without_changing_the_choice(ready: Page):
    page = ready
    _enter_audit(page)
    band = page.locator("#shown_band_ui")
    expect(band).to_contain_text("Shown: AMR Heatmap: Figure", timeout=30_000)
    _dot(page, "T1:MLST").click()
    wait_shiny(page)
    _settle(page)
    assert _chosen(page) == ["T1:MLST"], "a single click chooses"
    expect(band).to_contain_text("Shown: AMR Heatmap: Figure")
    # a double click on another node: it is shown, and the choice is as it was before the double click (MUTATION D1)
    _dot(page, "T1:ResFinder").dblclick()
    _shown_ok(page, "T1:ResFinder")
    expect(band).to_contain_text("Shown: ResFinder: Table, T1", timeout=30_000)
    assert _chosen(page) == ["T1:MLST"], "the double click leaves the choice as it was"
    # a double click on a node that is not chosen, with nothing chosen, leaves nothing chosen (the two clicks must not toggle it on or off)
    _clear_choice(page)
    assert _chosen(page) == []
    _line(page, "T1:MLST").dblclick()
    _shown_ok(page, "T1:MLST")
    assert _chosen(page) == []
    # a double click on the node that IS chosen keeps it chosen
    _dot(page, "T1:ResFinder").click()
    _settle(page)
    assert _chosen(page) == ["T1:ResFinder"]
    _dot(page, "T1:ResFinder").dblclick()
    _shown_ok(page, "T1:ResFinder")
    assert _chosen(page) == ["T1:ResFinder"]


@NEEDS_AUDIT
def test_the_shown_one_is_a_filled_green_mark_with_a_tick_and_show_stays_a_plain_button(ready: Page):
    page = ready
    _enter_audit(page)
    _dot(page, "T1:ResFinder").click()
    _settle(page)
    _dot(page, "T1:ResFinder").dblclick()
    _shown_ok(page, "T1:ResFinder")
    tag = _line(page, "T1:ResFinder").locator(".spv-lin-shown")
    expect(tag).to_have_text("shown")
    css = tag.evaluate("e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color, getComputedStyle(e, '::before').content]")
    assert css[0] == "rgb(30, 126, 52)" and css[1] == "rgb(255, 255, 255)", css
    assert "✓" in css[2], "a tick, so the state is not told by colour alone"
    texts = page.locator("#lineage_root .spv-lin-shownmark").evaluate_all("els => els.map(e => e.textContent).filter(t => t)")
    assert texts == ["\u2713 shown"], texts
    assert page.locator("#lineage_root .spv-lin-shownbg").evaluate_all("els => els.filter(e => e.style.display !== 'none').map(e => getComputedStyle(e).fill)") == ["rgb(30, 126, 52)"]
    show = page.locator("#lineage_root .spv-lin-staged .spv-lin-show").first
    assert show.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 255, 255)", "Show stays the plain button"


@NEEDS_AUDIT
def test_a_table_in_the_open_plots_lineage_keeps_the_plot_above_and_a_table_outside_it_does_not(ready: Page):
    page = ready
    _enter_audit(page)
    area = page.locator(AREA)
    expect(area).to_contain_text("Plot shown: AMR Heatmap", timeout=30_000)
    # inside the lineage of AMR Heatmap: the plot stays, the table is below, one line says which is which (MUTATION D2)
    _dot(page, "T1:ResFinder").dblclick()
    _shown_ok(page, "T1:ResFinder")
    expect(area).to_contain_text("Plot: AMR Heatmap. Table below: ResFinder: Table, T1", timeout=30_000)
    expect(page.locator("#plot_group_amr_heatmap")).to_be_visible(timeout=30_000)
    expect(page.locator("#shown_band_ui")).to_contain_text("Shown: ResFinder: Table, T1")
    # outside its lineage: that table's own plots, as for the other choices; no plot of the open one is drawn
    _dot(page, "T1:MLST").dblclick()
    _shown_ok(page, "T1:MLST")
    expect(area).to_contain_text("No figure: MLST: Table, T1 is a table", timeout=30_000)
    expect(page.locator("[id^='plot_group_']")).to_have_count(0)
    # a table no plot reads: the empty holder
    _dot(page, "T1:Quality_metrics").dblclick()
    _shown_ok(page, "T1:Quality_metrics")
    expect(page.locator(f"{AREA} .spv-no-plot-holder")).to_be_visible(timeout=30_000)
    # a double click on a plot shows it, and a table of ITS lineage keeps it
    _dot(page, "P:mlst_bar").dblclick()
    _shown_ok(page, "P:mlst_bar")
    expect(area).to_contain_text("Plot shown: MLST Bar", timeout=30_000)
    _dot(page, "T1:MLST").dblclick()
    _shown_ok(page, "T1:MLST")
    expect(area).to_contain_text("Plot: MLST Bar. Table below: MLST: Table, T1", timeout=30_000)
    expect(page.locator("#plot_group_mlst_bar")).to_be_visible()


@NEEDS_AUDIT
def test_shift_enter_on_a_focused_dot_shows_it_and_enter_still_chooses(ready: Page):
    page = ready
    _enter_audit(page)
    dot = _dot(page, "T1:ResFinder")
    dot.focus()
    page.keyboard.press("Enter")
    wait_shiny(page)
    assert _chosen(page) == ["T1:ResFinder"], "Enter chooses"
    band = page.locator("#shown_band_ui")
    expect(band).to_contain_text(re.compile("other place|Shown: ResFinder"), timeout=30_000)      # the server has drawn the band for this choice: judge only now
    wait_shiny(page)
    expect(band).not_to_contain_text("Shown: ResFinder")
    dot = _dot(page, "T1:MLST")
    dot.focus()
    page.keyboard.press("Shift+Enter")
    _shown_ok(page, "T1:MLST")
    assert _chosen(page) == ["T1:ResFinder"], "Shift+Enter shows and leaves the choice"
