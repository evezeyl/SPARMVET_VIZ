"""The buttons "?Recipe" and "?Recipe guide" in a real browser (items 638, 639), in each place where a recipe is in use: HOME in both modes, with the left panel folded, with Compare on,
in a setup with no right panel; and no button where no recipe is chosen (empty choice, GALLERY, TEST_LAB).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_recipe_line_browser.py -q

# @deps
# provides: test:recipe_line_browser
# consumes: app/handlers/recipe_guide_handlers.py, app/src/ui.py, config/ui/theme.css (section 51), app/tests/gate_stage.py
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md (the recipe and its guide)
# @end_deps
"""
from __future__ import annotations

from playwright.sync_api import Browser, Page, expect

from app.modules import recipe_guide_view as gv
from app.tests import gate_stage as g
from app.tests.browser_view import set_compare, set_mode
from app.tests.example_data_page import auto_continue
from app.tests.subprocess_env import app_command

CARD = ".spv-guide-card"
OPEN_LEFT = "#btn_recipe_text"
FOLDED_LEFT = "#btn_recipe_text_folded"


def _open(browser: Browser, url: str, width: int = 1500, ready: str = ".nav-link:has-text('Quality Control')") -> Page:
    page = browser.new_page(viewport={"width": width, "height": 1000})
    auto_continue(page)
    page.goto(url)
    page.wait_for_selector(ready, timeout=240_000)
    g.wait_shiny(page, 120_000)
    return page


def _fold_left(page: Page, folded: bool) -> None:
    page.locator(".bslib-sidebar-layout:has(> #nav_sidebar) > .collapse-toggle").click()
    page.wait_for_function(f"() => document.querySelector('#nav_sidebar').closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed') === {str(folded).lower()}")


def _go(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    g.wait_shiny(page, 120_000)


def _both_fit(page: Page) -> None:
    """Side by side on one line, neither word cut, both inside the left panel (at 1100 px the panel has its narrowest width, 190 px)."""
    boxes = [page.locator(s).bounding_box() for s in (OPEN_LEFT, "#btn_recipe_guide")]
    assert abs(boxes[0]["y"] - boxes[1]["y"]) < 2 and boxes[0]["x"] + boxes[0]["width"] <= boxes[1]["x"]
    panel = page.locator("#nav_sidebar").bounding_box()
    assert boxes[1]["x"] + boxes[1]["width"] <= panel["x"] + panel["width"]
    for selector in (OPEN_LEFT, "#btn_recipe_guide"):
        assert page.locator(selector).evaluate("e => e.scrollWidth <= e.clientWidth"), f"{selector} is cut"


def test_the_buttons_in_both_modes_with_compare_and_with_the_left_panel_folded(browser: Browser, tmp_path):
    with g.running_app(tmp_path) as (url, log):
        page = _open(browser, url, width=1100)
        try:
            expect(page.locator(OPEN_LEFT)).to_be_visible()
            expect(page.locator(FOLDED_LEFT)).to_be_hidden()
            _both_fit(page)

            page.locator(OPEN_LEFT).focus()
            page.keyboard.press("Enter")      # the keyboard reaches it
            card = page.locator(CARD)
            expect(card.locator(".spv-recipe-text")).to_contain_text(f"id: {g.STAGE}", timeout=60_000)
            expect(card.locator(".accordion-button")).to_have_text("Recipe")
            expect(card).not_to_contain_text("!include")
            expect(card).not_to_contain_text(gv.AUDIT_TEXT_NOTE)

            page.locator("#btn_recipe_guide").click()
            expect(card.locator(".accordion-button")).to_have_text("Recipe guide", timeout=60_000)
            expect(card).to_contain_text("wrote no guide")
            expect(card).to_contain_text(gv.WHY_A_GUIDE)
            expect(page.locator("#recipe_guide_status_ui")).to_contain_text("no guide")

            page.locator(OPEN_LEFT).click()
            expect(card.locator(".spv-recipe-text")).to_be_visible(timeout=60_000)
            set_mode(page, "audit")
            expect(card).to_contain_text(gv.AUDIT_TEXT_NOTE, timeout=60_000)
            set_compare(page, True)
            expect(page.locator(OPEN_LEFT)).to_be_visible()
            page.locator("#recipe_guide_larger").click()
            window = page.locator("#recipe_guide_window")
            expect(window.locator(".spv-guide-win-name")).to_have_text("Recipe")
            expect(window.locator(".spv-recipe-text")).to_contain_text(f"id: {g.STAGE}")
            window.get_by_role("button", name="Close").click()
            page.locator("#recipe_guide_close").click()
            expect(card).to_have_count(0)

            _fold_left(page, True)
            expect(page.locator(OPEN_LEFT)).to_be_hidden()
            expect(page.locator(FOLDED_LEFT)).to_be_visible()
            expect(page.locator("#recipe_guide_status_folded_ui")).to_contain_text("no guide")
            # the button that opens the left panel again does not lie on "?Recipe" (waited for: it slides to its place with the panel)
            page.wait_for_function("""() => { const t = document.querySelector('#nav_sidebar').closest('.bslib-sidebar-layout').querySelector(':scope > .collapse-toggle').getBoundingClientRect();
                const b = document.querySelector('#btn_recipe_text_folded').getBoundingClientRect(); return b.left >= t.right || b.top >= t.bottom; }""")
            page.locator(FOLDED_LEFT).click()
            expect(card.locator(".spv-recipe-text")).to_be_visible(timeout=60_000)
            page.locator("#btn_recipe_guide_folded").click()
            expect(card).to_contain_text("wrote no guide", timeout=60_000)
            _fold_left(page, False)
            expect(page.locator(FOLDED_LEFT)).to_be_hidden()

            _go(page, "Gallery")
            expect(page.locator(".spv-recipe-buttons:visible")).to_have_count(0)
            _fold_left(page, True)
            expect(page.locator(".spv-recipe-buttons:visible")).to_have_count(0)
            _fold_left(page, False)
            _go(page, "Test Lab")
            expect(page.locator(".spv-recipe-buttons:visible")).to_have_count(0)
            _go(page, "Home")
            expect(page.locator(OPEN_LEFT)).to_be_visible(timeout=60_000)
            page.locator(OPEN_LEFT).click()      # the button of a redrawn left panel still works
            expect(card.locator(".spv-recipe-text")).to_be_visible(timeout=60_000)
            assert not g.server_errors(log)
        finally:
            page.close()


def test_a_setup_with_no_right_panel_opens_the_recipe_in_a_window_over_the_page(browser: Browser, tmp_path):
    with g.running_app(tmp_path, features="pipeline-static") as (url, log):
        page = _open(browser, url)
        try:
            page.locator(OPEN_LEFT).click()
            modal = page.locator(".modal-dialog")
            expect(modal.locator(".spv-recipe-text")).to_contain_text(f"id: {g.STAGE}", timeout=60_000)
            expect(modal.locator(".modal-title")).to_have_text("Recipe")
            assert page.locator(CARD).count() == 0 and not g.server_errors(log)
        finally:
            page.close()


def test_no_button_while_no_recipe_is_chosen(browser: Browser, tmp_path):
    with g.running_app(tmp_path, deployment_extra={"default_data_analysis_recipe": None},
                       command=lambda port: ["env", "-u", "SPARMVET_DATA_ANALYSIS_RECIPE", *app_command(port)]) as (url, log):
        page = _open(browser, url, ready="#data_analysis_recipe_id")
        try:
            assert page.locator("#data_analysis_recipe_id").input_value() == ""
            expect(page.locator(".spv-recipe-buttons")).to_have_count(0)
            _fold_left(page, True)
            expect(page.locator(".spv-recipe-buttons")).to_have_count(0)
            _fold_left(page, False)
            page.select_option("#data_analysis_recipe_id", g.STAGE)
            expect(page.locator(OPEN_LEFT)).to_be_visible(timeout=240_000)
            assert not g.server_errors(log)
        finally:
            page.close()


def test_the_recipe_page_shows_comments_apart_and_folds_a_long_one(browser: Browser, tmp_path, monkeypatch):
    """Item 667: a `#` line of the recipe is read in "?Recipe", marked as a comment; a long block is one closed line until it is opened."""
    real = g.stage

    def stage(*args, **kwargs):
        deployment = real(*args, **kwargs)
        file = g.WORK / "recipes" / f"{g.STAGE}.yaml"
        file.write_text("# a short comment stays open\n\n# short note of the author\n" + "".join(f"# long line {n}\n" for n in range(12)) + file.read_text(encoding="utf-8"), encoding="utf-8")
        return deployment
    monkeypatch.setattr(g, "stage", stage)
    with g.running_app(tmp_path) as (url, log):
        page = _open(browser, url)
        try:
            page.locator("#btn_recipe_text").click()
            box = page.locator(".spv-guide-card .spv-recipe-text")
            fold = box.locator(".spv-recipe-fold", has_text="short note of the author")     # the recipe's own long comments have folds too
            expect(fold.locator("summary")).to_be_visible(timeout=60_000)
            expect(box.get_by_text("# a short comment stays open")).to_be_visible()
            expect(fold.get_by_text("# long line 7")).not_to_be_visible()
            fold.locator("summary").click()
            expect(fold.get_by_text("# long line 7")).to_be_visible()
        finally:
            page.close()
