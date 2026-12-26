"""The movable "Open larger" window of the recipe guide in a real browser (item 321, Eve 2026-12-23): it opens without blocking the page, is dragged by its title bar and kept inside the
window, closes on Escape, takes the focus in and gives it back, is reachable with Tab, and is not offered on a narrow screen (the folding panel is the way there).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_recipe_guide_window_browser.py -q

# @deps
# provides: test:recipe_guide_window_browser
# consumes: app/src/www/guide_window.js, app/handlers/recipe_guide_handlers.py (guide_window_ui), app/src/ui.py, config/ui/theme.css (section 47), app/tests/gate_stage.py
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/current_limits.md
# @end_deps
"""
from __future__ import annotations

from playwright.sync_api import Browser, Page, expect

from app.tests import gate_stage as g
from app.tests.browser_view import set_mode
from app.tests.test_recipe_guide_browser import _go, _open, with_guide  # noqa: F401  (the fixture is used by name)

WINDOW = "#recipe_guide_window"
TITLE = "#recipe_guide_window .spv-guide-win-title"
LARGER = "#recipe_guide_larger"


def _ready(page: Page) -> None:
    """The guide stands in the right panel and the window is open."""
    page.locator("#btn_recipe_guide").click()
    expect(page.locator(LARGER)).to_be_visible(timeout=30_000)
    page.locator(LARGER).click()
    expect(page.locator(WINDOW)).to_contain_text("Which samples carry the gene?", timeout=30_000)
    expect(page.locator(WINDOW)).to_be_visible()


def _box(page: Page) -> dict:
    return page.locator(WINDOW).bounding_box()


def test_it_opens_without_blocking_the_page(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            assert page.locator(WINDOW).evaluate("e => e.open && !e.matches(':modal')"), "shown without blocking (show(), not showModal())"
            assert page.locator(".modal-dialog").count() == 0
            set_mode(page, "audit")      # the page behind still takes clicks while the window stays
            expect(page.locator("#audit_nodes_header_ui")).to_be_visible(timeout=60_000)
            expect(page.locator(WINDOW)).to_be_visible()
            assert not g.server_errors(log)
        finally:
            page.close()


def test_the_title_bar_drags_it_and_it_stays_inside_the_window(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            before = _box(page)
            bar = page.locator(TITLE).bounding_box()
            x, y = bar["x"] + 40, bar["y"] + bar["height"] / 2
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x - 300, y + 120, steps=6)
            page.mouse.up()
            after = _box(page)
            assert abs((after["x"] - before["x"]) - (-300)) <= 2 and abs((after["y"] - before["y"]) - 120) <= 2, (before, after)
            page.mouse.move(after["x"] + 40, after["y"] + 10)      # far out of the page: the window is held at the edge, a part stays to grab it again
            page.mouse.down()
            page.mouse.move(5000, 5000, steps=4)
            page.mouse.up()
            far = _box(page)
            viewport = page.viewport_size
            assert far["x"] < viewport["width"] and far["y"] < viewport["height"] and far["x"] + far["width"] > 0, far
            assert viewport["width"] - far["x"] >= 30 and viewport["height"] - far["y"] >= 30, ("a part of the title bar stays in view", far)
            assert not g.server_errors(log)
        finally:
            page.close()


def test_escape_closes_it_and_the_focus_goes_in_and_comes_back(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            assert page.evaluate("() => document.activeElement.classList.contains('spv-guide-win-title')"), "the focus went into the window"
            page.keyboard.press("Escape")
            expect(page.locator(WINDOW)).not_to_be_visible()
            assert page.evaluate("() => document.activeElement.id") == "recipe_guide_larger", "the focus is back on the button that opened it"
            page.locator(LARGER).press("Enter")      # opened by the keyboard too
            expect(page.locator(WINDOW)).to_be_visible()
            page.locator(WINDOW).get_by_role("button", name="Close").click()
            expect(page.locator(WINDOW)).not_to_be_visible()
            assert page.evaluate("() => document.activeElement.id") == "recipe_guide_larger"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_every_control_is_reachable_with_tab_and_the_arrow_keys_move_it(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            before = _box(page)
            page.keyboard.press("ArrowLeft")
            page.keyboard.press("Shift+ArrowDown")
            after = _box(page)
            assert round(before["x"] - after["x"]) == 20 and round(after["y"] - before["y"]) == 100, (before, after)
            seen = []
            for _i in range(3):
                page.keyboard.press("Tab")
                seen.append(page.evaluate("() => { const e = document.activeElement; return (e.closest('#recipe_guide_window') ? (e.className + ' ' + e.tagName) : 'outside'); }"))
            assert "spv-guide-win-close" in seen[0], seen
            assert any("SUMMARY" in s or "A" == s.split()[-1] for s in seen[1:]), seen      # the guide's own controls come next
            assert not g.server_errors(log)
        finally:
            page.close()


def test_a_narrow_window_has_the_folding_panel_and_no_floating_window(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page = browser.new_page(viewport={"width": 800, "height": 900})
        try:
            from app.tests.example_data_page import auto_continue
            auto_continue(page)
            page.goto(url)
            page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)
            g.wait_shiny(page, 120_000)
            page.locator("#btn_recipe_guide").click()
            expect(page.locator(".spv-guide-card")).to_contain_text("Which samples carry the gene?", timeout=30_000)      # the folding panel
            expect(page.locator(LARGER)).not_to_be_visible()
            page.evaluate("() => document.getElementById('recipe_guide_larger').click()")      # even a forced click opens nothing
            assert page.locator(WINDOW).evaluate("e => e.open") is False
            assert not g.server_errors(log)
        finally:
            page.close()


def test_the_window_goes_when_the_user_leaves_home(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            _go(page, "Gallery")
            assert page.locator(WINDOW).evaluate("e => e.open") is False
            _go(page, "Home")
            assert page.locator(WINDOW).evaluate("e => e.open") is False, "the app does not open it again by itself"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_escape_in_another_modal_leaves_the_window_alone(browser: Browser, tmp_path, with_guide):
    """The Escape handler acts only while the focus is inside the window: a Bootstrap modal (like the ones Shiny shows) closes by its own rule and the window stays."""
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            page.evaluate("""() => {
                const m = document.createElement('div');
                m.className = 'modal'; m.id = 'scratch_modal'; m.tabIndex = -1;
                m.innerHTML = '<div class="modal-dialog"><div class="modal-content"><div class="modal-body"><button id="scratch_ok" class="btn">ok</button></div></div></div>';
                document.body.appendChild(m);
                bootstrap.Modal.getOrCreateInstance(m).show();
            }""")
            expect(page.locator("#scratch_modal")).to_be_visible()
            page.locator("#scratch_ok").focus()
            page.keyboard.press("Escape")
            expect(page.locator("#scratch_modal")).not_to_be_visible(timeout=10_000)      # the modal closed by its own rule
            assert page.locator(WINDOW).evaluate("e => e.open"), "Escape in the modal did not close the window"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_focus_returns_to_the_recipe_button_when_the_opener_was_drawn_again(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            page.evaluate("() => { window.__old = document.getElementById('recipe_guide_larger'); }")
            set_mode(page, "audit")      # the panel is drawn again: the button that opened the window is a new element
            expect(page.locator("#audit_nodes_header_ui")).to_be_visible(timeout=60_000)
            g.wait_shiny(page, 60_000)
            assert page.evaluate("() => !document.body.contains(window.__old)"), "the opener really was replaced"
            page.locator(TITLE).focus()
            page.keyboard.press("Escape")
            expect(page.locator(WINDOW)).not_to_be_visible()
            assert page.evaluate("() => document.activeElement.id") == "btn_recipe_guide"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_focus_returns_to_the_button_of_the_recipe_after_the_recipe_was_read(browser: Browser, tmp_path, with_guide):
    """The window shows the recipe, its opener was drawn again: the focus goes to "?Recipe", and to its copy on the centre while the left panel is folded."""
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            for button, mode, fold in (("btn_recipe_text", "audit", False), ("btn_recipe_text_folded", "exploration", True)):
                if fold:
                    page.locator(".bslib-sidebar-layout:has(> #nav_sidebar) > .collapse-toggle").click()
                page.locator(f"#{button}").click()
                expect(page.locator(".spv-guide-card .spv-recipe-text")).to_be_visible(timeout=60_000)
                page.locator(LARGER).click()
                expect(page.locator(WINDOW).locator(".spv-recipe-text")).to_be_visible(timeout=30_000)
                page.evaluate("() => { window.__old = document.getElementById('recipe_guide_larger'); }")
                set_mode(page, mode)
                page.wait_for_function("() => !document.body.contains(window.__old)", timeout=60_000)
                g.wait_shiny(page, 60_000)
                page.locator(TITLE).focus()
                page.keyboard.press("Escape")
                expect(page.locator(WINDOW)).not_to_be_visible()
                assert page.evaluate("() => document.activeElement.id") == button
            assert not g.server_errors(log)
        finally:
            page.close()


def test_a_change_of_recipe_changes_the_text_and_the_window_stays_open(browser: Browser, tmp_path, with_guide):
    """Chosen behaviour: the window shows the guide of the recipe now open (the app never closes it for the user); the second staged recipe has no guide."""
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            _ready(page)
            before = _box(page)
            page.select_option("#data_analysis_recipe_id", g.OTHER)
            expect(page.locator(WINDOW)).to_contain_text("wrote no guide", timeout=240_000)
            expect(page.locator(WINDOW)).not_to_contain_text("Which samples carry the gene?")
            assert page.locator(WINDOW).evaluate("e => e.open")
            after = _box(page)
            assert abs(after["x"] - before["x"]) <= 1 and abs(after["y"] - before["y"]) <= 1, "the place is kept"
            g.wait_shiny(page, 240_000)      # the app is still opening the second recipe: let it finish before it is stopped
            assert not g.server_errors(log)
        finally:
            page.close()
