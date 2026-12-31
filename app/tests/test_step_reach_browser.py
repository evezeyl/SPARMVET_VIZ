"""The choice of the plots an audit step reaches, in the browser (FROM-ONE-PLOT; D-1456, D-1469, D-1475, D-1514, D-1612, D-1613).

Run alone (qa app features: every flag on):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --memory-max 4G -- ./.venv/bin/python -m pytest app/tests/test_step_reach_browser.py -q

# @deps
# consumes: app/handlers/step_bar_handlers.py (step_reach_ui, step_reach_line_ui), app/handlers/trial_handlers.py, app/modules/step_reach.py, app/tests/browser_view.py
# doc: .claude/design/spaces/HOME.md (the step bar), .claude/knowledge/decision_ledger.md (D-1456, D-1469, D-1475, D-1613)
# @end_deps

On the demo `1_test_data_ST22_dummy` the table `one_row_per_sample` (a named T2) is read by two plots, `predicted_mdr_by_country` and `predicted_mdr_by_source`. What a person sees:
- with that table shown, the control "This step reaches" is on the page with every reader first and then each plot, and a plain line names the place the step is written at and lists the plots;
- choosing one plot changes the line (it says which place holds the step and that the other plot keeps its table) before Try; the trial and the added step say it too;
- with a figure shown and nothing chosen, Try is off, the line says what to do and one click reaches the table the plot reads (no control for a table with one reader).

Mutation index (each seen failing): MUTATION B1 `offered` is true for one reader too (the control shows for a table with one reader); MUTATION B2 the trial ignores the choice (the step is written for every plot).
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import add_to_pipeline, open_plot, set_mode, show_place, stage_condition, try_staged, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_lineage_view_browser import _clear_choice, _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _open_filters_panel, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
ROOT = Path(__file__).resolve().parents[2]
SHARED = "T2:one_row_per_sample"                 # read by the two plots below
PLOT_A, PLOT_B = "predicted_mdr_by_country", "predicted_mdr_by_source"
LINE = ".spv-stepbar-reach-line"


def _label(plot):
    from utils.config_loader import ConfigManager
    from utils.recipe_tiers import plot_entry
    return plot_entry(ConfigManager(str(ROOT / "testing" / "recipes" / f"{RECIPE}.yaml")).raw_config, plot)["ui_label"]


@pytest.fixture(scope="module")
def a_country(tmp_path_factory):
    """A real country of the data (computed here from the engine's own read, not typed in)."""
    from app.modules.orchestrator import DataOrchestrator
    orch = DataOrchestrator(ROOT / "testing" / "recipes")
    table = orch.materialize_plot_table(RECIPE, PLOT_A, tmp_path_factory.mktemp("reach")).collect()
    return next(v for v in table["country"].to_list() if v and v != "no country")


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    _open_filters_panel(page)
    open_plot(page, PLOT_A)
    _wait_shiny(page)
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    wait_shiny(page)
    yield page


@NEEDS_AUDIT
def test_a_table_read_by_two_plots_offers_the_choice_and_says_which_plots_and_where(ready: Page):
    page = ready
    show_place(page, SHARED, keep_chosen=False)
    control = page.locator("#step_reach")
    expect(control).to_be_visible(timeout=30_000)
    options = control.locator("option").all_inner_texts()
    assert options[0].startswith("Every plot that reads this table (2)") and len(options) == 3 and all(o.startswith("Only ") for o in options[1:]), options
    assert sorted(options[1:]) == sorted(f"Only {_label(p)}" for p in (PLOT_A, PLOT_B)), options      # the labels of the recipe, nothing added
    expect(page.locator(LINE)).to_contain_text("reaches every plot", timeout=15_000)
    show_place(page, "T3:predicted_mdr_per_country", keep_chosen=False)            # read by one plot only: nothing to choose, no control
    expect(page.locator("#step_reach")).to_have_count(0, timeout=15_000)
    expect(page.locator(LINE)).to_contain_text("Only ", timeout=15_000)


@NEEDS_AUDIT
def test_choosing_one_plot_says_where_the_step_goes_before_try_and_the_trial_and_the_step_say_it_too(ready: Page, a_country):
    page = ready
    show_place(page, SHARED, keep_chosen=False)
    expect(page.locator("#step_reach")).to_be_visible(timeout=30_000)
    page.locator("#step_reach").select_option(index=1)
    wait_shiny(page)
    expect(page.locator(LINE)).to_contain_text("keep their table", timeout=15_000)
    sentence = page.locator(LINE).inner_text()
    stage_condition(page, "country", "ne", a_country)
    try_staged(page)
    expect(page.locator(".spv-trial-panel")).to_contain_text("keep their table", timeout=15_000)
    add_to_pipeline(page, "this plot only, for the test")
    wait_shiny(page)
    assert "keep their table" in sentence
    for b in page.locator("[id^='t3_delete_']").all():       # leave the page as it was found
        b.click()
        wait_shiny(page)


@NEEDS_AUDIT
def test_with_a_figure_shown_and_nothing_chosen_try_is_off_the_line_says_what_to_do_and_one_click_reaches_the_table(ready: Page):
    page = ready
    show_place(page, f"P:{PLOT_A}", keep_chosen=False)
    expect(page.locator("#step_reach")).to_have_count(0)
    expect(page.locator(LINE)).to_contain_text("A figure is shown", timeout=15_000)
    expect(page.locator("#step_try")).to_be_disabled()
    page.locator(f"{LINE} button", has_text="Show the table this plot reads").click()
    wait_shiny(page)
    expect(page.locator(LINE)).not_to_contain_text("A figure is shown", timeout=15_000)
