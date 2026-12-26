"""The caption and the remarks of a figure, shown under it in HOME (D-1948). Browser test.

Run (qa app features): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_figure_notes_browser.py -q

# @deps
# provides: test:figure_notes_browser
# consumes: app/handlers/home_theater.py (plot_notes_<id>), app/modules/figure_notes.py, app/tests/tiny_recipe.py
# doc: .claude/design/export_specification.md, .claude/knowledge/decision_ledger.md (D-1948)
# @end_deps

The user sees, on a small recipe: the caption and the remarks under the plot with no click; text that looks like HTML shown as text; one block under both panes of Compare; no sideways
scroll of the block at 1100 px with both side panels open; no block for a recipe that has none.
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_compare, set_mode, wait_shiny
from app.tests.test_home_no_recipe_at_start_browser import SELECTOR, _App, _deployment, _no_server_errors, _open_recipes_panel
from app.tests.tiny_recipe import tiny_recipe, write_tiny

HOSTILE = "<img src=x onerror=\"document.title='ran'\"> **not bold**"
LONG = "A_long_word_without_any_place_to_break_" * 8
NOTES = "#plot_notes_p"


def _recipes(folder):
    with_notes = tiny_recipe("with_notes")
    plot = with_notes["analysis_groups"]["g"]["plots"]["p"]
    plot["figure_caption"] = "Count of rows for each a."
    plot["figure_remarks"] = [HOSTILE, LONG]
    write_tiny(folder, with_notes)
    write_tiny(folder, tiny_recipe("without_notes"))


def test_the_caption_and_remarks_stand_under_the_figure(page: Page, tmp_path):
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    _recipes(recipes)
    dep, _ = _deployment(tmp_path, str(recipes) + "/")
    with _App(dep, tmp_path) as app:
        page.set_viewport_size({"width": 1100, "height": 800})
        page.goto(app.url)
        _open_recipes_panel(page)
        page.select_option(SELECTOR, "with_notes")
        block = page.locator(f"{NOTES} .spv-figure-notes")
        expect(block).to_be_visible(timeout=120_000)
        expect(block).to_contain_text("Count of rows for each a.")
        expect(block).to_contain_text(HOSTILE)
        expect(page.locator(f"{NOTES} img")).to_have_count(0)
        assert page.title() != "ran"
        assert block.evaluate("e => e.scrollWidth <= e.clientWidth")
        for described in ("plot_notes_p", "plot_facts_p"):      # the figure is described by both texts, and both are on the page
            expect(page.locator(f"[role='figure'][aria-describedby~='{described}']")).to_have_count(1)
            expect(page.locator(f"#{described}")).to_have_count(1)
        set_mode(page, "audit")
        set_compare(page, True)
        wait_shiny(page)
        expect(page.locator(".spv-compare-panes")).to_be_visible(timeout=60_000)
        expect(page.locator(".spv-figure-notes")).to_have_count(1)
        set_mode(page, "exploration")
        page.select_option(SELECTOR, "without_notes")
        expect(page.locator("#plot_group_p img")).to_be_visible(timeout=120_000)
        expect(page.locator(".spv-figure-notes")).to_have_count(0)
        _no_server_errors(app)
