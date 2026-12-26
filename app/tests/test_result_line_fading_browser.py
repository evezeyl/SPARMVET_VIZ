"""A result line that arrives while the line before it is fading out stays on the page (real browser; the clock of the page is held, so the order is forced and does not depend on the speed of the
machine). Without `app/src/www/result_lines.js` Shiny writes the new text into the fading element and removes both.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_result_line_fading_browser.py -q

# @deps
# provides: test:result_line_fading_browser
# consumes: app/src/www/result_lines.js, app/shared/notices.py (make_notifier: the fixed id of a panel), app/src/ui.py (mounts the script)
# consumed_by: CI
# doc: .claude/rules/ui_implementation_contract.md (result lines of the panels)
# @end_deps
"""
from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Browser, expect
from shiny import App, reactive, ui

from app.shared.notices import make_notifier

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "app" / "src" / "www" / "result_lines.js"
LINE = "#shiny-notification-panel"


def _app() -> App:
    page = ui.page_fluid(ui.head_content(ui.tags.script(ui.HTML(SCRIPT.read_text(encoding="utf-8")))), ui.input_action_button("first", "first"), ui.input_action_button("second", "second"))

    def server(input, output, session):
        notify = make_notifier(None, "audit")

        @reactive.Effect
        @reactive.event(input.first)
        def _first():
            notify("the line of the first action", duration=8)

        @reactive.Effect
        @reactive.event(input.second)
        def _second():
            notify("the line of the second action", duration=8)

    return App(page, server)


@pytest.fixture
def url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(_app(), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}/"
    server.should_exit = True
    thread.join(timeout=10)


@pytest.mark.parametrize("cause", ["closed by the user", "its time ran out"])
def test_the_new_line_stays_when_the_old_one_is_fading(browser: Browser, url, cause):
    page = browser.new_page()
    try:
        page.clock.install()
        page.goto(url)
        page.wait_for_function("() => window.Shiny && window.Shiny.shinyapp && window.Shiny.shinyapp.isConnected()", polling=100)
        page.locator("#first").click()
        expect(page.locator(LINE)).to_contain_text("first action")
        page.clock.pause_at(page.evaluate("() => Date.now()") / 1000 + 1)      # from here the page's time moves only when the test says so
        fading = "() => window.jQuery('#shiny-notification-spv-result-audit').is(':animated')"
        if cause == "closed by the user":
            page.locator(".shiny-notification-close").click()      # the fade starts and stands still
        else:
            for _ in range(200):      # to the start of the fade at the end of the 8 s, and not past it
                if page.evaluate(fading):
                    break
                page.clock.run_for(50)
        assert page.evaluate(fading), "the old line is fading"
        page.locator("#second").click()
        expect(page.locator(LINE)).to_contain_text("second action")
        page.clock.run_for(2000)      # the fade of the old line would end here
        expect(page.locator(LINE)).to_contain_text("second action")
    finally:
        page.close()


def test_the_page_of_the_app_has_the_script():
    assert '_versioned("/result_lines.js")' in (ROOT / "app" / "src" / "ui.py").read_text(encoding="utf-8")
