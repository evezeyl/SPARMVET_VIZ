"""
The Source view stays readable when the data of a first use moves from the view's intake folder to the session's own copies (the intake copy is
then removed): after a change of recipe, and after a Data Import upload, both made while "Source" had been viewed. The headless half is
`test_source_view_moved_file.py`.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_source_view_moved_file_browser.py -q
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_mode, wait_shiny
from app.tests.test_home_no_recipe_at_start_browser import _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

REPO = Path(__file__).resolve().parents[2]
FIRST, SECOND = "1_test_data_ST22_dummy", "3_test_no_joins"
MLST = REPO / "testing/data/1_test_data_ST22_dummy/test_data_MLST_results_20260307_105756.tsv"


@pytest.fixture
def app(tmp_path):
    """A new app with no session on disk (each case is a first use)."""
    user = tmp_path / "user"
    user.mkdir()
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep.pop("listed_data_analysis_recipes")             # the second recipe is not one of the demo's list
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp_path)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.tmp = tmp_path
        yield a


def _choose(page: Page, recipe: str) -> None:
    page.locator("#data_analysis_recipe_id").select_option(recipe)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.wait_for_selector("#data_view input[value=SRC]", state="attached", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _source(page: Page) -> None:
    set_mode(page, "exploration")
    page.locator("#data_view input[value=SRC]").check(force=True)
    wait_shiny(page, 30_000)


def _preview_reads(page: Page, column: str) -> None:
    preview = page.locator("#home_data_preview")
    expect(preview).to_contain_text(column, timeout=60_000)
    page.wait_for_timeout(3_000)          # the session is made after the first draw; the preview is drawn again from it
    wait_shiny(page, 60_000)
    text = preview.inner_text(timeout=30_000)
    assert "No such file" not in text and "session_intake" not in text, text[:600]
    assert column in text, text[:600]


def test_a_change_of_recipe_in_the_source_view(page: Page, app):
    _open_app(page, app.url)
    _choose(page, FIRST)
    _source(page)
    wait_shiny(page, 60_000)
    _choose(page, SECOND)
    _source(page)
    _preview_reads(page, "locus_1")


def test_an_upload_after_the_source_view(page: Page, app):
    _open_app(page, app.url)
    _choose(page, SECOND)
    _source(page)
    _preview_reads(page, "locus_1")
    short = app.tmp / "MLST_three_lines.tsv"
    short.write_text("".join(MLST.read_text().splitlines(keepends=True)[:3]))
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    page.set_input_files("#data_import_multi_upload", [str(short)])
    page.wait_for_selector("#data_import_assign_0", timeout=30_000)
    page.select_option("#data_import_assign_0", "MLST")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    page.get_by_role("button", name="Apply: start a new session").click()      # other main data than the session reads
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    _source(page)
    _preview_reads(page, "locus_1")
