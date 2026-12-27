"""A file that waits for its table in Data Import keeps the table picked for it over a visit to another user space, and only that file does (HOME-RETURN-STATE, D-0938).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_data_import_return_browser.py -q

# @deps
# consumes: app/handlers/data_import_handlers.py, app/modules/home_return.py, app/src/www/return_state.js
# @end_deps
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_shiny_data_import import OWN_FILE, _open_data_import
from app.tests.test_shiny_smoke import _choose_recipe, _wait_shiny

# the Apply step makes a session
pytestmark = pytest.mark.usefixtures("no_stored_sessions")

PICK = "#data_import_assign_0"


def _file(tmp_path: Path, name: str) -> str:
    path = tmp_path / name
    path.write_text("sample_id\tvalue\nS1\t1\n")
    return str(path)


def _upload(page: Page, tmp_path: Path, name: str) -> None:
    page.set_input_files("#data_import_multi_upload", _file(tmp_path, name))
    expect(page.locator("#data_import_assignment_ui")).to_contain_text(name, timeout=30_000)
    _wait_shiny(page)


def _visit_and_return(page: Page) -> None:
    for space in ("Gallery", "Home"):
        page.locator("#sidebar_nav").get_by_text(space).first.click()
        _wait_shiny(page, 120_000)
        page.wait_for_timeout(2_000)
    expect(page.locator("#data_import_multi_upload")).to_be_attached(timeout=60_000)


def test_the_picked_table_stays_over_a_visit_and_only_for_the_file_it_was_picked_for(page: Page, shiny_app: ShinyAppProc, tmp_path):
    _open_data_import(page, shiny_app.url)
    _upload(page, tmp_path, "first.tsv")
    page.select_option(PICK, "metadata_schema")
    _wait_shiny(page)

    _visit_and_return(page)
    expect(page.locator(PICK)).to_have_value("metadata_schema", timeout=30_000)
    assert page.evaluate("() => Shiny.shinyapp.$inputValues['data_import_assign_0']") == "metadata_schema"

    # another file in the same place of the list is not given the table picked for the first one, before or after a visit
    _upload(page, tmp_path, "second.tsv")
    expect(page.locator("#data_import_assignment_ui")).not_to_contain_text("first.tsv")
    expect(page.locator(PICK)).to_have_value("")
    _visit_and_return(page)
    expect(page.locator(PICK)).to_have_value("", timeout=30_000)

    # after Apply nothing waits: no control, no pick, and the same file uploaded again is not given the old pick
    update = tmp_path / "metadata_update.tsv"
    update.write_text("\n".join(OWN_FILE.read_text().splitlines()[:-1]) + "\n")  # not the content the app reads now, which Apply refuses
    page.set_input_files("#data_import_multi_upload", str(update))
    expect(page.locator("#data_import_assignment_ui")).to_contain_text(update.name, timeout=30_000)
    _wait_shiny(page)
    page.select_option(PICK, "metadata_schema")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator(PICK)).to_have_count(0, timeout=120_000)
    _wait_shiny(page, 180_000)
    _visit_and_return(page)
    expect(page.locator(PICK)).to_have_count(0, timeout=30_000)
    _upload(page, tmp_path, "first.tsv")
    expect(page.locator(PICK)).to_have_value("")

    # another data analysis recipe takes the waiting files and their picks, also after a visit
    page.select_option(PICK, "metadata_schema")
    _wait_shiny(page)
    _choose_recipe(page, "figshare_integration")
    _wait_shiny(page, 180_000)
    _visit_and_return(page)
    expect(page.locator(PICK)).to_have_count(0, timeout=30_000)
