"""BLUEPRINT's two lists in a browser (qa app features): after a limit is changed the screen shows the texts that still say the old one, and it says where a column is used.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_used_lists_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/used_panel.py, app/blueprint/used_lists.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import shutil
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.conftest import own_run_folder
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import SetValue

RECIPE = Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
FOLDER = own_run_folder("blueprint_state")      # the same name as in the other BLUEPRINT browser module: conftest sets the environment value to it
BLUEPRINT_FOLDER = FOLDER

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


@pytest.fixture(scope="module")
def used_page(browser, screen_app):
    """A session of the demo recipe in which the limit of ResFinder was raised from 90 to 95, opened on the screen."""
    shutil.rmtree(FOLDER, ignore_errors=True)
    session = DraftStore(FOLDER).import_recipe(RECIPE, name="limit").session
    steps = session.recipe()[0]["data_schemas"]["ResFinder"]["tier1"]["steps"]
    index, step = next((i, s) for i, s in enumerate(steps) if "> 90" in str(s.get("named_exprs")))
    name, formula = next(iter(step["named_exprs"].items()))
    session.apply(SetValue(("data_schemas", "ResFinder", "tier1", "steps", index, "named_exprs", name), formula.replace("> 90", "> 95")))
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.goto(screen_app.url)
    page.locator("[onclick*='bp-open_session']").first.click(timeout=30000)
    _wait(page)
    yield page
    page.close()


def test_the_old_limit_is_listed_and_a_text_can_be_said_to_be_right(used_page: Page):
    page = used_page
    box = page.locator("#bp-old_texts_list")
    expect(box).to_contain_text("T1: ResFinder, step 4, comment", timeout=60000)
    expect(box).to_contain_text("Guide")
    expect(page.locator("text=The recipe changed since you last checked the guide.")).to_be_visible()
    before = box.locator("button:has-text('This is right')").count()
    box.locator("button:has-text('This is right')").first.click()
    _wait(page)
    expect(box.locator("button:has-text('This is right')")).to_have_count(before - 1, timeout=30000)
    box.locator("button:has-text('Open')").first.click()
    _wait(page)
    expect(page.locator("#bp-right_view h5").first).to_contain_text("Tier 1", timeout=30000)


def test_where_a_column_is_used_is_listed_and_a_line_opens_the_place(used_page: Page):
    page = used_page
    page.locator("[onclick*='\"table:ResFinder\"']").first.click()
    _wait(page)
    expect(page.locator("#bp-right_view h5").first).to_have_text("ResFinder", timeout=30000)      # the box of the earlier place is replaced first
    _wait(page)
    expect(page.locator("#bp-used_box")).to_contain_text("Where is it used?", timeout=30000)
    page.select_option("#bp-used_column", "identity")
    listing = page.locator("#bp-used_column_list")
    expect(listing).to_contain_text("in a formula", timeout=30000)
    expect(listing).to_contain_text(re.compile(r"\d+ uses? in \d+ places?"))
    listing.locator("button:has-text('in a formula')").first.click()
    _wait(page)
    expect(page.locator("#bp-right_view h5").first).to_contain_text("Tier 1", timeout=30000)
    expect(page.locator("#bp-used_box")).to_contain_text("Read by:")


def test_a_field_says_how_often_it_is_used_and_undo_takes_the_old_texts_away(used_page: Page):
    page = used_page
    page.locator("[onclick*='\"fields:ResFinder\"']").first.click()
    _wait(page)
    row = page.locator("#bp-fields_table tr", has_text="identity")
    row.locator("button:has-text(' in ')").click(timeout=30000)
    _wait(page)
    expect(page.locator("#bp-used_column")).to_have_value("identity")
    expect(page.locator("#bp-used_column_list")).to_contain_text("in a formula", timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-old_texts_list")).to_have_count(0, timeout=30000)
