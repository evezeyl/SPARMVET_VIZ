"""A source file opened from "Path of the data" in Audit mode, read-only, in the browser (HOME-SOURCE-TABLE-READONLY-1; D-0842, D-0860; the words are PROVISIONAL).

Run (qa): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_source_readonly_browser.py -q

# @deps
# consumes: app/handlers/lineage_handlers.py (the grey dots and list lines of the source files), app/handlers/home_theater.py (the band, the title, the badge, the plot area), app/modules/source_view.py, app/tests/browser_view.py
# doc: .claude/knowledge/decision_ledger.md (D-0842, D-0860)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy`: in Audit mode a source file is a grey dot at the start of the map and a line of the list with its own "Show"; "Show" on it shows the file as read in the data preview
(its rows are the rows of the file), the band and the title say it is a source file, read-only, and that no audit step can be written there; the figure area says so too; showing a plot after it
brings back the normal screen; leaving Audit mode forgets it.

Mutation index (each seen failing): MUTATION B1 `viewed` does not accept `DS:` (nothing is shown, a notice); B2 the band shows the original/audited words instead of the source sentence.
"""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_plot, set_mode, show_place, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_lineage_view_browser import _clear_choice, _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _open_filters_panel, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def source_rows():
    from app.modules.orchestrator import DataOrchestrator
    orch = DataOrchestrator(ROOT / "testing" / "recipes")
    return {t: orch.read_source(RECIPE, t).collect().height for t in ("ResFinder", "MLST")}


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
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


def _show_source(page: Page, table: str) -> None:
    page.locator(f"#lineage_root .spv-lin-list .spv-lin-show[data-place='DS:{table}']").click()
    wait_shiny(page)


@NEEDS_AUDIT
def test_a_source_file_is_shown_read_only_with_its_rows_and_the_sentence(ready: Page, source_rows):
    page = ready
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    expect(page.locator("#lineage_root .spv-lin-line[data-id='DS:ResFinder']")).to_contain_text("As received, read-only")   # a grey dot of the map and a line of the list
    expect(page.locator("#lineage_root .spv-lin-dot[data-id='DS:ResFinder']")).to_have_count(1)
    expect(page.locator("#lineage_root .spv-lin-line[data-id='DS:metadata_schema']")).to_have_count(0)                      # the metadata is not drawn as a source file
    _show_source(page, "ResFinder")
    expect(page.locator("#shown_band_ui")).to_contain_text("No audit step can be written here", timeout=30_000)
    expect(page.locator("#shown_band_ui")).to_contain_text("file as read")
    expect(page.locator("#shown_band_ui")).not_to_contain_text("Original Recipe")
    expect(page.locator("#home_data_preview_title")).to_contain_text("As received, read-only")
    wait_preview_rows(page, source_rows["ResFinder"])
    expect(page.locator("#plots_area_frame, body")).to_contain_text("As received file shown")
    # another source table: its own rows
    _show_source(page, "MLST")
    wait_preview_rows(page, source_rows["MLST"])
    expect(page.locator("#home_data_preview_title")).to_contain_text("MLST")


@NEEDS_AUDIT
def test_showing_a_plot_after_a_source_file_brings_the_normal_screen_back(ready: Page):
    page = ready
    set_mode(page, "audit")
    _open_panel(page)
    _show_source(page, "ResFinder")
    expect(page.locator("#shown_band_ui")).to_contain_text("As received, read-only", timeout=30_000)
    show_place(page, "T3:hits_no_hit_labelled")      # a named T3: the place the plot amr_heatmap reads
    expect(page.locator("#shown_band_ui")).not_to_contain_text("No audit step can be written here", timeout=30_000)
    expect(page.locator("#home_data_preview_title")).not_to_contain_text("As received")


@NEEDS_AUDIT
def test_leaving_audit_mode_forgets_the_source_file(ready: Page):
    page = ready
    set_mode(page, "audit")
    _open_panel(page)
    _show_source(page, "ResFinder")
    expect(page.locator("#home_data_preview_title")).to_contain_text("As received", timeout=30_000)
    set_mode(page, "exploration")
    wait_shiny(page)
    expect(page.locator("#home_data_preview_title")).not_to_contain_text("As received")
    set_mode(page, "audit")
    _open_panel(page)
    expect(page.locator("#shown_band_ui")).not_to_contain_text("No audit step can be written here", timeout=30_000)


@NEEDS_AUDIT
def test_try_on_a_source_file_shows_the_sentence_and_writes_nothing(ready: Page):
    """D-0842: with a source file shown the button Try is off and says why in the bar; a click that reaches the server anyway (sent by hand) gets the same sentence as a notice, computes no trial and
    writes no step. MUTATION S3 (the guard removed from `_try_step` and `try_state`) fails here."""
    from app.modules.source_view import TRY_REFUSAL
    page = ready
    set_mode(page, "audit")
    _open_panel(page)
    _show_source(page, "ResFinder")
    expect(page.locator("#home_data_preview_title")).to_contain_text("As received", timeout=30_000)
    expect(page.locator("#step_try")).to_be_disabled(timeout=15_000)
    expect(page.locator(".spv-stepbar-actions .spv-stepbar-why")).to_contain_text("file as received, read-only", timeout=15_000)
    before = page.locator("#right_sidebar_content_ui").inner_text()
    page.evaluate("Shiny.setInputValue('step_try', Date.now(), {priority: 'event'})")
    expect(page.locator(".shiny-notification")).to_contain_text("no audit step can be written there", timeout=15_000)
    wait_shiny(page)
    assert TRY_REFUSAL.split(".")[0] in page.locator(".shiny-notification").first.inner_text()
    assert page.locator("#trial_panel_ui .spv-trial-panel").count() == 0, "no trial was computed"
    assert page.locator("#trial_entry_ui .spv-trial-entry").count() == 0, "nothing to add: no step can be written"
    after = page.locator("#right_sidebar_content_ui").inner_text()
    assert before == after, "the audit panel did not change"
