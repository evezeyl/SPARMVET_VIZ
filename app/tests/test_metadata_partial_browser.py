"""A metadata file that holds only some values of the data, on the real page (D-1912): the app says how many and asks, and nothing changes until the user says yes.

The data table names no id column; the metadata is joined on `farm`. Cancel leaves the user folder, the session and the figure as they were; yes takes the file.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_metadata_partial_browser.py -q

# @deps
# consumes: app/handlers/data_import_handlers.py, app/modules/data_import_check.py, app/modules/metadata_link.py, app/tests/test_column_notes_browser.py (_free_port)
# @end_deps
"""
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_column_notes_browser import _free_port
from app.tests.test_shiny_smoke import _open_app, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_join, minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_metadata_partial")
DATA = "farm\tvalue\nf1\t1\nf2\t2\nf3\t3\n"
META = "isolate\tfarm\tcountry\ni1\tf1\tNorway\ni2\tf2\tSweden\ni3\tf3\tDenmark\n"
SOME = META.replace("i3\tf3", "i3\tf9")       # the same ids, one farm the data does not hold


@pytest.fixture(scope="module")
def staged_app():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "a.tsv").write_text(DATA, encoding="utf-8")
    (WORK / "meta.tsv").write_text(META, encoding="utf-8")
    table = minimal_schema({"farm": "String", "value": "Int64"}, table_id="A", label="A")
    metadata = minimal_schema({"isolate": "String", "farm": "String", "country": "String"}, entity_key="isolate", table_id="metadata_schema")
    join = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["farm"], "how": "left", "maintain_order": "left_right"}
    recipe = minimal_recipe("t", label="T", schemas={"A": table}, joins={"AM": minimal_join(["A", "metadata_schema"], [join])},
                            plots={"per_country": minimal_plot("AM", {"x": "country"}, [{"name": "plotnine_geom_bar", "params": {}}], label="per country")})
    recipe["metadata_schema"] = metadata
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "t.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    (recipes / "t.data.yaml").write_text(example_data_text("t", {"A": "../a.tsv", "metadata_schema": "../meta.tsv"}), encoding="utf-8")
    (WORK / "user").mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    locations = {"data_analysis_recipes": str(recipes), "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations, "default_data_analysis_recipe": "t",
                                          "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(deployment))
    with open(WORK / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(90):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=20)


def _user_files() -> dict:
    """The sessions and kept copies of the user folder (not the app's logs, which record that the page was used)."""
    root = WORK / "user"
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file() and "logs" not in p.relative_to(root).parts}


def _figure(page: Page) -> str:
    image = page.locator(".shiny-plot-output img").first
    expect(image).to_be_visible(timeout=30_000)
    return image.get_attribute("src")


def _upload(page: Page, path: Path) -> None:
    page.set_input_files("#data_import_multi_upload", str(path))
    expect(page.locator("#data_import_assignment_ui")).to_contain_text(path.name, timeout=15_000)
    page.select_option("#data_import_assign_0", "metadata_schema")
    page.wait_for_function("() => Shiny.shinyapp.$inputValues['data_import_assign_0'] === 'metadata_schema'", timeout=15_000)
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


def test_a_partial_match_is_asked_cancel_changes_nothing_and_yes_takes_the_file(page: Page, staged_app, tmp_path):
    some = tmp_path / "meta_some.tsv"
    some.write_text(SOME, encoding="utf-8")
    _open_app(page, staged_app)
    _wait_shiny(page)
    figure = _figure(page)
    page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    _wait_shiny(page)
    page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)
    listing = page.locator("#data_import_files_ui").inner_text()
    before = _user_files()

    _upload(page, some)
    dialog = page.locator(".modal-dialog")
    expect(dialog).to_contain_text("2 of 3 values of 'farm' in 'A' are in the metadata. Not in the metadata: f3.", timeout=30_000)
    expect(dialog).to_contain_text("Nothing has been kept yet")
    dialog.get_by_role("button", name="Cancel: change nothing").click()
    expect(dialog).to_be_hidden()
    _wait_shiny(page)
    assert _user_files() == before
    assert page.locator("#data_import_files_ui").inner_text() == listing
    assert _figure(page) == figure
    expect(page.locator("body")).not_to_contain_text("imported and kept by the app")

    _upload(page, some)
    expect(dialog).to_contain_text("2 of 3 values of 'farm'", timeout=30_000)
    page.locator("#data_import_confirm_partial").click()
    expect(page.locator("body")).to_contain_text("1 file(s) imported and kept by the app", timeout=60_000)
    _wait_shiny(page, 60_000)
    assert _user_files() != before
    expect(page.locator("#data_import_files_ui")).to_contain_text("meta_some.tsv")
    assert _figure(page) != figure
