"""A choice clicked while HOME draws its controls again is not lost (STRIP-CLICK-1).

"Table to view", the list of source tables and "All rows" are drawn by the server, with the choice the server knew when it drew. A click made while such a draw is on its way was
overwritten by the new control, which sent the older choice back. The first test holds the server's messages so that the click always falls in that window; the second clicks at fixed
delays after a plot is opened, as a user does.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_strip_click_browser.py -q

# @deps
# consumes: app/src/www/keep_click.js, app/handlers/home_theater.py (data_strip_ui, source_table_ui, dynamic_tabs), app/tests/browser_view.py, app/tests/server_messages.py
# @end_deps
"""
import os

import pytest
from playwright.sync_api import expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_plot, set_view, wait_shiny
from app.tests.conftest import browser, shiny_app  # noqa: F401
from app.tests.example_data_page import auto_continue
from app.tests.server_messages import drawn
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe

pytestmark = pytest.mark.skipif(os.environ.get("SPARMVET_APP_FEATURES", "developer") not in _INTERACTIVE_APP_FEATURES, reason="needs the data choice")

RECIPE, OTHER_RECIPE = "1_test_data_ST22_dummy", "3_test_no_joins"
PLOT, NEXT_PLOT = "amr_heatmap", "virulence_bar"                                   # one group; their places differ, so the strip is drawn again
BY_COUNTRY, BY_SOURCE = "predicted_mdr_by_country", "predicted_mdr_by_source"   # one group; both read the same several source tables
NOT_OFFERED_NEXT = "AMR_phenotype_reference"                                        # a source table of BY_COUNTRY that the plasmid figure does not read


class Held:
    """The page's connection to the app, with the app's messages held back on demand (in their order)."""

    def __init__(self, page):
        self.holding, self.kept = False, []

        def route(ws):
            server = ws.connect_to_server()

            def from_app(message):
                if self.holding:
                    self.kept.append((ws, message))
                else:
                    ws.send(message)
            server.on_message(from_app)
        page.route_web_socket("**/websocket/**", route)

    def release(self) -> list:
        self.holding = False
        kept, self.kept = self.kept, []
        for ws, message in kept:
            ws.send(message)
        return [m for _, m in kept]


@pytest.fixture()
def home(browser, shiny_app: ShinyAppProc):
    page = browser.new_page()
    auto_continue(page)
    held = Held(page)
    try:
        _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
        yield page, held
    finally:
        page.close()


def _settle(page) -> None:
    page.wait_for_timeout(2500)
    wait_shiny(page, 60_000)
    page.wait_for_timeout(1500)
    wait_shiny(page, 60_000)


def _click_during_a_redraw(page, held, redraw, click, output_id: str) -> None:
    """`redraw` makes the app draw again; its answer is held; `click` is made on the control still on the page; then the answer arrives."""
    held.holding = True
    redraw()
    for _ in range(120):
        if drawn([message for _, message in held.kept], output_id):
            break
        page.wait_for_timeout(500)
    else:
        pytest.fail(f"the app did not draw {output_id!r} again, so the test cannot test the click")
    click()
    page.wait_for_timeout(3000)
    held.release()
    _settle(page)


def _tab(page, plot):
    return lambda: page.locator(f"a.nav-link[data-value='subtab_{plot}']").click()


def test_the_table_to_view_clicked_during_a_redraw_stays(home):
    page, held = home
    open_plot(page, PLOT)
    _settle(page)
    _click_during_a_redraw(page, held, _tab(page, NEXT_PLOT), lambda: page.locator("#data_view input[value='SRC']").check(), "data_strip_ui")
    expect(page.locator("#data_view input:checked")).to_have_value("SRC")
    expect(page.locator("#source_table")).to_be_visible()


def test_the_source_table_picked_during_a_redraw_stays(home):
    page, held = home
    open_plot(page, BY_COUNTRY)
    set_view(page, "SRC")
    expect(page.locator("#source_table option").nth(1)).to_be_attached(timeout=30_000)
    _settle(page)
    second = page.locator("#source_table option").nth(1).get_attribute("value")
    _click_during_a_redraw(page, held, _tab(page, BY_SOURCE), lambda: page.locator("#source_table").select_option(second), "source_table_ui")
    expect(page.locator("#source_table")).to_have_value(second)


# "All rows" is drawn again only with the whole tab set (another recipe, a change of the sidebar), and the app removes the old switch before it sends the new one, so that race
# cannot be staged by holding messages. What is checked: the switch the app draws says how many clicks it has seen, and the page keeps a click that a draw has not seen.
_STALE_SWITCH = '''seen => {
    const e = jQuery.Event("shiny:value");
    e.value = {html: '<div data-click-of="preview_all_rows" data-seen-click="' + seen + '"><input type="checkbox" id="preview_all_rows"></div>'};
    jQuery(document).trigger(e);
    const t = document.createElement("template");
    t.innerHTML = e.value.html;
    return t.content.querySelector("input").hasAttribute("checked");
}'''


def test_all_rows_a_draw_that_has_not_seen_the_click_keeps_it(home):
    page, _ = home
    open_plot(page, PLOT)
    _settle(page)
    wrapper = page.locator("[data-click-of='preview_all_rows']")
    expect(wrapper).to_have_attribute("data-seen-click", "0")
    page.locator("#preview_all_rows").evaluate("e => e.click()")
    wait_shiny(page)
    assert page.evaluate(_STALE_SWITCH, 0) is True, "a draw made before the click shows the click"
    assert page.evaluate(_STALE_SWITCH, 1) is False, "a draw that has seen the click shows what the app chose"
    page.locator("#data_analysis_recipe_id").select_option(OTHER_RECIPE)
    expect(wrapper).to_have_attribute("data-seen-click", "1", timeout=60_000)      # the app counts the clicks it has seen
    expect(page.locator("#preview_all_rows")).to_be_checked()


def test_a_choice_the_app_changes_still_shows(home):
    """The click that is kept is only one the app had not seen: a table that the next plot does not offer is replaced by the app's choice."""
    page, _ = home
    open_plot(page, PLOT)
    set_view(page, "T1")
    set_view(page, "SRC")
    expect(page.locator("#source_table option").first).to_be_attached(timeout=30_000)
    open_plot(page, BY_COUNTRY)
    _settle(page)
    page.locator("#source_table").select_option(NOT_OFFERED_NEXT)
    wait_shiny(page)
    open_plot(page, "plasmid_by_country")           # its source tables do not include the one picked
    _settle(page)
    offered = page.locator("#source_table option").evaluate_all("els => els.map(e => e.value)")
    assert NOT_OFFERED_NEXT not in offered, "the plot opened offers the picked table: this test needs one it does not offer"
    expect(page.locator("#source_table")).to_have_value(offered[0])
    expect(page.locator("#data_view input:checked")).to_have_value("SRC")


@pytest.mark.parametrize("delay", [0, 50, 100, 150, 200, 400])
def test_source_clicked_just_after_a_plot_is_opened(home, delay):
    page, _ = home
    open_plot(page, PLOT)
    for plot in (NEXT_PLOT, PLOT, NEXT_PLOT):
        set_view(page, "T1")
        _settle(page)
        _tab(page, plot)()
        page.wait_for_timeout(delay)
        page.locator("#data_view input[value='SRC']").check()
        _settle(page)
        expect(page.locator("#data_view input:checked")).to_have_value("SRC")
        expect(page.locator("#source_table")).to_be_visible()
