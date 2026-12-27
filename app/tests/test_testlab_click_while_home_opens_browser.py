"""A click on Test Lab while HOME still opens its recipe (task TEST-CLICK-TESTLAB-WHILE-HOME-OPENS).

Proved here: the click is made while the progress line of the first opening is on the page; the Test Lab then shows (its menu in the left panel and its own centre); the
end of the opening does not take the user back to HOME; back in HOME the groups and a plot of the recipe are there; no progress line and no cover is left on the page; the
server has no error. The staged recipe starts with an EMPTY store of tables, so the first opening really builds and lasts long enough to click into it
(`app/tests/gate_stage.py`).

Flags: SPARMVET_APP_FEATURES=qa (`gate_stage.running_app`). NOT covered: a click on another user space, a click during a change of recipe, the words of the progress line.

# @deps
# consumes: app/handlers/opening_handlers.py, app/src/ui.py, app/tests/gate_stage.py
# @end_deps
"""
from playwright.sync_api import Page, expect

from app.handlers.opening_handlers import COVER_ID
from app.tests import gate_stage as g
from app.tests.gate_stage import wait_shiny

OPENING_WAIT_MS = 240_000
PROGRESS_LINES = ".shiny-progress-notification .progress-message"
PROGRESS = ".shiny-progress-notification"
TL_CENTRE = '.theater-container-main[data-display-if*="Test Lab"]'


def test_a_click_on_test_lab_while_home_opens_shows_test_lab_and_home_ends_its_opening(page: Page, tmp_path):
    with g.running_app(tmp_path) as (url, log):
        page.goto(url)
        opening = page.locator(PROGRESS_LINES).filter(has_text=f"Opening '{g.STAGE}'")
        opening.first.wait_for(timeout=90_000)
        page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
        assert opening.count() == 1, "the click was made while HOME was still opening"

        expect(page.locator("#nav_sidebar #tl-menu .accordion-button").first).to_be_visible(timeout=OPENING_WAIT_MS)
        expect(page.locator(TL_CENTRE)).to_be_visible()
        expect(page.locator(PROGRESS)).to_have_count(0, timeout=OPENING_WAIT_MS)      # no line is left hanging
        wait_shiny(page, OPENING_WAIT_MS)
        expect(page.locator(TL_CENTRE)).to_be_visible()                               # the end of the opening did not take the user back to HOME

        page.locator("#sidebar_nav").get_by_text("Home").first.click()
        expect(page.locator(".nav-link:has-text('Quality Control')")).to_be_visible(timeout=60_000)
        expect(page.locator("#dynamic_tabs img").first).to_be_visible(timeout=60_000)
        expect(page.locator(TL_CENTRE)).to_be_hidden()
        expect(page.locator(PROGRESS)).to_have_count(0)
        expect(page.locator(f"#{COVER_ID}")).to_have_count(0)
        assert g.server_errors(log) == []
