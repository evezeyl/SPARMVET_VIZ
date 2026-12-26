"""The sign of a figure that takes long (item 657), in a browser: a real app whose drawing is held by a file (`slow_figure_app`).

One app, one walk: the opening's bar gets the time passed; a mode change draws a figure, held: the sign names it, its rows and the time; a second page whose
click waits is told so; releasing takes both away; a click no part of the app reads leaves no waiting line; the export's bar gets the time passed.

MUTATIONS it is made to see: no note from the server (no sign), no `shiny:idle` handling (the sign stays), waiting started by any input without a click or
never cleared by the server's messages, no clock beside the bar, no bar in the export, a sign wide enough to reach a notification.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_drawing_sign_browser.py -q
"""
import os
import re
import sys
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_left_panel
from app.tests.example_data_page import auto_continue
from app.tests.gate_stage import running_app, wait_shiny
from app.tests.slow_figure_app import HOLD_ENV

SIGN = "#spv-drawing-sign"
DRAWING = re.compile(r"Drawing the figure '.+' \(from [\d,]+ rows\)\. A large figure can take minutes and others wait\. Time passed: \d+ s")
BAR = ".shiny-progress-notification .spv-bar-clock"
PICTURES = os.environ.get("SPARMVET_TEST_PICTURES")      # a folder that gets a picture of the two signs; unset: none
MODE_AUDIT = "#home_mode label:has(input[value=audit])"


def _box(page: Page, selector: str) -> dict:
    box = page.locator(selector).first.bounding_box()
    assert box and box["height"] > 0, f"{selector} is not on the screen, so nothing would be checked"
    return box


def assert_sign_covers_nothing(page: Page) -> None:
    """The sign's box does not meet the warning about the ids nor a notification, at a wide and at a narrow window."""
    page.evaluate("() => window.Shiny.notifications.show({html: 'A notification of the app', id: 'spv-test-note', duration: null})")
    for width, height in ((1100, 720), (1280, 720)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(1500)      # the sign's own clock ticks once a second; after a change of size it is read again
        sign = _box(page, SIGN)
        assert sign["x"] >= 0 and sign["x"] + sign["width"] <= width and sign["y"] + sign["height"] <= height, (width, sign)
        for selector in ("#id_warning_ui > *", "#shiny-notification-spv-test-note"):
            other = _box(page, selector)
            apart = (sign["x"] + sign["width"] <= other["x"] or other["x"] + other["width"] <= sign["x"]
                     or sign["y"] + sign["height"] <= other["y"] or other["y"] + other["height"] <= sign["y"])
            assert apart, (width, selector, sign, other)
    page.evaluate("() => window.Shiny.notifications.remove('spv-test-note')")
    expect(page.locator("#shiny-notification-spv-test-note")).to_have_count(0)      # gone before a picture is taken


@pytest.fixture(scope="module")
def held_app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("drawing_sign")
    hold = tmp / "hold"
    hold.touch()      # the opening's proof drawing is held from the start
    command = lambda port: [sys.executable, "-m", "app.tests.slow_figure_app", "--port", str(port)]
    with running_app(tmp, command=command, env_extra={HOLD_ENV: str(hold)}) as (url, _log):
        yield url, hold


def test_the_page_says_what_is_being_drawn_and_that_a_click_waits(page: Page, browser, held_app):
    url, hold = held_app
    other_context = None
    auto_continue(page.context)
    try:
        page.goto(url)
        # the opening: the bar is there, after 3 s the time passed stands beside it
        expect(page.locator(BAR)).to_contain_text(re.compile(r"others wait\. Time passed: \d+ s"), timeout=150_000)
        hold.unlink()
        expect(page.locator(".shiny-plot-output img").first).to_be_visible(timeout=150_000)
        wait_shiny(page, 150_000)
        expect(page.locator(SIGN)).to_be_hidden()

        other_context = browser.new_context()      # another user: its own page and session
        auto_continue(other_context)
        other = other_context.new_page()
        other.goto(url)
        expect(other.locator(".shiny-plot-output img").first).to_be_visible(timeout=150_000)
        wait_shiny(other, 150_000)

        page.evaluate("() => { window.__spvDone = []; window.jQuery(document).on('shiny:recalculated', e => window.__spvDone.push(e.target.id)); window.Shiny.setInputValue('spv_nobody_reads_this', 'same'); }")
        wait_shiny(page, 150_000)
        hold.touch()
        page.locator(MODE_AUDIT).first.click()      # the figure is drawn again, and held
        expect(page.locator(SIGN)).to_contain_text(DRAWING, timeout=150_000)
        assert page.locator(SIGN).get_attribute("role") == "status"
        assert page.locator(f"{SIGN} .spv-draw-time").first.get_attribute("aria-hidden") == "true"
        assert_sign_covers_nothing(page)
        if PICTURES:
            page.screenshot(path=str(Path(PICTURES) / "home_while_a_figure_is_drawn.png"))

        other.locator(MODE_AUDIT).first.click()
        expect(other.locator(SIGN)).to_contain_text(re.compile(r"The app is busy\. Your click is waiting \(\d+ s\)\."), timeout=150_000)
        assert_sign_covers_nothing(other)
        if PICTURES:
            other.screenshot(path=str(Path(PICTURES) / "other_page_click_waits.png"))

        hold.unlink()
        expect(page.locator(SIGN)).to_be_hidden(timeout=150_000)
        assert any("plot_group_" in name for name in page.evaluate("window.__spvDone")), "the page is not told when a figure's output is finished"
        expect(other.locator(SIGN)).to_be_hidden(timeout=150_000)
        wait_shiny(page, 150_000)
        wait_shiny(other, 150_000)

        # a click that sends an input no part of the app reads: the server answers every input, so no waiting line stays
        page.locator("body").click(position={"x": 2, "y": 2})
        page.evaluate("() => window.Shiny.setInputValue('spv_nobody_reads_this', Date.now())")
        page.wait_for_timeout(5_000)
        expect(page.locator(SIGN)).to_be_hidden()

        # a click that changes nothing: Shiny sends nothing for a value it sent before, so nothing waits
        page.locator("body").click(position={"x": 2, "y": 2})
        page.evaluate("() => window.Shiny.setInputValue('spv_nobody_reads_this', 'once')")
        page.wait_for_timeout(2_000)
        page.locator("body").click(position={"x": 2, "y": 2})
        page.evaluate("() => window.Shiny.setInputValue('spv_nobody_reads_this', 'once')")
        page.wait_for_timeout(5_000)
        expect(page.locator(SIGN)).to_be_hidden()

        # the export draws every figure: its own bar with the time passed
        open_left_panel(page, "Reproducibility bundle", "#export_bundle_download")      # opened before the hold: a figure drawn again after the changes of size would block it
        hold.touch()
        with page.expect_download(timeout=150_000) as download:
            page.locator("#export_bundle_download:not(.export-not-ready)").click(timeout=150_000)
            expect(page.locator(BAR)).to_contain_text(re.compile(r"Time passed: \d+ s"), timeout=150_000)
            hold.unlink()
        assert download.value.path()      # waits for the whole zip: the headers come before the figures are drawn, and a fixture that stops a drawing app waits too long
        expect(page.locator(BAR)).to_have_count(0, timeout=150_000)      # the bar of the export goes with it

        # a lost connection: no sign, and a click does not bring one back
        page.evaluate("() => window.Shiny.shinyapp.$socket.close()")
        page.wait_for_timeout(1_000)
        page.locator("body").click(position={"x": 2, "y": 2})
        page.evaluate("() => window.Shiny.setInputValue('spv_nobody_reads_this', 'after')")
        page.wait_for_timeout(5_000)
        expect(page.locator(SIGN)).to_be_hidden()
    finally:
        hold.unlink(missing_ok=True)
        if other_context is not None:
            other_context.close()
