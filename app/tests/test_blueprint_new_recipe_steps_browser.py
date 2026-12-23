"""BLUEPRINT, "New recipe from data files", the step by step way (Eve's answer 350, 2026-12-23), in a browser (qa app features).

The first screen asks only the table id, the id column and the kind of each table (no join); a popup shows the first 20 rows as read and the proposed type of each column; the recipe is
made with the tables only and one line says that the metadata needs its join next. The files are made up in the test.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_new_recipe_steps_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py, app/blueprint/new_recipe_flow.py, app/blueprint/words.py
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
    (tmp_path / "amr.tsv").write_text("sample\tgene\tidentity\n" + "".join(f"{i:03d}\tg{i % 3}\t{90 + i % 10}\n" for i in range(1, 26)), encoding="utf-8")
    (tmp_path / "metadata.tsv").write_text("sample\tcountry\n" + "".join(f"{i:03d}\tNO\n" for i in range(1, 26)), encoding="utf-8")
    (tmp_path / "lookup.tsv").write_text("gene\tclass\ng0\tx\ng1\ty\ng2\tz\n", encoding="utf-8")
    return tmp_path


def test_the_first_screen_has_no_join_a_popup_previews_the_data_and_the_recipe_is_made_with_the_tables_only(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        page.goto(screen_app.url)
        page.wait_for_selector("#bp-start_new")
        page.click("#bp-start_new")
        _wait(page)
        page.fill("#bp-new_id", "steps")
        page.set_input_files("#bp-data_files", [str(files / n) for n in ("amr.tsv", "metadata.tsv", "lookup.tsv")])
        for n in ("amr.tsv", "metadata.tsv", "lookup.tsv"):
            expect(page.locator(".spv-bp-filecard", has_text=n)).to_have_count(1, timeout=15000)
        # the first screen asks the table id, the id column and the kind: no join, no "which table is the metadata", no type table
        assert page.locator("[id^='bp-jwith_'], [id^='bp-jleft_'], [id^='bp-jhow_'], #bp-meta_table, #bp-join_choices").count() == 0
        assert page.locator(".spv-bp-filecard").count() == 3
        for key in ("amr_tsv", "metadata_tsv", "lookup_tsv"):
            for control in ("tid", "idcol", "kind", "preview"):
                assert page.locator(f"#bp-{control}_{key}").count() == 1, (control, key)
        assert page.locator(".spv-bp-filecard select[id^='bp-type_']").count() == 0
        # the popup: the first 20 rows as read (the leading zeros kept) and the proposed type of each column
        page.click("#bp-preview_amr_tsv")
        modal = page.locator("#new_recipe_preview")
        expect(modal).to_be_visible(timeout=15000)
        expect(modal).to_contain_text("The first 20 of 25 rows")
        expect(modal.locator("tbody tr")).to_have_count(20)
        expect(modal.locator("tbody tr").first).to_contain_text("001")
        expect(modal.locator("thead")).to_contain_text("identity")
        expect(modal.locator("thead")).to_contain_text("Int64")
        page.click(".modal-footer button")
        expect(modal).to_have_count(0, timeout=10000)
        # a second click on another file opens that file's popup
        page.click("#bp-preview_lookup_tsv")
        expect(page.locator("#new_recipe_preview")).to_contain_text("All 3 rows", timeout=15000)
        page.click(".modal-footer button")
        expect(page.locator("#new_recipe_preview")).to_have_count(0, timeout=10000)
        # the choices, then the recipe with the tables only
        page.select_option("#bp-idcol_amr_tsv", "sample")
        page.select_option("#bp-idcol_metadata_tsv", "sample")
        page.select_option("#bp-kind_metadata_tsv", "metadata")
        page.select_option("#bp-idcol_lookup_tsv", "__none__")
        page.select_option("#bp-kind_lookup_tsv", "additional")
        page.click("#bp-create_session")
        _wait(page)
        expect(page.locator("#bp-message_text")).to_contain_text("New join", timeout=30000)
        expect(page.locator("#bp-message_text")).to_contain_text("metadata table needs its join")
        tree = page.locator(".spv-bp-tree")
        expect(tree).to_contain_text("amr")
        expect(tree).to_contain_text("lookup")
        expect(tree).to_contain_text("metadata_schema")
    finally:
        page.close()


def test_the_grey_text_of_the_top_banner_is_on_a_new_line_under_the_title(browser, screen_app):
    page = browser.new_page()
    try:
        page.goto(screen_app.url)
        page.wait_for_selector(".spv-bp-titles")
        title = page.locator(".spv-bp-titles .spv-bp-title").bounding_box()
        sub = page.locator(".spv-bp-titles .spv-bp-sub").bounding_box()
        assert sub["y"] >= title["y"] + title["height"] - 1, (title, sub)      # the grey text starts below the title, not beside it
        assert sub["x"] <= title["x"] + 2
    finally:
        page.close()
