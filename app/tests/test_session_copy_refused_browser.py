"""A session whose copy of its template cannot be used runs nothing, in a real browser (slice W2; D-0960, D-1002).

A session of the demo template on its real data is seeded, then its copy in the store is deleted outside the app. Choosing the template opens that session (D-0999): HOME says that the
session's copy of the template cannot be used and why, shows no group tab, and never runs the template file instead. Its own file: one app process per file.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_copy_refused_browser.py -q
"""
import shutil

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

from app.tests.test_session_copy_browser import _LAUNCH_APP_FEATURES, DEMO
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="sessions only in interactive app features files")
def test_a_session_whose_copy_is_gone_runs_nothing_and_says_why(page: Page, shiny_app: ShinyAppProc):
    from app.modules import session_register as sr
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register
    sm = SessionManager(bootloader.get_location("user_data"))
    key = seed_register(sm, DEMO, real_files(DEMO), label="w2_copy_gone")
    (sm.folder_of(key) / sr.copy_record(sm.read_register(key))["copy_path"]).unlink()      # W4a: the copy is the file named by the template id in the session folder
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        # D-1058: the template's sessions are listed and none opens by itself; the page fixture continues the session and the refusal is told in a notice, in the session's own words
        expect(page.locator("body")).to_contain_text("This session cannot run", timeout=60_000)
        expect(page.locator("body")).to_contain_text("copy of its template is no longer in the session's folder")
        expect(page.locator("body")).to_contain_text("deleted outside the app")
        expect(page.locator("body")).to_contain_text("Nothing was restored")
        _wait_shiny(page)
        assert page.locator("#home_groups_nav .nav-link").count() == 0, "nothing is built: the template is never run instead"
        expect(page.locator("#home_recipe_run_words")).to_have_count(0)
    finally:
        shutil.rmtree(sm.root / key, ignore_errors=True)
