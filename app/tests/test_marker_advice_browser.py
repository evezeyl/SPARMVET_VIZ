"""D-1347 in the browser: a completion marker the recipe wrote that cannot be used (here: the marker of an earlier table) does not refuse the recipe; the app picks another
column name and HOME SHOWS the advice that names it (the user is informed, not silently changed).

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


def test_a_marker_that_clashes_is_replaced_and_home_shows_the_advice_naming_the_chosen_column(page: Page, tmp_path, monkeypatch):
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
        wait_shiny(page, timeout=120_000)
        # not refused: the recipe is in the list and its content is on the page
        assert g.STAGE in g.selector_options(page)
        expect(page.locator("body")).to_contain_text(g.LABEL, timeout=30_000)
        # and the advice is shown, with the column the app chose
        notes = page.locator("#recipe_gate_notes_ui")
        expect(notes).to_contain_text("[E06]", timeout=30_000)
        expect(notes).to_contain_text(f"the app uses the column name '{chosen}'")
        expect(notes).to_contain_text(CLASHING)
