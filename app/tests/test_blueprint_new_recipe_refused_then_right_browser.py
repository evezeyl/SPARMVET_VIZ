"""BLUEPRINT, "New recipe from data files": a refused file first, then the right files, with no page refresh (Eve's report 349), in a browser (qa app features).

The first upload is a `.csv` (refused by its name); the second is three `.tsv` files. The second upload must be taken as if the first had not happened: the three files are shown with
their tables and the refusal line of the first upload is gone. The files are made up in the test.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_new_recipe_refused_then_right_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py, app/blueprint/new_recipe_flow.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.conftest import own_run_folder

FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


@pytest.fixture()
def files(tmp_path):
    (tmp_path / "amr.csv").write_text("sample;gene\ns1;a\n", encoding="cp1252")
    (tmp_path / "amr.tsv").write_text("sample\tgene\ns1\ta\ns2\tb\n", encoding="utf-8")
    (tmp_path / "metadata.tsv").write_text("sample\tcountry\ns1\tNO\ns2\tSE\n", encoding="utf-8")
    (tmp_path / "lookup.tsv").write_text("gene\tclass\na\tx\nb\ty\n", encoding="utf-8")
    return tmp_path


def test_a_refused_file_then_the_right_files_are_taken_without_a_refresh(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        page.goto(screen_app.url)
        page.wait_for_selector("#bp-start_new")
        page.click("#bp-start_new")
        _wait(page)
        page.set_input_files("#bp-data_files", str(files / "amr.csv"))
        _wait(page)
        expect(page.locator("#bp-message_text")).to_contain_text("tab-separated")
        page.set_input_files("#bp-data_files", [str(files / n) for n in ("amr.tsv", "metadata.tsv", "lookup.tsv")])
        _wait(page)
        for n in ("amr.tsv", "metadata.tsv", "lookup.tsv"):
            expect(page.locator(".spv-bp-filecard", has_text=n)).to_have_count(1, timeout=15000)
        expect(page.locator("#bp-message_text")).to_contain_text("Files taken: amr.tsv, metadata.tsv, lookup.tsv")
        expect(page.locator("#bp-message_text")).not_to_contain_text("comma-separated")      # the refusal of the first upload is replaced, not left on the screen
    finally:
        page.close()
