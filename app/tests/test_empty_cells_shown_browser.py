"""The warning about empty cells that the recipe does not call "no value" (D-1855), on the real page: the Alerts of the opening and the "Warnings about the
data" block under the recipe choice, which is drawn again when the data of the view becomes usable (here: after "Continue" on the example data).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_empty_cells_shown_browser.py -q
"""
from pathlib import Path

from playwright.sync_api import Page, expect

from app.tests.test_home_no_recipe_at_start_browser import SELECTOR, _App, _deployment, _no_server_errors, _open_recipes_panel
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe

# This module clicks "Continue" itself: the page must not also answer the question by itself (`example_data_page`, conftest), or one question gets two answers.
ANSWERS_THE_EXAMPLE_DATA_QUESTION = True
ALREADY_ANSWERED = "already answered"
TEXT = "sample_id\tnote\ns1\t\ns2\tx\n"


def test_the_warning_is_in_the_alerts_and_under_the_recipe_choice(page: Page, tmp_path: Path):
    recipes = tmp_path / "recipes"
    (recipes / "d").mkdir(parents=True)
    (recipes / "d" / "t.tsv").write_text(TEXT)
    table = minimal_schema({"sample_id": "String", "note": "String"}, label="t", null_values=[])
    write_recipe(recipes / "w.yaml", minimal_recipe("w", schemas={"T": table}), data={"T": "d/t.tsv"})
    dep, _ = _deployment(tmp_path, str(recipes) + "/")
    with _App(dep, tmp_path) as app:
        page.goto(app.url)
        _open_recipes_panel(page)
        page.select_option(SELECTOR, "w")
        page.locator("#example_data_continue").click(timeout=60_000)
        alerts = page.locator("#notification_log_panel_ui")
        expect(alerts).to_contain_text("note (1 cell)", timeout=90_000)
        expect(alerts).to_contain_text("then start a new session")
        notes = page.locator("#recipe_gate_notes_ui")
        expect(notes).to_contain_text("Warnings about the data", timeout=30_000)
        expect(notes).to_contain_text("note (1 cell)")
        # one click is one answer: nothing says that the question was answered already
        expect(alerts).not_to_contain_text(ALREADY_ANSWERED)
        # a late second answer is still told
        page.evaluate("() => Shiny.setInputValue('example_data_answer', {recipe: 'w', answer: 'continue', at: Date.now()}, {priority: 'event'})")
        expect(alerts).to_contain_text(ALREADY_ANSWERED, timeout=30_000)
        _no_server_errors(app)
