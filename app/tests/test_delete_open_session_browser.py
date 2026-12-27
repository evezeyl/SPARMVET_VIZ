"""Delete the session the view is on, then import its zip and Restore, without a reload (walk 2026-12-05, finding 5), in a real browser.

# @deps
# consumes: app/handlers/session_handlers.py (_handle_delete_one_confirmed, _finish_import, _restore_session), app/handlers/id_warning_handlers.py, app/handlers/audit_stack.py,
#           app/handlers/filter_and_audit_handlers.py (_active_frame), app/handlers/example_data_handlers.py (the question)
# @end_deps

What the design expects (stated before the run, D-0561; .claude/design/session_register.md, ui_implementation_contract.md section 14):
- the view's session is deleted: HOME has no data (the question of the example data is asked again, nothing is built, D-1006); everything that belongs to the data of the view says
  nothing: the red warning of the ids and the one line of the Export panel (their log belongs to the deleted session), the recipe line and the cards of the Pipeline Audit panel (no
  recipe and no collection are open: no "None" and no "Untitled_Collection"); and the app logs no error for it (a table whose data file is not there waits for it, D-0764: it is
  not a fault);
- the zip of that session is imported: it is a session of the open template, so HOME LISTS it and reads nothing by itself (D-1058: it never opens a session by itself; the question of the
  example data waits behind the list); Restore then brings the step back with no reload and no "Data Assembly Failed";
- the same, when the user answered "Replace it" to the question first (the files then change at the Restore itself: the Restore must publish it to the readers of the recipe).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_delete_open_session_browser.py -q
"""
import os
import zipfile

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import RECORD_NOTICES, open_left_panel, set_mode, show_plot
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.example_data_page import QUESTION, SESSION_CONTINUE, answer
from app.tests.test_shiny_session_restore import _free, _notices, _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand
_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
DEMO = "1_test_data_ST22_dummy"
REASON = "kept through the delete of the open session"
GROUP = ".nav-link:has-text('Quality Control')"
OPENING_MS = 90_000

pytestmark = [pytest.mark.usefixtures("no_stored_sessions"),
              pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")]

# What the server logs for a table that has no data file yet (the waiting state of D-0764) and for the counts of a form with no table: these were logged as errors with a traceback
_NOISE = ("filter dialog: the table the filter acts on could not be built", "filter dialog: the counts of column", "TableWithoutFile")


def _server_lines(shiny_app) -> list[str]:
    return [line for name in ("stdout", "stderr") for line in list(getattr(getattr(shiny_app, name, None), "_lines", []))]


def _open_session_panel(page: Page) -> None:
    open_left_panel(page, "Session")
    page.wait_for_selector("#session_groups_accordion", timeout=10_000)


def _open_demo(page: Page, url: str) -> None:
    """Load the page and open the demo template on its session; the question of the example data is answered "Continue" when it is asked."""
    _open_app(page, url)
    _choose_recipe(page, DEMO)
    if page.locator(QUESTION).count() or not page.locator(GROUP).count():
        try:
            answer(page, "continue", timeout=OPENING_MS)
        except AssertionError:
            pass        # the question was not asked: the session of these example files is followed
    page.wait_for_selector(GROUP, timeout=OPENING_MS)
    _wait_shiny(page, OPENING_MS)
    page.evaluate(RECORD_NOTICES)


def _continue_after_reload(page: Page, url: str, by_the_fixture: bool = False) -> None:
    """Load the page again and continue the session from the list (D-1058): it loads the audit steps written behind the page. `by_the_fixture`: the module's page presses
    "Continue this session" itself (`example_data_page.auto_continue`)."""
    _open_app(page, url)
    _choose_recipe(page, DEMO)
    if not by_the_fixture:
        page.locator(SESSION_CONTINUE).first.click(timeout=OPENING_MS)
    expect(page.get_by_text("Restored session: 1 audit step is applied", exact=False)).to_be_visible(timeout=OPENING_MS)
    _wait_shiny(page, OPENING_MS)
    page.evaluate(RECORD_NOTICES)      # after the notices of this restore: the tests count the notices of what follows


def _start_on_a_session_with_a_step(page: Page, url: str, tmp_path):
    """The demo template open on its session (the question answered "Continue"), one audit step saved in it, and its zip downloaded. Returns (session manager, session id, zip path)."""
    from app.modules.session_manager import SessionManager, make_audit_step
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader

    sm = SessionManager(bootloader.get_location("user_data"))
    _open_demo(page, url)
    (register,) = registers_of_recipe(sm.root, DEMO)
    sid = register["session_id"]
    step = make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, REASON, place="T2:samples_with_era")
    sm.write_t3_ghost(sid, [step], {}, recipe_sha256=register["data_analysis_recipe_sha256"])
    # the step was written by another copy of the app (this test): a page that holds the older state exports nothing (item 665), so the page is loaded again and the session is
    # continued from the list (D-1058), which loads the step
    _continue_after_reload(page, url)
    set_mode(page, "audit")      # the Pipeline Audit panel of the right is open in Audit mode: what it shows after the delete is part of the test
    expect(page.locator("#audit_nodes_header_ui")).to_contain_text(f"Data analysis recipe: {DEMO}", timeout=30_000)
    _open_session_panel(page)
    with page.expect_download(timeout=60_000) as info:
        page.locator("#session_export_active").click()
    zip_path = tmp_path / f"{sid}.zip"
    info.value.save_as(str(zip_path))
    with zipfile.ZipFile(zip_path) as archive:      # a real export, not the zip of a refused one, and it holds the step
        names = archive.namelist()
        assert "EXPORT_NOT_CREATED.txt" not in names, archive.read("EXPORT_NOT_CREATED.txt").decode()
        assert any(REASON.encode() in archive.read(name) for name in names), f"the step is not in the zip: {names}"
    return sm, sid, zip_path


def _delete_open_session(page: Page, sid: str) -> None:
    from app.modules.session_manager import session_input_id_part
    safe = session_input_id_part(sid)
    _show_card(page, "demo", f"#session_delete_{safe}")
    page.locator(f"#session_delete_{safe}").click()
    expect(page.locator(".modal-dialog")).to_contain_text("Delete this session?", timeout=15_000)
    page.locator("#session_delete_one_confirm").click()
    expect(page.locator(f"#session_delete_{safe}")).to_have_count(0, timeout=15_000)
    expect(page.locator(QUESTION)).to_be_visible(timeout=30_000)      # the view has no data of the template any more: the question of the example data is asked again
    _free(page, "delete of the open session")


def _restore(page: Page, sid: str, expected_restores: int, card: bool) -> None:
    """Restore the session from its card. A Restore opens Audit mode, which draws one plot and no tabs: the step is told by the band ("Restored session: N audit steps are applied"), and,
    when the plot it is written at is the one open (`card`), by its card in the Pipeline Audit panel."""
    from app.modules.session_manager import session_input_id_part
    safe = session_input_id_part(sid)
    _open_session_panel(page)
    _show_card(page, "demo", f"#session_restore_{safe}")
    page.locator(f"#session_restore_{safe}").click()
    _notices(page, "restore after the import", "Session restored", expected_restores)
    _free(page, "restore after the import")
    expect(page.get_by_text("Restored session: 1 audit step is applied", exact=False)).to_be_visible(timeout=OPENING_MS)
    expect(page.get_by_text("Data Assembly Failed", exact=False)).to_have_count(0)
    expect(page.locator("#audit_nodes_header_ui")).not_to_contain_text("Untitled_Collection")
    expect(page.locator("#audit_nodes_header_ui")).to_contain_text(f"Data analysis recipe: {DEMO}")
    if card:
        show_plot(page, "mlst_bar")      # the plot the step is written at, so that its card is in the Pipeline Audit panel
        expect(page.locator("#audit_nodes_tier3 .spv-audit-reason").filter(has_text=REASON)).to_have_count(1, timeout=30_000)


def _nothing_of_the_deleted_session_is_shown(page: Page, shiny_app: ShinyAppProc, lines_before: int) -> None:
    # the red warning of the ids and the line of the Export panel: their log is the deleted session's, and no data is open
    expect(page.locator("#id_warning_ui .spv-id-warning")).to_have_count(0, timeout=15_000)
    for slot in ("#id_warning_ui", "#export_id_warning_ui"):
        assert "log of the ids" not in "".join(page.locator(slot).all_text_contents()), slot      # the slot of the Export panel is in the page only while that panel is drawn
    # the Pipeline Audit panel: no recipe is open, so no recipe line, no collection and no plot name
    expect(page.locator("#audit_nodes_header_ui")).not_to_contain_text("Data analysis recipe", timeout=15_000)
    text = "".join(page.locator("#audit_sidebar").all_text_contents())
    assert "Untitled_Collection" not in text and "Data analysis recipe: None" not in text and "My Adjustments" not in text, text
    # nothing was logged as an error because of it
    new = [line for line in _server_lines(shiny_app)[lines_before:] if any(n in line for n in _NOISE)]
    assert not new, new[:3]


def test_delete_the_open_session_then_import_its_zip_and_restore_without_a_reload(page: Page, shiny_app: ShinyAppProc, tmp_path):
    sm, sid, zip_path = _start_on_a_session_with_a_step(page, shiny_app.url, tmp_path)
    try:
        before = len(_server_lines(shiny_app))
        _delete_open_session(page, sid)
        page.wait_for_timeout(3_000)      # the readers that still held the deleted session's table have had their turn
        _nothing_of_the_deleted_session_is_shown(page, shiny_app, before)

        page.set_input_files("#session_import_upload", str(zip_path))
        _notices(page, "import", "Imported as a session of", 1)
        _free(page, "import")
        # D-1058: the imported session is listed with the sessions of the open template and the view does not read it by itself: the list waits for "Continue this session" and the question
        # of the example data waits behind it; nothing is built until the user acts
        expect(page.locator("#home_session_list")).to_be_visible(timeout=30_000)
        expect(page.locator(QUESTION)).to_have_count(0)
        expect(page.locator("#lineage_root")).to_have_count(0)
        _restore(page, sid, 1, card=True)
    finally:
        _clean(sm)


def test_delete_the_open_session_answer_replace_it_then_import_and_restore(page: Page, shiny_app: ShinyAppProc, tmp_path):
    sm, sid, zip_path = _start_on_a_session_with_a_step(page, shiny_app.url, tmp_path)
    try:
        _delete_open_session(page, sid)
        answer(page, "replace")                   # no example data: the tables wait for the user's files, and the session of the zip is not followed by itself
        _wait_shiny(page, OPENING_MS)
        page.set_input_files("#session_import_upload", str(zip_path))
        _notices(page, "import", "Imported as a session of", 1)
        _free(page, "import")
        _restore(page, sid, 1, card=False)        # the Restore itself changes the files of the view: its readers must be told
    finally:
        _clean(sm)


def _clean(sm) -> None:
    from app.modules.session_register import registers_of_recipe
    for r in registers_of_recipe(sm.root, DEMO):
        sm.delete_session(r["session_id"])
