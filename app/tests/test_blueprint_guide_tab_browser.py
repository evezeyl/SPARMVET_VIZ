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

from app.tests.test_blueprint_used_lists_browser import BLUEPRINT_FOLDER, RECIPE, _wait, used_page  # noqa: F401 - fixtures and the folder conftest sets
from blueprint_arch.draft_session import DraftStore
from utils.recipe_guide import GUIDE_SUFFIX

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _guide_entry(page: Page):
    """The first guide sentence of the list "still say". The demo guide says 90 in six sentences or more, so they stand under one closed line with their number (BLUEPRINT.md, "Texts that may be
    old"); the line is opened as a user would, also after the list was drawn again."""
    box = page.locator("#bp-old_texts_list")
    line = box.locator("details", has=page.locator("summary", has_text="sentences of the guide"))
    expect(line).to_have_count(1, timeout=60000)
    if line.get_attribute("open") is None:
        line.locator("summary").click()
    return box.locator(".spv-bp-form", has_text="of the guide file").first


def test_from_the_list_to_the_sentence_of_the_guide(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})      # low enough that the sentence is below the fold without the scroll
    entry = _guide_entry(page)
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
    _guide_entry(page).locator("button:has-text('Open')").click()
    expect(body.locator(".spv-guide-here")).to_have_count(1, timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-old_texts_list")).to_have_count(0, timeout=30000)
    expect(body.locator(".spv-guide-here")).to_have_count(0, timeout=30000)
    expect(body).to_contain_text("no longer in the list")


def test_the_sentence_asked_for_is_forgotten_when_another_draft_is_opened(used_page: Page):
    page = used_page
    DraftStore(BLUEPRINT_FOLDER).import_recipe(RECIPE, name="other")      # a draft with nothing in the list "still say"
    page.click("#bp-show_guide")
    page.click("#bp-redo")      # the limit is raised again (the test above took it back), so there is a sentence to ask for
    _wait(page)
    _guide_entry(page).locator("button:has-text('Open')").click()
    body = page.locator("#bp-guide_body")
    expect(body.locator(".spv-guide-here")).to_have_count(1, timeout=30000)
    page.click("#bp-sessions")
    page.locator(".spv-bp-row", has_text="other (").locator("button:has-text('Open')").click()
    _wait(page)
    page.get_by_role("tab", name="Guide").click()
    _wait(page)
    expect(body.locator(".spv-guide-text")).to_be_visible(timeout=30000)
    expect(body).not_to_contain_text("no longer in the list")
