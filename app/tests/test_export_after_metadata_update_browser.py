"""The export after a metadata update holds the step measured again on the new metadata (coverage gap 15, 2026-12-05; .claude/design/session_register.md slice S7, .claude/design/spaces/HOME.md section 16, .claude/design/export_specification.md (old rules 8 and 11)).

The demo session gets one saved audit step written at the table `QA_year_types` (keep the Norwegian samples), restored in the browser. The metadata is then replaced in Data Import by a file
with the same ids in which one sample of Norway is now of Sweden. The same session gets metadata version m2 and the step is applied again and re-measured (D-0715). The bundle that is
downloaded must say what was measured on m2, not on m1:
  - `audit_steps.yaml` lists the step with `remeasured` (rows after = the Norwegian rows of the NEW file) and no `set_aside`;
  - its `decisions` entry gives the same rows before and after;
  - effective_run.yaml records the metadata version m2 of the session, and the data files of the session name the new metadata file.

NOT covered here, on purpose: the export after a step is SET ASIDE. A step is set aside only when a table it needs cannot be built on the new metadata, and then HOME shows "This data
analysis recipe has no usable data yet" and offers no Export panel (found 2026-12-05), so that bundle cannot be reached from the screen; the set-aside lines of the bundle are tested
headless (`test_metadata_update.py::test_the_export_names_a_step_set_aside_and_the_decision_is_partial`).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_after_metadata_update_browser.py -q
"""
import os
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_export_download import _download, _open_export_panel
from app.tests.test_shiny_session_restore import _RECORD_NOTICES, _free, _notices, _show_card
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _wait_shiny

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
REPO = Path(__file__).resolve().parents[2]
DEMO = "1_test_data_ST22_dummy"
META = REPO / "testing" / "data" / DEMO / "test_metadata_20260307_105756.tsv"
REASON = "keep the Norwegian samples (seeded)"

pytestmark = pytest.mark.usefixtures("no_stored_sessions")


def _read(z, suffix: str) -> str:
    return z.read(next(n for n in z.namelist() if n.endswith(suffix))).decode()


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_the_export_after_a_metadata_update_holds_the_step_measured_on_the_new_metadata(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager, make_audit_step, session_input_id_part
    from app.modules.session_register import registers_of_recipe
    from app.src.bootloader import bootloader

    sm = SessionManager(bootloader.get_location("user_data"))
    lines = META.read_text().splitlines(keepends=True)
    cells = lines[1].rstrip("\n").split("\t")
    assert cells[3] == "Norway"
    cells[3] = "Sweden"
    update = tmp_path / "metadata_one_sample_moved_to_sweden.tsv"
    update.write_text(lines[0] + "\t".join(cells) + "\n" + "".join(lines[2:]))
    norway_before = sum(1 for l in lines[1:] if l.rstrip("\n").split("\t")[3] == "Norway")
    ids = len(lines) - 1
    try:
        _load_data_analysis_recipe(page, shiny_app.url)
        page.evaluate(_RECORD_NOTICES)
        (register,) = registers_of_recipe(sm.root, DEMO)
        sid = register["session_id"]
        step = make_audit_step("filter_row", {"column": "country", "op": "in", "value": ["Norway"], "dtype": "String", "na": "remove"}, REASON, place="T1:QA_year_types")
        sm.write_t3_ghost(sid, [step], {}, recipe_sha256=register["data_analysis_recipe_sha256"])

        page.locator("#nav_accordion").get_by_text("Session Management").first.click()
        _wait_shiny(page)
        safe = session_input_id_part(sid)
        _show_card(page, "demo", f"#session_restore_{safe}")
        page.locator(f"#session_restore_{safe}").click()
        _notices(page, "restore", "Session restored", 1)
        _free(page, "restore")
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page)
        page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
        page.set_input_files("#data_import_multi_upload", str(update))
        page.wait_for_selector("#data_import_assign_0", timeout=15_000)
        page.select_option("#data_import_assign_0", "metadata_schema")
        _wait_shiny(page)
        page.locator("#data_import_apply").click()
        result = page.locator("#data_import_result")
        expect(result).to_contain_text("(metadata m2)", timeout=120_000)
        expect(result).to_contain_text("applied again on metadata m2 and re-measured", timeout=120_000)
        _wait_shiny(page, 120_000)

        _open_export_panel(page)
        z = _download(page)
        names = z.namelist()
        refused = [n for n in names if n.endswith("EXPORT_NOT_CREATED.txt")]
        assert not refused, f"the export was refused: {z.read(refused[0]).decode()[:600]}"

        audit = yaml.safe_load(_read(z, "audit_steps.yaml"))
        assert not audit.get("steps_set_aside"), audit.get("steps_set_aside")
        (step_out,) = [x for x in audit["steps_by_place"] if x["reason"] == REASON]
        assert step_out["written_at"] == "T1:QA_year_types" and "set_aside" not in step_out
        assert step_out["remeasured"]["rows_after"] == norway_before - 1, (step_out["remeasured"], norway_before)
        assert step_out["remeasured"]["rows_before"] >= ids - 1, step_out["remeasured"]
        (decision,) = [d for d in audit["decisions"] if d["reason"] == REASON]
        assert decision["rows_before_after"]["T1:QA_year_types"][1] == norway_before - 1, decision

        run = yaml.safe_load(_read(z, "effective_run.yaml"))
        assert run["session"]["metadata_version"] == "m2", run["session"]
        assert run["data_files"]["metadata_schema"]["original_name"] == update.name, run["data_files"]["metadata_schema"]
        assert run["data_files"]["metadata_schema"]["read_from"] == "app_copy_of_upload"
    finally:
        page.close()
        for r in registers_of_recipe(sm.root, DEMO):
            sm.delete_session(r["session_id"])
