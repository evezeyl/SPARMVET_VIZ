"""BLUEPRINT's tabs lie below the map, in a browser (qa app features): a button that opens a tab brings it into view, and a tab opened while below the fold shows the draft as it is now.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_tabs_below_map_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/into_view.py, app/blueprint/screen.py, app/shared/recipe_text_view.py (TEXT_CLASS), app/tests/test_blueprint_used_lists_browser.py (the draft with a raised limit)
# doc: .claude/design/spaces/BLUEPRINT.md (8.5)
# @end_deps
"""
from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.shared.recipe_text_view import TEXT_CLASS
from app.tests.test_blueprint_used_lists_browser import BLUEPRINT_FOLDER, _wait, used_page  # noqa: F401 - fixtures and the folder conftest sets

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _file_with(text: str) -> str:
    return next(p.relative_to(BLUEPRINT_FOLDER).as_posix() for p in sorted(BLUEPRINT_FOLDER.rglob("*.yaml")) if text in p.read_text())


def _open_tab_without_scrolling(page: Page, name: str) -> None:
    page.evaluate("n => document.querySelector(`#bp-centre_tab a[data-value='${n}']`).click()", name)
    _wait(page)


def test_recipe_text_opened_below_the_fold_shows_the_draft_as_it_is_now(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})
    changed = Path(_file_with("> 95"))
    body = page.locator("#bp-text_body")
    page.get_by_role("tab", name="Recipe text").click()
    _wait(page)
    pick = page.locator("#bp-text_file")
    names = pick.evaluate("e => [...e.options].map(o => o.value)")
    pick.select_option(next(n for n in names if changed.as_posix().endswith(n)))
    _wait(page)
    expect(body).to_contain_text("> 95", timeout=30000)
    _open_tab_without_scrolling(page, "Table")
    page.evaluate("window.scrollTo(0, 0)")
    page.click("#bp-undo")
    _wait(page)
    page.evaluate("window.scrollTo(0, 0)")
    _open_tab_without_scrolling(page, "Recipe text")
    expect(body).not_to_be_in_viewport()      # else this says nothing about a tab below the fold
    expect(body).to_contain_text("> 90", timeout=15000)
    expect(body).not_to_contain_text("> 95")
    assert changed.as_posix().endswith(pick.input_value()), "the file the user chose stays chosen after an edit"


def test_the_recipe_button_brings_its_tab_into_view(used_page: Page):
    page = used_page
    page.set_viewport_size({"width": 1600, "height": 700})
    _open_tab_without_scrolling(page, "Table")
    for _ in range(2):      # a second click, after the user scrolled away, brings it into view again
        page.evaluate("window.scrollTo(0, 0)")
        expect(page.locator("#bp-centre_tab")).not_to_be_in_viewport()
        page.click("#bp-show_recipe")
        _wait(page)
        expect(page.locator("#bp-centre_tab")).to_be_in_viewport(timeout=10000)
        expect(page.locator(f"#bp-text_body :is(.{TEXT_CLASS}, textarea)").first).to_be_in_viewport(timeout=10000)
