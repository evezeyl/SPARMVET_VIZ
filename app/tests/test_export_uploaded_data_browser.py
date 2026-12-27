"""The export after a Data Import upload reads the UPLOADED data, not the example data (coverage gap 14, 2026-12-05).

Every other export test in a real browser runs on the recipe's own example data ("Continue"). This one uploads a main table of the demo recipe (`ResFinder`, one gene name changed to
a marker) through Data Import, says yes to the new session that other main data starts (section 9, step 4), and downloads the bundle. The bundle must:
  - not be refused (no EXPORT_NOT_CREATED.txt): the keys the view was built on are the ones computed now;
  - hold the uploaded rows (the marker is in `ResFinder/T1.tsv`), while an export made before the upload does not;
  - record the table as `app_copy_of_upload` in `effective_run.yaml`, with the original file name, the sha256 of the uploaded bytes and a path inside the session's own folder;
  - say so in README.txt (the uploaded file, kept by the app);
  - carry a `tier1_key` of ResFinder that differs from the one of the export on the example data (the key holds the content of the data file).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_uploaded_data_browser.py -q
"""
import hashlib
import os
import re
import zipfile
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_export_panel
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_export_download import _download
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _wait_shiny
from app.modules.session_data import SHORT_HASH_LENGTH

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
REPO = Path(__file__).resolve().parents[2]
DEMO = "1_test_data_ST22_dummy"
TABLE_FILE = REPO / "testing" / "data" / DEMO / "test_data_ResFinder_20260307_105756.tsv"
MARKER = "uploadedmarkergene"

pytestmark = pytest.mark.usefixtures("no_stored_sessions")


def _read(z: zipfile.ZipFile, suffix: str) -> str:
    return z.read(next(n for n in z.namelist() if n.endswith(suffix))).decode()


def _tier1_key(readme: str, table: str) -> str:
    m = re.search(rf"{re.escape(table)}: tier1_key=(\S+)", readme)
    assert m, f"no tier1_key of {table} in the README"
    return m.group(1)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_the_export_after_an_upload_reads_the_uploaded_data_and_says_so(page: Page, shiny_app: ShinyAppProc, tmp_path):
    lines = TABLE_FILE.read_text().splitlines(keepends=True)
    assert MARKER not in "".join(lines), "the example data holds the marker: the test would prove nothing"
    cells = lines[1].split("\t")
    gene_column = lines[0].rstrip("\n").split("\t").index("Gene")
    assert cells[gene_column] not in ("", MARKER)
    cells[gene_column] = MARKER
    own = tmp_path / "my_own_resfinder.tsv"
    own.write_text(lines[0] + "\t".join(cells) + "".join(lines[2:]))
    sha = hashlib.sha256(own.read_bytes()).hexdigest()
    original = TABLE_FILE.read_bytes()
    _load_data_analysis_recipe(page, shiny_app.url)
    open_export_panel(page)
    before = _download(page)
    before_names = before.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in before_names)
    assert MARKER not in _read(before, "/ResFinder/T1.tsv"), "the marker is in the export made on the example data: the test would prove nothing"
    before_key = _tier1_key(_read(before, "README.txt"), "ResFinder")

    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    _wait_shiny(page)
    page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
    page.set_input_files("#data_import_multi_upload", str(own))
    page.wait_for_selector("#data_import_assign_0", timeout=15_000)
    page.select_option("#data_import_assign_0", "ResFinder")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator(".modal-content")).to_contain_text("This starts a new session", timeout=60_000)
    page.locator("#data_import_confirm_new_session").click()
    expect(page.locator("body")).to_contain_text("1 file(s) imported and kept by the app", timeout=60_000)
    _wait_shiny(page, 120_000)

    open_export_panel(page)
    z = _download(page)
    names = z.namelist()
    refused = [n for n in names if n.endswith("EXPORT_NOT_CREATED.txt")]
    assert not refused, f"the export after an upload was refused: {z.read(refused[0]).decode()[:600]}"
    assert not [n for n in names if n.endswith("_ERROR.txt")], [n for n in names if n.endswith("_ERROR.txt")]

    # the data of the figures is the uploaded data
    assert MARKER in _read(z, "/ResFinder/T1.tsv"), "the export did not read the uploaded file"
    readme = _read(z, "README.txt")
    assert _tier1_key(readme, "ResFinder") != before_key, "the tier-1 key did not change with the uploaded content"
    assert "the uploaded file 'my_own_resfinder.tsv', kept by the app" in readme
    assert f"sha256 {sha}" in readme

    run = yaml.safe_load(_read(z, "effective_run.yaml"))
    record = run["data_files"]["ResFinder"]
    assert record["read_from"] == "app_copy_of_upload" and record["original_name"] == "my_own_resfinder.tsv" and record["sha256"] == sha, record
    # D-1460: no machine path is written; the path is relative to the session's folder, and the reader still tells the data came from the session's upload (read_from, the session id, the README line)
    assert record["path"].replace("\\", "/") == f"data/{sha[:SHORT_HASH_LENGTH]}.tsv", record["path"]
    assert run["session"]["session_id"], run["session"]
    assert f"read from the session's copy ({record['path']})" in readme, readme
    # the other tables still say they are the example data (they were not replaced)
    other = {t: r["read_from"] for t, r in run["data_files"].items() if t != "ResFinder"}
    assert other and set(other.values()) == {"app_copy_of_example_data"}, other
    assert TABLE_FILE.read_bytes() == original, "the user's own file was changed"
