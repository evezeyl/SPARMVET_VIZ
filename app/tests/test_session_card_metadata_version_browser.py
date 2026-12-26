"""The card of the session shows the metadata version it holds NOW (walk 2026-12-05, finding 9), in a real browser.

# @deps
# consumes: app/handlers/session_handlers.py (_sync_panel_inputs, session_management_ui), app/modules/session_manager.py (words_metadata_version)
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_card_metadata_version_browser.py -q
"""
import os

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_left_panel
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.example_data_page import answer
from app.tests.test_shiny_session_restore import _RECORD_NOTICES, _free, _notices, _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand
_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
DEMO = "1_test_data_ST22_dummy"
GROUP = ".nav-link:has-text('Quality Control')"
OPENING_MS = 90_000

pytestmark = [pytest.mark.usefixtures("no_stored_sessions"),
              pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")]


def _open_session_panel(page: Page) -> None:
    open_left_panel(page, "Session")
    page.wait_for_selector("#session_groups_accordion", timeout=10_000)


def _clean(sm) -> None:
    from app.modules.session_register import registers_of_recipe
    for r in registers_of_recipe(sm.root, DEMO):
        sm.delete_session(r["session_id"])


DEMO_META = os.path.join(os.path.dirname(__file__), "..", "..", "testing", "data", DEMO, "test_metadata_20260307_105756.tsv")


def test_the_card_of_the_session_shows_the_new_metadata_version_right_after_the_upload(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """What the design expects (stated before the run, D-0561): the metadata upload is an update of the SAME session (S7, D-1018) and records m2 in its register; the card in the
    Session panel ("metadata m2: file (date)", `session_manager.words_metadata_version`) shows it without a reload; before the fix it still said m1 until the next draw."""
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader
    from app.modules.session_manager import SessionManager, session_input_id_part

    sm = SessionManager(bootloader.get_location("user_data"))
    lines = open(DEMO_META, encoding="utf-8").read().splitlines(keepends=True)
    update = tmp_path / "demo_metadata_v2.tsv"
    changed_row = lines[1].replace("\tLayer\t", "\tBroiler\t")
    assert changed_row != lines[1]   # the same file again is refused as identical metadata, not taken as an update
    update.write_text(lines[0] + changed_row + "".join(lines[2:]))
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        try:
            answer(page, "continue", timeout=OPENING_MS)
        except AssertionError:
            pass
        page.wait_for_selector(GROUP, timeout=OPENING_MS)
        _wait_shiny(page, OPENING_MS)
        page.evaluate(_RECORD_NOTICES)
        (register,) = registers_of_recipe(sm.root, DEMO)
        card = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(f"#session_restore_{session_input_id_part(register['session_id'])}"))
        _open_session_panel(page)
        _show_card(page, "demo", f"#session_restore_{session_input_id_part(register['session_id'])}")
        expect(card).to_contain_text("metadata m1")
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page, 60_000)
        page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
        page.set_input_files("#data_import_multi_upload", str(update))
        page.wait_for_selector("#data_import_assign_0", timeout=15_000)
        page.select_option("#data_import_assign_0", "metadata_schema")
        _wait_shiny(page)
        page.locator("#data_import_apply").click()
        expect(page.locator("#data_import_result")).to_contain_text("demo_metadata_v2.tsv", timeout=120_000)
        _notices(page, "metadata update", "Metadata of this session: m1 -> m2", 1)
        _free(page, "metadata update")
        assert sm.read_register(register["session_id"])["current_metadata_version"] == "m2"
        _open_session_panel(page)
        expect(card).to_contain_text("metadata m2", timeout=15_000)
        expect(card).not_to_contain_text("metadata m1")
    finally:
        _clean(sm)
