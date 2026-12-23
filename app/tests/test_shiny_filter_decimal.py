"""Browser: HOME's filter form on a Decimal column (open the form, see the range line, type an 18-digit value, Apply, the right rows stay).

Column `d` is declared Decimal(20, 18). Its rows differ only after the 15th digit, so a number box (which delivers a float) would keep
three rows for 0.1 and could never pick one of them; a text box keeps every digit. Before the fix the form could not be opened on a Decimal
column at all (the range line raised, the number box raised TypeError).

Run (one browser file at a time): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_filter_decimal.py -q
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.shared.gate import checker_problems
from app.tests.conftest import own_run_folder
from app.tests.browser_view import wait_preview_rows
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_decimal_filter")
DIGITS = ["0.100000000000000001", "0.100000000000000000", "0.100000000000000002", "5.500000000000000000"]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def decimal_app():
    WORK.mkdir(parents=True, exist_ok=True)
    rows = [("s1", DIGITS[0]), ("s2", DIGITS[1]), ("s3", DIGITS[2]), ("s4", DIGITS[3]), ("s5", "")]
    (WORK / "t.tsv").write_text("sample_id\td\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "d": {"type": "Decimal", "precision": 20, "scale": 18}}, entity_key="sample_id", label="t")
    schema["description"] = "One row per sample."
    plot = minimal_plot("t", {"x": "d"}, [{"name": "plotnine_geom_bar", "params": {}}, {"name": "plotnine_scale_x_discrete", "params": {}}], label="Samples")   # d on a discrete axis: the list operators are offered
    plot["description"] = "Samples."
    recipe = minimal_recipe("dec", label="Dec", schemas={"t": schema}, plots={"dec_plot": plot})
    recipe["info"]["description"] = "A Decimal column in the filter form, for a browser test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "Dec", "description": "The one group."})
    recipe["analysis_groups"] = {"dec_group": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "dec.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    (recipes / "dec.data.yaml").write_text(example_data_text("dec", {"t": "../t.tsv"}), encoding="utf-8")
    refused = checker_problems(recipes / "dec.yaml")      # the words HOME's gate shows: a refused recipe fails here with its cause, not as a 30 s wait for a tab
    assert not refused, "the test recipe is refused by the recipe gate: " + "; ".join(f"{p.location}: {p.problem}" for p in refused)
    locations = {"data_analysis_recipes": str(recipes), "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    Path(locations["user_data"]).mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations, "default_data_analysis_recipe": "dec",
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


def _open_form(page: Page, url: str, operator: str) -> None:
    _open_app(page, url)
    page.locator(".nav-link:has-text('Dec')").first.click()
    _wait_shiny(page)
    _open_filters_panel(page)
    _wait_for_fb_col_option(page, "d")
    page.locator("#fb_col").select_option("d")
    _wait_shiny(page)
    page.locator("#fb_op").select_option(operator)
    _wait_shiny(page)


def _add_and_apply(page: Page) -> None:
    page.locator("#filter_add_row").click()
    _wait_shiny(page)
    page.locator("#filter_apply").click()
    _wait_shiny(page)


def test_between_shows_the_exact_range_line_and_two_text_boxes(page: Page, decimal_app):
    _open_form(page, decimal_app, "between")
    expect(page.locator("#filter_value_ui")).to_contain_text("The column runs from 0.100000000000000000 to 5.500000000000000000.", timeout=8_000)
    expect(page.locator("#fb_value_lo")).to_have_attribute("type", "text", timeout=8_000)      # waits: the form is drawn again after the operator
    expect(page.locator("#fb_value_hi")).to_have_attribute("type", "text", timeout=8_000)


def test_an_18_digit_value_keeps_only_the_row_that_is_equal(page: Page, decimal_app):
    # `d` is on a discrete axis, so `eq` is the list: pick the one value, only its row stays (a float of it would match three rows)
    _open_form(page, decimal_app, "eq")
    page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length === 4; }", timeout=15_000)
    page.evaluate("() => document.getElementById('fb_value').selectize.addItem('0.100000000000000001')")
    _wait_shiny(page)
    _add_and_apply(page)
    expect(page.locator("#filter_rows_ui")).to_contain_text("0.100000000000000001", timeout=10_000)
    wait_preview_rows(page, 1)


def test_a_greater_or_equal_text_keeps_every_digit(page: Page, decimal_app):
    _open_form(page, decimal_app, "ge")
    expect(page.locator("#fb_value")).to_have_attribute("type", "text", timeout=8_000)      # waits: the form is drawn again after the operator
    page.locator("#fb_value").fill("0.100000000000000002")
    page.locator("#fb_value").press("Tab")
    _wait_shiny(page)
    _add_and_apply(page)
    wait_preview_rows(page, 2)   # 0.100000000000000002 and 5.5; a float of the text would keep the row 0.1 too


def test_text_that_is_no_number_adds_nothing_and_says_why(page: Page, decimal_app):
    _open_form(page, decimal_app, "ge")
    page.locator("#fb_value").fill("abc")
    page.locator("#fb_value").press("Tab")
    _wait_shiny(page)
    page.locator("#filter_add_row").click()
    _wait_shiny(page)
    expect(page.locator(".shiny-notification-error")).to_contain_text("holds decimal numbers", timeout=8_000)
    expect(page.locator("#filter_rows_ui")).to_contain_text("No filters yet")


def test_picking_two_values_from_the_list_keeps_both_rows(page: Page, decimal_app):
    _open_form(page, decimal_app, "in")
    first, second = "0.100000000000000001", "0.100000000000000002"
    page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length === 4; }", timeout=15_000)
    options = page.evaluate("() => Object.keys(document.getElementById('fb_value').selectize.options)")
    assert first in options and second in options              # every value of the column is in the list, none merged by a float
    page.evaluate("(v) => { const s = document.getElementById('fb_value').selectize; v.forEach(x => s.addItem(x)); }", [first, second])
    _wait_shiny(page)
    _add_and_apply(page)
    wait_preview_rows(page, 2)
