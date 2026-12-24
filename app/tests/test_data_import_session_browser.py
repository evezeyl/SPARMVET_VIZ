"""Data Import tells the user, before Apply, that other MAIN data starts a new session (S8), in a real browser.

The test seeds the session of the open recipe on its real data with one saved audit step, opens the recipe, and uploads a main table (`ResFinder`) with one data row
less. Apply shows the dialog (new session from the template in the list; the audit stays in the session of the earlier data) and keeps NOTHING; Cancel closes it and nothing is
kept or made; Apply and "start a new session" keeps the copy in the app's store, HOME's sync makes a second register on the new data, and the earlier session (register
and saved step) is byte for byte as it was. The words of the dialog are PROVISIONAL.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_data_import_session_browser.py -q
"""
import hashlib
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny
from app.modules.session_data import SHORT_HASH_LENGTH

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
REPO = Path(__file__).resolve().parents[2]
OPEN_RECIPE = "1_test_data_ST22_dummy"
TABLE_FILE = REPO / "testing" / "data" / OPEN_RECIPE / "test_data_ResFinder_20260307_105756.tsv"
REASON = "seeded step of the earlier session"


def _tree(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def _wait_dialog_shown(page: Page, timeout: int = 30_000) -> None:
    """Wait until the dialog has finished fading in. Bootstrap ignores a close while the fade runs, so a button clicked then leaves the dialog open."""
    page.wait_for_function("""() => {
        const dialog = document.querySelector('.modal.show');
        const modal = dialog && window.bootstrap.Modal.getInstance(dialog);
        return !!modal && modal._isShown && !modal._isTransitioning;
    }""", timeout=timeout)


def _registers(manager) -> list[str]:
    return sorted(p.parent.name for p in manager.root.glob("*/session.json"))


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_other_main_data_asks_first_cancel_keeps_nothing_yes_starts_a_new_session_and_leaves_the_earlier_one(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager, make_audit_step
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register

    manager = SessionManager(bootloader.get_location("user_data"))
    manager.delete_all_sessions()
    msig = SessionManager.compute_data_analysis_recipe_sha256(Path(bootloader.discovered_data_analysis_recipes[OPEN_RECIPE]))
    step = make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, REASON, place="T2:samples_with_era")
    earlier = seed_register(manager, OPEN_RECIPE, real_files(OPEN_RECIPE), label="earlier data", steps=[step], kept=real_files(OPEN_RECIPE))

    lines = TABLE_FILE.read_text().splitlines(keepends=True)
    other = tmp_path / "ResFinder_one_row_less.tsv"
    other.write_text("".join(lines[:-1]))
    sha = hashlib.sha256(other.read_bytes()).hexdigest()
    app = bootloader.get_app_folder("sessions").parent

    def kept() -> list:
        """W4a: every copy of the upload the app holds (the view's intake folder, or a session's own folder, D-1034)."""
        return list(app.glob(f"session_intake/*/data/{sha[:SHORT_HASH_LENGTH]}.tsv")) + list(app.glob(f"sessions/*/data/{sha[:SHORT_HASH_LENGTH]}.tsv"))
    original = TABLE_FILE.read_bytes()
    try:
        # the seeded session holds a step, so the list of the template's sessions is continued and HOME opens in Audit mode, which draws no group tabs (D-1058, restored steps open Audit mode)
        _open_app(page, shiny_app.url)
        _choose_recipe(page, OPEN_RECIPE)
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page)
        page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
        assert _registers(manager) == [earlier]
        saved = _tree(manager.root / earlier)
        assert any("audits" in name for name in saved)

        def choose_and_apply():
            page.set_input_files("#data_import_multi_upload", str(other))
            page.wait_for_selector("#data_import_assign_0", timeout=15_000)
            page.select_option("#data_import_assign_0", "ResFinder")
            _wait_shiny(page)
            page.locator("#data_import_apply").click()

        # Apply: the dialog first, nothing kept
        choose_and_apply()
        dialog = page.locator(".modal-content")
        expect(dialog).to_contain_text("This starts a new session", timeout=60_000)
        expect(dialog).to_contain_text("starts a new session from the template in the list")
        expect(dialog).to_contain_text("Your audit stays in")
        assert not kept() and _registers(manager) == [earlier]

        # Cancel: closed, nothing kept, nothing made, the earlier session untouched
        _wait_dialog_shown(page)
        dialog.get_by_role("button", name="Cancel: change nothing").click()
        expect(page.locator(".modal-content")).to_have_count(0, timeout=10_000)
        _wait_shiny(page)
        assert not kept() and _registers(manager) == [earlier] and _tree(manager.root / earlier) == saved

        # Apply again and say yes
        page.locator("#data_import_apply").click()
        expect(page.locator(".modal-content")).to_contain_text("This starts a new session", timeout=60_000)
        _wait_dialog_shown(page)
        page.locator("#data_import_confirm_new_session").click()
        expect(page.locator("body")).to_contain_text("1 file(s) imported and kept by the app", timeout=240_000)
        _wait_shiny(page, 240_000)
        assert kept()
        page.wait_for_function("() => !document.querySelector('.modal-content')", timeout=10_000)
        for _ in range(60):          # HOME's sync makes the register of the recipe on the new data
            if len(_registers(manager)) == 2:
                break
            page.wait_for_timeout(500)
        assert len(_registers(manager)) == 2 and earlier in _registers(manager)
        new = next(r for r in _registers(manager) if r != earlier)
        assert [p.parent.parent.name for p in kept() if p.parent.parent.parent.name == "sessions"] == [new], "the upload is in the NEW session's own folder (D-1034)"
        assert _tree(manager.root / earlier) == saved       # the earlier session and its saved step: byte for byte
        assert TABLE_FILE.read_bytes() == original           # the user's own file is not changed
    except Exception as error:
        # a failure under load left no text before: keep the page state (screenshot, HTML, the dialog and the registers) and say where it is
        shot, html = tmp_path / "failure_page.png", tmp_path / "failure_page.html"
        try:
            page.screenshot(path=str(shot), full_page=True)
            html.write_text(page.content())
            dialog_text = page.locator(".modal-content").all_inner_texts()
        except Exception as capture_error:
            dialog_text = [f"(the page could not be captured: {capture_error})"]
        raise AssertionError(f"{type(error).__name__}: {error}\npage state kept in {shot} and {html}; dialog text: {dialog_text}; registers: {_registers(manager)}; the upload is kept: {bool(kept())}") from error
    finally:
        manager.delete_all_sessions()
