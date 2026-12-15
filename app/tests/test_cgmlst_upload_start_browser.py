"""cgMLST starts by REPLACING its invented example data and the user uploads two files at once (Eve, 2026-12-06; D-1022, D-0967, D-0968, D-0764, D-0720).

What the design expects (stated before the run, D-0561): the template `cgmlst_hamming` has invented example data (D-1203), so
(1) choosing it asks the example-data question; the user answers "Replace it" and nothing is built; HOME names both tables (hamming, additional_information) as having no data file in this session yet;
(2) in the Data Import panel ONE upload of two files, each assigned to its table, then Apply: the notice names both files, the recipe opens, the plots draw
    (no error in their place), and the session folder holds the two copies (W4a);
(3) the user's own files are never written.

The two small converted files are read from the owner's USER_DIRECTORY of the main checkout (standing permit 2026-11-30 and her yes of 2026-12-06 for this test); they are
never copied into git. A scratch copy goes under the test's tmp folder. When they are not there (CI, another machine) the test is skipped.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_cgmlst_upload_start_browser.py -q
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.example_data_page import answer
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand ("Replace it")
RECIPE = "cgmlst_hamming"
GROUP = ".nav-link:has-text('Typing QC')"
HAMMING = "2026-11-27_Streptococcus_uberis_hamming_distance.tsv"
INFO = "2026-11-27_Streptococcus_uberis_additional_information.tsv"


def _main_checkout() -> Path:
    # a worktree has no USER_DIRECTORY: the main checkout is the first entry of the worktree list
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    return Path(out.splitlines()[0].split(" ", 1)[1])


SMALL = _main_checkout() / "USER_DIRECTORY" / "demo_data" / "converted" / "small"
pytestmark = pytest.mark.skipif(not (SMALL / HAMMING).is_file() or not (SMALL / INFO).is_file(), reason="the owner's small cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted/small)")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("cgmlst_upload")
    user = tmp / "user"
    user.mkdir()
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.user, a.tmp = user, tmp
        yield a


def test_cgmlst_starts_without_data_and_two_files_are_uploaded_at_once(page: Page, app):
    ups = app.tmp / "ups"
    ups.mkdir()
    for n in (HAMMING, INFO):
        shutil.copyfile(SMALL / n, ups / n)
    before = {n: (SMALL / n).stat().st_mtime_ns for n in (HAMMING, INFO)}

    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    _wait_shiny(page, OPENING_WAIT_MS)
    answer(page, "replace")      # the template has invented example data; this test brings the user's own files instead
    _wait_shiny(page, OPENING_WAIT_MS)
    waiting = page.locator("#home_recipe_waiting_data")
    expect(waiting).to_contain_text("has no data file in this session yet", timeout=60_000)
    expect(waiting).to_contain_text("hamming")
    expect(waiting).to_contain_text("additional_information")
    assert page.locator(GROUP).count() == 0, "nothing is built"

    panel = page.locator("#nav_accordion").get_by_text("Data Import").first
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        panel.click()
    page.set_input_files("#data_import_multi_upload", [str(ups / HAMMING), str(ups / INFO)])
    page.wait_for_selector("#data_import_assign_1", timeout=30_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    assert rows.count() == 2
    for i in range(2):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()

    body = page.locator("body")
    expect(body).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    for n in (HAMMING, INFO):
        expect(body).to_contain_text(n)
    page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    # the plots draw: no error in their place
    page.locator(GROUP).first.click()
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(page.locator(".central-theater, body").first).not_to_contain_text("Traceback")
    assert page.locator("#home_recipe_waiting_data").count() == 0
    # the quiet page can come before the picture is put in its place (full run 2026-12-15: count 0 at once), so the picture is awaited, not counted at once
    try:
        page.wait_for_selector(".shiny-plot-output img, .shiny-image-output img", timeout=OPENING_WAIT_MS)
    except Exception:
        pass
    assert page.locator(".shiny-plot-output img, .shiny-image-output img").count() >= 1, "a plot is drawn"
    errors = page.locator(".shiny-output-error")
    assert errors.count() == 0, [errors.nth(i).inner_text()[:200] for i in range(errors.count())]
    # the session folder holds the two copies (W4a)
    copies = sorted(p.name for p in (app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/data/*"))
    assert len(copies) == 2, copies
    # the user's own files are untouched
    assert before == {n: (SMALL / n).stat().st_mtime_ns for n in (HAMMING, INFO)}
