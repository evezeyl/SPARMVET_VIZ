"""A click on Audit is not undone by a redraw of the theater that was computed before the server took the click (MODE-ROW-REDRAW-1).

Run (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_mode_row_redraw_browser.py -q

# @deps
# consumes: app/handlers/home_theater.py (the output home_mode_row_ui holds the mode control; dynamic_tabs does not; `_track_mode_input`), app/tests/server_messages.py, app/tests/test_shiny_data_import.py
# doc: .claude/rules/ui_implementation_contract.md#14
# @end_deps

What a person sees on a slow machine: they click Audit, the page shows Audit for a moment, then jumps back to Exploration. The cause (ui_implementation_contract.md
section 14, R4): the control was mounted by `dynamic_tabs`, which reads the mode isolated. When that output is drawn from the server's old mode and the page applies it
after the click, the new radio reports "exploration" and `_track_mode_input` writes it back. The control is now mounted by `home_mode_row_ui`, which is drawn only when
the row appears or goes, not when the theater is drawn again.

The test makes the order deterministic: the server messages that follow an import of the recipe's own data file (a redraw of the theater computed with the mode still
Exploration) are held back, the click on Audit is made on the page that still shows the old theater, and then the held messages are let through in their order.
"""
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.browser_view import set_mode, wait_shiny
from app.tests.server_messages import drawn
from app.tests.test_shiny_data_import import OWN_FILE, _open_data_import
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _wait_shiny


def test_a_click_on_audit_survives_a_redraw_of_the_theater_computed_before_the_click(page: Page, shiny_app: ShinyAppProc, tmp_path):
    original = OWN_FILE.read_bytes()
    # an upload identical to the metadata the session reads is refused and draws nothing (D-1020): the data refresh needs a file whose content differs
    lines = original.decode().split("\n")
    first = lines[1].split("\t")
    first[3] = "Sweden" if first[3] != "Sweden" else "Norway"
    lines[1] = "\t".join(first)
    changed = tmp_path / "metadata_one_country_changed.tsv"
    changed.write_text("\n".join(lines))
    assert changed.read_bytes() != original
    state = {"hold": False, "ws": None}
    held: list = []

    def handler(ws):
        server = ws.connect_to_server()
        ws.on_message(lambda message: server.send(message))

        def from_server(message):
            if state["hold"] and isinstance(message, str):
                held.append(message)
            else:
                ws.send(message)

        server.on_message(from_server)
        state["ws"] = ws

    try:
        page.route_web_socket("**/websocket/", handler)
        _open_data_import(page, shiny_app.url)
        page.wait_for_selector("#data_view", timeout=60_000)
        _wait_shiny(page, 120_000)
        page.wait_for_timeout(2_500)

        page.set_input_files("#data_import_multi_upload", str(changed))        # a changed metadata file (the recipe's own file is not written, S5): the data refresh draws the theater again
        page.wait_for_selector("#data_import_assign_0", timeout=15_000)
        page.select_option("#data_import_assign_0", "metadata_schema")
        _wait_shiny(page)
        state["hold"] = True
        page.locator("#data_import_apply").click()
        for _ in range(240):                    # the redraw has been computed when the server has sent the value of dynamic_tabs
            if drawn(held, "dynamic_tabs"):
                break
            page.wait_for_timeout(500)
        else:
            raise AssertionError("the redraw of the theater never came: the test cannot say anything")
        page.locator("#home_mode label:has(input[value=audit])").first.click()       # the page still shows the old theater; the server takes this click next
        page.wait_for_timeout(4_000)

        state["hold"] = False
        for message in held:                    # the server's messages, in the order the server sent them: the redraw first, then what the click caused
            state["ws"].send(message)
        page.wait_for_timeout(10_000)
        _wait_shiny(page, 60_000)
        expect(page.locator("#home_mode input[value=audit]")).to_be_checked()
    finally:
        OWN_FILE.write_bytes(original)


def test_a_click_on_exploration_right_after_a_visit_to_the_gallery_is_not_undone(page: Page, shiny_app: ShinyAppProc):
    """In Audit mode the user opens the Gallery and comes straight back while the app still works on the visit, and clicks "Exploration" on the control that is on the page.
    Seen before: the app emptied the mode row when HOME was left and drew it again at the return with the mode it knew then (Audit); the new control replaced the clicked one
    and reported "audit". The row is now left as it is over a visit, so there is no draw that can be older than the click. The server's messages are held over the three
    clicks, as on a slow machine, and then let through in their order."""
    state = {"hold": False, "ws": None}
    held: list = []

    def handler(ws):
        server = ws.connect_to_server()
        ws.on_message(lambda message: server.send(message))

        def from_server(message):
            if state["hold"] and isinstance(message, str):
                held.append(message)
            else:
                ws.send(message)

        server.on_message(from_server)
        state["ws"] = ws

    page.route_web_socket("**/websocket/", handler)
    _load_data_analysis_recipe(page, shiny_app.url)
    set_mode(page, "audit")
    wait_shiny(page, 60_000)
    page.wait_for_timeout(2_500)
    wait_shiny(page, 60_000)
    page.evaluate("() => { document.querySelector('#home_mode').dataset.sameControl = 'yes'; }")

    state["hold"] = True
    nav = page.locator("#sidebar_nav")
    nav.get_by_text("Gallery", exact=True).first.click()
    page.wait_for_timeout(4_000)
    nav.get_by_text("Home", exact=True).first.click()
    page.wait_for_timeout(4_000)
    page.locator("#home_mode label:has(input[value=exploration])").first.click()
    page.wait_for_timeout(4_000)
    assert held, "no message of the server was held: the test cannot say anything"
    state["hold"] = False
    for message in held:
        state["ws"].send(message)
    page.wait_for_timeout(8_000)
    wait_shiny(page, 60_000)

    expect(page.locator("#home_mode input[value=exploration]")).to_be_checked()
    expect(page.locator("#mode_caption_ui")).to_contain_text("Exploration:")
    expect(page.locator("#home_mode[data-same-control=yes]")).to_have_count(1)
