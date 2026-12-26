"""BLUEPRINT in two windows on one draft: "Apply this text" and "Undo" never write over, or take back, a change the window did not show; what was typed stays in the box.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_unshown_changes_browser.py -q

# @deps
# consumes: app/tests/blueprint_edit_text_app.py, app/blueprint/screen.py, app/blueprint/screen_model.py
# @end_deps
"""
import re
from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint import words
from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.tests.test_blueprint_form_on_element_browser import page  # noqa: F401 - the fixture: a fresh draft in window A
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_edit_text_app.py"), scope="module")


def _draft_text() -> str:
    found = [f for f in FOLDER.rglob("*.yaml") if f.parent.name == "recipe" and not f.name.endswith(".data.yaml")]
    return found[0].read_text(encoding="utf-8")


def _open_text(window: Page) -> None:
    window.click("#bp-show_recipe")
    _wait(window)
    expect(window.locator("#bp-text_edit")).to_be_visible(timeout=30000)


def _apply(window: Page, line: str) -> str:
    box = window.locator("#bp-text_edit")
    typed = box.input_value() + line
    box.fill(typed)
    _wait(window)
    window.click("#bp-text_apply")
    _wait(window)
    return typed


def _second(browser, screen_app) -> Page:
    other = browser.new_page(viewport={"width": 1500, "height": 1000})
    other.goto(screen_app.url)
    other.locator("button:text-is('Open')").first.click(timeout=30000)
    _wait(other)
    return other


def test_apply_this_text_keeps_the_other_windows_change_and_the_typed_text(page: Page, browser, screen_app):
    _open_text(page)
    other = _second(browser, screen_app)
    try:
        _open_text(other)
        _apply(other, "# from window B\n")
        typed = _apply(page, "# from window A\n")
        expect(page.locator("#bp-text_stale")).to_contain_text(words.TEXT_CHANGED, timeout=30000)
        expect(page.locator("#bp-text_edit")).to_have_value(typed)
        assert "# from window B" in _draft_text() and "# from window A" not in _draft_text()
        page.click("#bp-text_apply")
        _wait(page)
        assert "# from window A" not in _draft_text(), "a second press does not write over it either"
        page.click("#bp-text_reload")
        _wait(page)
        expect(page.locator("#bp-text_edit")).to_have_value(re.compile("# from window B"))
    finally:
        other.close()


def test_undo_does_not_take_back_the_other_windows_change(page: Page, browser, screen_app):
    _open_text(page)
    _apply(page, "# first\n")
    other = _second(browser, screen_app)
    try:
        _open_text(other)
        _apply(other, "# from window B\n")
        page.click("#bp-undo")
        expect(page.locator("body")).to_contain_text(CHANGED_MEANWHILE, timeout=30000)
        assert "# from window B" in _draft_text()
    finally:
        other.close()
