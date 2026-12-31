"""BLUEPRINT in a browser: the boxes of a step (the columns before it, the joined table's columns, a typed value) and "What HOME would say" with the figures (items 464, 624).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_step_columns_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py
# @end_deps
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


@pytest.fixture(scope="module")
def step_page(browser, screen_app, tmp_path_factory):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("bpsource"), CLEAN)
    page = browser.new_page()
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-import_path")      # the start view
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    yield page
    page.close()


def _offered(page: Page, box: str) -> list:
    page.click(f"#bp-{box} + .selectize-control .selectize-input")
    options = page.locator(f"#bp-{box} + .selectize-control .option")
    expect(options.first).to_be_visible(timeout=15000)
    found = [t.strip() for t in options.all_inner_texts()]
    page.keyboard.press("Escape")
    return found


def test_the_boxes_of_the_join_offer_each_table_its_columns_and_take_a_typed_value(step_page: Page):
    page = step_page
    page.click(".spv-bp-node:has-text('Tier 1') >> nth=2")      # the joined table C, after T and metadata_schema
    _wait(page)
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_join")
    _wait(page)
    before = _offered(page, "sp_right_on")
    assert "country" in before and "score" in before          # no table chosen yet: the columns of every other table
    page.click("#bp-sp_on + .selectize-control .selectize-input")      # a typed value, before the joined table is chosen
    page.keyboard.type("^s.*$")
    page.keyboard.press("Enter")
    page.keyboard.press("Escape")
    page.select_option("#bp-sp_right_ingredient", "metadata_schema")
    _wait(page)
    typed = page.locator("#bp-sp_on + .selectize-control .item")
    expect(typed).to_have_attribute("data-value", "^s.*$")            # choosing the table redraws the right-table boxes only
    after = _offered(page, "sp_right_on")
    assert "country" in after and "score" not in after, after
    assert "score" in _offered(page, "sp_on")
    # a column chosen in the joined table's box, then another table: the choice stays and is marked
    page.click("#bp-sp_right_on + .selectize-control .selectize-input")
    page.click("#bp-sp_right_on + .selectize-control .option[data-value='country']")
    page.keyboard.press("Escape")
    page.select_option("#bp-sp_right_ingredient", "T")
    _wait(page)
    chosen = page.locator("#bp-sp_right_on + .selectize-control .item")
    expect(chosen).to_contain_text("country (not a column here)")
    expect(typed).to_have_attribute("data-value", "^s.*$")
    page.click("#bp-step_cancel")
    _wait(page)


def test_see_why_says_what_the_figures_of_home_say(step_page: Page):
    page = step_page
    page.click("#bp-see_why")
    _wait(page)
    expect(page.locator("#bp-home_figures")).to_contain_text("figures drawn as HOME does", timeout=60000)
    ids = page.locator("#bp-home_says [data-part='ids not in the metadata']")      # item 725: the fixture's " s1" is not in the metadata
    expect(ids.first).to_contain_text("is not in the metadata")
    expect(ids).to_have_count(2)      # the line that names it, and what that does
    page.click("#bp-see_why")
    _wait(page)
    expect(page.locator("#bp-home_figures")).to_have_count(0)
