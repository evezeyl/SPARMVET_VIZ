"""A plot that cannot be drawn, in the browser (VIZ-STANDARD-1, V7): the message in the plot's place, ONE alert, the rest works.

# @deps
# consumes: app/handlers/home_theater.py, app/modules/plot_issue_reporter.py, app/handlers/export_handlers.py, app/tests/test_shiny_step_order.py (_press, _confirm_and_apply: the audit step), app/tests/browser_view.py
# @end_deps

A staged recipe of one table and three plots in one group; the middle one has a `geom_density_2d` and a `scale_y_log10` (no log scale of no value: the empty case). It draws from the table the opening
draws it from (the proof of drawing at the opening, D-0335, passes: the recipe opens), and it cannot be drawn once an audit step of the
user leaves one row, because a density of two variables needs more rows than that. A plot that fails to draw is only possible when
the user sends a step to audit (a recipe whose plot cannot be drawn from its own table is refused at the opening, D-0327;
`test_opening_browser.py` holds that test). A step that leaves no row is told as an empty table, which is no failure: its own case.
What must hold, in the qa app features, once the user has audited the filter `value >= 5` on that plot (one row stays):

- the message is drawn in the failing plot's place (a red-text picture, not a Shiny error box) and the other two plots draw; in Exploration the
  same plot still draws (the Result plot is the table of the opening);
- the Alerts panel holds ONE entry for it however often the plot is drawn again (tab changes, the Compare view);
- the session goes on: the Export panel opens and a bundle downloads, with the message once in `plots/<id>_ERROR.txt` and
  a report that says the plot was not drawn, with no link to a picture that is not there;
- the Compare pane still draws the original (Result) plot, and the Alerts panel holds one entry.

The first version of this report read a reactive value outside a reactive context in `session.on_flushed`: the alert was lost,
the other plots stayed blank and the Export panel opened empty.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_plot_errors.py -q
"""
import io
import os
import socket
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pytest
import yaml
from PIL import Image
from playwright.sync_api import Page, expect

from app.tests.conftest import own_run_folder
from app.tests.browser_view import in_audit_mode, open_export_panel, set_compare, set_mode, set_view, show_plot, show_the_plots_table
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny
from app.tests.test_shiny_step_order import _confirm_and_apply, _press
from app.tests.fresh_user_data import ONE_USER
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_plot_errors")
GOOD_A, BAD, GOOD_B = "plot_good_a", "plot_bad", "plot_good_b"
LABELS = {GOOD_A: "Good A", BAD: "Bad plot", GOOD_B: "Good B"}
ROWS = [("s1", "a", 1, 3), ("s2", "a", 2, 1), ("s3", "b", 3, 4), ("s4", "b", 4, 2), ("s5", "c", 5, 5)]
ONE_ROW = 5         # value >= 5 keeps one row: the density of two variables cannot be computed
NO_ROW = 100        # value >= 100 keeps no row of the table


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def staged_app():
    """The app on a deployment of its own, with a recipe whose second plot fails when it is drawn."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "table.tsv").write_text("sample_id\tgroup\tvalue\tother\n" + "".join(f"{a}\t{b}\t{c}\t{d}\n" for a, b, c, d in ROWS), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "group": "String", "value": "Int64", "other": "Int64"},
                            entity_key="sample_id", label='table')
    schema["description"] = "One row per sample."
    plots = {
        GOOD_A: minimal_plot("table", {"x": "group"}, [{"name": "plotnine_geom_bar", "params": {}}], label=LABELS[GOOD_A]),
        BAD: minimal_plot("table", {"x": "value", "y": "other"}, [{"name": "plotnine_geom_point", "params": {}}, {"name": "plotnine_geom_density_2d", "params": {}},
                                                      {"name": "plotnine_scale_y_log10", "params": {}}], label=LABELS[BAD]),
        GOOD_B: minimal_plot("table", {"x": "group", "y": "value"}, [{"name": "plotnine_geom_col", "params": {}}], label=LABELS[GOOD_B]),
    }
    for plot in plots.values():
        plot["description"] = "A plot of the staged table."
    recipe = minimal_recipe("staged", label="Staged", schemas={"table": schema}, plots=plots)
    recipe["info"]["description"] = "A table and three plots, one of which cannot be drawn, for a browser test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "Plots", "description": "The one group."})
    recipe["analysis_groups"] = {"plots_group": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "staged.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    # W5 (D-0967, D-1022): the recipe names no data file; its example-data file does (the page fixture answers "Continue")
    (recipes / "staged.data.yaml").write_text(example_data_text("staged", {"table": "../table.tsv"}), encoding="utf-8")
    locations = {"data_analysis_recipes": str(recipes),
                 "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    for key in ("user_data",):
        Path(locations[key]).mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": "staged", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(deployment))
    with open(WORK / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port),
                                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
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


def _server_log() -> str:
    return (WORK / "server.log").read_text(errors="replace")


def _show_plot(page: Page, plot_id: str) -> None:
    """The plot's tab in Exploration; in Audit mode there are no plot tabs (slice 3b), the plot is shown from "Path of the data"."""
    if in_audit_mode(page):
        show_plot(page, plot_id)
        return
    page.locator(f".nav-link:has-text('{LABELS[plot_id]}')").first.click()
    _wait_shiny(page, 20_000)


def _image_of(page: Page, selector: str) -> Image.Image:
    box = page.locator(selector)
    expect(box.locator("img")).to_be_visible(timeout=20_000)
    return Image.open(io.BytesIO(box.locator("img").screenshot())).convert("RGB")


def _red_pixels(image: Image.Image) -> int:
    """Pixels of the error colour (#d62828, anti-aliased); a good plot of this recipe has none."""
    pixels = np.asarray(image)
    return int(((pixels[..., 0] > 170) & (pixels[..., 1] < 100) & (pixels[..., 2] < 100)).sum())


def _nonblank(image: Image.Image) -> bool:
    return len(np.unique(np.asarray(image).reshape(-1, 3), axis=0)) > 3


def _open_home(page: Page, url: str) -> None:
    _open_app(page, url)
    page.wait_for_selector(".nav-link:has-text('Plots')", timeout=60_000)
    _wait_shiny(page, 30_000)


def _break_the_bad_plot(page: Page, threshold: int = ONE_ROW) -> None:
    """Audit mode, the table of the bad plot, the filter `value >= threshold` tried and added to the audit pipeline with a reason."""
    _show_plot(page, BAD)
    _open_filters_panel(page)
    set_mode(page, "audit")
    set_view(page, "T3")
    show_the_plots_table(page)   # D-1456: with a figure shown Try is off; the step is written at the table the plot reads
    _wait_for_fb_col_option(page, "value")
    page.locator("#fb_col").select_option("value")
    _wait_shiny(page)
    page.locator("#fb_op").select_option("ge")
    _wait_shiny(page)
    page.wait_for_function("() => document.querySelector('#fb_value') !== null", timeout=15_000)   # the box is mounted again with the smallest value
    page.locator("#fb_value").fill(str(threshold))
    page.locator("#fb_value").press("Tab")
    _wait_shiny(page)
    _press(page, "#filter_add_row")
    _wait_shiny(page)
    expect(page.locator("#filter_rows_ui")).to_contain_text(f"value \u2265 {threshold}", timeout=10_000)
    _confirm_and_apply(page, "few rows stay: a plot that cannot be drawn", 1)


def _alerts(page: Page) -> list:
    header = page.locator("#notification_log_accordion .accordion-button")
    if "collapsed" in (header.get_attribute("class") or ""):
        header.click()
        page.wait_for_timeout(400)
    return page.locator("#notification_log_accordion .spv-tag-row").all_inner_texts()


def _mentions_the_bad_plot(alerts: list) -> list:
    return [a for a in alerts if "Plot 'plot_bad'" in a and "cannot be compared" not in a]      # the colour warning of Compare is another entry


def _download_bundle(page: Page) -> zipfile.ZipFile:
    """Press Export in the open Export panel and read the zip."""
    expect(page.locator("#export_bundle_download")).to_be_visible(timeout=10_000)
    page.locator("#export_user_name").fill("autotest")
    page.locator("#export_user_name").press("Tab")   # the change event of the field is sent now, not at the press on the button
    # the click must land on the settled link: no accordion still opening, no redraw of the panel under it
    page.wait_for_function("() => !document.querySelector('#nav_accordion .accordion-collapse.collapsing')", timeout=10_000)
    _wait_shiny(page, 30_000)
    # the Export button is grey (class export-not-ready, a press on it is swallowed by design, D-0270) from each change of a field of the panel until the
    # server has echoed the values it holds: click only on the settled button, a real condition of the page, not a time
    page.wait_for_function("() => { const b = document.getElementById('export_bundle_download'); return !!b && !b.classList.contains('export-not-ready') && !b.hasAttribute('aria-disabled'); }", timeout=30_000)
    with page.expect_download(timeout=120_000) as info:
        page.locator("#export_bundle_download").click()
    z = zipfile.ZipFile(io.BytesIO(Path(info.value.path()).read_bytes()))
    return z


def test_a_plot_that_cannot_be_drawn_after_the_opening_does_not_blank_the_other_plots(page: Page, staged_app):
    _open_home(page, staged_app)
    _show_plot(page, BAD)
    exploration = _image_of(page, f"#plot_group_{BAD}")
    assert _nonblank(exploration) and _red_pixels(exploration) == 0, "before the audit step the plot draws: the recipe opened because it draws"
    _break_the_bad_plot(page)
    _show_plot(page, GOOD_A)
    good_a = _image_of(page, f"#plot_group_{GOOD_A}")
    assert _nonblank(good_a) and _red_pixels(good_a) == 0
    _show_plot(page, GOOD_B)
    good_b = _image_of(page, f"#plot_group_{GOOD_B}")
    assert _nonblank(good_b) and _red_pixels(good_b) == 0, "a failing plot does not blank the others"
    assert "No current reactive context" not in _server_log()


def test_the_message_is_in_the_failing_plots_place(page: Page, staged_app):
    _open_home(page, staged_app)
    _break_the_bad_plot(page)
    _show_plot(page, BAD)
    bad = _image_of(page, f"#plot_group_{BAD}")
    assert _red_pixels(bad) > 100, "the message (red text) is drawn where the plot would be"
    expect(page.locator(f"#plot_group_{BAD}.shiny-output-error")).to_have_count(0)


def test_the_alerts_panel_holds_one_entry_however_often_the_plot_is_drawn(page: Page, staged_app):
    _open_home(page, staged_app)
    _break_the_bad_plot(page)
    for _ in range(3):   # draw it again: other tabs and back
        _show_plot(page, GOOD_A)
        _show_plot(page, BAD)
    found = _mentions_the_bad_plot(_alerts(page))
    assert len(found) == 1, found
    assert "layer 2 (plotnine_geom_density_2d)" in found[0] and "Fix:" in found[0], found
    assert "No current reactive context" not in _server_log()


def test_the_original_pane_of_compare_still_draws_and_the_alert_stays_one(page: Page, staged_app):
    _open_home(page, staged_app)
    _break_the_bad_plot(page)
    _show_plot(page, BAD)   # Compare is drawn only while a plot is shown (D-1456: the step was written at the table)
    set_compare(page, True)
    reference = _image_of(page, f"#plot_group_{BAD}_cmp_base")
    assert _nonblank(reference) and _red_pixels(reference) == 0, "the original (Result) pane of Compare draws: the opening drew that table"
    assert len(_mentions_the_bad_plot(_alerts(page))) == 1, "one entry for the audited plot"
    set_compare(page, False)
    set_mode(page, "exploration")


def test_the_export_panel_opens_and_the_bundle_says_the_plot_was_not_drawn(page: Page, staged_app):
    _open_home(page, staged_app)
    _break_the_bad_plot(page)
    open_export_panel(page)
    z = _download_bundle(page)
    names = z.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), "the export was refused"
    stub = next(n for n in names if n.endswith(f"plots/{BAD}_ERROR.txt"))
    text = z.read(stub).decode()
    assert text.startswith("Plot render failed:") and text.count("Fix:") == 1 and "geom_density_2d" in text, text
    note = z.read(next(n for n in names if n.endswith(f"plots/{BAD}_notes.txt"))).decode()   # the notes file is written for a refused figure too (D-2027)
    assert "Not drawn:" in note, note
    drawn = [n for n in names if "/plots/" in n and not n.endswith(("_ERROR.txt", "_notes.txt"))]
    assert any(GOOD_A in n for n in drawn) and any(GOOD_B in n for n in drawn), names
    assert not any(BAD in n for n in drawn), [n for n in drawn if BAD in n]
    report = z.read(next(n for n in names if n.endswith("report.qmd"))).decode()
    assert "This plot was not drawn." in report
    assert f"_render/{BAD}." not in report, "the report links no picture that is not in the bundle"
    assert f"_render/{GOOD_A}." in report


def test_a_figure_of_a_table_with_no_row_is_named_once_and_is_not_called_a_failure(page: Page, staged_app):
    """An empty table is valid: one Alerts entry that names the figure however often it is drawn, and a bundle note that does not say the drawing failed."""
    _open_home(page, staged_app)
    _break_the_bad_plot(page, NO_ROW)
    for _ in range(3):
        _show_plot(page, GOOD_A)
        _show_plot(page, BAD)
    found = _mentions_the_bad_plot(_alerts(page))
    assert len(found) == 1 and "This table has no row" in found[0] and "After the audit step" in found[0] and "trying" not in found[0], found   # tried and added: one entry
    open_export_panel(page)
    z = _download_bundle(page)
    text = z.read(next(n for n in z.namelist() if n.endswith(f"plots/{BAD}_ERROR.txt"))).decode()
    assert text.startswith("No figure was drawn for this plot:") and "This table has no row" in text and "Fix" not in text, text
