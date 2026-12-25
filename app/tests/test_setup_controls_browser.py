"""The setup with metadata upload and no data upload, in a browser (items 594, 595). `pipeline-exploration-advanced`, one process.

The demo template runs with its example files copied into a scratch recipes folder, so they can be changed. Stated before the run (D-0561):
1. "Continue" makes session A; after another template the list shows A with the button "Start a new session" (no words about data the user cannot choose);
2. an example file changes: A is marked "Made with earlier example data";
3. "Start a new session", "Continue": a second session holding the new file; A's copy is as it was;
4. a metadata file can be uploaded in the new session (metadata version m2);
5. the template has no example data any more: the list has no button for a new session, and the sessions stay.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_setup_controls_browser.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.example_data_page import answer
from app.tests.listed_data import copy_recipes
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_session_list_browser import LIST, _choose, _registers
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question by hand
ANSWERS_THE_SESSION_LIST = True

DEMO = "1_test_data_ST22_dummy"
OTHER = "cgmlst_hamming"
MARK = "Made with earlier example data."
CHANGED_TABLE = "Quality_metrics"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("setup_controls")
    user, recipes = tmp / "user", tmp / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    listing = recipes / f"{DEMO}.data.yaml"
    listed = yaml.safe_load((REPO / "testing" / "recipes" / f"{DEMO}.data.yaml").read_text())
    (recipes / "example_files").mkdir(exist_ok=True)
    for entry in listed["tables"].values():
        source = (REPO / "testing" / "recipes" / entry["path"]).resolve()
        shutil.copy(source, recipes / "example_files" / source.name)
        entry["path"] = f"example_files/{source.name}"
    listing.write_text(yaml.safe_dump(listed))
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "pipeline-exploration-advanced"
    with a:
        a.user, a.tmp, a.recipes, a.listing = user, tmp, recipes, listing
        a.listed = {table: recipes / entry["path"] for table, entry in listed["tables"].items()}
        yield a


def _again(page: Page) -> None:
    _choose(page, OTHER)
    _choose(page, DEMO)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)


def test_a_new_session_where_data_cannot_be_uploaded(page: Page, app):
    _open_app(page, app.url)
    _choose(page, DEMO)
    answer(page, "continue", timeout=OPENING_WAIT_MS)
    page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    [first] = _registers(app)

    _again(page)      # 1
    button = page.locator("#session_list_new")
    expect(button).to_have_text("Start a new session")
    assert "data I choose" not in page.locator(LIST).inner_text() and MARK not in page.locator(LIST).inner_text()

    changed = app.listed[CHANGED_TABLE]      # 2
    lines = changed.read_text().rstrip("\n").split("\n")
    changed.write_text("\n".join(lines[:-1]) + "\n")
    _again(page)
    expect(page.locator(LIST)).to_contain_text(MARK)

    button.click()      # 3
    answer(page, "continue", timeout=60_000)
    page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    registers = {r["session_id"]: r for r in _registers(app)}
    assert len(registers) == 2, registers
    [second] = [r for sid, r in registers.items() if sid != first["session_id"]]
    old_hash = first["main_data"]["files"][CHANGED_TABLE]["sha256"]
    assert second["main_data"]["files"][CHANGED_TABLE]["sha256"] != old_hash
    assert registers[first["session_id"]]["main_data"]["files"][CHANGED_TABLE]["sha256"] == old_hash

    metadata = app.tmp / "metadata_corrected.tsv"      # 4
    metadata.write_text(app.listed["metadata_schema"].read_text().replace("Broiler", "Layer", 1))
    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    page.set_input_files("#data_import_multi_upload", str(metadata))
    page.wait_for_selector("#data_import_assign_0", timeout=30_000)
    page.select_option("#data_import_assign_0", "metadata_schema")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator("#data_import_result")).to_contain_text("metadata_corrected.tsv", timeout=120_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.wait_for_timeout(1500)
    _wait_shiny(page, OPENING_WAIT_MS)
    registers = {r["session_id"]: r for r in _registers(app)}
    assert len(registers) == 2 and registers[second["session_id"]]["current_metadata_version"] == "m2"

    app.listing.unlink()      # 5
    _again(page)
    assert page.locator(f"{LIST} .spv-session-list-row").count() == 2
    assert page.locator("#session_list_new").count() == 0, "no example data and no data upload: a new session could get no data"
    assert "start a new" not in page.locator(LIST).inner_text()
