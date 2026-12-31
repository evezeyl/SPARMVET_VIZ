"""HOME in the browser: a figure refused for a value its axis has no place for (D-1859) has "Show these rows" and a button that prepares the step leaving the row out.

The recipe is the test's own: a scatter plot on a logarithmic axis of a table in which one row holds 0.
Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_refused_figure_rows_browser.py -q
"""
import subprocess
import time
import urllib.request

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.handlers.plot_rows_handlers import BUTTON_ONE, PREPARE_ONE
from app.tests.browser_view import add_to_pipeline, set_mode, show_plot, try_staged, wait_preview_rows
from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_column_notes_browser import REPO, _free_port
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

WORK = own_run_folder("browser_refused_rows")
PLOT = "points"
N = 12
ZERO = 5      # the sample with a score of 0


@pytest.fixture(scope="module")
def refused_app():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "t.tsv").write_text("sample_id\tyear\tscore\n" + "".join(f"s{i}\t{2000 + i % 3}\t{0 if i == ZERO else i}\n" for i in range(1, N + 1)), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "year": "Int64", "score": "Int64"}, entity_key="sample_id", label="t")
    schema["description"] = "One row per sample."
    plot = minimal_plot("t", {"x": "year", "y": "score"}, [{"name": "plotnine_geom_point", "params": {}}, {"name": "plotnine_scale_y_log10", "params": {}}], label="points")
    plot["description"] = "The score of each sample, per year."
    recipe = minimal_recipe("t", label="T", schemas={"t": schema}, plots={PLOT: plot})
    recipe["info"]["description"] = "A table of 12 samples, one of them with a score of 0, for a browser test."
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


def test_a_refused_figure_shows_its_row_and_after_the_prepared_step_it_is_drawn(page: Page, refused_app):
    _open_app(page, refused_app)
    _wait_shiny(page)
    set_mode(page, "audit", wait_timeout=60_000)
    show_plot(page, PLOT)
    notes = page.locator(".spv-figure-notes").first
    expect(notes).to_contain_text("1 of 12 rows holds a value in the column score that the axis cannot show", timeout=60_000)

    page.locator(".spv-show-rows").click()
    expect(page.locator(".spv-shown-rows")).to_contain_text(f"Only 1 of the {N} rows", timeout=30_000)
    wait_preview_rows(page, 1)
    expect(page.locator("#home_data_preview tbody tr td:first-child")).to_have_text([f"s{ZERO}"])
    expect(page.locator(".spv-show-rows")).to_have_text(BUTTON_ONE)

    button = page.locator(".spv-prepare-removal")
    expect(button).to_have_text([PREPARE_ONE])
    button.click()
    expect(page.locator("#step_bar_condition_ui")).to_contain_text("score", timeout=30_000)
    expect(page.locator("#step_bar_condition_ui")).to_contain_text("0")
    _open_filters_panel(page)
    wait_preview_rows(page, N)      # nothing was tried or removed
    expect(page.locator(".spv-trial-panel")).to_have_count(0)
    try_staged(page)
    # the app said at the opening that this plot is refused: that notice, and no other, is read and closed
    errors = page.locator("#shiny-notification-panel .shiny-notification-error")
    expect(errors).to_have_count(1)
    expect(errors).to_contain_text("has no place for")
    errors.locator(".shiny-notification-close").click()
    add_to_pipeline(page, "0 has no place on a logarithmic axis")
    wait_preview_rows(page, N - 1)
    show_plot(page, PLOT)
    expect(page.locator(f"#plot_group_{PLOT} img")).to_be_attached(timeout=60_000)
    expect(page.locator(".spv-show-rows")).to_have_count(0, timeout=60_000)
    expect(page.locator(".spv-prepare-removal")).to_have_count(0)
