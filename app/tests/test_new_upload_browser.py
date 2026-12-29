"""A new upload replaces the former file (item 471), in a real browser: "Prepare and check files", Anonymise, Dummy data and the table chosen in HOME's Data Import.

The app empties a file box after each upload, so the same path chosen again (a file corrected on disk) reaches the server; these tests choose files that way.

# @deps
# consumes: app/testlab/screen.py, app/testlab/model.py, app/handlers/test_lab_handlers.py, app/handlers/data_import_handlers.py, app/tests/testlab_screen_app.py
# @end_deps
"""
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture
from shiny.run import ShinyAppProc

from app.testlab import words
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.example_data_page import answer
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_app, _wait_shiny

ROOT = Path(__file__).resolve().parents[2]
tl = create_app_fixture(str(ROOT / "app" / "tests" / "testlab_screen_app.py"), scope="module")
ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the HOME test answers the question by hand
RECIPE = "1_test_data_ST22_dummy"


def _write(folder: Path, name: str, text: str) -> Path:
    folder.mkdir(exist_ok=True)
    path = folder / name
    path.write_text(text)
    return path


def _pick(page: Page, box: str, *paths) -> None:
    page.set_input_files(box, [str(p) for p in paths])
    _wait_shiny(page)


def test_prepare_takes_the_newest_file_of_a_name_and_refuses_two_at_once(page: Page, tl: ShinyAppProc, tmp_path):
    first = _write(tmp_path / "a", "data.tsv", "id\tv\nS1\t1\n")
    page.goto(tl.url)
    page.wait_for_selector("#tl-files", state="attached", timeout=60_000)
    _pick(page, "#tl-files", first)
    message, cards = page.locator("#tl-message_line"), page.locator("#tl-files_view")
    expect(message).to_contain_text("Added 1 file.")

    _write(tmp_path / "a", "data.tsv", "id;newcol\nS1;1\n")      # the same path, corrected on disk
    _pick(page, "#tl-files", first)
    expect(message).to_contain_text("data.tsv replaced by the new file.")
    expect(cards).to_contain_text("columns split by a semicolon")

    other = _write(tmp_path / "b", "data.tsv", "id,third\nS2,2\n")      # another folder, the same name
    _pick(page, "#tl-files", other)
    expect(message).to_contain_text("data.tsv replaced by the new file.")
    expect(cards).to_contain_text("columns split by a comma")

    _pick(page, "#tl-files", _write(tmp_path / "c", "data.tsv", "id\tq\nS1\t1\n"), other)
    expect(message).to_contain_text(words.same_name_in_one_pick("data.tsv"))
    expect(cards).to_contain_text("columns split by a comma")      # neither of the two was taken


def _open_tool(page: Page, app: ShinyAppProc, tool: str, box: str) -> None:
    # HOME opens its default recipe first, and the app answers nobody until that is over (current limit, D-1433): wait for it
    _open_app(page, app.url)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=120_000)
    _wait_shiny(page, timeout=120_000)
    page.locator("#nav_sidebar").get_by_role("button", name=tool, exact=True).click()
    page.wait_for_selector(box, state="attached", timeout=60_000)


def _gives_no_file(page: Page, url: str) -> None:
    """The server answers with an error and no file: nothing for the browser to save, not even an empty file."""
    answer = page.request.get(url)
    assert answer.status == 500, f"status {answer.status} and {len(answer.body())} bytes for a download that no longer matches the settings"
    assert "content-disposition" not in answer.headers, answer.headers
    with page.expect_download() as clicked:
        page.evaluate("u => { const a = document.createElement('a'); a.href = u; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); }", url)
    assert clicked.value.failure(), "the browser saved a file for a refused download"


@pytest.mark.parametrize("tool, box, run, status, button, columns", [
    ("Anonymise", "#tl_anon_file", "#tl_anon_run", "#tl_anon_status_ui", "#tl_anon_download", "#tl_anon_columns_ui"),
    ("Dummy data", "#tl_dummy_files", "#tl_dummy_generate", "#tl_dummy_status_ui", "#tl_dummy_download", "#tl_dummy_options_ui"),
])
def test_a_new_file_takes_away_the_result_of_the_former_one(page: Page, shiny_app: ShinyAppProc, tmp_path, tool, box, run, status, button, columns):
    path = _write(tmp_path / "a", "data.tsv", "sample\tv\nS1\t1\n")
    _open_tool(page, shiny_app, tool, box)
    _pick(page, box, path)
    expect(page.locator(columns)).to_contain_text("sample", timeout=60_000)      # the upload is done and read
    page.click(run)
    expect(page.locator(button)).to_be_visible(timeout=60_000)
    _wait_shiny(page)
    expect(page.locator(button)).to_have_attribute("href", re.compile("/download/"))      # the address is set after the button appears
    url = page.locator(button).evaluate("e => e.href")
    assert page.request.get(url).body().startswith(b"PK"), url

    _write(tmp_path / "a", "data.tsv", "isolate\tnew\nA1\t7\nA2\t8\n")      # the same path, corrected on disk; no click on the run button
    _pick(page, box, path)
    expect(page.locator(columns)).to_contain_text("isolate", timeout=60_000)

    expect(page.get_by_text(words.CHANGED_RUN_AGAIN)).to_have_count(1)
    expect(page.locator(button)).to_have_count(0)
    expect(page.locator(status)).to_have_text("")
    if tool == "Anonymise":
        expect(page.locator("#tl_anon_preview_table")).not_to_contain_text("ANON")
    _gives_no_file(page, url)      # the link of the former result

    page.click(run)
    expect(page.locator(button)).to_be_visible(timeout=60_000)
    expect(page.get_by_text(words.CHANGED_RUN_AGAIN)).to_have_count(0)


@pytest.mark.usefixtures("no_stored_sessions")
def test_data_import_keeps_the_table_chosen_for_a_file_given_again(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from utils.example_data import read_example_data
    source = read_example_data(ROOT / "testing" / "recipes" / f"{RECIPE}.data.yaml", RECIPE).entries["ResFinder"].path
    path = _write(tmp_path / "a", "again_ResFinder.tsv", source.read_text())
    page.goto(shiny_app.url)
    page.wait_for_selector("#data_analysis_recipe_id", timeout=OPENING_WAIT_MS)
    page.locator("#data_analysis_recipe_id").select_option("")
    _wait_shiny(page, OPENING_WAIT_MS)
    _choose_recipe(page, RECIPE)
    answer(page, "continue")
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    _pick(page, "#data_import_multi_upload", path)
    page.wait_for_selector("#data_import_assign_0", timeout=30_000)
    page.select_option("#data_import_assign_0", "ResFinder")
    _wait_shiny(page)

    other = _write(tmp_path / "b", "new_file.tsv", source.read_text())
    _pick(page, "#data_import_multi_upload", path, other)

    expect(page.locator("#data_import_assign_1")).to_have_value("", timeout=30_000)      # a file that was not there has no table
    expect(page.locator("#data_import_assign_0")).to_have_value("ResFinder")
