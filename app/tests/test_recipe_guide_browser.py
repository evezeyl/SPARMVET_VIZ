"""The guide of the recipe in a real browser (D-1655, D-1656, D-1658, D-1662): the button above the folded Info panel in both modes, the guide in the right panel, the pop-up, a guide that tries to run
something, a recipe with no guide, and a setup that has no right panel.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_recipe_guide_browser.py -q

# @deps
# provides: test:recipe_guide_browser
# consumes: app/handlers/recipe_guide_handlers.py, app/handlers/home_theater.py (the right panel follows the guide), app/src/ui.py (the slot), app/tests/gate_stage.py
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md
# @end_deps
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Browser, Page, expect

from app.tests import gate_stage as g
from app.tests.browser_view import set_mode
from app.tests.example_data_page import auto_continue
from app.tests.test_recipe_guide_view import HOSTILE

GUIDE = HOSTILE + "\n## The question this recipe answers\n\nWhich samples carry the gene?\n\n| You want to | Put the filter at |\n|---|---|\n| keep one country | the joined table |\n"
CARD = ".spv-guide-card"


@pytest.fixture
def with_guide(monkeypatch):
    """The staged recipe gets the hostile guide beside it before the app starts; the second staged recipe has none."""
    real = g.stage

    def stage(*args, **kwargs):
        deployment = real(*args, **kwargs)
        (g.WORK / "recipes" / f"{g.STAGE}_readme.md").write_text(GUIDE, encoding="utf-8")
        return deployment
    monkeypatch.setattr(g, "stage", stage)


def _open(browser: Browser, url: str) -> tuple[Page, list]:
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    asked: list = []
    page.on("request", lambda request: asked.append(request.url))
    auto_continue(page)
    page.goto(url)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)
    g.wait_shiny(page, 120_000)
    return page, asked


def _panel_is_open(page: Page) -> bool:
    return page.locator("#audit_sidebar").evaluate("e => e.getBoundingClientRect().width > 50 && getComputedStyle(e).visibility !== 'hidden' && !e.closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed')")


def test_the_guide_in_both_modes_the_pop_up_and_nothing_of_it_runs(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, asked = _open(browser, url)
        try:
            button = page.locator("#btn_recipe_guide")
            info = page.locator("#nav_accordion .accordion-item[data-value='Info'] .accordion-button")
            assert "collapsed" in (info.get_attribute("class") or ""), "Info is folded"
            expect(button).to_be_visible()
            assert button.bounding_box()["y"] < info.bounding_box()["y"]
            expect(page.locator("#recipe_guide_status_ui")).to_contain_text("about this guide", timeout=30_000)
            assert not _panel_is_open(page), "Exploration: the right panel is closed until the guide is asked for"

            button.click()
            card = page.locator(CARD)
            expect(card).to_contain_text("Which samples carry the gene?", timeout=30_000)
            expect(card.locator(".spv-guide-text td").first).to_have_text("keep one country")
            page.wait_for_function("() => !document.querySelector('#audit_sidebar').closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed')")
            card.locator("summary").click()
            expect(card.locator(".spv-guide-place", has_text="ResFinder (T1)").first).to_be_visible()

            page.locator("#recipe_guide_larger").click()
            window = page.locator("#recipe_guide_window")
            expect(window).to_contain_text("Which samples carry the gene?")
            expect(window).to_be_visible()
            assert window.bounding_box()["width"] > 2 * card.bounding_box()["width"]
            window.get_by_role("button", name="Close").click()      # the movable window: app/tests/test_recipe_guide_window_browser.py
            expect(window).not_to_be_visible()

            set_mode(page, "audit")
            expect(page.locator("#audit_nodes_header_ui")).to_be_visible(timeout=60_000)
            g.wait_shiny(page, 60_000)      # both stand in outputs the change of mode draws again
            expect(card).to_be_visible()
            assert card.bounding_box()["y"] < page.locator(".spv-audit-card").bounding_box()["y"], "the guide stands above the audit panel, and both are there"
            link = page.locator("#btn_recipe_guide_panel")      # "Read the recipe guide" of the panel, from the keyboard
            link.focus()
            link.evaluate("e => { window.linkBefore = e; }")
            page.keyboard.press("Enter")
            expect(card).to_contain_text("Which samples carry the gene?")
            g.wait_shiny(page, 60_000)
            assert page.evaluate("() => window.linkBefore.isConnected && document.activeElement === window.linkBefore"), "the link is not drawn again when it is pressed: the focus stays on it"
            set_mode(page, "exploration")
            g.wait_shiny(page, 60_000)
            assert _panel_is_open(page), "the guide keeps the panel open when Audit mode is left"
            page.locator("#recipe_guide_close").click()
            expect(card).to_have_count(0)
            page.wait_for_function("() => document.querySelector('#audit_sidebar').closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed')")

            assert page.evaluate("() => window.ran") is None, "nothing of the guide ran"
            assert not [a for a in asked if "example.org" in a or "secret" in a or a.endswith("/x")], "nothing of the guide was loaded"

            page.select_option("#data_analysis_recipe_id", g.OTHER)
            expect(page.locator("#recipe_guide_status_ui")).to_have_text("This recipe has no guide: its author wrote no overall explanation of it.", timeout=120_000)
            button.click()
            expect(card).to_contain_text("wrote no guide", timeout=240_000)      # the second recipe is being opened: the app answers when it is done
            expect(card.locator(".spv-guide-place", has_text="ResFinder (T1)").first).to_be_visible()      # the steps are open when nobody wrote a text
            assert not g.server_errors(log)
        finally:
            page.close()


def test_a_setup_with_no_right_panel_opens_the_pop_up(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path, features="pipeline-static") as (url, log):
        page, _ = _open(browser, url)
        try:
            assert page.locator("#audit_sidebar").count() == 0
            page.locator("#btn_recipe_guide").click()
            expect(page.locator(".modal-dialog")).to_contain_text("Which samples carry the gene?", timeout=30_000)
            assert page.locator(CARD).count() == 0 and not g.server_errors(log)
        finally:
            page.close()


# -- the guide while the user moves about (RECIPE-GUIDE-FIXES S5) ------------------------------------------------------------------------------------------------------------------------------------
def _go(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    g.wait_shiny(page, 120_000)


def _guide_stays_open(page: Page) -> None:
    expect(page.locator(CARD)).to_contain_text("Which samples carry the gene?", timeout=60_000)


def test_the_guide_is_still_open_when_the_user_comes_back_from_another_user_space(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            page.locator("#btn_recipe_guide").click()
            _guide_stays_open(page)
            _go(page, "Gallery")
            expect(page.locator(CARD)).to_have_count(0)      # the guide belongs to HOME
            _go(page, "Home")
            _guide_stays_open(page)
            assert _panel_is_open(page), "the panel the guide stands in is open again"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_a_change_of_recipe_while_the_guide_is_open_never_leaves_the_guide_of_the_recipe_before(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            page.locator("#btn_recipe_guide").click()
            _guide_stays_open(page)
            page.select_option("#data_analysis_recipe_id", g.OTHER)
            expect(page.locator("#recipe_guide_status_ui")).to_have_text("This recipe has no guide: its author wrote no overall explanation of it.", timeout=120_000)
            g.wait_shiny(page, 240_000)
            card = page.locator(CARD)
            expect(card).to_contain_text("wrote no guide", timeout=240_000)
            assert "Which samples carry the gene?" not in card.inner_text(), "the guide of the first recipe is gone with it"
            page.select_option("#data_analysis_recipe_id", g.STAGE)
            g.wait_shiny(page, 240_000)
            _guide_stays_open(page)
            assert "wrote no guide" not in page.locator(CARD).inner_text()
            assert not g.server_errors(log)
        finally:
            page.close()


def test_the_panel_folded_by_hand_while_the_guide_is_open_opens_again_at_the_next_press_of_the_button(browser: Browser, tmp_path, with_guide):
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            page.locator("#btn_recipe_guide").click()
            _guide_stays_open(page)
            page.locator(".bslib-sidebar-layout:has(> #audit_sidebar) > .collapse-toggle").click()
            page.wait_for_function("() => document.querySelector('#audit_sidebar').closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed')")
            assert not _panel_is_open(page)
            page.locator("#btn_recipe_guide").click()
            page.wait_for_function("() => !document.querySelector('#audit_sidebar').closest('.bslib-sidebar-layout').classList.contains('sidebar-collapsed')", timeout=30_000)
            _guide_stays_open(page)
            page.wait_for_function("() => { const e = document.querySelector('#audit_sidebar'); return e.getBoundingClientRect().width > 50 && getComputedStyle(e).visibility !== 'hidden'; }", timeout=30_000)      # the panel slides open
            assert _panel_is_open(page) and not g.server_errors(log)
        finally:
            page.close()


def test_the_guide_accordion_folds_and_keeps_its_state_over_the_mode_and_another_user_space(browser: Browser, tmp_path, with_guide):
    """Item 302: the guide is an accordion panel; folded, it stays folded when the mode changes and when the user comes back from GALLERY; unfolded again, the text is back."""
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            header = page.locator(f"{CARD} .accordion-button")
            text = page.locator(f"{CARD} .spv-guide-text")
            page.locator("#btn_recipe_guide").click()
            _guide_stays_open(page)
            assert "collapsed" not in (header.get_attribute("class") or ""), "the guide is shown unfolded when it is asked for"
            header.click()
            expect(text).to_be_hidden(timeout=10_000)
            assert "collapsed" in (header.get_attribute("class") or "")

            set_mode(page, "audit")
            expect(page.locator("#audit_nodes_header_ui")).to_be_visible(timeout=60_000)
            g.wait_shiny(page, 60_000)
            assert "collapsed" in (header.get_attribute("class") or ""), "a change of mode keeps the guide folded"
            expect(page.locator("#audit_nodes_header_ui")).to_be_visible()      # the audit panel is there beside it

            _go(page, "Gallery")
            expect(page.locator(CARD)).to_have_count(0)
            _go(page, "Home")
            expect(page.locator(CARD)).to_have_count(1, timeout=60_000)
            assert "collapsed" in (header.get_attribute("class") or ""), "the guide comes back folded"

            header.click()
            expect(text).to_be_visible(timeout=10_000)
            _go(page, "Gallery")
            expect(page.locator(CARD)).to_have_count(0)      # without this the card of before the visit can be read
            _go(page, "Home")
            expect(page.locator(CARD)).to_have_count(1, timeout=60_000)
            assert "collapsed" not in (header.get_attribute("class") or ""), "the guide comes back unfolded"
            expect(text).to_contain_text("Which samples carry the gene?")
            assert not g.server_errors(log)
        finally:
            page.close()


def _count_the_draws(page: Page) -> None:
    """From here on, count each time a card of the guide or the recipe is put into the page."""
    page.evaluate("""() => { window.__draws = 0; window.__moved = Date.now();
        new MutationObserver(changes => { window.__moved = Date.now(); changes.forEach(c => c.addedNodes.forEach(n => {
            if (n.nodeType === 1 && (n.matches('.spv-guide-card') || n.querySelector('.spv-guide-card'))) window.__draws += 1; })); })
        .observe(document.body, {childList: true, subtree: true}); }""")


def _page_has_settled(page: Page) -> None:
    """Nothing was put into or taken out of the page for 5 s and the app is not busy: every draw that follows from the return has happened."""
    page.wait_for_function("() => Date.now() - window.__moved > 5000 && !document.documentElement.classList.contains('shiny-busy')", timeout=120_000)


@pytest.mark.parametrize("button", ["#btn_recipe_guide", "#btn_recipe_text"])
def test_the_card_is_drawn_once_when_home_comes_back(browser: Browser, tmp_path, with_guide, button):
    """A second draw, made before the user's click and arriving after it, put the card back as it was before the click: the guide and the recipe page are drawn once."""
    with g.running_app(tmp_path) as (url, log):
        page, _ = _open(browser, url)
        try:
            header = page.locator(f"{CARD} .accordion-button")
            page.locator(button).click()
            expect(page.locator(CARD)).to_have_count(1, timeout=60_000)
            _go(page, "Gallery")
            expect(page.locator(CARD)).to_have_count(0)
            _count_the_draws(page)
            _go(page, "Home")
            expect(page.locator(CARD)).to_have_count(1, timeout=60_000)
            header.click()      # at once, as a fast user does
            _page_has_settled(page)
            assert page.evaluate("() => window.__draws") == 1
            assert "collapsed" in (header.get_attribute("class") or ""), "the fold made right after the return is kept"
            assert not g.server_errors(log)
        finally:
            page.close()


def test_the_details_of_a_guide_are_folded_and_open_on_a_click(browser: Browser, tmp_path, monkeypatch):
    """Items 692, 693: the quick guide is read without a click, the details after one."""
    real = g.stage

    def stage(*args, **kwargs):
        deployment = real(*args, **kwargs)
        (g.WORK / "recipes" / f"{g.STAGE}_readme.md").write_text(
            "## The question this recipe answers\n\nQuick words.\n\n## Do not do\n\nThat.\n\n## Details\n\nLong words.\n", encoding="utf-8")
        return deployment
    monkeypatch.setattr(g, "stage", stage)
    with g.running_app(tmp_path) as (url, log):
        page, _asked = _open(browser, url)
        try:
            page.locator("#btn_recipe_guide").click()
            card = page.locator(CARD)
            expect(card.get_by_text("Quick words.")).to_be_visible(timeout=30_000)
            expect(card.get_by_text("Long words.")).not_to_be_visible()
            card.locator(".spv-guide-details > summary").click()
            expect(card.get_by_text("Long words.")).to_be_visible()
        finally:
            page.close()
