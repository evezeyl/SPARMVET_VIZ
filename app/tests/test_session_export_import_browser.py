"""Export session, delete, import the zip, restore: the round trip of the Session panel in a real browser (coverage gap 19 and 23, 2026-12-05).

The session of the demo recipe is the one the app made itself (the answer "Continue" to the example-data question). One audit step is saved into it (a seeded save, as
`test_shiny_session_restore` does: the qa app features file has ghost save off). The test clicks "Export session" (`#session_export_active`), saves the download, checks that the
zip IS the session folder (register, the save, the session's copy of its template, the copies of its data: .claude/design/session_register.md), opens another recipe so that the
app does not write a new register for the demo recipe, deletes the session through its card, imports the zip through the real file input of the panel (a plain import: no conflict
is left), and then restores it on the demo recipe: the step comes back and no second session was made.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_export_import_browser.py -q
"""
import io
import json
import os
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import RECORD_NOTICES, open_left_panel, set_mode
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_delete_open_session_browser import _continue_after_reload
from app.tests.test_shiny_session_restore import _free, _notices, _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _load_data_analysis_recipe, _open_app, _wait_shiny

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
DEMO = "1_test_data_ST22_dummy"
OTHER = "figshare_integration"
REASON = "kept through the export and the import of the session"

pytestmark = pytest.mark.usefixtures("no_stored_sessions")


def _open_session_panel(page: Page) -> None:
    open_left_panel(page, "Session")
    page.wait_for_selector("#session_groups_accordion", timeout=10_000)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")
def test_export_session_download_is_the_session_folder_and_the_zip_imports_and_restores(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager, make_audit_step, session_input_id_part
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader

    sm = SessionManager(bootloader.get_location("user_data"))
    try:
        _load_data_analysis_recipe(page, shiny_app.url)
        page.evaluate(RECORD_NOTICES)
        (register,) = registers_of_recipe(sm.root, DEMO)
        sid = register["session_id"]
        step = make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, REASON, place="T2:samples_with_era")
        sm.write_t3_ghost(sid, [step], {}, recipe_sha256=register["data_analysis_recipe_sha256"])
        # the step was written behind the page: a page that holds the older state exports nothing (item 665), so it is loaded again
        _continue_after_reload(page, shiny_app.url, by_the_fixture=True)

        # the download of the active session (the handler, its file name, the zip)
        _open_session_panel(page)
        # D-1792: the panel says beside the button that the data files go into the zip
        expect(page.get_by_text("The data files go into the zip.", exact=True)).to_be_visible(timeout=10_000)
        with page.expect_download(timeout=60_000) as info:
            page.locator("#session_export_active").click()
        download = info.value
        assert download.suggested_filename.endswith(".zip"), download.suggested_filename
        zip_path = tmp_path / "exported_session.zip"
        download.save_as(str(zip_path))
        assert zip_path.stat().st_size > 0, "the download is empty: the handler failed or found no active session"
        with zipfile.ZipFile(zip_path) as made:
            assert "EXPORT_NOT_CREATED.txt" not in made.namelist(), made.read("EXPORT_NOT_CREATED.txt").decode()
            assert any(REASON.encode() in made.read(n) for n in made.namelist()), "the step is not in the zip"
        archive = zipfile.ZipFile(io.BytesIO(zip_path.read_bytes()))
        names = archive.namelist()
        assert names and all(n.startswith(sid + "/") for n in names), f"the zip is not the one session folder {sid}: {names[:5]}"
        assert f"{sid}/session.json" in names
        assert any("/audits/" in n and n.endswith(".json") for n in names), "the save of the audit steps is not in the zip"
        copies = [n for n in names if "/data/" in n]
        assert copies, "the session's copies of its data files are not in the zip (section 12d: the zip IS the session folder)"
        recorded = json.loads(archive.read(f"{sid}/session.json"))
        assert recorded["session_id"] == sid
        assert recorded["recipe_copy"]["copy_path"] in {n[len(sid) + 1:] for n in names}, "the session's copy of its template is not in the zip"

        # the card of the session made in this same page is used as it is (BUG-SESSION-CARD-DEAD fixed: no reload). Another recipe is then opened, so that deleting
        # the demo's session does not make the app write a new register for the demo recipe.
        set_mode(page, "exploration")      # the continued session is in Audit mode, which draws no group tabs: the call below would wait for them
        _load_data_analysis_recipe(page, shiny_app.url)
        page.evaluate(RECORD_NOTICES)
        _choose_recipe(page, OTHER)
        _open_session_panel(page)
        safe = session_input_id_part(sid)
        _show_card(page, "demo", f"#session_delete_{safe}")
        _wait_shiny(page)
        page.locator(f"#session_delete_{safe}").click()
        expect(page.locator(".modal-dialog")).to_contain_text("Delete this session?", timeout=15_000)
        page.locator("#session_delete_one_confirm").click()
        expect(page.locator(f"#session_delete_{safe}")).to_have_count(0, timeout=15_000)
        assert not (sm.root / sid).exists()
        assert not registers_of_recipe(sm.root, DEMO), "a register of the demo recipe is still there after the delete"

        # D-1342: the session zip given to "Import bundle" (Reproducibility bundle panel) is refused with the line that names the Session panel; nothing was written
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        page.wait_for_selector("#import_bundle_upload", state="attached", timeout=10_000)
        expect(page.locator("body")).to_contain_text("Import bundle (.zip)")
        page.set_input_files("#import_bundle_upload", str(zip_path))
        expect(page.locator("body")).to_contain_text("this is a session zip, not a reproducibility bundle", timeout=30_000)
        expect(page.locator("body")).to_contain_text("Import session")
        assert not (sm.root / sid).exists(), "the refused import wrote the session"
        _open_session_panel(page)

        # a plain import through the real file input: the session is listed again, the same id, its files back
        page.set_input_files("#session_import_upload", str(zip_path))
        _notices(page, "import", "Imported as a session of", 1)
        _free(page, "import")
        assert (sm.root / sid / "session.json").is_file()
        assert [r["session_id"] for r in registers_of_recipe(sm.root, DEMO)] == [sid]
        back = sorted(str(p.relative_to(sm.root)).replace("\\", "/") for p in (sm.root / sid).rglob("*") if p.is_file())
        # the copy of the id log and of the audit log beside the session files are not stored in the folder: the id log is restored into the app folder (D-0983), the audit log is ES-4
        stored = sorted(n for n in names if not n.endswith("/") and not n.endswith((".id_log.yaml", ".audit_log.jsonl")))
        assert back == stored, "the imported folder is not the exported one"
        assert "imported" in [e["kind"] for e in sm.read_register(sid)["events"]]

        # the demo recipe on a fresh page: HOME lists the imported session and opens none by itself (D-1058); the page fixture clicks "Continue this session" (`auto_continue`), which is the
        # Restore of the panel. The session holds an audit step, so it opens in Audit mode (no plot tabs there): the step is back and no second session was made.
        page.reload()
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        page.evaluate(RECORD_NOTICES)
        expect(page.locator("#lineage_root")).to_be_visible(timeout=90_000)      # the panel "Path of the data"; its name is also in the hidden guide of the recipe
        _wait_shiny(page)
        assert [r["session_id"] for r in registers_of_recipe(sm.root, DEMO)] == [sid], "the app made a second session of the demo recipe instead of using the imported one"
        # the step is back: the restored session applied it again and said so (the right panel lists steps only for an item shown, and nothing is shown yet)
        expect(page.locator("body")).to_contain_text("1 audit step(s) applied again", timeout=60_000)
        expect(page.locator("body")).to_contain_text("year > 1900")
    finally:
        for r in registers_of_recipe(sm.root, DEMO) + registers_of_recipe(sm.root, OTHER):
            sm.delete_session(r["session_id"])


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="Session panel only present for interactive app features files")
def test_a_session_made_while_the_page_is_open_can_be_deleted_from_its_card(page: Page, shiny_app: ShinyAppProc):
    from app.modules.session_manager import SessionManager, session_input_id_part
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader

    sm = SessionManager(bootloader.get_location("user_data"))
    page.reload()                     # a fresh page whose panel starts with no session at all (the fixture emptied the store)
    _load_data_analysis_recipe(page, shiny_app.url)
    (register,) = registers_of_recipe(sm.root, DEMO)    # made by the app for the open recipe, after the panel's effect first ran
    safe = session_input_id_part(register["session_id"])
    _open_session_panel(page)
    _show_card(page, "demo", f"#session_delete_{safe}")
    _wait_shiny(page)
    page.locator(f"#session_delete_{safe}").click()
    expect(page.locator(".modal-dialog")).to_contain_text("Delete this session?", timeout=15_000)
