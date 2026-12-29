"""BLUEPRINT in a browser (D-1154): the help "?" opens and closes with the mouse and the keyboard without drawing the form again, and the lines of the box a
person works in are marked in the tab "Recipe text" while what is typed (in the form, and in the box of the tab) stays.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_blueprint_field_help_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/tests/blueprint_edit_text_app.py, app/blueprint/help_view.py, app/blueprint/field_mark.py
# @end_deps
"""
import os
import re
import shutil
from contextlib import contextmanager
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint import words
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.conftest import own_run_folder
from app.tests.page_quiet import wait_quiet
from blueprint_arch.draft_session import DraftSession
from utils.recipe_edit import AddKey

FOLDER = own_run_folder("blueprint_field_help")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")
edit_app = create_app_fixture(str(Path(__file__).parent / "blueprint_edit_text_app.py"), scope="module")


@contextmanager
def opened(browser, url: str, tmp_path: Path, write=write_source):
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write(tmp_path, CLEAN)
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(url)
    page.wait_for_selector("#bp-import_path", timeout=120_000)
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60_000)
    wait_quiet(page)
    yield page
    page.close()


def _node(page: Page, key: str) -> None:
    page.locator(f"button[onclick*='\"{key}']").first.click()
    wait_quiet(page)


def _picture(page: Page, name: str) -> None:
    if os.environ.get("SPARMVET_PICTURES"):
        page.screenshot(path=f"{os.environ['SPARMVET_PICTURES']}/{name}.png", full_page=True)


def test_the_help_opens_and_closes_with_mouse_and_keyboard_and_what_is_typed_stays(browser, screen_app, tmp_path):
    with opened(browser, screen_app.url, tmp_path) as page:
        _node(page, "tier:schema:T:tier1")
        ask = page.locator("#bp-right_view .spv-bp-steps").get_by_role("button", name="Help on step 1, modif_filter")
        box = page.locator("#bp-right_view").get_by_role("region", name="Help on step 1, modif_filter")
        expect(ask).to_have_attribute("aria-expanded", "false")
        expect(box).to_be_hidden()
        ask.click()
        expect(ask).to_have_attribute("aria-expanded", "true")
        expect(box).to_contain_text("Keep the rows where a column meets a condition")
        expect(box.locator("summary")).to_have_text("Help of polars.LazyFrame.filter, as its authors wrote it")
        expect(box.locator("pre")).to_be_hidden()
        ask.press("Enter")
        expect(box).to_be_hidden()
        expect(ask).to_have_attribute("aria-expanded", "false")

        page.click("#bp-add_open")
        wait_quiet(page)
        page.select_option("#bp-step_action", "polars_sort")
        wait_quiet(page)
        page.fill("#bp-sp_comment", "typed and not saved")
        wait_quiet(page)
        page.evaluate("() => { document.querySelector('#bp-sp_comment').dataset.same = 'yes'; }")
        chosen = page.locator("#bp-step_action_help").get_by_role("button", name="Help on the new step, polars_sort")
        chosen.focus()
        chosen.press("Space")
        wait_quiet(page)
        help_box = page.locator("#bp-step_action_help").get_by_role("region", name="Help on the new step, polars_sort")
        engine = help_box.locator("details")
        expect(engine.locator("pre")).to_be_hidden()
        engine.locator("summary").click()
        expect(engine.locator("pre")).to_contain_text("Sort the LazyFrame")
        wait_quiet(page)
        expect(page.locator("#bp-sp_comment")).to_have_value("typed and not saved")
        expect(page.locator("#bp-sp_comment")).to_have_attribute("data-same", "yes")         # the same box: the form was not drawn again
        _picture(page, "help_open")


def test_the_lines_of_the_box_worked_in_are_marked_in_the_recipe_text(browser, screen_app, tmp_path):
    with opened(browser, screen_app.url, tmp_path) as page:
        _node(page, "info")
        label = page.locator("#bp-ef_ui_label")
        label.fill("Typed, not saved")
        wait_quiet(page)
        expect(page.locator("#bp-recipe_text")).to_have_count(0)                              # the tab does not come to the front by itself
        page.click("#bp-show_recipe")
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_have_text("Marked: ui_label, line 3 of messy.yaml.")
        marked = page.locator("#bp-recipe_text .spv-recipe-marked")
        expect(marked).to_have_text(re.compile(r"^info: \{ui_label: Messy\}\s*$"))
        expect(label).to_have_value("Typed, not saved")
        label.focus()
        page.keyboard.press("Tab")                                                            # the keyboard: the next box of the card
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_contain_text("is not written in the recipe yet. Marked: the part it belongs to, line 3 of messy.yaml.")
        _picture(page, "mark_read_only")

        _node(page, "tier:schema:T:tier1")                                                    # another part: its boxes, not the old mark
        expect(page.locator("#bp-mark_words")).to_have_count(0)
        expect(page.locator(".spv-recipe-marked")).to_have_count(0)
        page.click("#bp-add_open")
        wait_quiet(page)
        page.locator("#bp-step_action + div .selectize-input, #bp-step_action").first.focus()
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_contain_text("The new step is not written in the recipe yet")
        expect(page.locator(".spv-recipe-marked")).to_contain_text("polars_sort")


def test_what_is_typed_in_the_box_of_the_tab_is_not_touched_by_the_mark(browser, edit_app, tmp_path):
    with opened(browser, edit_app.url, tmp_path) as page:
        page.click("#bp-show_recipe")
        area = page.locator("#bp-text_body textarea")
        expect(area).to_be_visible()
        wait_quiet(page)
        mine = area.input_value() + "# typed and not applied\n"
        area.fill(mine)
        wait_quiet(page)
        _node(page, "info")
        expect(area).to_have_value(mine)
        page.evaluate("() => { document.querySelector('#bp-text_body textarea').dataset.same = 'yes'; }")      # after the click: what follows is the mark only
        page.locator("#bp-ef_ui_label").focus()
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_have_text("Marked: ui_label, line 3 of messy.yaml.")
        expect(page.locator("#bp-text_mark")).to_contain_text("what you typed in the box below is not applied")
        expect(page.locator("#bp-mark_excerpt .spv-recipe-marked")).to_contain_text("info: {ui_label: Messy}")
        expect(area).to_have_value(mine)
        expect(area).to_have_attribute("data-same", "yes")                                    # the box was not drawn again
        _picture(page, "mark_editable")


def _mark_step_one(page: Page) -> None:
    """Open the form of step 1 of the table's tier 1, work in its note, show the recipe text: the line of step 1 is marked."""
    _node(page, "tier:schema:T:tier1")
    page.locator("#bp-right_view .spv-bp-steps").get_by_role("button", name="Edit").first.click()
    wait_quiet(page)
    page.click("#bp-show_recipe")
    wait_quiet(page)
    page.locator("#bp-sp_comment").focus()
    wait_quiet(page)
    expect(page.locator("#bp-mark_words")).to_contain_text("comment is not written in the recipe yet")
    expect(page.locator(".spv-recipe-marked")).to_contain_text("modif_filter")


def test_the_mark_ends_when_another_step_stands_where_it_was(browser, screen_app, tmp_path):
    with opened(browser, screen_app.url, tmp_path) as page:
        _mark_step_one(page)
        page.locator("#bp-right_view .spv-bp-steps").get_by_role("button", name="Down").first.click()
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_have_count(0)
        expect(page.locator(".spv-recipe-marked")).to_have_count(0)


def test_no_mark_on_a_draft_another_window_changed_since_the_page_was_drawn(browser, screen_app, tmp_path):
    with opened(browser, screen_app.url, tmp_path) as page:
        _mark_step_one(page)
        (recipe,) = FOLDER.rglob("messy.yaml")                     # the draft's own copy
        DraftSession(recipe.parent.parent).apply(AddKey(("info",), "description", "written by another window"))
        page.locator("#bp-sp_comment").blur()
        page.locator("#bp-sp_comment").focus()
        wait_quiet(page)
        expect(page.locator("#bp-mark_words")).to_have_count(0)
        expect(page.locator(".spv-recipe-marked")).to_have_count(0)


def test_typed_text_of_a_file_that_is_not_shown_is_named_until_it_is_taken_back(browser, edit_app, tmp_path):
    def with_include(folder: Path, steps: dict) -> Path:
        recipe = write_source(folder, steps)
        text = recipe.read_text()
        line = next(x for x in text.split("\n") if x.startswith("    tier1: {steps:"))
        (folder / "messy").mkdir()
        (folder / "messy" / "t1.yaml").write_text(line.split("tier1: ", 1)[1] + "\n")
        recipe.write_text(text.replace(line, "    tier1: !include messy/t1.yaml", 1))
        return recipe

    with opened(browser, edit_app.url, tmp_path, with_include) as page:
        page.click("#bp-show_recipe")
        area = page.locator("#bp-text_body textarea")
        expect(area).to_be_visible()
        wait_quiet(page)
        expect(page.locator("#bp-text_waits")).to_have_count(0)
        mine = area.input_value() + "# typed and not applied\n"
        area.fill(mine)
        wait_quiet(page)
        expect(page.locator("#bp-text_waits")).to_have_count(0)                              # its own box is shown: the box says it
        _node(page, "tier:schema:T:tier1")
        page.locator("#bp-right_view .spv-bp-steps").get_by_role("button", name="Edit").first.click()
        wait_quiet(page)
        page.locator("#bp-sp_comment").focus()
        wait_quiet(page)
        expect(page.locator("#bp-text_body textarea")).to_have_attribute("aria-label", "Text of messy/t1.yaml")
        expect(page.locator("#bp-text_waits")).to_contain_text("What you typed for messy.yaml is not applied")
        _picture(page, "text_waits")
        page.select_option("#bp-text_file", "messy.yaml")
        wait_quiet(page)
        expect(area).to_have_value(mine)
        expect(page.locator("#bp-text_waits")).to_have_count(0)
        page.locator("#bp-text_body").get_by_role("button", name=words.TEXT_RELOAD).click()
        wait_quiet(page)
        page.select_option("#bp-text_file", "messy/t1.yaml")
        wait_quiet(page)
        expect(page.locator("#bp-text_waits")).to_have_count(0)
