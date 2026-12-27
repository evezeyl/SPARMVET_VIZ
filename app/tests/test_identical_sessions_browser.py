"""D-1339: two identical sessions (the same recipe, data and audit steps; a folder copied by hand) as the user meets them. HOME's list of the sessions of the template lists both and each says
it is the same as the other; nothing says to delete one; the Continue of the second one opens THAT one and it stays the open one (the several-sessions notice does not come, the page
runs the second session: its id is in the text of the page). MUTATIONS: the "Same as" line of `session_choice.row_lines` removed -> the first check fails; `find_session` ignoring `prefer`
-> the notice comes back and the open session is not the one chosen.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_identical_sessions_browser.py -q
"""
import shutil

from playwright.sync_api import Page
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 - re-exports fixture
import pytest

from app.tests.browser_view import RECORD_NOTICES
from app.tests.test_shiny_session_restore import OPEN_RECIPE, SAVED_REASON
from app.tests.test_shiny_smoke import _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

ANSWERS_THE_SESSION_LIST = True      # this module clicks the buttons of the list by hand (`example_data_page.SESSION_LIST_FLAG`)


def test_two_identical_sessions_are_both_listed_say_so_and_the_continue_of_one_opens_that_one(page: Page, shiny_app: ShinyAppProc):
    from app.modules.session_manager import SessionManager, make_audit_step
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register
    sm = SessionManager(bootloader.get_location("user_data"))
    files = real_files(OPEN_RECIPE)
    steps = [make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, SAVED_REASON, place="T2:samples_with_era")]
    a = seed_register(sm, OPEN_RECIPE, files, label="twin_a", steps=steps, kept=dict(files))
    b = seed_register(sm, OPEN_RECIPE, files, label="twin_b", steps=steps, kept=dict(files))
    try:
        page.add_init_script("document.addEventListener('DOMContentLoaded', " + RECORD_NOTICES + ");")
        page.goto(shiny_app.url)
        page.wait_for_selector("#home_session_list", timeout=60_000)
        rows = page.locator(".spv-session-list-row")
        assert rows.count() == 2
        text = page.locator("#home_session_list").inner_text()
        assert text.count("same recipe, data and audit steps. You can continue either one.") == 2, text
        assert "delete" not in text.lower()
        page.locator(f".spv-session-list-continue[onclick*=\"{b}\"]").click()
        page.wait_for_function("() => [...document.querySelectorAll('.shiny-notification-content-text')].some(e => e.textContent.includes('restored'))", timeout=60_000)
        _wait_shiny(page, 60_000)
        page.wait_for_timeout(3000)
        seen = page.evaluate("() => window.__seenNotices")
        assert [t for t in seen if "Several sessions" in t or "cannot run" in t] == [], seen
        body = page.locator("body").inner_text()
        assert b in body and a not in body, "the page does not run the session that was continued (its id is shown in the text of the ids)"
    finally:
        for k in (a, b):
            if (sm.root / k).exists():
                shutil.rmtree(sm.root / k)
