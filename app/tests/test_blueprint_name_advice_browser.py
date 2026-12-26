"""BLUEPRINT screen in a browser (items 610, 675): the maker chooses a plot whose legend names do not fit the data and reads the advice "i", under the figure
and with the layers.

The screen is mounted alone (`blueprint_screen_app.py`); the draft is the small messy recipe of the BLUEPRINT tests with a label layer.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_name_advice_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py, app/blueprint/form_panels.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from pathlib import Path

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.conftest import own_run_folder
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")

BARE = "          - name: plotnine_geom_bar\n            params: {}\n"
NAMED = BARE + "          - name: plotnine_scale_x_discrete\n            params: {labels: {a: Alpha, Z: Zed}}\n"


def test_the_plot_shows_the_comparison_of_the_names(page: Page, screen_app, tmp_path):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    recipe = write_source(tmp_path / "source", CLEAN)
    recipe.write_text(recipe.read_text(encoding="utf-8").replace(BARE, NAMED), encoding="utf-8")
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new", timeout=120_000)      # the start view: the path box of the import is on its card
    page.fill("#bp-import_path", str(recipe))
    page.click("#bp-do_import")
    page.locator("button.spv-bp-node").filter(has=page.locator("span:text-is('p')")).click(timeout=30000)      # the tree line of the plot `p`
    page.click("a[data-value='Plot']")
    note = page.locator("#bp-plot_note [data-part='name advice']")
    expect(note).to_contain_text("layer 2 (plotnine_scale_x_discrete)", timeout=60000)
    expect(note).to_contain_text("'Z'")
    expect(page.locator("#bp-layer_advices [data-part='name advice']")).to_contain_text("do not pair", timeout=30000)
