"""The metadata update of a session (S7) in a real browser: refused with a new id, accepted as an update of the SAME session, the audit step applied again and re-measured.

The test seeds the session of `figshare_integration` (a recipe whose metadata file is read by the metadata only) on its real data with one saved audit step written at the joined
table (keep the cats), restores it, and uploads two metadata files in Data Import:
  1. the metadata with one new id: refused as a FILE, the id named, nothing kept, the session unchanged (D-0986, D-0763);
  2. the metadata with one cat written as a dog (the same ids, other information): accepted, the SAME session gets metadata version m2 and the events `metadata_update` and
     `steps_reapplied`, the step is applied again and re-measured, shown on its card and in the result of Data Import (D-0713, D-0715, D-0987).
The words on screen are PROVISIONAL.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_metadata_update_browser.py -q
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

from app.tests.test_shiny_session_restore import _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
REPO = Path(__file__).resolve().parents[2]
RECIPE = "figshare_integration"
META = REPO / "libs" / "transformer" / "tests" / "data" / "fg_metadata.tsv"
REASON = "keep the cats (seeded)"


def _upload(page: Page, path: Path) -> None:
    page.set_input_files("#data_import_multi_upload", str(path))
    page.wait_for_selector("#data_import_assign_0", timeout=15_000)
    page.select_option("#data_import_assign_0", "metadata_schema")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_a_metadata_update_refuses_a_new_id_and_otherwise_updates_the_same_session_and_applies_the_step_again(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager, make_audit_step
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register

    manager = SessionManager(bootloader.get_location("user_data"))
    manager.delete_all_sessions()
    msig = SessionManager.compute_data_analysis_recipe_sha256(Path(bootloader.discovered_data_analysis_recipes[RECIPE]))
    step = make_audit_step("filter_row", {"column": "host_animal_common", "op": "in", "value": ["cat"], "dtype": "String", "na": "remove"}, REASON,
                           place="T1:figshare_triple_join")
    sid = seed_register(manager, RECIPE, real_files(RECIPE), label="figshare seeded", steps=[step], kept=real_files(RECIPE))

    lines = META.read_text().splitlines(keepends=True)
    header, rows = lines[0], lines[1:]
    with_new_id = tmp_path / "fg_metadata_new_id.tsv"
    with_new_id.write_text(header + "".join(rows) + "zz_not_an_id_of_the_session\tFelis catus\tcat\tear\tmyringitis\tNot UTI/urine/urinary tract\n")
    first_cat = next(i for i, r in enumerate(rows) if r.split("\t")[2] == "cat")
    changed = list(rows)
    cells = changed[first_cat].split("\t")
    cells[2] = "dog"
    changed[first_cat] = "\t".join(cells)
    update = tmp_path / "fg_metadata_v2.tsv"
    update.write_text(header + "".join(changed))
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, RECIPE)
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page, 60_000)      # the opening of the recipe may still be drawing on a busy machine
        button = f"#session_restore_{sid}"
        _show_card(page, "figshare seeded", button)
        page.locator(button).click()
        _wait_shiny(page, 120_000)
        # the step saved before S7 is applied again once, on the metadata read now (m1), and says so on its card
        card = page.locator("#audit_nodes_tier3 .audit-node-tier3").filter(has_text=REASON)
        expect(card).to_contain_text("Applied again on metadata m1", timeout=120_000)

        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page, 60_000)
        page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)

        # 1. a new id: refused as a FILE, the id named, nothing kept
        _upload(page, with_new_id)
        error = page.locator(".spv-import-error")
        expect(error).to_contain_text("zz_not_an_id_of_the_session", timeout=60_000)
        expect(error).to_contain_text("not ids of this session")
        register = manager.read_register(sid)
        assert [v["id"] for v in register["metadata_versions"]] == ["m1"] and register["current_metadata_version"] == "m1"

        # 2. the same ids, other information: the SAME session, metadata m2, the step applied again and re-measured
        _upload(page, update)
        result = page.locator("#data_import_result")
        expect(result).to_contain_text("fg_metadata_v2.tsv", timeout=120_000)
        expect(result).to_contain_text("(metadata m2)", timeout=120_000)
        expect(result).to_contain_text("applied again on metadata m2 and re-measured", timeout=120_000)
        expect(card).to_contain_text("Applied again on metadata m2", timeout=60_000)
        expect(card).to_contain_text("before the update it removes")
        expect(page.locator("body")).to_contain_text("The session stays the same one; no new session is made.", timeout=60_000)
        assert "This data is a session of its own" not in page.locator("body").inner_text()
        from app.modules.session_register import registers_of_recipe
        registers = [r["session_id"] for r in registers_of_recipe(manager.root, RECIPE)]
        assert registers == [sid], "a metadata update is the same session (D-0713); the app opened its default recipe first, which has a session of its own"
        register = manager.read_register(sid)
        assert register["current_metadata_version"] == "m2"
        kinds = [e["kind"] for e in register["events"]]
        assert "metadata_update" in kinds and kinds[-1] == "steps_reapplied"
        assert register["events"][-1]["metadata_version"] == "m2" and register["events"][-1]["steps"][0]["state"] == "applied"
        # the session save is not checked here: the qa app features file has `ghost_save` off (no save is written, as for an Add); the save of the metadata version is a headless test
    finally:
        manager.delete_all_sessions()


DEMO = "1_test_data_ST22_dummy"
DEMO_META = REPO / "testing" / "data" / DEMO / "test_metadata_20260307_105756.tsv"


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_a_metadata_upload_of_the_demo_recipe_is_an_update_of_the_same_session(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """D-1018: the demo's QA tables read the metadata file, so they count as metadata for the identity: no dialog of a new session, the same register gets m2, the change is told
    and recorded in the register and the audit log (D-1017)."""
    from app.modules import audit_log as L
    from app.modules.app_root import app_folder
    from app.modules.session_manager import SessionManager
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader
    from app.tests.test_shiny_smoke import _load_data_analysis_recipe

    manager = SessionManager(bootloader.get_location("user_data"))
    manager.delete_all_sessions()
    lines = DEMO_META.read_text().splitlines(keepends=True)
    update = tmp_path / "demo_metadata_v2.tsv"
    changed_row = lines[1].replace("\tLayer\t", "\tBroiler\t")
    assert changed_row != lines[1]   # the same file again is refused as identical metadata, not taken as an update
    update.write_text(lines[0] + changed_row + "".join(lines[2:]))
    try:
        _load_data_analysis_recipe(page, shiny_app.url)
        (before,) = [r["session_id"] for r in registers_of_recipe(manager.root, DEMO)]
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page, 60_000)
        page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
        _upload(page, update)
        result = page.locator("#data_import_result")
        expect(result).to_contain_text("demo_metadata_v2.tsv", timeout=120_000)
        expect(page.locator(".modal-content")).to_have_count(0)
        page.wait_for_function("() => [...document.querySelectorAll('.shiny-notification')].some(n => n.textContent.includes('Metadata of this session: m1 -> m2'))",
                               timeout=60_000)
        assert [r["session_id"] for r in registers_of_recipe(manager.root, DEMO)] == [before], "the same session (D-1018)"
        register = manager.read_register(before)
        change = [e for e in register["events"] if e["kind"] == "metadata_update"][-1]
        assert register["current_metadata_version"] == "m2" and {"QA_year_types", "QA_aggregated_no_key"} <= set(change["tables_rebuilt"])
        log = L.AuditLog(L.log_path(app_folder(bootloader.get_location("user_data"), "audit_logs"), before))
        assert any(r["event"] == L.EVENT_METADATA and r["to"] == "m2" for r in log.read())
    finally:
        manager.delete_all_sessions()
