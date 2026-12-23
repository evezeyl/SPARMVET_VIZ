"""After "Delete session" no notice says that a source data file changed (walk W6), in a real browser.

What the design expects (stated before the run, D-0561): deleting the session the view is on removes the data the view read; no file of the project changed, so the sentence "A source data
file of this project changed. The tables and plots are rebuilt from the new files" (which protects a result when a file is edited under the view) must not come; the deletion says what
happened to the data ("Session deleted ... This view read data of the deleted session"). The two cases of the notice itself are tested in `test_data_change_notice.py` (same content: nothing;
other content: a true sentence; a file edited in place: the old notice).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_delete_session_data_notice_browser.py -q
"""
import pytest
from playwright.sync_api import Page
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_delete_open_session_browser import _LAUNCH_APP_FEATURES, _clean, _delete_open_session, _start_on_a_session_with_a_step
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the helper of the other module answers the question by hand (conftest.py `page`, example_data_page.MODULE_FLAG)
pytestmark = [pytest.mark.usefixtures("no_stored_sessions"),
              pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")]


def test_deleting_the_open_session_does_not_say_that_a_source_file_changed(page: Page, shiny_app: ShinyAppProc, tmp_path):
    sm, sid, _zip = _start_on_a_session_with_a_step(page, shiny_app.url, tmp_path)
    try:
        _delete_open_session(page, sid)
        # the deletion has said what happened, and the app has nothing left to compute: the sync of the provenance has had its turn (no fixed wait)
        page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Session deleted'))", timeout=30_000)
        _wait_shiny(page)
        seen = page.evaluate("window.__seenNotices")
        assert any("Session deleted" in t for t in seen), seen
        assert not any("A source data file of this project changed" in t for t in seen), seen
    finally:
        _clean(sm)
