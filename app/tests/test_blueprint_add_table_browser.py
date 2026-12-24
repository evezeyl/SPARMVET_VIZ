"""BLUEPRINT, "Add a table from a data file" on an open recipe (D-1381, BP-ADD-TABLE), in a browser (qa app features).

What is tested: with a recipe open, the button opens the box; a data file is read and its columns and proposed types shown; the table is added only when the user has said which column
is the id; the new table is in the tree and as a dot on the map; Undo takes the table out of the tree again; a file that does not read is refused with one line and the tree is unchanged.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_add_table_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/blueprint/screen.py, app/blueprint/screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 8.2, 14.2)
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


map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


@pytest.fixture(scope="module")
def demo_page(browser, map_app):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    page.wait_for_selector(".spv-bp-map .spv-lin-dot", timeout=60000)
    yield page
    page.close()


def test_add_a_table_then_see_it_in_the_tree_and_on_the_map_and_undo_it(demo_page: Page, tmp_path):
    page = demo_page
    good = tmp_path / "lookup.tsv"
    good.write_text("code\tweight\nA\t1.5\nB\t2.5\n", encoding="utf-8")
    expect(page.locator(".spv-bp-addtable")).to_be_hidden()
    page.click("#bp-add_table_open")
    expect(page.locator(".spv-bp-addtable")).to_be_visible()
    page.set_input_files("#bp-add_table_file", str(good))
    expect(page.locator(".spv-bp-addtable")).to_contain_text("lookup.tsv", timeout=30000)
    expect(page.locator("#bp-add_table_id")).to_have_value("lookup")
    page.click("#bp-add_table_do")                                         # no id choice yet: nothing is added
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Say which column")
    expect(page.locator(".spv-bp-tree")).not_to_contain_text("lookup")
    page.select_option("#bp-add_table_idcol", "code")
    page.click("#bp-add_table_do")
    expect(page.locator("#bp-message_text")).to_contain_text("Add table lookup", timeout=30000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("lookup")
    page.wait_for_selector(".spv-bp-map .spv-lin-dot[data-id='T1:lookup']", state="attached", timeout=30000)
    expect(page.locator(".spv-bp-addtable")).to_be_hidden()
    page.click("#bp-undo")
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=30000)      # the server takes seconds on the demo recipe
    expect(page.locator(".spv-bp-tree")).not_to_contain_text("lookup", timeout=30000)
    expect(page.locator(".spv-bp-map .spv-lin-dot[data-id='T1:lookup']")).to_have_count(0, timeout=30000)


def test_a_file_that_does_not_read_is_refused_in_one_line_and_the_tree_is_unchanged(demo_page: Page, tmp_path):
    page = demo_page
    bad = tmp_path / "bad.tsv"
    bad.write_bytes(b"code\tname\nA\tcaf\xe9\n")
    before = page.locator(".spv-bp-tree").inner_text()
    page.click("#bp-add_table_open")
    page.set_input_files("#bp-add_table_file", str(bad))
    expect(page.locator("#bp-message_text")).to_contain_text("UTF-8", timeout=30000)      # refused when it is given, in HOME's words; the file is not kept
    expect(page.locator("#bp-add_table_do")).to_have_count(0)
    page.click("#bp-add_table_close")
    _wait(page)
    assert page.locator(".spv-bp-tree").inner_text() == before


# ---- the three kinds (D-1404) ----------------------------------------------------------------------------------------------------------------------------
NO_META = REPO / "testing" / "recipes" / "3_test_no_joins.yaml"


def test_the_metadata_is_not_offered_when_the_recipe_has_one(demo_page: Page):
    page = demo_page
    page.click("#bp-add_table_open")
    expect(page.locator(".spv-bp-kind-note")).to_contain_text("already has a metadata table", timeout=30000)
    expect(page.locator("input[name='bp-add_table_kind']")).to_have_count(2)
    expect(page.locator("input[name='bp-add_table_kind'][value='metadata']")).to_have_count(0)
    page.click("#bp-add_table_close")
    _wait(page)


@pytest.fixture(scope="module")
def no_meta_page(browser, map_app):
    page = browser.new_page()
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(NO_META))
    page.click("#bp-do_import")
    page.wait_for_selector(".spv-bp-tree", timeout=60000)
    page.wait_for_selector(".spv-bp-map .spv-lin-dot", timeout=60000)
    yield page
    page.close()


def test_add_the_metadata_see_it_in_the_tree_and_the_map_then_the_choice_goes_off(no_meta_page: Page, tmp_path):
    page = no_meta_page
    meta = tmp_path / "samples.tsv"
    meta.write_text("sample\tcountry\nS1\tNO\nS2\tSE\n", encoding="utf-8")
    page.click("#bp-add_table_open")
    expect(page.locator("input[name='bp-add_table_kind'][value='metadata']")).to_have_count(1, timeout=30000)
    expect(page.locator(".spv-bp-kind-note")).to_contain_text("left join")
    page.check("input[name='bp-add_table_kind'][value='metadata']")
    page.set_input_files("#bp-add_table_file", str(meta))
    expect(page.locator(".spv-bp-addtable")).to_contain_text("metadata_schema", timeout=30000)
    expect(page.locator("#bp-add_table_id")).to_have_count(0)
    page.select_option("#bp-add_table_idcol", "sample")
    page.click("#bp-add_table_do")
    expect(page.locator("#bp-message_text")).to_contain_text("Add table metadata_schema", timeout=30000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("metadata_schema")
    # the metadata is never a node of the map (D-0632, lineage_data.py): the tree is where it shows
    assert page.locator(".spv-bp-map .spv-lin-dot[data-id='T1:metadata_schema']").count() == 0
    page.click("#bp-add_table_open")
    expect(page.locator(".spv-bp-kind-note")).to_contain_text("already has a metadata table", timeout=30000)
    expect(page.locator("input[name='bp-add_table_kind'][value='metadata']")).to_have_count(0)
    page.click("#bp-add_table_close")
    _wait(page)
