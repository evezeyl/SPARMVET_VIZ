"""BLUEPRINT screen, in a browser (qa app features): rename and delete a named T2 or named T3 from the menu of the selected node (PLACE-RENAME-DELETE-BLUEPRINT).

What is tested (the design expects, before the run): the menu of a selected named place offers "Rename this place" and "Delete this place"; a rename changes the key and the `from:` that reads it in
ONE edit (the plot that read the place now reads the new id, the selection stays on the renamed place) and Undo brings everything back; a delete of a place that is read asks first, names the readers,
changes nothing until the answer "Delete it and let them read ...", and is one edit that Undo takes back; a delete the format does not allow (a named T3 would read a table) is a WARNING with the confirmation, not a refusal (Eve item 297), and the recipe check then reports what it made; a name that is used
is refused with one plain line and nothing changes.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_place_rename_delete_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/blueprint/screen.py, app/blueprint/map_panel.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import os
import shutil
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

HERE = Path(__file__).parent
REPO = HERE.parents[1]
FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it
DEMO = REPO / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
T3 = "multiresistant_per_country"
T2 = "one_row_per_sample"

map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


def _node(page: Page, tier: str, ident: str):
    return page.locator(f"button.spv-bp-node[onclick*='tier:named_{tier}:{ident}:tier{tier[-1]}']")


@pytest.fixture(scope="module")
def page(browser, map_app):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    yield page
    page.close()


def _select(page: Page, tier: str, ident: str) -> None:
    _node(page, tier, ident).click()
    _wait(page)
    expect(page.locator(".spv-bp-chosen")).to_have_attribute("onclick", __import__("re").compile(f"named_{tier}:{ident}:"), timeout=15000)


def test_rename_from_the_menu_changes_the_place_and_its_plot_in_one_edit_and_undo_takes_it_back(page: Page):
    _select(page, "t3", T3)
    menu = page.locator(".spv-bp-mapmenu")
    expect(menu.locator("button[data-menu='rename']")).to_be_visible()
    expect(menu.locator("button[data-menu='delete']")).to_be_visible()
    menu.locator("button[data-menu='rename']").click()
    _wait(page)
    page.fill("#bp-place_new_id", T3)
    page.click("#bp-place_rename_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("already")                       # the same id: refused, one plain line
    page.fill("#bp-place_new_id", "one_per_country")
    page.click("#bp-place_rename_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("rename named T3", timeout=30000)
    expect(page.locator("#bp-message_text")).to_contain_text("plot multi_resistance_by_country")
    expect(_node(page, "t3", "one_per_country")).to_have_count(1, timeout=15000)
    expect(_node(page, "t3", T3)).to_have_count(0, timeout=15000)
    expect(page.locator(".spv-bp-chosen")).to_have_attribute("onclick", __import__("re").compile("named_t3:one_per_country:"))   # the selection follows the place
    page.click("#bp-undo")
    _wait(page)
    expect(_node(page, "t3", T3)).to_have_count(1, timeout=15000)
    expect(_node(page, "t3", "one_per_country")).to_have_count(0, timeout=15000)
    expect(page.locator("button.spv-bp-node", has_text="one_per_country")).to_have_count(0, timeout=15000)


def test_a_name_that_is_used_is_refused_and_nothing_changes(page: Page):
    _select(page, "t3", T3)
    page.locator(".spv-bp-mapmenu button[data-menu='rename']").click()
    _wait(page)
    page.fill("#bp-place_new_id", T2)
    page.click("#bp-place_rename_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("already used")
    expect(_node(page, "t3", T3)).to_have_count(1, timeout=15000)
    page.click("#bp-place_op_cancel")
    _wait(page)


def test_delete_of_a_place_that_is_read_names_the_readers_and_changes_nothing_until_the_answer(page: Page):
    _select(page, "t3", T3)
    page.locator(".spv-bp-mapmenu button[data-menu='delete']").click()
    _wait(page)
    text = page.locator("#bp-place_delete_text")
    expect(text).to_contain_text("plot multi_resistance_by_country")
    expect(text).to_contain_text("They would read one_row_per_sample")
    expect(text).to_contain_text("lose")
    expect(_node(page, "t3", T3)).to_have_count(1, timeout=15000)                                               # nothing changed yet
    page.click("#bp-place_op_cancel")
    _wait(page)
    expect(_node(page, "t3", T3)).to_have_count(1, timeout=15000)
    page.locator(".spv-bp-mapmenu button[data-menu='delete']").click()
    _wait(page)
    page.click("#bp-place_delete_rewire")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("delete named T3", timeout=30000)
    expect(_node(page, "t3", T3)).to_have_count(0, timeout=15000)
    expect(page.locator(".spv-bp-chosen")).to_have_attribute("onclick", __import__("re").compile(f"named_t2:{T2}:"))   # the selection goes to what it read
    page.click("#bp-undo")
    _wait(page)
    expect(_node(page, "t3", T3)).to_have_count(1, timeout=15000)


def test_a_named_t2_that_a_named_t3_reads_is_deleted_after_a_warning_and_undo_brings_it_back(page: Page):
    _select(page, "t2", T2)
    page.locator(".spv-bp-mapmenu button[data-menu='delete']").click()
    _wait(page)
    text = page.locator("#bp-place_delete_text")
    expect(text).to_contain_text("named T3")
    expect(text).to_contain_text("fail its check")
    expect(text).to_contain_text("HOME does not open")
    expect(text).to_contain_text("Undo is possible")
    expect(page.locator("#bp-place_delete_do")).to_have_count(0, timeout=15000)
    page.click("#bp-place_op_cancel")                                                                           # cancel: nothing changes
    _wait(page)
    expect(_node(page, "t2", T2)).to_have_count(1, timeout=15000)
    page.locator(".spv-bp-mapmenu button[data-menu='delete']").click()
    _wait(page)
    page.click("#bp-place_delete_rewire")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("delete named T2", timeout=30000)
    expect(_node(page, "t2", T2)).to_have_count(0, timeout=15000)
    page.click("#bp-undo")
    _wait(page)
    expect(_node(page, "t2", T2)).to_have_count(1, timeout=15000)
