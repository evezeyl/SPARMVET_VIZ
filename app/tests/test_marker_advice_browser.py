"""D-1347 in the browser: a completion marker the recipe wrote that cannot be used (here: the marker of an earlier table) does not refuse the recipe; the app picks another
column name. HOME does not show the advice of the checker (BLUEPRINT tells it to the recipe's author: `test_checker_advice_visible.py`).

The recipe is a staged copy of the demo recipe (`app/tests/gate_stage.py`, removed at the end): the marker of its second table is set to the marker of its first one.
Run under qa: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_marker_advice_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests import gate_stage as g
from app.tests.gate_stage import wait_shiny
from utils.id_completion import resolve_markers
from utils.recipe_loader import load_recipe

CLASHING = "Summary_quality"       # the table whose marker is set to the one of `Summary`
CLASH_MARKER = "Summary_not_in_original_data"
OPENING_WAIT_MS = 120_000          # the name of the recipe is on the page only when the opening (every table, every plot) is over; 64 s measured at load 7


def test_a_marker_that_clashes_is_replaced_and_home_opens_the_recipe_without_an_advice_box(page: Page, tmp_path, monkeypatch):
    original_stage = g.stage

    def stage_with_clash(blueprint=False, deployment_extra=None):
        deployment = original_stage(blueprint, deployment_extra)
        recipe = g.WORK / "recipes" / f"{g.STAGE}.yaml"
        text = recipe.read_text()
        assert "marker: Summary_quality_not_in_original_data" in text
        recipe.write_text(text.replace("marker: Summary_quality_not_in_original_data", f"marker: {CLASH_MARKER}", 1))
        return deployment

    monkeypatch.setattr(g, "stage", stage_with_clash)
    with g.running_app(tmp_path) as (url, log):
        raw, _ = load_recipe(g.WORK / "recipes" / f"{g.STAGE}.yaml")
        chosen, why = resolve_markers(raw)[CLASHING]
        assert why and chosen != CLASH_MARKER, "the staged recipe really clashes"
        page.goto(url)
        page.wait_for_selector("#sidebar_nav", timeout=60_000)
        wait_shiny(page, timeout=120_000)     # may return before the app gets busy: the opening is waited for by the line that looks for the name
        # not refused: the recipe is in the list and its content is on the page
        assert g.STAGE in g.selector_options(page)
        expect(page.locator("#home_mode_title_ui .banner-title")).to_have_text(g.LABEL, timeout=OPENING_WAIT_MS)
        # and no advice box: the advice is for the author
        expect(page.locator("#recipe_gate_notes_ui")).not_to_contain_text("[E06]")
        expect(page.locator("#recipe_gate_notes_ui")).not_to_contain_text("Advice")
