"""The question before the first run on a template's example data, in the browser (slice W4b; D-0967, D-1022, D-0966, D-0968, D-0764). qa app features, one process.

What the design expects (stated before the run, D-0561):
- when the demo template is chosen and no session exists on its example data, HOME asks "Replace it" or "Continue" with the sentence of the design page and the tables and
  their files; nothing is built or shown before the answer, and no session is made;
- "Replace it": the question goes and is not asked again while the template stays chosen; the Data Import panel opens; HOME names the tables that have no file in the session;
  still no session;
- the empty choice, then the template again: the question is asked again; "Continue": the plots appear, and ONE session is made whose register records, for every table, the
  origin kind "example" and the original path the example-data file lists, with the session's own copy;
- a new page on the same template: the session on these example files is listed, nothing is loaded and no question is asked; "Continue this session" shows the plots (D-1058).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_example_data_browser.py -q
"""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.example_data_page import QUESTION, answer
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand

ROOT = Path(__file__).resolve().parents[2]
RECIPE = "1_test_data_ST22_dummy"
GROUP = ".nav-link:has-text('Quality Control')"


def _sessions():
    from app.modules import session_register as sr
    from app.src.bootloader import bootloader
    root = bootloader.get_app_folder("sessions")
    return [sr.read_register(p) for p in sorted(root.glob("s_*")) if (p / sr.REGISTER_FILE).is_file()] if root.is_dir() else []


def _listed():
    from utils.example_data import read_example_data
    return read_example_data(ROOT / "testing" / "recipes" / f"{RECIPE}.data.yaml", RECIPE).entries


def test_the_question_replace_it_and_continue(page: Page, shiny_app: ShinyAppProc):
    _open_app(page, shiny_app.url)
    _choose_recipe(page, RECIPE)
    question = page.locator(QUESTION)
    expect(question).to_contain_text("This session uses example data from the template. It is not your own data. Replace it or continue.", timeout=OPENING_WAIT_MS)
    expect(question).to_contain_text("ResFinder: ../data/1_test_data_ST22_dummy/test_data_ResFinder_20260307_105756.tsv")
    assert page.locator(GROUP).count() == 0, "nothing is built or shown before the answer"
    assert _sessions() == [], "no session is made before the answer"
    assert page.locator(".shiny-notification").filter(has_text="plots are ready").count() == 0, "walk 2026-12-05, finding 4: no 'plots are ready' toast before the answer"

    answer(page, "replace")
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=30_000)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("ResFinder")
    expect(page.locator(".accordion-item[data-value='Data Import'] .accordion-collapse.show")).to_have_count(1, timeout=15_000)
    assert page.locator(QUESTION).count() == 0 and _sessions() == []

    page.locator("#data_analysis_recipe_id").select_option("")
    _wait_shiny(page, OPENING_WAIT_MS)
    _choose_recipe(page, RECIPE)
    expect(question).to_be_visible(timeout=OPENING_WAIT_MS)
    answer(page, "continue")
    expect(page.locator(".shiny-notification").filter(has_text="plots are ready")).to_have_count(1, timeout=OPENING_WAIT_MS)      # told after the opening that follows the answer
    page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    registers = _sessions()
    assert len(registers) == 1, registers
    register = registers[0]
    listed = _listed()
    meta = next(v for v in register["metadata_versions"] if v["id"] == register["current_metadata_version"])
    # D-1018: the tables that read the metadata file are recorded with the metadata version (`tables`), not as main data
    files = {**register["main_data"]["files"], "metadata_schema": meta, **{t: meta for t in meta.get("tables") or []}}
    assert set(files) == set(listed)
    for table, rec in files.items():
        assert rec["source"] == "example" and rec["original_path"] == listed[table].from_project and rec["stored"] and rec["copy_path"].startswith("data/"), (table, rec)


def test_a_new_page_lists_the_session_on_these_example_files_and_opens_it_only_on_continue(browser, shiny_app: ShinyAppProc):
    other = browser.new_page()
    try:
        _open_app(other, shiny_app.url)
        _choose_recipe(other, RECIPE)
        # D-1058: the session on these example files is LISTED, never opened by itself; the example question waits behind the list
        expect(other.locator("#home_session_list")).to_be_visible(timeout=OPENING_WAIT_MS)
        assert other.locator(GROUP).count() == 0 and other.locator(QUESTION).count() == 0
        other.locator("#home_session_list .spv-session-list-continue").first.click()
        other.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
        assert other.locator(QUESTION).count() == 0, "the first run on this example data has happened: no question"
        assert len(_sessions()) == 1
    finally:
        other.close()
