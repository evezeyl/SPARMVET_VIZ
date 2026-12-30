"""Browser: the range line and the empty-text sentence of the filter dialog say only what the data says (D-0915, D-0865).

Columns: `w` decimal with fractions only (one missing), `m` decimal that MIXES whole numbers and fractions (1, 2.5, 4, 10.5), `k` constant whole, `z` all missing decimal, `t` text with whitespace-only cells (strip makes them empty text, which is not missing because the field's own `null_values` names nothing); `u` the same with its own missing word 'NA'.
Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_filter_range_and_empty.py -q
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.conftest import own_run_folder
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny
from app.tests.fresh_user_data import ONE_USER
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_range_empty")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def range_app():
    WORK.mkdir(parents=True, exist_ok=True)
    rows = [("s1", "1.5", "2024", "", "a", "NA", "1"), ("s2", "5.5", "2024", "", "  ", "  ", "2.5"), ("s3", "3.5", "2024", "", " ", " ", "4"), ("s4", "", "2024", "", "b", "x", "10.5")]
    (WORK / "t.tsv").write_text("sample_id\tw\tk\tz\tt\tu\tm\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "w": "Float64", "k": "Int64", "z": "Float64", "t": "String", "u": "String", "m": "Float64"}, entity_key="sample_id", strip=True, label='t')
    schema["description"] = "One row per sample."
    # `t` and `u` declare their own missing words, and neither names the empty text: the table's words (the shared recipe names "") are not read for them
    schema["input_fields"]["t"]["null_values"] = []
    schema["input_fields"]["u"]["null_values"] = ["NA"]
    plot = minimal_plot("t", {"x": "sample_id"}, [{"name": "plotnine_geom_bar", "params": {}}], label="Samples")
    plot["description"] = "Samples."
    recipe = minimal_recipe("rng", label="Rng", schemas={"t": schema}, plots={"rng_plot": plot})
    recipe["info"]["description"] = "Range line and empty text, for a browser test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "Rng", "description": "The one group."})
    recipe["analysis_groups"] = {"rng_group": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "rng.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    # W5 (D-0967, D-1022): the recipe names no data file; its example-data file does (the page fixture answers "Continue")
    (recipes / "rng.data.yaml").write_text(example_data_text("rng", {"t": "../t.tsv"}), encoding="utf-8")
    locations = {"data_analysis_recipes": str(recipes),
                 "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    Path(locations["user_data"]).mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": "rng", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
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


def _open_form(page: Page, url: str, column: str) -> None:
    _open_app(page, url)
    page.locator(".nav-link:has-text('Rng')").first.click()
    _wait_shiny(page)
    _open_filters_panel(page)
    _wait_for_fb_col_option(page, column)
    page.locator("#fb_col").select_option(column)
    _wait_shiny(page)


def _between(page: Page, url: str, column: str) -> None:
    _open_form(page, url, column)
    page.locator("#fb_op").select_option("between")
    _wait_shiny(page)


@pytest.mark.parametrize("column,text", [
    ("w", "The column runs from 1.5 to 5.5."),
    ("k", "All values are 2024."),
    ("z", "No number in this column (all missing)."),
])
def test_range_line_says_only_the_data(page: Page, range_app, column, text):
    _between(page, range_app, column)
    expect(page.locator("#filter_value_ui")).to_contain_text(text, timeout=8_000)
    for false in ("0.0 to 1.0", "2024 to 2025"):
        assert false not in page.locator("#filter_value_ui").inner_text()


def test_range_line_of_a_column_that_mixes_whole_numbers_and_fractions_is_built_from_the_data(page: Page, range_app):
    """HOME-RANGE-LINE-EDGE-CASES (3): the line of a mixed decimal column is the one the rule gives for the data: the ends are written as Python writes them
    (1.0, not 1), because not every value is whole (D-0812, D-0915), and no missing value is claimed."""
    import polars as pl
    from app.modules.t3_audit_engine import range_line_text
    expected = range_line_text(pl.LazyFrame({"m": [1.0, 2.5, 4.0, 10.5]}), "m")
    assert expected == "The column runs from 1.0 to 10.5."      # the rule, stated plainly: min and max of the data
    _between(page, range_app, "m")
    expect(page.locator("#filter_value_ui")).to_contain_text(expected, timeout=8_000)
    shown = page.locator("#filter_value_ui").inner_text()
    assert "missing" not in shown and "from 1 to" not in shown


def test_empty_text_sentence_is_shown_and_not_counted_as_missing(page: Page, range_app):
    _open_form(page, range_app, "t")
    expect(page.locator("#filter_na_text_ui")).to_contain_text("Empty t: 2 rows, not counted as missing. Treated as text in this recipe.", timeout=8_000)
    assert "no value in t" not in page.locator("#filter_na_text_ui").inner_text()


def test_empty_text_sentence_names_the_words_of_the_columns_own_declaration(page: Page, range_app):
    _open_form(page, range_app, "u")
    expect(page.locator("#filter_na_text_ui")).to_contain_text("Empty u: 2 rows, not counted as missing. Treated as text in this recipe; only 'NA' count as missing.", timeout=8_000)
