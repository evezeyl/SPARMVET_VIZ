"""BLUEPRINT and TEST_LAB show their frame while a recipe opens, and never HOME's left panel.

A user who goes to another user space during an opening must see where she is: title, menu, controls. The server is busy for the whole opening, so whatever the
server has to draw then arrives only when the opening ends; the frame must therefore be in the page before (`@output(suspend_when_hidden=False)`). The opening
is HELD by `held_opening_app.py` for as long as the test looks, so a frame that is not there cannot arrive by luck.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_frames_during_opening_browser.py -q
"""
import sys

from playwright.sync_api import Page, expect

from app.modules.panel_of_space import COMING_LINE
from app.tests import gate_stage as g
from app.tests.held_opening_app import GATE_ENV, HELD_LINE

FRAME_WAIT_MS = 8_000


def held_command(port: int) -> list:
    return [sys.executable, "-m", "app.tests.held_opening_app", "--port", str(port)]


def test_blueprint_and_test_lab_show_their_frame_while_the_recipe_opens(page: Page, tmp_path):
    gate = tmp_path / "release"
    with g.running_app(tmp_path, blueprint=True, command=held_command, env_extra={GATE_ENV: str(gate)}) as (url, log):
        try:
            page.goto(url)
            page.wait_for_selector("#sidebar_nav", timeout=60_000)
            for _ in range(600):                              # the server is now inside the opening, and stays there until the gate file exists
                if HELD_LINE in log.read_text():
                    break
                page.wait_for_timeout(100)
            assert HELD_LINE in log.read_text(), "the opening never started"

            home_panels = page.locator("#sidebar_tools_ui #nav_accordion")
            coming = page.locator("#sidebar_tools_ui").get_by_text(COMING_LINE)
            expect(home_panels).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(coming).to_be_hidden()

            page.locator("#sidebar_nav").get_by_text("Blueprint Architect").first.click()
            expect(page.locator("#bp-top_bar .spv-bp-title")).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(page.locator("#bp-sessions_list")).to_contain_text("No session yet", timeout=FRAME_WAIT_MS)
            # HOME's panels and Alerts are not BLUEPRINT's: the server cannot draw BLUEPRINT's yet, so one line says they come
            expect(coming).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(home_panels).to_be_hidden(timeout=FRAME_WAIT_MS)
            expect(page.locator("#sidebar_tools_ui #notification_log_panel_ui")).to_be_hidden()

            page.locator("#sidebar_nav").get_by_text("Home").first.click()        # back during the opening: HOME's own again
            expect(home_panels).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(coming).to_be_hidden()

            page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
            expect(page.locator("#tl-menu button").first).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(coming).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(home_panels).to_be_hidden()
            expect(page.locator("#tl-top_bar div").first).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(page.locator("#tl-similar_box input[type=range]")).to_be_visible(timeout=FRAME_WAIT_MS)
            expect(page.locator("#tl-files_view .spv-tl-note").first).to_be_visible(timeout=FRAME_WAIT_MS)

            # the other tools are one click in the menu (kept by the page), so their forms must be there too
            page.locator("#tl-menu button", has_text="Dummy data").first.click()
            expect(page.locator("#tl_dummy_generate")).to_be_visible(timeout=FRAME_WAIT_MS)
            page.locator("#tl-menu button", has_text="Anonymi").first.click()
            expect(page.locator("#tl_anon_pattern")).to_be_attached(timeout=FRAME_WAIT_MS)
        finally:
            gate.write_text("go")
        page.locator("#sidebar_nav").get_by_text("Home").first.click()
        page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)      # released: the opening ends
        assert g.server_errors(log) == []
