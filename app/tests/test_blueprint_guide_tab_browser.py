"""BLUEPRINT's tab "Guide" in a browser (qa app features): from the list "still say" to the sentence of the guide, which is in view; the button "?Recipe guide"; the list and the tab after an undo.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_guide_tab_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/guide_tab.py, app/blueprint/used_panel.py, app/tests/test_blueprint_used_lists_browser.py (the draft with a raised limit)
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.test_blueprint_used_lists_browser import BLUEPRINT_FOLDER, _wait, used_page  # noqa: F401 - fixtures and the folder conftest sets
from utils.recipe_guide import GUIDE_SUFFIX

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def test_from_the_list_to_the_sentence_of_the_guide(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})      # low enough that the sentence is below the fold without the scroll
    box = page.locator("#bp-old_texts_list")
    entry = box.locator(".spv-bp-form", has_text="of the guide file").first
    expect(entry).to_be_visible(timeout=60000)
    entry.locator("button:has-text('Open')").click()
    _wait(page)
    here = page.locator("#bp-guide_body .spv-guide-here")
    expect(here).to_have_count(1, timeout=30000)
    expect(here.locator("mark").first).to_have_text("90")
    expect(here).to_be_in_viewport(timeout=10000)
    expect(page.locator("#bp-guide_body")).to_contain_text("still says 90")
    # the same sentence asked for again is shown again, also after the user scrolled away
    page.evaluate("window.scrollTo(0, 0)")
    expect(here).not_to_be_in_viewport()
    entry.locator("button:has-text('Open')").click()
    expect(here).to_be_in_viewport(timeout=15000)


def test_the_button_opens_the_guide_with_nothing_framed_and_undo_keeps_tab_and_list_alike(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})
    page.get_by_role("tab", name="Table").click()
    page.evaluate("window.scrollTo(0, 0)")
    page.click("#bp-show_guide")
    _wait(page)
    body = page.locator("#bp-guide_body")
    expect(body).to_contain_text(GUIDE_SUFFIX, timeout=30000)
    # the tab is below the map: the button brings it into view, else it looks as if nothing happened
    expect(body.locator(".spv-bp-note").first).to_be_in_viewport(timeout=10000)
    expect(body.locator(".spv-guide-text")).to_be_visible()
    expect(body.locator(".spv-guide-here")).to_have_count(0)
    page.locator("#bp-old_texts_list .spv-bp-form", has_text="of the guide file").first.locator("button:has-text('Open')").click()
    expect(body.locator(".spv-guide-here")).to_have_count(1, timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-old_texts_list")).to_have_count(0, timeout=30000)
    expect(body.locator(".spv-guide-here")).to_have_count(0, timeout=30000)
    expect(body).to_contain_text("no longer in the list")
