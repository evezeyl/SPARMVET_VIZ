"""Renaming a session in the Session panel: pressing Enter saves it, a plain "Name saved." tells so, and the register on disk holds it, in a real browser.

# @deps
# consumes: app/handlers/session_handlers.py (the label box, the effect that saves it), app/modules/session_manager.py
# @end_deps

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_label_browser.py -q
"""
import os

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.example_data_page import answer
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_card_metadata_version_browser import _clean, _open_session_panel
from app.tests.browser_view import RECORD_NOTICES
from app.tests.test_shiny_session_restore import _notices, _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True
_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
DEMO = "1_test_data_ST22_dummy"
GROUP = ".nav-link:has-text('Quality Control')"
OPENING_MS = 90_000
OTHER_SESSION = "s_20261128T100215_aaaaaa"

pytestmark = [pytest.mark.usefixtures("no_stored_sessions"),
              pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")]


def test_enter_saves_the_name_tells_so_and_it_is_in_the_register(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager, session_input_id_part
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader

    sm = SessionManager(bootloader.get_location("user_data"))
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        try:
            answer(page, "continue", timeout=OPENING_MS)
        except AssertionError:
            pass
        page.wait_for_selector(GROUP, timeout=OPENING_MS)
        _wait_shiny(page, OPENING_MS)
        page.evaluate(RECORD_NOTICES)
        (register,) = registers_of_recipe(sm.root, DEMO)
        part = session_input_id_part(register["session_id"])
        _open_session_panel(page)
        _show_card(page, "label", f"#session_restore_{part}")
        box = page.locator(f"#session_label_input_{part}")
        box.fill("Eve's own name")
        box.press("Enter")
        _notices(page, "rename", "Name saved.", 1)
        # what a restart reads: a new manager on the same folder
        assert SessionManager(bootloader.get_location("user_data")).get_session_label(register["session_id"]) == "Eve's own name"
        # D-1764: a name that another session has is stored with a number, and the box shows the stored name
        write_register(sm, OTHER_SESSION, data_files(tmp_path), label="Taken")
        box.fill("Taken")
        box.press("Enter")
        _notices(page, "rename", "Name saved as 'Taken (2)': another session has this name.", 1)
        expect(box).to_have_value("Taken (2)")
        assert sm.get_session_label(register["session_id"]) == "Taken (2)"
    finally:
        _clean(sm)
        if (sm.root / OTHER_SESSION).exists():
            sm.delete_session(OTHER_SESSION)
