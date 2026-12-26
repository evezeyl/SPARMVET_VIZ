"""BLUEPRINT in a browser: under the plot the maker reads that rows are not drawn, shows them, and they close when another part is chosen (D-1854).

The screen is mounted alone (`blueprint_screen_app.py`); the draft is the small messy recipe of the BLUEPRINT tests, its plot drawing the score of each group.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_plot_rows_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py, app/tests/test_blueprint_plot_rows.py (the recipe)
# doc: .claude/knowledge/decision_ledger.md (D-1854)
# @end_deps
"""
from pathlib import Path

from app.tests.blueprint_recipe_fixture import write_source
from app.tests.conftest import own_run_folder
from app.tests.test_blueprint_plot_rows import POINTS, STEPS
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def test_the_rows_that_are_not_drawn_are_shown_and_closed_with_the_choice(page: Page, screen_app, tmp_path):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    recipe = write_source(tmp_path / "source", STEPS)
    text = recipe.read_text(encoding="utf-8")
    for old, new in POINTS:
        text = text.replace(old, new)
    recipe.write_text(text, encoding="utf-8")
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new", timeout=120_000)
    page.fill("#bp-import_path", str(recipe))
    page.click("#bp-do_import")
    page.locator("""button.spv-bp-node[onclick*='"info"']""").click(timeout=30000)      # one change, so that there is something to undo
    page.fill("#bp-ef_ui_label", "Renamed card")
    page.click("#bp-elem_save")
    expect(page.locator("#bp-message_text")).to_contain_text("Change info card.", timeout=60000)
    plot_line = page.locator("button.spv-bp-node").filter(has=page.locator("span:text-is('p')"))
    plot_line.click(timeout=30000)
    page.click("a[data-value='Plot']")
    note = page.locator("#bp-plot_note [data-part='rows not drawn']")
    expect(note).to_contain_text("4 of 7 rows are not drawn", timeout=60000)
    rows = page.locator("#bp-plot_rows [data-part='rows shown']")
    expect(rows).to_have_count(0)
    note.get_by_role("button", name="Show these rows").click()
    expect(rows).to_contain_text("All 4 rows", timeout=30000)
    expect(rows).to_contain_text("s9")
    page.click("#bp-rows_close")
    expect(rows).to_have_count(0, timeout=30000)
    note.get_by_role("button", name="Show these rows").click()
    expect(rows).to_have_count(1, timeout=30000)
    page.locator("button.spv-bp-node").filter(has=page.locator("span:text-is('T')")).first.click()
    expect(rows).to_have_count(0, timeout=30000)
    plot_line.click()
    expect(note).to_contain_text("4 of 7 rows are not drawn", timeout=60000)
    expect(rows).to_have_count(0)
    note.get_by_role("button", name="Show these rows").click()
    expect(rows).to_have_count(1, timeout=30000)
    page.click("#bp-undo")      # the plot stays chosen: only the draft changes
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=60000)
    expect(rows).to_have_count(0, timeout=30000)
