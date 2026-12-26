"""D-0270 in the browser: the Export button is shown ready only when a press gives the export.

Two faults of the page (found 2026-12-25): (a) the button looked ready while its link had no address, so a press downloaded
`download.html` and not the bundle; (b) Shiny sets the address and removes `aria-disabled` itself, also on a button the page holds grey,
so a press that started at "ready" landed on grey and was swallowed without a word.

The server's messages are held by the test where the order matters (`Gate`), so no test depends on a moment of a few milliseconds.

# @deps
# consumes: app/src/www/export_ready.js, app/handlers/export_handlers.py (EXPORT_READY_TEXTS), app/tests/test_export_ready_button.py (open_export_panel)
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_ready_address.py -v
"""
import io
import json
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from shiny.run import ShinyAppProc

from app.handlers.export_handlers import EXPORT_READY_TEXTS
from app.tests.browser_view import open_export_panel
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.example_data_page import auto_continue
from app.tests.test_export_ready_button import BTN
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _wait_shiny

WAITING = EXPORT_READY_TEXTS["waiting"]

# Every state of the button, read in a task after the change (so after the page's own observers have run: a user can only press between tasks).
_RECORD = """() => {
    window.__states = [];
    const read = () => { const b = document.getElementById('export_bundle_download'); if (!b) return;
        window.__states.push({ disabled: b.getAttribute('aria-disabled') === 'true', grey: b.classList.contains('export-not-ready'),
                               href: b.getAttribute('href') || '', off: b.classList.contains('disabled') }); };
    new MutationObserver(() => setTimeout(read, 0)).observe(document, { subtree: true, childList: true, attributes: true,
                                                                        attributeFilter: ['href', 'aria-disabled', 'class'] });
}"""


class Gate:
    """Holds the address of the Export link and the echo of the server back on the way to the page, and gives them out later."""

    def __init__(self):
        self.hold_address = False
        self.hold_echo = False
        self.address = None
        self._page_side = None

    def route(self, ws):
        self._page_side = ws
        server = ws.connect_to_server()

        def _from_server(message):
            if isinstance(message, str):
                if self.hold_echo and "export_ready_echo" in message:
                    return
                if "export_bundle_download" in message:
                    data = json.loads(message)
                    values = data.get("values") if isinstance(data, dict) else None
                    if values and "export_bundle_download" in values:
                        self.address = values["export_bundle_download"]
                        if self.hold_address:
                            del values["export_bundle_download"]
                            message = json.dumps(data)
            ws.send(message)

        ws.on_message(lambda m: server.send(m))
        server.on_message(_from_server)

def _give_address(page: Page, url: str) -> dict:
    """Shiny's own code for a download output whose value arrives: the link gets the address and `aria-disabled` is removed. Returns the button as a user could first press it after that: read in the
    next task, after the page's own observers. (Read later, a change anywhere else on the page would have greyed it again, and a button enabled for a moment would not be seen.)"""
    return page.evaluate("""async (url) => {
        await window.jQuery('#export_bundle_download').data('shiny-output-binding').onValueChange(url);
        await new Promise(r => setTimeout(r, 0));
        const b = document.getElementById('export_bundle_download');
        return { disabled: b.getAttribute('aria-disabled') === 'true', href: b.getAttribute('href') };
    }""", url)


def _page(browser, url: str, gate: Gate) -> Page:
    page = browser.new_page()
    auto_continue(page)
    page.add_init_script(f"({_RECORD})()")
    page.route_web_socket("**/websocket/", gate.route)
    _load_data_analysis_recipe(page, url)
    open_export_panel(page)
    return page


@pytest.fixture()
def gated(browser, shiny_app: ShinyAppProc):
    pages = []
    gate = Gate()

    def _make(**held):
        for name, value in held.items():
            setattr(gate, name, value)
        pages.append(_page(browser, shiny_app.url, gate))
        return pages[-1], gate

    yield _make
    for page in pages:
        page.close()


def _expect_ready(page: Page) -> None:
    expect(page.locator(BTN)).not_to_have_attribute("aria-disabled", "true", timeout=30_000)
    expect(page.locator(BTN)).not_to_have_class("export-not-ready", timeout=30_000)
    assert page.locator(BTN).get_attribute("href")


def _expect_grey(page: Page) -> None:
    expect(page.locator(BTN)).to_have_attribute("aria-disabled", "true", timeout=2_000)
    assert page.locator(BTN).inner_text().strip() == WAITING


def test_from_the_page_load_the_button_is_never_enabled_without_an_address_or_while_grey(gated):
    page, _ = gated()
    page.wait_for_function("() => { const b = document.getElementById('export_bundle_download');"
                           " return !!b && !!b.getAttribute('href') && !b.classList.contains('export-not-ready'); }", timeout=30_000)
    _wait_shiny(page)
    page.wait_for_timeout(1000)
    states = page.evaluate("() => window.__states")
    assert states, "the recorder saw no button"
    # `off` is Shiny's own disabled class (no pointer events) before the first address
    enabled = [s for s in states if not s["disabled"] and not s["off"]]
    bad = [s for s in enabled if not s["href"] or s["grey"]]
    assert not bad, f"{len(bad)} of {len(states)} states are enabled without an address or while grey: {bad[:3]}"


def test_without_its_address_the_button_stays_grey_and_a_press_says_so(gated):
    page, gate = gated(hold_address=True)
    _wait_shiny(page)
    page.wait_for_timeout(1500)          # the server's echo has long arrived: only the address is missing
    assert gate.address, "the server sent no address for the button"
    _expect_grey(page)
    # before its first address Shiny's own class lets no mouse press through, and the button says why on its face; an event sent to the button itself is still answered
    with pytest.raises(PlaywrightTimeout):
        with page.expect_download(timeout=1500):
            page.locator(BTN).dispatch_event("click")
    expect(page.locator("#shiny-notification-panel")).to_contain_text(WAITING)
    _give_address(page, gate.address)
    _expect_ready(page)
    with page.expect_download(timeout=120_000) as info:
        page.locator(BTN).click()
    assert info.value.suggested_filename.endswith(".zip")
    assert zipfile.ZipFile(io.BytesIO(Path(info.value.path()).read_bytes())).namelist()


def test_an_address_that_arrives_during_the_wait_does_not_enable_the_grey_button(gated):
    """The press that starts at "ready" and lands on grey: the address comes (Shiny removes `aria-disabled`) while the page waits."""
    page, gate = gated()
    _expect_ready(page)
    _wait_shiny(page)
    gate.hold_echo = True
    page.locator("#export_ready_panel").evaluate("e => e.setAttribute('data-timeout-ms', '60000')")
    page.locator("#export_user_name").fill("late")
    _expect_grey(page)
    later = gate.address + "&again=1"
    assert _give_address(page, later) == {"disabled": True, "href": later}, "the address opened the grey button"
    _expect_grey(page)
    with pytest.raises(PlaywrightTimeout):
        with page.expect_download(timeout=1500):
            page.locator(BTN).click(force=True, no_wait_after=True)
    expect(page.locator("#shiny-notification-panel")).to_contain_text(WAITING)


def test_a_button_drawn_again_after_a_user_space_switch_is_grey_before_it_is_ready(gated):
    page, _ = gated()
    _expect_ready(page)
    page.locator("#sidebar_nav").get_by_text("Blueprint Architect").first.click()
    _wait_shiny(page)
    # "Not busy" can be true before the server has begun: the button of HOME stays on the page for a moment, ready. What follows is recorded only once it is gone.
    expect(page.locator(BTN)).to_have_count(0, timeout=60_000)
    page.evaluate("() => { window.__states = []; }")
    page.get_by_text("Home", exact=True).first.click()
    _wait_shiny(page)
    open_export_panel(page)
    _expect_ready(page)
    page.wait_for_timeout(500)
    states = page.evaluate("() => window.__states")
    enabled = [i for i, s in enumerate(states) if not s["disabled"] and not s["off"]]
    assert enabled, states
    assert all(states[i]["href"] and not states[i]["grey"] for i in enabled), states
    assert any(s["grey"] for s in states[:enabled[0]]), f"ready before any wait for the server: {states}"
