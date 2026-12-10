"""The path "Replace it" -> upload -> assign -> Apply, in the browser (demo rehearsal of 2026-12-05, commit 233e8063). qa app features, one process.

What the design expects (stated before the run, D-0561; `ui_implementation_contract.md` section 9, "The example data of a template", and step 5 and 8 of the flow):
- (1) after "Replace it" and an upload of every table's file with each file assigned to its table, Apply opens the recipe: the group tabs appear, the progress line
  "Opening ..." is gone and no "Untitled_Collection" error is shown;
- (2) the assign list of every uploaded file offers every table of the recipe: the data tables, the metadata (`metadata_schema`) and the look-up table of
  `additional_datasets_schemas` (`APEC_STEC_virulence_genes` of the ST22 recipe, `testing/recipes/1_test_data_ST22_dummy.yaml:182`);
- (3) afterwards the file list of the Data Import panel names the uploaded file ("your upload '<name>', kept by the app") and no longer the example data of the template, and the notice
  says that the files were imported and kept and that the user's own files were not changed.
The files are copies, under the test's tmp folder, of the example files the template lists (small test data of the repository).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_data_import_replace_browser.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.example_data_page import QUESTION, answer
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand
pytestmark = pytest.mark.usefixtures("no_stored_sessions")

ROOT = Path(__file__).resolve().parents[2]
RECIPE = "1_test_data_ST22_dummy"
GROUP = ".nav-link:has-text('Quality Control')"
LOOKUP = "APEC_STEC_virulence_genes"


def _listed():
    from utils.example_data import read_example_data
    return read_example_data(ROOT / "testing" / "recipes" / f"{RECIPE}.data.yaml", RECIPE, base=ROOT).entries


def test_the_assign_list_offers_every_table_of_the_recipe_headless():
    """The dropdown reads the recipe's schemas (data, metadata, look-up), not the empty stand-in of an unopened recipe."""
    from app.shared.build import schemas_of
    from app.modules.orchestrator import load_data_analysis_recipe
    raw = load_data_analysis_recipe(ROOT / "testing" / "recipes" / f"{RECIPE}.yaml").raw
    schemas = schemas_of(raw)
    assert "metadata_schema" in schemas and LOOKUP in schemas and "ResFinder" in schemas
    assert set(schemas) == set(_listed()), "every table the template lists has a place in the list"


def test_replace_it_upload_assign_apply_opens_the_recipe(page: Page, shiny_app: ShinyAppProc, tmp_path):
    listed = _listed()
    uploads = {}
    for table, entry in listed.items():
        src = Path(entry.text) if Path(entry.text).is_absolute() else ROOT / entry.text
        dst = tmp_path / f"up_{table}.tsv"
        shutil.copyfile(src, dst)
        uploads[table] = dst

    _open_app(page, shiny_app.url)
    _choose_recipe(page, RECIPE)
    answer(page, "replace")
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=30_000)
    expect(page.locator(".accordion-item[data-value='Data Import'] .accordion-collapse.show")).to_have_count(1, timeout=15_000)

    names = list(uploads)
    page.set_input_files("#data_import_multi_upload", [str(uploads[t]) for t in names])
    page.wait_for_selector(f"#data_import_assign_{len(names) - 1}", timeout=30_000)

    # (2) every table is offered in every list
    offered = page.locator("#data_import_assign_0 option").evaluate_all("els => els.map(e => e.value).filter(v => v)")
    assert set(offered) == set(listed), sorted(set(listed) ^ set(offered))
    assert LOOKUP in offered and "metadata_schema" in offered

    # the file shown in the list of file i is the one of its upload: assign by the file name
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(rows.count()):
        label = rows.nth(i).locator("small").first.inner_text().strip()
        page.select_option(f"#data_import_assign_{i}", label[len("up_"):-len(".tsv")])
    _wait_shiny(page)
    page.locator("#data_import_apply").click()

    # (1) the recipe opens
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    body = page.locator("body")
    expect(body).not_to_contain_text("Untitled_Collection")
    assert page.locator("text=/Opening '.*': tables/").count() == 0, "the opening line is gone"

    # (3) the file list names the uploads, not the example data; the notice says the user's files were not changed
    files = page.locator("#data_import_files_ui")
    expect(files).to_contain_text("your upload 'up_ResFinder.tsv', kept by the app", timeout=30_000)
    expect(files).not_to_contain_text("example data of the template")
    expect(body).to_contain_text("your own files were not changed")


def test_after_continue_an_upload_replaces_the_example_data_in_the_file_list(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """Continue first (the file list names the example data), then upload another ResFinder file: the new session reads the upload and the list says so, not the example data."""
    table = "ResFinder"
    src = ROOT / _listed()[table].text
    lines = src.read_text().splitlines(keepends=True)
    other = tmp_path / "ResFinder_one_row_less.tsv"
    other.write_text("".join(lines[:-1]))

    page.goto(shiny_app.url)
    page.wait_for_selector("#data_analysis_recipe_id", timeout=OPENING_WAIT_MS)
    page.locator("#data_analysis_recipe_id").select_option("")
    _wait_shiny(page, OPENING_WAIT_MS)
    _choose_recipe(page, RECIPE)
    answer(page, "continue")
    page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    files = page.locator("#data_import_files_ui")
    expect(files).to_contain_text("example data of the template", timeout=30_000)

    # two tables, as in the rehearsal: a main table of other content and a look-up table (one row less)
    look = ROOT / _listed()[LOOKUP].text
    look_lines = look.read_text().splitlines(keepends=True)
    other2 = tmp_path / "APEC_one_row_less.tsv"
    other2.write_text("".join(look_lines[:-1]))
    page.set_input_files("#data_import_multi_upload", [str(other), str(other2)])
    page.wait_for_selector("#data_import_assign_1", timeout=30_000)
    page.select_option("#data_import_assign_0", table)
    page.select_option("#data_import_assign_1", LOOKUP)
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator(".modal-content")).to_contain_text("This starts a new session", timeout=60_000)
    page.locator("#data_import_confirm_new_session").click()
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=60_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(files).to_contain_text("your upload 'ResFinder_one_row_less.tsv', kept by the app", timeout=60_000)
    expect(files).to_contain_text("your upload 'APEC_one_row_less.tsv', kept by the app")
    for name in (table, LOOKUP):      # the lines of the two uploaded tables no longer say example data
        line = files.locator(f"div:has(> small:text-is('{name}: '))").first.inner_text()
        assert "example data of the template" not in line, line
