"""BLUEPRINT in a browser: the key `palette` of a plot is a list of the palettes with their numbers of colours, and a chosen one is written (item 676).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_palette_list_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py, app/blueprint/screen_model.py (element_controls), app/blueprint/form_text.py (palette_control)
# @end_deps

The screen app is mounted without deployment engines: the built-in palettes are offered (the deployment's are tested without a browser).
"""
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_form_on_element_browser import _recipes
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _written():
    for recipe in _recipes():
        for group in (recipe.get("analysis_groups") or {}).values():
            for plot in group.get("plots", {}).values():
                if isinstance(plot, dict):
                    return plot.get("palette")
    return next((r.get("palette") for r in _recipes() if "mapping" in r), None)


def test_the_palette_is_chosen_from_a_list_with_the_numbers_of_colours(browser, screen_app, tmp_path_factory):
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("bpsource"), CLEAN)
    page: Page = browser.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    page.locator("button[onclick*='\"plot:']").first.click()
    _wait(page)
    box = page.locator("select#bp-ef_palette")
    expect(box).to_be_attached(timeout=30000)
    for label in ("Dark2 (8 colours)", "sparmvet_brand (6 colours)", "viridis (continuous, no fixed number of colours)"):
        expect(box.locator("option", has_text=label)).to_have_count(1)
    assert _written() is None
    page.select_option("#bp-ef_palette", "Dark2")
    _wait(page)
    page.click("#bp-elem_save")
    _wait(page)
    assert _written() == "Dark2"
    expect(box).to_have_value("Dark2")
    page.close()
