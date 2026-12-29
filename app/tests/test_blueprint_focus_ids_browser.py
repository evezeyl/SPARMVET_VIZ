"""BLUEPRINT in a browser (qa app features): the map reduced to one table (D-1788) and the ids that match while a join is designed (D-1791), on invented data.

What is tested (the design expects, before the run): "Focus the map on this", pressed with the keyboard, hides the dots that are neither before nor after the chosen place and says how many
tables, named places and plots are hidden; "Show all" brings them back, and the keyboard focus stays on a control each time; the line of a focus ended by a delete goes when Undo brings the place back; the join form says how many ids are found each way, directly under its key boxes, changes when the key changes, and draws no count while the second
table is not chosen.

Set SPARMVET_TEST_PICTURES to a folder to keep a picture of each of the two.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_focus_ids_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/tests/blueprint_recipe_fixture.py, app/blueprint/map_panel.py, app/blueprint/screen.py, app/blueprint/join_ids.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import os
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.conftest import own_run_folder

HERE = Path(__file__).parent
FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it

map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


def _picture(page: Page, name: str, target: str) -> None:
    folder = os.environ.get("SPARMVET_TEST_PICTURES")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.locator(target).screenshot(path=str(Path(folder) / name))


def _dot(page: Page, place: str):
    return page.locator(f".spv-bp-map .spv-lin-dot[data-id='{place}']")


@pytest.fixture(scope="module")
def page(browser, map_app, tmp_path_factory):
    shutil.rmtree(FOLDER, ignore_errors=True)
    recipe = write_source(tmp_path_factory.mktemp("src"), CLEAN)
    page = browser.new_page(viewport={"width": 1500, "height": 1100})
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(recipe))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60000)
    page.wait_for_selector(".spv-bp-map .spv-lin-dot", timeout=60000)
    yield page
    page.close()


def _tree(page: Page, key: str):
    page.locator(f"button.spv-bp-node[onclick*='{key}']").first.click()
    _wait(page)


def test_focus_hides_the_other_branches_and_show_all_brings_them_back(page: Page):
    expect(_dot(page, "T1:C")).to_be_attached()
    expect(page.locator(".spv-bp-map .spv-lin-switch").first).to_be_hidden()      # HOME's "around my selection" switch is not BLUEPRINT's way
    _tree(page, "tier:named_t2:t_clean:tier2")
    button = page.locator("button[data-menu='focus']")
    button.focus()
    page.keyboard.press("Enter")
    _wait(page)
    expect(page.locator(".spv-bp-focus")).to_contain_text("Focus on T2 T clean")
    expect(page.locator(".spv-bp-focus button[data-menu='show-all']")).to_be_focused()      # the pressed button is gone: the keyboard goes on from here
    expect(page.locator(".spv-bp-focus")).to_contain_text("Hidden on the map: 1 table, 2 named places, 1 plot.")
    expect(_dot(page, "T1:C")).to_have_count(0)
    expect(_dot(page, "T2:t_clean")).to_be_attached()
    _picture(page, "focus.png", ".spv-bp-map")
    _tree(page, "tier:join:C:tier1")                                            # a hidden part chosen in the list is said
    expect(page.locator(".spv-bp-focus")).to_contain_text("is hidden on the map")
    page.locator("button[data-menu='show-all']").focus()
    page.keyboard.press("Enter")
    _wait(page)
    expect(page.locator(".spv-bp-focus")).to_have_count(0)
    expect(_dot(page, "T1:C")).to_be_attached()
    expect(page.locator(".spv-bp-map > summary, button[data-menu='focus']").and_(page.locator(":focus"))).to_have_count(1)


def test_the_line_of_an_ended_focus_goes_when_undo_brings_the_place_back(page: Page):
    _tree(page, "tier:named_t2:t_clean:tier2")
    page.locator("button[data-menu='focus']").click()
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='delete']").click()
    _wait(page)
    page.locator("#bp-place_delete_do, #bp-place_delete_rewire").first.click()
    _wait(page)
    expect(page.locator(".spv-bp-map")).to_contain_text("The focus ended: t_clean is not in the recipe any more", timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator(".spv-bp-map")).not_to_contain_text("The focus ended", timeout=30000)
    expect(_dot(page, "T2:t_clean")).to_be_attached()


def test_the_join_form_counts_the_matching_ids_and_follows_the_key(page: Page):
    _tree(page, "tier:join:C:tier1")
    page.locator("button[onclick*='\"edit\"'], button[onclick*='&quot;edit&quot;']").first.click()
    _wait(page)
    lines = page.locator("[data-part='join ids']")
    expect(lines).to_contain_text("Entities in this table, also found in the metadata (metadata_schema): 7 of 7.", timeout=30000)
    boxes = [page.locator(selector).bounding_box()["y"] for selector in ("#bp-sp_right_on + .selectize-control", "[data-part='join ids']", "#bp-sp_suffix")]
    assert boxes == sorted(boxes), boxes      # under the second table's key box, above the next box
    expect(page.locator("#bp-sp_left_on-label")).to_contain_text("Key columns of this table")
    expect(lines).to_contain_text("only on lines the app added")
    _picture(page, "join_ids.png", ".spv-bp-right")
    page.evaluate("() => { const s = document.getElementById('bp-sp_on').selectize; s.clear(); }")
    _wait(page)
    expect(lines).to_contain_text("Choose the second table and the key columns")
    page.evaluate("() => { const s = document.getElementById('bp-sp_on').selectize; s.addItem('sample_id'); }")
    _wait(page)
    expect(lines).to_contain_text("7 of 7", timeout=30000)
    page.click("#bp-step_cancel")
    _wait(page)
    expect(lines).to_have_count(0)
