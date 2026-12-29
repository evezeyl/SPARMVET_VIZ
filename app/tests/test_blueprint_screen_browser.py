"""BLUEPRINT screen, slice BP-S18, in a browser (qa app features): the goal of D-1366 as the user does it.

She starts a recipe from her data files, sees the input fields and changes a column type, adds a plot so that a table can be shown, adds a step, undoes it, and sees the check line
and the recipe text change with each. The screen is mounted alone (`blueprint_screen_app.py`).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_screen_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 8.1, 8.2, 14.2)
# @end_deps
"""
import os
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

ISOLATES = "isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-{i % 28 + 1:02d}\t{i * 0.5}\tA{i}\n" for i in range(1, 21))
FOLDER = own_run_folder("blueprint_state")      # one name for every module that starts a BLUEPRINT test app: they run one after the other and all set the same environment value
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


@pytest.fixture(scope="module")
def bp_page(browser, screen_app, tmp_path_factory):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new")
    data = tmp_path_factory.mktemp("bpdata") / "isolates.tsv"
    data.write_text(ISOLATES, encoding="utf-8")
    page.data_file = data
    yield page
    page.close()


def test_start_from_a_data_file_and_see_the_fields(bp_page: Page):
    page = bp_page
    page.click("#bp-start_new")
    _wait(page)
    page.fill("#bp-new_id", "iso")
    page.set_input_files("#bp-data_files", str(page.data_file))
    expect(page.locator("text=isolates.tsv").first).to_be_visible(timeout=15000)
    page.select_option("#bp-idcol_isolates_tsv", "isolate")
    page.select_option("#bp-kind_isolates_tsv", "data")
    page.click("#bp-create_session")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)      # creating the session reads and checks the files: slow on a busy machine
    page.click("button:has-text('Fields')")
    _wait(page)
    expect(page.locator("#bp-fields_table")).to_contain_text("weight")
    expect(page.locator("#bp-fields_table")).to_contain_text("isolate")


def test_a_type_is_changed_and_undone(bp_page: Page):
    page = bp_page
    select = page.locator("#bp-fields_table select[aria-label='Type of code']")
    before = select.input_value()
    page.select_option("#bp-fields_table select[aria-label='Type of code']", "Categorical")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Set the type of code", timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=30000)
    expect(page.locator("#bp-fields_table select[aria-label='Type of code']")).to_have_value(before, timeout=30000)


def test_a_date_type_shows_a_format_box_and_the_problem_goes_when_it_is_written(bp_page: Page):
    """Item 409: choosing a date type asks for its format; the app guesses none. The change is undone so the next tests see the same recipe."""
    page = bp_page
    box = page.locator("#bp-fields_table input[aria-label='Format of code']")
    expect(box).to_have_count(0)
    page.select_option("#bp-fields_table select[aria-label='Type of code']", "Date")
    _wait(page)
    expect(box).to_have_value("")
    expect(page.locator("#bp-check_line")).to_contain_text("1 error", timeout=30000)
    box.fill("%d/%m/%Y")
    box.press("Tab")
    _wait(page)
    expect(box).to_have_value("%d/%m/%Y")
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)
    for _ in range(2):
        page.click("#bp-undo")
        _wait(page)
    expect(box).to_have_count(0)


def test_the_button_recipe_opens_the_recipe_text_of_the_draft(bp_page: Page):
    """Items 638, 639: the line of the recipe in use; in BLUEPRINT the recipe is the tab "Recipe text"."""
    page = bp_page
    page.click("#bp-show_recipe")
    _wait(page)
    expect(page.locator("#bp-recipe_text")).to_be_visible(timeout=15000)
    expect(page.locator("#bp-recipe_text")).to_contain_text("id: iso")
    page.get_by_role("tab", name="Table").click()
    _wait(page)


def test_a_table_is_shown_before_any_plot_and_a_new_plot_is_added(bp_page: Page):
    page = bp_page
    page.click("button:has-text('Tier 1')")
    _wait(page)
    expect(page.locator("#bp-table_line")).to_contain_text("20 rows")      # no plot yet: the preview still shows the table (design 4)
    page.click("button:has-text('New plot')")
    page.fill("#bp-br_id", "p1")
    page.fill("#bp-br_label", "First plot")
    page.click("#bp-branch_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("plot", timeout=30000)
    page.click("button:has-text('Tier 1')")
    _wait(page)
    expect(page.locator("#bp-table_line")).to_contain_text("20 rows", timeout=30000)


def test_a_step_is_added_shown_and_undone(bp_page: Page):
    page = bp_page
    page.click("button:has-text('Tier 1')")
    _wait(page)
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_head")
    _wait(page)
    page.fill("#bp-sp_n", "5")
    page.click("#bp-step_save")
    _wait(page)
    expect(page.locator(".spv-bp-step")).to_contain_text("polars_head", timeout=30000)
    expect(page.locator("#bp-table_line")).to_contain_text("5 rows", timeout=30000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator(".spv-bp-step")).to_have_count(0, timeout=30000)
    expect(page.locator("#bp-table_line")).to_contain_text("20 rows", timeout=30000)


def test_the_recipe_text_is_read_only_without_the_flag(bp_page: Page):
    page = bp_page
    page.click("a[data-value='Recipe text']")
    _wait(page)
    expect(page.locator("#bp-recipe_text")).to_contain_text("iso")
    assert page.locator(".spv-bp-textbox textarea").count() == 0


def test_import_a_recipe_and_a_shared_file_is_asked_before_it_changes_two_places(bp_page: Page):
    page = bp_page
    page.click("#bp-import_recipe")
    _wait(page)
    page.fill("#bp-import_path", str(Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=30000)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=30000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=30000)      # the tree of the imported recipe, not the one of the session before
    page.click(".spv-bp-node:has-text('Fields') >> nth=0", timeout=30000)
    expect(page.locator(".spv-bp-chosen")).to_contain_text("Fields", timeout=30000)
    _wait(page)
    page.locator("#bp-fields_table select").first.select_option("String")
    _wait(page)
    expect(page.locator("#bp-shared_text")).to_contain_text("would change all of them", timeout=30000)
    expect(page.locator("#bp-shared_own")).to_be_visible()
    page.click("#bp-shared_cancel")
    _wait(page)
    expect(page.locator("#bp-shared_text")).to_have_count(0)
    expect(page.locator("#bp-message_text")).to_contain_text("Nothing was changed")


def test_export_for_home_writes_the_folder_with_the_unchanged_id_and_export_session_writes_a_zip(bp_page: Page, tmp_path):
    """D-1382: the date is in the folder name only, so the demo recipe, whose dated id broke HOME's length rule, is exported. The session export keeps the work."""
    page = bp_page
    page.click("#bp-export_home_open")
    _wait(page)
    expect(page.locator("#bp-export_box")).to_contain_text("The recipe id stays 1_test_data_ST22_dummy")
    out = tmp_path / "for_home"
    page.fill("#bp-export_home_target", str(out))
    page.click("#bp-export_home_do")      # the whole recipe is run first (items 668, 669): minutes on a loaded computer
    expect(page.locator("#bp-message_text")).to_contain_text("HOME would open this recipe", timeout=300000)
    expect(page.locator("#bp-export_run")).to_contain_text("figures drawn")
    _wait(page)
    folders = [p for p in out.iterdir() if p.is_dir()]
    assert len(folders) == 1 and folders[0].name.startswith("1_test_data_ST22_dummy_20")
    assert (folders[0] / "1_test_data_ST22_dummy.yaml").is_file()
    page.click("#bp-export_home_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("already there", timeout=60000)
    page.click("#bp-export_session_open")
    _wait(page)
    expect(page.locator("#bp-export_box")).to_contain_text("Write the zip file into", timeout=30000)      # the session box, not still the box for HOME
    zips = tmp_path / "zips"
    expect(page.locator("#bp-export_session_target")).not_to_have_value(str(out))          # its own box: never pre-filled with HOME's folder
    page.fill("#bp-export_session_target", str(zips))
    page.click("#bp-export_session_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Session exported to", timeout=30000)
    for _ in range(50):                                                    # the file is on disk when the message is shown; poll rather than read once
        if list(zips.glob("*.zip")):
            break
        page.wait_for_timeout(100)
    assert len(list(zips.glob("*.zip"))) == 1, [p.name for p in zips.iterdir()] if zips.exists() else "no folder"
    page.click("#bp-export_close")
    _wait(page)
    expect(page.locator("#bp-export_box")).to_have_count(0)
