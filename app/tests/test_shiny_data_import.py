"""Data Import accepts the file the engine reads and refuses the file it cannot read, in a real browser (D-0034, D-0050).

# @deps
# consumes: app/handlers/data_import_handlers.py, app/modules/data_import_check.py, app/tests/test_shiny_smoke.py
# @end_deps

The demo recipe `1_test_data_ST22_dummy` is open; the dataset is `metadata_schema` (the single file Data Import takes under every
interactive app features file). The upload is the recipe's OWN data file. Since S5 (D-0720) a successful import KEEPS A COPY, since W4a in the
session's own folder (`SPARMVET-VIZ_APP/sessions/<id>/data/`, D-1034), and never writes the recipe's file: the test checks both; it still restores the original bytes in
`finally` whatever happens, so the tracked test data is never left changed. The refused file has
the slug headers (`source`, `year`, `country`) instead of the file headers the recipe reads (`Source`, `Year`, `Country`): it must be
refused with the ingestion's reason and must not be written.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_data_import.py -q
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _wait_shiny
from app.modules.session_data import SHORT_HASH_LENGTH

pytestmark = pytest.mark.usefixtures("no_stored_sessions")

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
REPO = Path(__file__).resolve().parents[2]
OWN_FILE = REPO / "testing" / "data" / "1_test_data_ST22_dummy" / "test_metadata_20260307_105756.tsv"


def _open_data_import(page: Page, url: str) -> None:
    _load_data_analysis_recipe(page, url)
    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    _wait_shiny(page)
    page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)


def _assign_and_apply(page: Page, upload: Path) -> None:
    page.set_input_files("#data_import_multi_upload", str(upload))
    # wait for the list of THIS upload, not for any select: the select of the earlier upload is still in the page until the server has the new file, and a choice made on it
    # is lost when the list is drawn again (the cause of the failure of 2026-12-03; shown by delaying the upload request)
    expect(page.locator("#data_import_assignment_ui")).to_contain_text(upload.name, timeout=15_000)
    page.select_option("#data_import_assign_0", "metadata_schema")
    page.wait_for_function("() => Shiny.shinyapp.$inputValues['data_import_assign_0'] === 'metadata_schema'", timeout=15_000)
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_the_recipes_own_file_is_accepted_and_a_file_with_slug_headers_is_refused_and_not_written(page: Page, shiny_app: ShinyAppProc, tmp_path):
    original = OWN_FILE.read_bytes()
    slugs = tmp_path / "metadata_with_slug_headers.tsv"
    header, _, rest = original.decode().partition("\n")
    assert header == "sample_id\tSource\tYear\tCountry"
    slugs.write_text("sample_id\tsource\tyear\tcountry\n" + rest)
    try:
        _open_data_import(page, shiny_app.url)
        # the picker offers only what the panel accepts for this recipe's tables (all tab-separated)
        expect(page.locator("#data_import_multi_upload")).to_have_attribute("accept", ".tsv")

        # the file with the slug headers: refused with the ingestion's reason, the data file is not written
        _assign_and_apply(page, slugs)
        error = page.locator(".spv-import-error")
        expect(error).to_contain_text("expected file headers", timeout=30_000)
        expect(error).to_contain_text("'Source'")
        # no suggestion to rename: held by test_data_import_check.py::test_the_file_with_slug_headers_is_refused_with_the_ingestions_reason_and_nothing_is_written
        assert OWN_FILE.read_bytes() == original

        # the recipe's own file is what the session reads now: refused as identical metadata (D-1020), nothing written, no notice of an import
        _assign_and_apply(page, OWN_FILE)
        error = page.locator(".spv-import-error")
        expect(error).to_contain_text("already uploaded and in use", timeout=30_000)
        expect(error).to_contain_text("Nothing was changed")
        assert OWN_FILE.read_bytes() == original

        # a metadata file whose content differs (same headers and ids, one Country changed): accepted, KEPT as a copy in the app's store; the recipe's file is not written (S5)
        changed = tmp_path / "metadata_one_country_changed.tsv"
        lines = original.decode().split("\n")
        first = lines[1].split("\t")
        first[3] = "Sweden" if first[3] != "Sweden" else "Norway"
        lines[1] = "\t".join(first)
        changed.write_text("\n".join(lines))
        assert changed.read_bytes() != original
        _assign_and_apply(page, changed)
        expect(page.locator("body")).to_contain_text("1 file(s) imported and kept by the app", timeout=60_000)
        expect(page.locator("body")).to_contain_text("your own files were not changed")
        _wait_shiny(page, 60_000)
        assert OWN_FILE.read_bytes() == original
        import hashlib
        from app.src.bootloader import bootloader
        kept = changed.read_bytes()
        sha = hashlib.sha256(kept).hexdigest()
        sessions = bootloader.get_app_folder("sessions")
        for _ in range(60):          # W4a: HOME's sync copies the upload into the session's own folder (D-1034)
            copies = list(sessions.glob(f"*/data/{sha[:SHORT_HASH_LENGTH]}.tsv"))
            if copies:
                break
            page.wait_for_timeout(500)
        assert len(copies) == 1 and copies[0].read_bytes() == kept
    finally:
        OWN_FILE.write_bytes(original)
