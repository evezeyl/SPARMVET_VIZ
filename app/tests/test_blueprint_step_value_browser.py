"""BLUEPRINT, item 660: a step that writes a formula as text or a value of another type is told in the Alerts panel; a click on the line opens the form of that step, which says it at
its box; the value is corrected there and saved. The screen is mounted with the Alerts lines of `blueprint_map_app.py`.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_blueprint_step_value_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/tests/blueprint_recipe_fixture.py, app/blueprint/screen.py
# @end_deps
"""
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import KEEP_ALL, write_source
from app.tests.conftest import own_run_folder
from utils.recipe_loader import load_recipe

FOLDER = own_run_folder("blueprint_step_value_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it
TIMEOUT = 30_000

map_app = create_app_fixture(str(Path(__file__).parent / "blueprint_map_app.py"), scope="module")

WORDS = {"action": "polars_fill_null", "columns": ["group"], "value": "pl.col('score')"}
TEXT_ZERO = {"action": "polars_fill_null", "columns": ["score"], "value": "0"}


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60_000)
    page.wait_for_timeout(300)


@pytest.fixture(scope="module")
def opened(browser, map_app, tmp_path_factory):
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("source"), {"t1": [KEEP_ALL, WORDS, TEXT_ZERO]})
    page = browser.new_page()
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path", timeout=120_000)
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60_000)
    _wait(page)
    draft, = [p for p in (FOLDER / "sessions").glob("*") if p.is_dir() and not p.name.startswith("~")]
    yield page, draft / "recipe" / "messy.yaml"
    page.close()


def _lines(page: Page):
    asked = int(page.locator("#test_alerts").get_attribute("data-poll")) + 1
    page.click("#poll_alerts")
    expect(page.locator(f"#test_alerts[data-poll='{asked}']")).to_be_attached(timeout=60_000)
    return page.locator(".test-alert button.spv-alert-link", has_text="BLUEPRINT, error: [ST2")


def _t1(path: Path) -> list:
    raw, problems = load_recipe(path, include_root=path.parent)
    assert raw is not None, problems
    return raw["data_schemas"]["T"]["tier1"]["steps"]


def test_an_alerts_line_opens_the_step_and_the_value_is_corrected_there(opened):
    page, recipe = opened
    form = page.locator(".spv-bp-form", has=page.locator("#bp-step_action"))
    lines = _lines(page)
    expect(lines).to_have_count(2)
    lines.filter(has_text="of the type of the column").click()
    expect(form).to_contain_text("Change step 3", timeout=TIMEOUT)
    expect(form.locator(".spv-bp-bad")).to_contain_text("is not of the type of the column")
    box = page.locator("#bp-sp_value")
    expect(box).to_have_value('"0"')                                  # the marks say: this is a text
    box.fill("0")
    page.click("#bp-step_save")
    expect(form).to_have_count(0, timeout=TIMEOUT)
    _wait(page)
    assert _t1(recipe)[2]["value"] == 0 and type(_t1(recipe)[2]["value"]) is int
    lines = _lines(page)                                              # the place is chosen already: the line still opens its step
    expect(lines).to_have_count(1)
    lines.click()
    expect(form).to_contain_text("Change step 2", timeout=TIMEOUT)
    expect(form.locator(".spv-bp-bad")).to_contain_text("a formula written as text")
    expect(form.locator(".spv-bp-bad")).to_contain_text("polars_with_columns")
    page.locator("#bp-sp_value").fill("no group")
    page.click("#bp-step_save")
    expect(form).to_have_count(0, timeout=TIMEOUT)
    _wait(page)
    assert _t1(recipe)[1]["value"] == "no group"
    expect(_lines(page)).to_have_count(0)
