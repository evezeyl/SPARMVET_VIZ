"""HOME keeps what the user looks at when she switches between Exploration and Audit (HOME-AUDIT-ENTRY-MOVE part 1, D-1488, D-1584; PROVISIONAL).

Run (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_scroll_keep_browser.py -q

# @deps
# consumes: app/src/www/scroll_keep.js (the restore of the scroll position), app/handlers/home_theater.py (the mode row, the theater), app/tests/browser_view.py, app/tests/test_home_mode_row_browser.py
# doc: .claude/design/spaces/HOME.md#4
# @end_deps

What a person saw before the fix: she scrolls down to a plot or to the data table in Exploration, clicks Audit, and the page is at the top again (the switch draws the theater
again, opens the right panel and mounts the lineage panel and the step bar: the old pixel offset is gone). Measured on the unfixed page: the centre column
(`#main_layout_inner`) went from scrollTop 500 to 0.

What the tests hold: the block at the top of the view (the plot area, the data preview) is at the same distance from the top of the centre column after the switch, in both
directions; at the end of the page the page stays at its end; a wheel, a key or a click of the user during the redraw wins; a change of recipe or user space ends the restore and
nothing of it is kept; the focus stays on the mode control for a keyboard user.
"""
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_mode
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_home_mode_row_browser import _ready
from app.tests.test_shiny_smoke import _choose_recipe, _wait_shiny

TOLERANCE_PX = 6                 # "the same place on the screen within a small tolerance"
VIEWPORT = {"width": 1400, "height": 700}
SHORT_VIEWPORT = {"width": 1400, "height": 500}
PLOTS = "[id^='plot_acc_']"
DATA = "#acc_home_data"
CENTRE = "#main_layout_inner"
OTHER_RECIPE = "stress_test_master"


def _distance(page: Page, selector: str) -> float:
    """Distance of the top of the block from the top of the centre column (negative: scrolled past its top)."""
    return page.evaluate(
        "([s, c]) => document.querySelector(s).getBoundingClientRect().top - document.querySelector(c).getBoundingClientRect().top", [selector, CENTRE])


def _scroll_block_to(page: Page, selector: str, distance: float) -> None:
    """Scroll the centre column so that the block is `distance` below the top of the column."""
    page.evaluate(
        """([s, c, d]) => { const col = document.querySelector(c); const el = document.querySelector(s);
             col.scrollTop += el.getBoundingClientRect().top - col.getBoundingClientRect().top - d; }""", [selector, CENTRE, distance])
    page.wait_for_timeout(200)
    assert abs(_distance(page, selector) - distance) <= 2, "the test could not put the block where it wanted it"


def _settled(page: Page) -> None:
    """The server is idle and the restore has ended (no sleep: the page says when it is done)."""
    _wait_shiny(page)
    page.wait_for_function("() => !window.__spvScrollKeep.active()", timeout=30_000)


def _press_space_on(page: Page, mode: str) -> None:
    """A trusted change of the control with no scroll of the page: focus the radio without scrolling to it, press Space. (An arrow key moves the focus and the browser scrolls the new
    radio into view; a click by Playwright scrolls too. A person with a tall window, or one who reaches the control in another way, has the page where it was.)"""
    page.evaluate("(m) => document.querySelector(`#home_mode input[value=${m}]`).focus({ preventScroll: true })", mode)
    page.keyboard.press("Space")


def _switch(page: Page, mode: str) -> None:
    """Switch the mode the way a person at a scrolled page does it: by the keyboard on the control. Playwright's own click scrolls the control into view first, which is a scroll
    the person did not make (the mode row is the first block of the page, not a fixed one)."""
    _press_space_on(page, mode)
    expect(page.locator(f"#home_mode input[value={mode}]")).to_be_checked(timeout=10_000)


def _setup(page: Page, url: str, viewport: dict = VIEWPORT) -> None:
    page.set_viewport_size(viewport)
    _ready(page, url)
    set_mode(page, "exploration")
    _settled(page)


def _switch_keeps(page: Page, selector: str, distance: float) -> None:
    set_mode(page, "exploration")
    _settled(page)
    _scroll_block_to(page, selector, distance)
    _switch(page, "audit")
    _settled(page)
    assert abs(_distance(page, selector) - distance) <= TOLERANCE_PX, (selector, distance, _distance(page, selector))
    _switch(page, "exploration")
    _settled(page)
    assert abs(_distance(page, selector) - distance) <= TOLERANCE_PX, ("back", selector, distance, _distance(page, selector))


def test_the_plot_area_stays_where_it_was_in_both_directions(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    _switch_keeps(page, PLOTS, -30)


def test_the_data_preview_stays_where_it_was_in_both_directions(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url, SHORT_VIEWPORT)          # a low window: the data preview can be scrolled past its top, so that it is the block at the top
    _switch_keeps(page, DATA, -10)


def test_at_the_end_of_the_page_the_page_stays_at_its_end(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url, SHORT_VIEWPORT)
    page.evaluate("(c) => { const col = document.querySelector(c); col.scrollTop = col.scrollHeight; }", CENTRE)
    page.wait_for_timeout(200)
    before = _distance(page, DATA)
    _switch(page, "audit")
    _settled(page)
    # the data preview is the last block in both modes: it is at the same distance, and the page does not end before its end
    assert abs(_distance(page, DATA) - before) <= TOLERANCE_PX, (before, _distance(page, DATA))
    assert page.evaluate(
        "(c) => { const col = document.querySelector(c); return col.scrollTop > 0 && col.scrollTop + col.clientHeight <= col.scrollHeight + 1; }", CENTRE)


def test_nothing_scrolled_nothing_restored(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    page.evaluate("(c) => { document.querySelector(c).scrollTop = 0; }", CENTRE)
    _switch(page, "audit")
    _settled(page)
    assert page.evaluate("(c) => document.querySelector(c).scrollTop", CENTRE) == 0


def test_a_scroll_of_the_user_during_the_redraw_wins(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    _scroll_block_to(page, PLOTS, -30)
    # the click starts the switch; her wheel comes in the same moment, before the server has answered
    _press_space_on(page, "audit")
    page.evaluate("() => document.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, bubbles: true }))")
    assert not page.evaluate("() => window.__spvScrollKeep.active()"), "a wheel ends the restore at once"
    # The restore never runs again after her wheel: it is not active at any moment until the server is idle and the page has settled. (What the PAGE does with her place when the audit
    # layout is drawn, about 780 px more content, is the browser's scroll anchoring, not the restore: measured 2026-12-20, the scroll offset jumps with the restore inactive; reported, see
    # the report of this task.)
    seen_active = page.evaluate(
        """() => new Promise(resolve => { let on = false; const t0 = performance.now();
             const id = setInterval(() => { if (window.__spvScrollKeep.active()) on = true; if (performance.now() - t0 > 4000) { clearInterval(id); resolve(on); } }, 40); })""")
    assert not seen_active, "the restore started again after her wheel"
    _wait_shiny(page)
    expect(page.locator("#home_mode input[value=audit]")).to_be_checked()


def test_a_key_of_the_user_ends_the_restore(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    _scroll_block_to(page, PLOTS, -30)
    _press_space_on(page, "audit")
    page.keyboard.press("PageDown")
    assert not page.evaluate("() => window.__spvScrollKeep.active()")
    _wait_shiny(page)


def test_a_change_of_recipe_or_user_space_ends_the_restore(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    for name in ("data_analysis_recipe_id", "sidebar_nav"):
        set_mode(page, "exploration")
        _settled(page)
        _scroll_block_to(page, PLOTS, -30)
        _press_space_on(page, "audit")
        assert page.evaluate("() => window.__spvScrollKeep.active()"), "the restore runs after a change of the user"
        # the page's own event for a changed input of that name (the real input is not touched)
        page.evaluate("(n) => window.jQuery(document).trigger(window.jQuery.Event('shiny:inputchanged', { name: n, value: 'x' }))", name)
        assert not page.evaluate("() => window.__spvScrollKeep.active()"), name
        _wait_shiny(page)
        page.wait_for_timeout(1_500)


def test_a_change_of_recipe_keeps_no_old_position(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    _scroll_block_to(page, PLOTS, -30)
    _switch(page, "audit")
    _settled(page)
    page.evaluate("(c) => { document.querySelector(c).scrollTop = 0; }", CENTRE)
    set_mode(page, "exploration")
    _settled(page)
    _choose_recipe(page, OTHER_RECIPE)
    _settled(page)
    assert not page.evaluate("() => window.__spvScrollKeep.active()")
    assert page.evaluate("(c) => document.querySelector(c).scrollTop", CENTRE) <= TOLERANCE_PX, "nothing of the switch is restored on a new recipe"


def test_the_focus_stays_on_the_mode_control_for_the_keyboard(page: Page, shiny_app: ShinyAppProc):
    _setup(page, shiny_app.url)
    _scroll_block_to(page, PLOTS, -30)
    _switch(page, "audit")                       # the radio group moves to Audit
    _settled(page)
    assert page.evaluate("() => !!document.activeElement.closest('#home_mode')"), "the focus is still on the mode control"
    assert abs(_distance(page, PLOTS) - (-30)) <= TOLERANCE_PX
