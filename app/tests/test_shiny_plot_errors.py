"""A plot that cannot be drawn, in the browser (VIZ-STANDARD-1, V7): the message in the plot's place, ONE alert, the rest works.

# @deps
# consumes: app/handlers/home_theater.py, app/modules/plot_issue_reporter.py, app/handlers/export_handlers.py, app/tests/test_shiny_step_order.py (_press, _confirm_and_apply: the audit step), app/tests/browser_view.py
# @end_deps

A staged recipe of one table and three plots in one group; the middle one has a `scale_y_log10`. It draws from the table the opening
draws it from (the proof of drawing at the opening, D-0335, passes: the recipe opens), and it cannot be drawn once an audit step of the
user leaves the table with no row, because plotnine refuses to put a log scale on no value. That is the case that is still
reachable after the opening: a plot that fails to draw is only possible when the user sends a step to audit (a recipe whose plot cannot be
drawn from its own table is refused at the opening, D-0327; `test_opening_browser.py` holds that test). What must hold, in the qa app
features, once the user has audited the filter `value >= 100` on that plot (no row stays):

- the message is drawn in the failing plot's place (a red-text picture, not a Shiny error box) and the other two plots draw; in Exploration the
  same plot still draws (the Result plot is the table of the opening);
- the Alerts panel holds ONE entry for it however often the plot is drawn again (tab changes, the Compare view);
- the session goes on: the Export panel opens and a bundle downloads, with the message once in `plots/<id>_ERROR.txt` and
  a report that says the plot was not drawn, with no link to a picture that is not there;
- the Compare pane still draws the original (Result) plot, and the Alerts panel holds one entry.

One expected failure is kept as a strict `xfail`: the message picture of a plot that fails in plotnine's build step (see the test).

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
from app.tests.browser_view import in_audit_mode, set_compare, set_mode, set_view, show_plot, show_the_plots_table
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
ROWS = [("s1", "a", 1), ("s2", "a", 2), ("s3", "b", 3), ("s4", "b", 4), ("s5", "c", 5)]
THRESHOLD = 100     # value >= 100 keeps no row of the table


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def staged_app():
    """The app on a deployment of its own, with a recipe whose second plot fails when it is drawn."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "table.tsv").write_text("sample_id\tgroup\tvalue\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in ROWS), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "group": "String", "value": "Int64"},
                            entity_key="sample_id", label='table')
    schema["description"] = "One row per sample."
    plots = {
        GOOD_A: minimal_plot("table", {"x": "group"}, [{"name": "plotnine_geom_bar", "params": {}}], label=LABELS[GOOD_A]),
        BAD: minimal_plot("table", {"x": "group", "y": "value"}, [{"name": "plotnine_geom_col", "params": {}}, {"name": "plotnine_scale_y_log10", "params": {}}], label=LABELS[BAD]),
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


def _break_the_bad_plot(page: Page) -> None:
    """Audit mode, the table of the bad plot, the filter `value >= THRESHOLD` tried and added to the audit pipeline with a reason: no row stays, the audited plot cannot be faceted."""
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
    page.locator("#fb_value").fill(str(THRESHOLD))
    page.locator("#fb_value").press("Tab")
    _wait_shiny(page)
    _press(page, "#filter_add_row")
    _wait_shiny(page)
    expect(page.locator("#filter_rows_ui")).to_contain_text(f"value \u2265 {THRESHOLD}", timeout=10_000)
    _confirm_and_apply(page, "no row stays: a plot that cannot be drawn", 1)


def _alerts(page: Page) -> list:
    header = page.locator("#notification_log_accordion .accordion-button")
    if "collapsed" in (header.get_attribute("class") or ""):
        header.click()
        page.wait_for_timeout(400)
    return page.locator("#notification_log_accordion .spv-tag-row").all_inner_texts()


def _mentions_the_bad_plot(alerts: list) -> list:
    return [a for a in alerts if "Plot 'plot_bad'" in a]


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


@pytest.mark.xfail(strict=True, reason="DEFECT found while adapting this file to the opening (reported, not fixed here): a plot that fails in plotnine's BUILD "
                   "step (an empty table under a log scale) is drawn as the message picture by CheckedPlot.draw, but Shiny then rebuilds the original plot to "
                   "get the coordinate map (`get_coordmap_plotnine`, `p._build()`), which raises the original error again: the box shows Shiny's own error "
                   "with the raw text instead of the picture. A failure that appears in the draw step only (the old fixture, `alpha: lots`) is shown right.")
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
    assert "layer 2 (plotnine_scale_y_log10)" in found[0] and "Fix:" in found[0], found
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
    if not page.locator("#export_bundle_download").is_visible():
        page.locator("#nav_accordion .accordion-button:has-text('Reproducibility bundle')").first.click()
        _wait_shiny(page)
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
    names = z.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), "the export was refused"
    stub = next(n for n in names if n.endswith(f"plots/{BAD}_ERROR.txt"))
    text = z.read(stub).decode()
    assert text.count("Fix:") == 1 and "scale_y_log10" in text, text
    drawn = [n for n in names if "/plots/" in n and not n.endswith("_ERROR.txt")]
    assert any(GOOD_A in n for n in drawn) and any(GOOD_B in n for n in drawn), names
    assert not any(BAD in n for n in drawn), "no picture of the plot that failed"
    report = z.read(next(n for n in names if n.endswith("report.qmd"))).decode()
    assert "This plot was not drawn." in report
    assert f"_render/{BAD}." not in report, "the report links no picture that is not in the bundle"
    assert f"_render/{GOOD_A}." in report
