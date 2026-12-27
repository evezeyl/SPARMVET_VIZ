"""BLUEPRINT's tab "Guide" in a browser (qa app features): from the list "still say" to the sentence of the guide, which is in view; the button "?Recipe guide"; the list and the tab after an undo.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_guide_tab_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/guide_tab.py, app/blueprint/used_panel.py, app/tests/test_blueprint_used_lists_browser.py (the draft with a raised limit)
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
import re
import shutil
from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.test_blueprint_used_lists_browser import BLUEPRINT_FOLDER, RECIPE, _wait, used_page  # noqa: F401 - fixtures and the folder conftest sets
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import SetValue
from utils.recipe_guide import GUIDE_SUFFIX

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _guide_entry(page: Page, last: bool = False):
    """The first (or last) guide sentence of the list "still say". The demo guide says 90 in six sentences or more, so they stand under one closed line with their number (BLUEPRINT.md, "Texts that may be
    old"); the line is opened as a user would, also after the list was drawn again."""
    box = page.locator("#bp-old_texts_list")
    line = box.locator("details", has=page.locator("summary", has_text="sentences of the guide"))
    expect(line).to_have_count(1, timeout=60000)
    if line.get_attribute("open") is None:
        line.locator("summary").click()
    entries = box.locator(".spv-bp-form", has_text="of the guide file")
    return entries.last if last else entries.first


def test_from_the_list_to_the_sentence_of_the_guide(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})      # low enough that the sentence is below the fold without the scroll
    entry = _guide_entry(page, last=True)      # far down the page: the first one stands in the quick guide at its top, in view with no scroll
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
    expect(body.locator(".spv-guide-text").first).to_be_visible()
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
    expect(body.locator(".spv-guide-text").first).to_be_visible(timeout=30000)
    expect(body).not_to_contain_text("no longer in the list")


def test_read_the_guide_again_after_it_was_corrected_outside(used_page: Page, tmp_path: Path):
    for name in (RECIPE.name, RECIPE.stem + "_readme.md"):
        shutil.copy(RECIPE.parent / name, tmp_path / name)
    shutil.copytree(RECIPE.parent / RECIPE.stem, tmp_path / RECIPE.stem)
    made = DraftStore(BLUEPRINT_FOLDER).import_recipe(tmp_path / RECIPE.name, name="reread").session
    steps = made.recipe()[0]["data_schemas"]["ResFinder"]["tier1"]["steps"]
    index, step = next((i, s) for i, s in enumerate(steps) if "> 90" in str(s.get("named_exprs")))
    column, formula = next(iter(step["named_exprs"].items()))
    made.apply(SetValue(("data_schemas", "ResFinder", "tier1", "steps", index, "named_exprs", column), formula.replace("> 90", "> 95")))
    changed = made.recipe()[0]

    page = used_page
    page.click("#bp-sessions")
    page.locator(".spv-bp-row", has_text="reread (").locator("button:has-text('Open')").click()
    _wait(page)
    page.get_by_role("tab", name="Guide").click()
    _wait(page)
    listed = page.locator("#bp-old_texts_list .spv-bp-form", has_text="of the guide file")
    expect(_guide_entry(page)).to_be_visible(timeout=60000)      # the closed line says their number; opening it shows the sentences
    body = page.locator("#bp-guide_body")
    again = body.locator("button:has-text('Read the guide again')")
    again.click()
    said = body.locator(".spv-guide-said")
    expect(said).to_contain_text("Nothing changed", timeout=30000)

    guide = tmp_path / (RECIPE.stem + "_readme.md")
    corrected = re.sub(r"(?<![\w.])90(?![\w]|[.,]\d)", "95", guide.read_text(encoding="utf-8")) + "\nCorrected by hand.\n"
    guide.write_text(corrected, encoding="utf-8")
    again.click()
    expect(said).to_contain_text("read again from", timeout=30000)
    expect(body.locator(".spv-guide-text").last).to_contain_text("Corrected by hand.")      # the page has a quick part and the details; the added line is at the end
    expect(listed).to_have_count(0, timeout=30000)
    assert guide.read_text(encoding="utf-8") == corrected
    assert DraftStore(BLUEPRINT_FOLDER).open(made.id).recipe()[0] == changed

    guide.unlink()
    again.click()
    expect(said).to_contain_text("There is no guide file", timeout=30000)
    expect(body.locator(".spv-guide-text").last).to_contain_text("Corrected by hand.")      # the page has a quick part and the details; the added line is at the end
