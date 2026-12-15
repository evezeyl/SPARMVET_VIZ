"""A group of the Session panel that the person opens while the panel is being drawn again stays open (task FULL-RUN-FLAKY-FOUR, point 2; D-0502: the redraw keeps what the user has open;
ui_implementation_contract.md section 14, R4).

Run (qa app features): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_panel_open_group_in_flight_browser.py -q

# @deps
# consumes: app/handlers/session_handlers.py (session_management_ui, _groups_open), app/src/www/session_groups.js
# doc: .claude/rules/ui_implementation_contract.md#14
# @end_deps

The server draws the panel from the open groups the page LAST REPORTED. A click that opens a group, made after the server drew but before the new HTML reached the page, is reported
too late: the new HTML replaces the page's accordion and the group is shut (full run 2026-12-15, test 6 of the cgMLST walk, "element is not visible" for 30 s). The test makes that order
happen: the page holds back what the server sends once the delete of one session is confirmed, the person opens the group of the other session, then the held draw arrives.

MUTATION (seen failing, then restored): without app/src/www/session_groups.js the group is shut after the held draw arrives.
"""
import os

import pytest
from playwright.sync_api import Page
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_SESSIONS = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the session panel")
RECIPE = "1_test_data_ST22_dummy"
GONE, KEPT = "inflight_gone", "inflight_kept"
ACC = "#session_groups_accordion"


def _seed(tmp_path, label: str, body: str):
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    manager = SessionManager(bootloader.get_location("user_data"))
    data = tmp_path / f"{label}.tsv"
    data.write_text(f"a\tb\n{body}\t2\n")
    key = manager.ensure_register(label, {"d": {"path": str(data), "sha256": SessionManager.compute_data_batch_hash({"d": data})}})["session_id"]
    return manager, key


def _group_button(page: Page, label: str):
    return page.locator(f"{ACC} .accordion-item").filter(has_text=f"📁 {label}").locator(".accordion-button").first


def _is_open(page: Page, label: str) -> bool:
    return page.locator(f"{ACC} .accordion-item").filter(has_text=f"📁 {label}").locator(".accordion-collapse.show").count() > 0


@NEEDS_SESSIONS
def test_a_group_opened_while_the_panel_is_drawn_again_stays_open(page: Page, shiny_app: ShinyAppProc, tmp_path):
    manager, gone_key = _seed(tmp_path, GONE, "1")
    _m2, kept_key = _seed(tmp_path, KEPT, "7")
    held: list[str] = []
    state = {"hold": False}

    def on_ws(ws):
        server = ws.connect_to_server()
        ws.on_message(lambda msg: server.send(msg))

        def from_server(msg):
            if state["hold"]:
                held.append(msg)
            else:
                ws.send(msg)
        server.on_message(from_server)
        state["ws"] = ws

    page.route_web_socket("**/websocket/**", on_ws)
    try:
        _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
        page.wait_for_selector(ACC, timeout=10_000)
        page.wait_for_selector("#session_export_active", timeout=60_000)
        _wait_shiny(page, 60_000)
        page.wait_for_function("() => !document.querySelector('#session_groups_accordion .accordion-collapse.collapsing')", timeout=10_000)
        safe = gone_key.replace(":", "_")
        # the group of the session to delete is open, the group of the other session is shut
        if not _is_open(page, GONE):
            _group_button(page, GONE).click()
            _wait_shiny(page)
        if _is_open(page, KEPT):
            _group_button(page, KEPT).click()
            _wait_shiny(page)
        page.wait_for_function("() => !document.querySelector('#session_groups_accordion .accordion-collapse.collapsing')", timeout=10_000)
        page.locator(f"#session_delete_{safe}").click()
        page.wait_for_selector("#session_delete_one_confirm", timeout=15_000)
        # from now on the page holds back what the server sends: the redraw of the panel that the delete causes
        state["hold"] = True
        page.locator("#session_delete_one_confirm").click()
        for _ in range(60):
            if any("session_management_ui" in m for m in held):
                break
            page.wait_for_timeout(250)
        assert any("session_management_ui" in m for m in held), "the server did not draw the Session panel again after the delete"
        # the person opens the group of the other session while the new draw is on its way (the click is reported to the server at once)
        page.evaluate("""(label) => { const items = [...document.querySelectorAll('#session_groups_accordion .accordion-item')];
                         items.find(i => i.textContent.includes('📁 ' + label)).querySelector('.accordion-button').click(); }""", KEPT)
        page.wait_for_timeout(1500)
        state["hold"] = False
        for msg in held:
            state["ws"].send(msg)
        held.clear()
        _wait_shiny(page, 30_000)
        page.wait_for_function("() => !document.querySelector('#session_groups_accordion .accordion-collapse.collapsing')", timeout=10_000)
        assert page.locator(f"#session_delete_{safe}").count() == 0, "the delete did not take effect"
        assert _is_open(page, KEPT), "the group the person opened while the panel was drawn again is shut"
    finally:
        for key in (gone_key, kept_key):
            try:
                manager.delete_session(key)
            except Exception:      # noqa: BLE001 - the delete of the test itself already removed one
                pass
