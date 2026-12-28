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


# Bootstrap ignores a click on Close while the popup fades in. The page marks each popup when it has finished opening; the mark stays, so a wait that starts late still sees it.
_MARK_OPENED = "document.addEventListener('shown.bs.modal', e => e.target.setAttribute('data-test-opened', '1'), true);"


def _close_popup(page: Page) -> None:
    page.wait_for_selector(".modal[data-test-opened]", timeout=30000)
    page.click(".modal-footer button")


@pytest.fixture()
def files(tmp_path):
    (tmp_path / "amr.tsv").write_text("sample\tgene\tidentity\n" + "".join(f"{i:03d}\tg{i % 3}\t{90 + i % 10}\n" for i in range(1, 26)), encoding="utf-8")
    (tmp_path / "metadata.tsv").write_text("sample\tcountry\n" + "".join(f"{i:03d}\tNO\n" for i in range(1, 26)), encoding="utf-8")
    (tmp_path / "lookup.tsv").write_text("gene\tclass\ng0\tx\ng1\ty\ng2\tz\n", encoding="utf-8")
    return tmp_path


def test_the_first_screen_has_no_join_a_popup_previews_the_data_and_the_recipe_is_made_with_the_tables_only(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.add_init_script(_MARK_OPENED)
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
        _close_popup(page)
        expect(modal).to_have_count(0, timeout=10000)
        # a second click on another file opens that file's popup
        page.click("#bp-preview_lookup_tsv")
        expect(page.locator("#new_recipe_preview")).to_contain_text("All 3 rows", timeout=15000)
        _close_popup(page)
        expect(page.locator("#new_recipe_preview")).to_have_count(0, timeout=10000)
        # the choices, then the recipe with the tables only
        page.select_option("#bp-idcol_amr_tsv", "sample")
        page.select_option("#bp-kind_amr_tsv", "data")
        page.select_option("#bp-idcol_metadata_tsv", "sample")
        page.select_option("#bp-kind_metadata_tsv", "metadata")
        page.select_option("#bp-idcol_lookup_tsv", "__none__")
        page.select_option("#bp-kind_lookup_tsv", "additional")
        page.click("#bp-create_session")
        _wait(page)
        expect(page.locator("#bp-next_step_text")).to_contain_text("New join", timeout=30000)
        expect(page.locator("#bp-next_step_text")).to_contain_text("metadata table is not joined yet")
        tree = page.locator(".spv-bp-tree")
        expect(tree).to_contain_text("amr")
        expect(tree).to_contain_text("lookup")
        expect(tree).to_contain_text("metadata_schema")
    finally:
        page.close()


def _new_recipe(page: Page, app, recipe_id: str) -> None:
    page.goto(app.url)
    page.wait_for_selector("#bp-start_new")
    page.click("#bp-start_new")
    _wait(page)
    page.fill("#bp-new_id", recipe_id)


def _give(page: Page, files, *names: str) -> None:
    page.set_input_files("#bp-data_files", [str(files / n) for n in names])
    for n in names:
        expect(page.locator(".spv-bp-filecard", has=page.locator("strong", has_text=n))).to_have_count(1, timeout=15000)
    _wait(page)


def test_a_file_added_later_or_given_again_keeps_the_choices_already_made_and_no_kind_is_assumed(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        _new_recipe(page, screen_app, "kept")
        _give(page, files, "amr.tsv", "metadata.tsv")
        expect(page.locator("#bp-kind_amr_tsv")).to_have_value("")      # no kind is chosen for her
        page.fill("#bp-tid_amr_tsv", "resfinder")
        page.select_option("#bp-idcol_metadata_tsv", "sample")
        page.select_option("#bp-kind_metadata_tsv", "metadata")
        _wait(page)
        _give(page, files, "lookup.tsv")

        def unchanged():
            expect(page.locator("#bp-tid_amr_tsv")).to_have_value("resfinder")
            expect(page.locator("#bp-idcol_amr_tsv")).to_have_value("")
            expect(page.locator("#bp-kind_amr_tsv")).to_have_value("")
            expect(page.locator("#bp-idcol_metadata_tsv")).to_have_value("sample")
            expect(page.locator("#bp-kind_metadata_tsv")).to_have_value("metadata")

        unchanged()
        expect(page.locator("#bp-idcol_lookup_tsv")).to_have_value("")
        expect(page.locator("#bp-kind_lookup_tsv")).to_have_value("")
        page.select_option("#bp-idcol_lookup_tsv", "__none__")
        _wait(page)
        _give(page, files, "amr.tsv")      # the same file again
        unchanged()
        expect(page.locator("#bp-idcol_lookup_tsv")).to_have_value("__none__")
        # Create is refused while a kind is not chosen, and the sentence names the file
        page.select_option("#bp-idcol_amr_tsv", "sample")
        page.click("#bp-create_session")
        _wait(page)
        expect(page.locator("#bp-message_text")).to_contain_text("Say what kind of table amr.tsv is")
        expect(page.locator("#bp-create_session")).to_be_visible()
        # a new recipe starts empty, also for a file of the same name
        page.click("#bp-cancel_new")
        _wait(page)
        page.click("#bp-start_new")
        _wait(page)
        _give(page, files, "amr.tsv")
        expect(page.locator("#bp-tid_amr_tsv")).to_have_value("amr")
        expect(page.locator("#bp-idcol_amr_tsv")).to_have_value("")
    finally:
        page.close()


def test_two_files_that_give_one_table_id_are_both_shown_and_the_user_can_solve_it_there(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    for name in ("a-b.tsv", "a_b.tsv"):
        (files / name).write_text("sample\tn\ns1\t1\n", encoding="utf-8")
    page = browser.new_page()
    try:
        _new_recipe(page, screen_app, "clash")
        _give(page, files, "a-b.tsv", "a_b.tsv")
        cards = page.locator(".spv-bp-filecard")
        expect(cards).to_have_count(2)
        expect(page.locator(".spv-bp-filecard [role=alert]", has_text="given to a-b.tsv and a_b.tsv")).to_have_count(2, timeout=15000)
        _give(page, files, "lookup.tsv")      # a later file is taken and shown
        expect(cards).to_have_count(3)
        for i in (0, 1):
            cards.nth(i).locator("select[id^='bp-idcol_']").select_option("sample")
            cards.nth(i).locator("select[id^='bp-kind_']").select_option("data")
        cards.nth(2).locator("select[id^='bp-idcol_']").select_option("__none__")
        cards.nth(2).locator("select[id^='bp-kind_']").select_option("additional")
        page.click("#bp-create_session")
        _wait(page)
        expect(page.locator("#bp-message_text")).to_contain_text("both give the table id 'a_b'")
        cards.nth(1).locator("input[type=text]").fill("a_b_second")
        expect(page.locator(".spv-bp-filecard [role=alert]")).to_have_count(0, timeout=15000)
        page.click("#bp-create_session")
        expect(page.locator(".spv-bp-tree")).to_contain_text("a_b_second", timeout=30000)
    finally:
        page.close()


def test_the_preview_shows_text_for_the_column_chosen_as_the_id(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        (files / "nums.tsv").write_text("sample\tn\n1\t5\n2\t6\n", encoding="utf-8")
        page.add_init_script(_MARK_OPENED)
        _new_recipe(page, screen_app, "types")
        _give(page, files, "nums.tsv")
        head = page.locator("#new_recipe_preview thead th").first
        for chosen, shown in (("", "Int64"), ("sample", "String"), ("__none__", "Int64")):      # changed after the popup was opened once: the next one says the new thing
            page.select_option("#bp-idcol_nums_tsv", chosen)
            _wait(page)
            page.click("#bp-preview_nums_tsv")
            expect(head).to_contain_text(shown, timeout=15000)
            _close_popup(page)
            expect(page.locator("#new_recipe_preview")).to_have_count(0, timeout=10000)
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


def test_the_line_about_the_metadata_names_the_whole_next_step_as_the_screen_has_it_and_stays_until_it_is_done(browser, screen_app, files):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        _new_recipe(page, screen_app, "joined")
        _give(page, files, "amr.tsv", "metadata.tsv")
        for key, kind in (("amr_tsv", "data"), ("metadata_tsv", "metadata")):
            page.select_option(f"#bp-idcol_{key}", "sample")
            page.select_option(f"#bp-kind_{key}", kind)
        page.click("#bp-create_session")
        line = page.locator("#bp-next_step_text")
        expect(line).to_contain_text("not joined yet", timeout=30000)
        # 1) "Recipe parts", "Tier 1" under the data table
        page.locator("button[onclick*='tier:schema:amr:tier1']").first.click()
        _wait(page)
        expect(line).to_be_visible()      # another message does not take it away
        # 2) "New join"
        page.locator("#bp-right_view button", has_text="New join").click()
        _wait(page)
        page.fill("#bp-br_id", "amr_meta")
        page.fill("#bp-br_label", "AMR with metadata")
        page.click("#bp-br_with + div .selectize-input, #bp-br_with-selectized")
        page.locator(".selectize-dropdown-content .option", has_text="metadata_schema").click()
        page.keyboard.press("Escape")
        page.click("#bp-branch_do")
        _wait(page)
        expect(line).to_contain_text("not joined yet")      # the join is there and has no step yet
        # 3) its Tier 1, "+ Add a step here", a join step
        page.locator("button[onclick*='tier:join:amr_meta:tier1']").first.click()
        _wait(page)
        page.click("#bp-add_open")
        _wait(page)
        page.select_option("#bp-step_action", "polars_join")
        _wait(page)
        # the fields are called what the line says
        page.select_option("#bp-sp_right_ingredient", "metadata_schema")
        page.click("#bp-sp_on + .selectize-control .selectize-input")      # the columns of the data table are offered
        page.locator("#bp-sp_on + .selectize-control .option[data-value='sample']").click()
        page.keyboard.press("Escape")
        page.select_option("#bp-sp_how", "left")
        page.select_option("#bp-sp_maintain_order", "left_right")
        page.click("#bp-step_save")
        expect(line).to_have_count(0, timeout=30000)      # done: the line goes
        expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)
    finally:
        page.close()


def test_no_id_column_is_not_offered_once_the_table_is_said_to_be_the_metadata(browser, screen_app, files):
    """A choice made before the kind goes back to "Choose...": the recipe check would refuse a metadata table without an id column."""
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        _new_recipe(page, screen_app, "noid")
        _give(page, files, "metadata.tsv")
        select = page.locator("#bp-idcol_metadata_tsv")
        page.select_option("#bp-idcol_metadata_tsv", "__none__")
        page.select_option("#bp-kind_metadata_tsv", "metadata")
        expect(select.locator("option[value='__none__']")).to_have_count(0, timeout=15000)
        expect(select).to_have_value("")
        expect(page.locator(".spv-bp-filecard")).to_contain_text("The metadata needs a column that holds the id of each row")
        page.click("#bp-create_session")
        _wait(page)
        expect(page.locator(".spv-bp-filecard")).to_have_count(1)                  # nothing was made
        page.select_option("#bp-kind_metadata_tsv", "data")
        expect(select.locator("option[value='__none__']")).to_have_count(1, timeout=15000)
    finally:
        page.close()


def test_an_id_column_with_empty_cells_is_said_before_create_with_the_number(browser, screen_app, tmp_path):
    (tmp_path / "gaps.tsv").write_text("sample\tvalue\n001\t1\n\t2\n\t3\n004\t4\n", encoding="utf-8")
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    try:
        _new_recipe(page, screen_app, "gaps")
        _give(page, tmp_path, "gaps.tsv")
        line = page.locator("#bp-noid_gaps_tsv")
        expect(line).to_have_text("")
        page.select_option("#bp-idcol_gaps_tsv", "sample")
        expect(line).to_contain_text("2 lines have no id in the column 'sample'", timeout=15000)
        page.select_option("#bp-idcol_gaps_tsv", "value")
        expect(line).to_have_text("", timeout=15000)
    finally:
        page.close()
