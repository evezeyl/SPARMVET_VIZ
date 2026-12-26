"""BLUEPRINT and TEST_LAB show their frame while a recipe opens, and never HOME's left panel.

A user who goes to another user space during an opening must see where she is: title, menu, controls. The server is busy for the whole opening, so whatever the
server has to draw then arrives only when the opening ends; the frame must therefore be in the page before (`@output(suspend_when_hidden=False)`). The opening
is HELD by `held_opening_app.py` for as long as the test looks, so a frame that is not there cannot arrive by luck.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_frames_during_opening_browser.py -q
"""
import sys

from playwright.sync_api import Page, expect

from app.modules.panel_of_space import COMING_LINE, HOME_CENTRE
from app.tests import gate_stage as g
from app.tests.browser_view import open_left_panel
from app.tests.example_data_page import auto_continue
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


def test_an_open_guide_card_and_its_larger_window_are_not_shown_while_another_recipe_opens(page: Page, tmp_path):
    """The card of the right panel holds the guide or the text of ONE recipe: beside "opening ..." it would be that of the recipe before."""
    gate = tmp_path / "release"
    gate.write_text("go")                                      # the first opening runs; the next one is held
    auto_continue(page)
    other = "1_test_data_ST22_dummy"
    with g.running_app(tmp_path, blueprint=True, command=held_command, env_extra={GATE_ENV: str(gate)}) as (url, log):      # blueprint: the stage then lists more recipes than one
        try:
            page.goto(url)
            page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)
            g.wait_shiny(page, 150_000)
            page.locator("#btn_recipe_text").first.click(timeout=60_000)
            card = page.locator("#recipe_guide_panel_ui .accordion")
            expect(card).to_be_visible(timeout=60_000)
            g.wait_shiny(page, 150_000)
            page.locator("#recipe_guide_larger").click()
            window = page.locator("#recipe_guide_window")      # "Open larger": it does not block the page, so the recipe can be changed beside it
            expect(window).to_be_visible(timeout=60_000)
            expect(window.locator(".spv-guide-win-body")).to_contain_text("id: ", timeout=60_000)

            status = page.locator("#recipe_guide_status_ui .spv-guide-status")      # the line under "?Recipe": it speaks of THIS recipe's guide
            expect(status).to_be_visible(timeout=60_000)

            gate.unlink()
            held = log.read_text().count(HELD_LINE)
            open_left_panel(page, "Data analysis templates", "#data_analysis_recipe_id")
            page.select_option("#data_analysis_recipe_id", other)
            for _ in range(600):
                if log.read_text().count(HELD_LINE) > held:
                    break
                page.wait_for_timeout(100)
            assert log.read_text().count(HELD_LINE) > held, "the second opening never started"
            expect(page.locator("#home_opening_cover")).to_be_attached(timeout=FRAME_WAIT_MS)
            expect(card).to_be_hidden(timeout=FRAME_WAIT_MS)
            expect(window).to_be_hidden(timeout=FRAME_WAIT_MS)
            for name in ("recipe_guide_status_ui", "recipe_guide_status_folded_ui"):      # hidden whatever the server has put in them
                expect(page.locator(f"#{name}")).to_have_css("visibility", "hidden", timeout=FRAME_WAIT_MS)

            gate.write_text("go")
            expect(page.locator("#home_opening_cover")).to_have_count(0, timeout=240_000)
            g.wait_shiny(page, 150_000)
            # both stay open over a change of recipe, and come back with the new recipe's text
            expect(card).to_be_visible(timeout=60_000)
            expect(card).to_contain_text(f"id: {other}", timeout=60_000)
            expect(window).to_be_visible(timeout=60_000)
            expect(window).to_contain_text(f"id: {other}", timeout=60_000)
        finally:
            gate.write_text("go")
        assert g.server_errors(log) == []


def test_homes_centre_is_not_shown_in_another_user_space_while_a_recipe_opens(page: Page, tmp_path):
    """A notice or a control of HOME above its theater stayed in the other user spaces until the opening ended: the server cannot take it away."""
    gate = tmp_path / "release"
    gate.write_text("go")
    auto_continue(page)
    with g.running_app(tmp_path, blueprint=True, command=held_command, env_extra={GATE_ENV: str(gate)}) as (url, log):
        try:
            page.goto(url)
            page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)
            g.wait_shiny(page, 150_000)
            gate.unlink()
            held = log.read_text().count(HELD_LINE)
            open_left_panel(page, "Data analysis templates", "#data_analysis_recipe_id")
            page.select_option("#data_analysis_recipe_id", "1_test_data_ST22_dummy")
            for _ in range(600):
                if log.read_text().count(HELD_LINE) > held:
                    break
                page.wait_for_timeout(100)
            assert log.read_text().count(HELD_LINE) > held, "the second opening never started"
            page.locator("#sidebar_nav").get_by_text("Blueprint Architect").first.click()
            for name in HOME_CENTRE:
                expect(page.locator(f"#{name}")).to_be_hidden(timeout=FRAME_WAIT_MS)
            gate.write_text("go")      # the opening ends before the app is stopped: a stop waits for it
            expect(page.locator("#home_opening_cover")).to_have_count(0, timeout=240_000)
            g.wait_shiny(page, 150_000)
        finally:
            gate.write_text("go")
        assert g.server_errors(log) == []
