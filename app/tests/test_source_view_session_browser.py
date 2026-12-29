"""The Source view reads the file the SESSION holds (Eve, 2026-12-06, demo bug; D-0310, D-0842, D-0967, D-0968, D-0970, W4a).

What the design expects (stated before the run, D-0561): after the user uploaded the two small cgMLST files (W4a: copies in the session folder),
(1) Exploration, "Table to view" = Source: for each source table (hamming, additional_information) the preview shows the rows of the uploaded file;
(2) Audit mode, "Path of the data": the source dots show no error and their "Show" displays the file as read;
(3) after a switch to another recipe and back, the same holds.
The two small converted files are read from the owner's USER_DIRECTORY (standing permit D-0882), copied to a scratch folder, never into git; skipped when absent.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_source_view_session_browser.py -q
"""
from __future__ import annotations

import shutil

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_mode, wait_shiny
from app.tests.test_cgmlst_upload_start_browser import GROUP, HAMMING, INFO, RECIPE, SMALL, REPO
from app.tests.test_home_no_recipe_at_start_browser import _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of a template and opens none by itself; this module clicks the list by hand (example_data_page.py)
# the first columns of each source table, as the recipe names them (testing/recipes/cgmlst_hamming.yaml); no two tables share the first one
COLUMNS = {"hamming": ["isolate1", "isolate2", "hamming"], "additional_information": ["species", "schema", "schema_origin"]}
pytestmark = pytest.mark.skipif(not (SMALL / HAMMING).is_file() or not (SMALL / INFO).is_file(), reason="the owner's small cgMLST files are not on this machine")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("source_view")
    user = tmp / "user"
    user.mkdir()
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    recipes = tmp / "recipes"
    shutil.copytree(REPO / "testing" / "recipes", recipes)
    (recipes / f"{RECIPE}.data.yaml").unlink()      # this test is about a template WITHOUT example data (D-1057); the shipped cgMLST template has invented example data since D-1203
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.tmp = tmp
        yield a


def _upload(page: Page, app, only: tuple = (HAMMING, INFO)) -> None:
    ups = app.tmp / "ups"
    ups.mkdir(exist_ok=True)
    for n in (HAMMING, INFO):
        shutil.copyfile(SMALL / n, ups / n)
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    page.set_input_files("#data_import_multi_upload", [str(ups / n) for n in only])
    page.wait_for_selector(f"#data_import_assign_{len(only) - 1}", timeout=30_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(len(only)):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    if len(only) == 2:
        page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _preview_text(page: Page) -> str:
    wait_shiny(page, 30_000)
    return page.locator("#home_data_preview").inner_text(timeout=30_000)


def _expect_table(page: Page, table: str) -> None:
    """Wait until the preview shows the rows of `table`: its first columns (another table has others), at least one row, no error."""
    columns = COLUMNS[table]
    page.wait_for_function(
        "(want) => { const got = Array.from(document.querySelectorAll('#home_data_preview thead th')).map(t => t.textContent.trim());"
        " return want.every((c, i) => got[i] === c) && !!document.querySelector('#home_data_preview tbody tr'); }",
        arg=columns, timeout=60_000)
    text = _preview_text(page)
    assert "no file" not in text.lower() and "error" not in text.lower() and "could not" not in text.lower(), (table, text[:300])


def _exploration_source(page: Page) -> None:
    set_mode(page, "exploration")
    page.locator("#data_view input[value=SRC]").check(force=True)
    wait_shiny(page, 30_000)
    # a state, not a time: the list is drawn after the choice reaches the server (measured 2026-12-20: Source checked, the list empty at first, drawn seconds later)
    page.wait_for_function("() => document.querySelectorAll('#source_table option').length >= 2", timeout=60_000)
    tables = page.evaluate("() => Array.from(document.querySelectorAll('#source_table option')).map(o => o.value)")
    assert set(tables) >= set(COLUMNS), tables
    for t in COLUMNS:
        page.locator("#source_table").select_option(t)
        _expect_table(page, t)


def _audit_source(page: Page) -> None:
    set_mode(page, "audit")
    page.wait_for_selector("#lineage_root .spv-lin-line", timeout=30_000)
    for t in COLUMNS:
        line = page.locator(f"#lineage_root .spv-lin-line[data-id='DS:{t}']")
        expect(line).to_have_count(1)
        assert "error" not in line.inner_text().lower() and "no file" not in line.inner_text().lower(), line.inner_text()
        line.locator(".spv-lin-show").click()
        expect(page.locator("#home_data_preview_title")).to_contain_text(f"Data Preview: {t} (", timeout=60_000)
        _expect_table(page, t)


def test_every_plot_tab_lists_its_source_tables(page: Page, app):
    _upload(page, app)
    set_mode(page, "exploration")
    page.locator("#data_view input[value=SRC]").check(force=True)
    wait_shiny(page, 30_000)
    for group in ("Typing QC", "Hamming distances"):
        page.locator(f".nav-link:has-text('{group}')").first.click()
        wait_shiny(page, 30_000)
        subs = page.locator(".nav-underline .nav-link:visible, .navset-underline .nav-link:visible")
        names = [subs.nth(i).inner_text() for i in range(subs.count())]
        for n in names or [""]:
            if n:
                page.locator(f".nav-underline .nav-link:has-text('{n}')").first.click()
                wait_shiny(page, 30_000)
            opts = page.evaluate("() => Array.from(document.querySelectorAll('#source_table option')).map(o => o.value)")
            assert opts, (group, n)
            _expect_table(page, page.locator("#source_table").input_value())      # the rows of the table the list names, not of the one before


def test_source_tables_show_the_uploaded_files_in_both_modes_and_after_a_switch(page: Page, app):
    _upload(page, app)
    _exploration_source(page)
    _audit_source(page)
    # a switch to another recipe and back: the existing session is chosen again
    set_mode(page, "exploration")
    page.locator("#data_analysis_recipe_id").select_option("1_test_data_ST22_dummy")
    _wait_shiny(page, OPENING_WAIT_MS)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    _wait_shiny(page, OPENING_WAIT_MS)
    # D-1057, D-1059: coming back, the template's tables wait for data; the session is listed and the user restores it
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
    page.locator("[id^=session_restore_]").first.click()
    page.wait_for_selector(GROUP, timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    _exploration_source(page)
    _audit_source(page)


def test_one_table_has_its_file_the_other_does_not(page: Page, app):
    """Only the hamming file is uploaded (Eve, 2026-12-06: "there is still a file that is a source of data, we should be able to see the file with the hamming distances"): the recipe
    cannot be drawn yet, but the file the session holds is shown as read, and the table with no file says it waits for its file (D-0970)."""
    _upload(page, app, only=(HAMMING,))
    held = page.locator("#home_held_files")
    expect(held).to_be_visible(timeout=60_000)
    hamming = page.locator("#held_file_hamming")
    expect(hamming).to_contain_text(HAMMING)
    expect(hamming).to_contain_text("isolate1")
    assert hamming.locator("tbody tr").count() >= 1
    expect(page.locator("#held_file_additional_information")).to_contain_text("Waiting for its file")
    assert "error" not in held.inner_text().lower()
