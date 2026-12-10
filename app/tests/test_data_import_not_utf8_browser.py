"""Data Import in a real browser: a file that is not UTF-8 is refused with the line of its first bad byte, and with "Test Lab converts it to UTF-8" only where the app
features file turns TEST_LAB on (TL3, D-1190; every word PROVISIONAL, Eve reads them in TL-W).

The demo recipe is open; the upload is the recipe's own metadata file written in Windows-1252 (Excel's "Text (tab delimited)"), assigned to `metadata_schema`. Run it twice:
under `qa` (TEST_LAB on: the hint is shown) and under `pipeline-exploration-advanced` (TEST_LAB off: the words are the ingestion's own). The flag is read from the app
features file that launched the app. Nothing is written: the refused file is never kept.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_data_import_not_utf8_browser.py -q
     PYTHONPATH=. SPARMVET_APP_FEATURES=pipeline-exploration-advanced ./.venv/bin/python -m pytest app/tests/test_data_import_not_utf8_browser.py -q
"""
import os

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_shiny_data_import import OWN_FILE, REPO, _assign_and_apply, _open_data_import
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")


def _test_lab_on() -> bool:
    flags = yaml.safe_load((REPO / "config" / "app_features" / f"{_LAUNCH_APP_FEATURES}.yaml").read_text(encoding="utf-8")) or {}
    return bool((flags.get("flags") or {}).get("test_lab_enabled"))


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_a_windows_1252_upload_names_its_line_and_the_hint_follows_the_flag(page: Page, shiny_app: ShinyAppProc, tmp_path):
    original = OWN_FILE.read_bytes()
    upload = tmp_path / "metadata_windows_text.tsv"
    upload.write_bytes(original.decode("utf-8").replace("Norway", "Troms\u00f8", 1).encode("cp1252"))      # the first Country, on line 2, has a letter that is not ASCII
    _open_data_import(page, shiny_app.url)
    _assign_and_apply(page, upload)
    error = page.locator(".spv-import-error")
    expect(error).to_contain_text("not UTF-8 text", timeout=30_000)
    expect(error).to_contain_text("line 2")                                       # the line of the first bad byte
    expect(error).to_contain_text("Troms\u00f8")                                     # how that line reads in Windows-1252
    if _test_lab_on():
        expect(error).to_contain_text("Test Lab converts it to UTF-8")
    else:
        assert "Test Lab" not in error.inner_text()
        expect(error).to_contain_text("the app does not convert files")
    assert OWN_FILE.read_bytes() == original                                      # nothing was written
