"""HOME in the browser: "Show these rows" under a figure (D-1854, slice C).

No shipped figure has rows that are not drawn (`test_plot_rows_line.py` checks that), so the recipe here is the test's own: a scatter plot of a table in
which four rows have no value in the plotted column `score`.
Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_show_rows_browser.py -q
"""
import subprocess
import time
import urllib.request

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.handlers.plot_rows_handlers import BACK, BUTTON, PREPARE
from app.handlers.trial_handlers import RECALCULATED
from app.tests.browser_view import add_to_pipeline, set_compare, set_mode, show_place, show_plot, stage_condition, try_staged, wait_preview_rows, wait_shiny
from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_column_notes_browser import REPO, _free_port
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

WORK = own_run_folder("browser_show_rows")
PLOT = "points"
N = 30
MISSING = (3, 8, 12, 21)      # the samples with no score


@pytest.fixture(scope="module")
def rows_app():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "t.tsv").write_text("sample_id\tyear\tscore\n" + "".join(f"s{i}\t{2000 + i % 3}\t{'' if i in MISSING else i}\n" for i in range(1, N + 1)), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "year": "Int64", "score": "Int64"}, entity_key="sample_id", label="t")
    schema["description"] = "One row per sample."
    plot = minimal_plot("t", {"x": "year", "y": "score"}, [{"name": "plotnine_geom_point", "params": {}}], label="points")
    plot["description"] = "The score of each sample, per year."
    recipe = minimal_recipe("t", label="T", schemas={"t": schema}, plots={PLOT: plot})
    recipe["info"]["description"] = "A table of 30 samples, four of them without a score, for a browser test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "TG", "description": "The one group."})
    recipe["analysis_groups"] = {"tg": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "t.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    (recipes / "t.data.yaml").write_text(example_data_text("t", {"t": "../t.tsv"}), encoding="utf-8")
    locations = {"data_analysis_recipes": str(recipes), "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    (WORK / "user").mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": "t", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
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


def _show_the_rows(page: Page) -> None:
    button = page.locator(".spv-show-rows")
    expect(button).to_have_count(1, timeout=60_000)
    expect(button).to_have_text(BUTTON)
    line = button.locator("xpath=ancestor::li").inner_text()
    assert str(len(MISSING)) in line, f"the line under the figure does not say {len(MISSING)}: {line!r}"
    button.click()
    view = page.locator(".spv-shown-rows")
    expect(view).to_contain_text(f"Only {len(MISSING)} of the {N} rows", timeout=30_000)
    wait_preview_rows(page, len(MISSING))
    ids = page.locator("#home_data_preview tbody tr td:first-child")
    expect(ids).to_have_text([f"s{i}" for i in MISSING])


def test_show_these_rows_and_what_ends_the_view(page: Page, rows_app):
    _open_app(page, rows_app)
    _wait_shiny(page)

    # Exploration: the line is under the figure, the button is not
    expect(page.locator(".spv-figure-notes").first).to_contain_text(str(len(MISSING)), timeout=60_000)
    expect(page.locator(".spv-show-rows")).to_have_count(0)

    set_mode(page, "audit", wait_timeout=60_000)
    show_plot(page, PLOT)
    show_place(page, "T1:t", keep_chosen=False)      # a table of the lineage is shown, the figure is kept above it
    title = page.locator("#home_data_preview_title")
    # a column is deselected, so that there is a choice to come back to
    page.evaluate("() => document.getElementById('preview_col_selector').selectize.removeItem('year')")
    wait_shiny(page)
    columns = page.locator("#home_data_preview thead th")
    expect(columns.filter(has_text="year")).to_have_count(0)
    chooser, drop = page.locator("#home_col_selector_ui .selectize-control"), page.locator("#step_try_drop")
    expect(drop).to_be_enabled(timeout=30_000)
    before = title.inner_text()
    _show_the_rows(page)
    expect(title).to_contain_text(f"that the figure \"points\" does not draw")
    expect(page.locator("#home_data_preview_badge")).to_contain_text(f"Rows not drawn: {len(MISSING)} rows")
    expect(chooser).to_have_count(0)
    expect(drop).to_have_count(0)
    expect(columns.filter(has_text="year")).to_have_count(1)

    # the way back: the table shown before comes back with its own title
    page.get_by_role("button", name=BACK).click()
    wait_preview_rows(page, N)
    expect(title).to_have_text(before)
    expect(chooser).to_have_count(1)
    expect(drop).to_be_enabled(timeout=30_000)
    expect(columns.filter(has_text="year")).to_have_count(0)      # the user's choice is back
    page.evaluate("() => document.getElementById('preview_col_selector').selectize.addItem('year')")
    wait_shiny(page)
    expect(page.locator(".spv-shown-rows")).to_have_count(0)

    # a visit to another user space ends it
    _show_the_rows(page)
    page.locator("#sidebar_nav").get_by_text("Gallery").first.click()
    wait_shiny(page, 60_000)
    page.locator("#sidebar_nav").get_by_text("Home").first.click()
    wait_shiny(page, 60_000)
    expect(page.locator(".spv-show-rows")).to_have_count(1, timeout=60_000)
    expect(page.locator(".spv-shown-rows")).to_have_count(0)
    wait_preview_rows(page, N)

    # a trial ends it, and the two panes of Compare have one button, on the right pane only
    _show_the_rows(page)
    old_click = page.locator(".spv-show-rows").get_attribute("onclick")
    _open_filters_panel(page)
    stage_condition(page, "year", "ne", 2000)
    try_staged(page)
    expect(page.locator(".spv-shown-rows")).to_have_count(0)
    show_plot(page, PLOT)      # Compare belongs to a plot: the switch is there only while a plot is open
    set_compare(page, True)
    wait_shiny(page, 60_000)
    expect(page.locator(f"#plot_group_{PLOT}_cmp_base img")).to_be_attached(timeout=60_000)
    expect(page.locator(".spv-show-rows")).to_have_count(1)
    set_compare(page, False)
    wait_shiny(page, 60_000)

    # the step is added; the button of before the change, clicked late, shows the rows of the line that stands there now (one row: three of the four were of the year 2000)
    add_to_pipeline(page, "the year 2000 is left out")
    expect(page.locator(".spv-shown-rows")).to_have_count(0)
    expect(page.locator(".spv-figure-facts")).to_contain_text("1 of 20 rows", timeout=60_000)
    page.evaluate(old_click)
    expect(page.locator(".spv-shown-rows")).to_contain_text("Only 1 of the 20 rows", timeout=30_000)
    expect(page.locator("#home_data_preview tbody tr td:first-child")).to_have_text(["s8"])


def test_the_button_prepares_the_step_and_the_user_tries_and_adds_it(page: Page, rows_app):
    _open_app(page, rows_app)
    _wait_shiny(page)
    set_mode(page, "audit", wait_timeout=60_000)
    show_plot(page, PLOT)      # a figure is shown, not a table: the step must be prepared at the table the figure reads
    button = page.locator(".spv-prepare-removal")
    expect(button).to_have_text([PREPARE], timeout=60_000)
    button.click()
    expect(page.locator("#step_bar_condition_ui")).to_contain_text("score has a value", timeout=30_000)
    expect(page.locator("#shown_band_ui")).to_contain_text("T1")
    _open_filters_panel(page)
    expect(page.locator("#step_try")).to_be_enabled(timeout=30_000)
    expect(page.locator(".spv-trial-panel")).to_have_count(0)
    wait_preview_rows(page, N)      # nothing was tried or removed
    page.locator(".spv-prepare-removal").click()
    expect(page.locator("#shiny-notification-panel")).to_contain_text("already being built", timeout=30_000)

    try_staged(page)
    expect(page.locator(".spv-trial-panel")).to_contain_text(f"{len(MISSING)} rows")
    expect(page.locator(".spv-prepare-removal")).to_have_count(0)
    expect(page.locator(".spv-trial-recalculated")).to_have_text(RECALCULATED)
    add_to_pipeline(page, "no score")
    wait_preview_rows(page, N - len(MISSING))
    show_plot(page, PLOT)
    expect(page.locator(f"#plot_group_{PLOT} img")).to_be_attached(timeout=60_000)
    expect(page.locator(".spv-show-rows")).to_have_count(0, timeout=60_000)
    expect(page.locator(".spv-prepare-removal")).to_have_count(0)
