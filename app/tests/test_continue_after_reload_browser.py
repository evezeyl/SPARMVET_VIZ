"""The demo order: work, reload the page, choose the template, "Continue this session" (D-1058): the plots and the audit step come back. Browser, developer app features, one process.

Eve restores and continues sessions in the demo, also after a reload of the page. The template is ST22 with its example data, in the demo deployment, in a fresh user folder.
Expected, stated before the run (D-0561):
1. the first run on the example data asks the question; "Continue" opens the recipe (tab "Quality Control");
2. one audit step is added in Audit mode (a session is made and the step is saved in it);
3. after a reload the page opens on the empty choice; choosing ST22 lists the session (nothing is loaded, no tab);
4. "Continue this session" opens Audit mode (the session holds a step): a plot is drawn, the plot of the step too, the audit step is in the right panel, and the session is the same one (no second session on disk).

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_continue_after_reload_browser.py -q
"""
from __future__ import annotations

import shutil

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests import example_data_page as edp
from app.tests.browser_view import add_condition_step, open_plot, set_mode, show_plot, show_the_plots_table
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _open_filters_panel, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # this module answers the question and the list by hand
ANSWERS_THE_SESSION_LIST = True

RECIPE = "1_test_data_ST22_dummy"
REASON = "a step added before the reload"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("continue_reload")
    user = tmp / "user"
    user.mkdir()
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.user = user
        yield a


def _registers(app):
    from app.modules import session_register as sr
    root = app.user / "SPARMVET-VIZ_APP" / "sessions"
    return [p for p in sorted(root.glob("s_*")) if (p / sr.REGISTER_FILE).is_file()] if root.is_dir() else []


def _reasons(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('.spv-audit-reason')].map(e => e.textContent.replace(/^Reason: /, ''))")


def test_work_reload_choose_continue_brings_the_plots_and_the_step_back(page: Page, app):
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    edp.answer(page, "continue")                      # 1
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    open_plot(page, "mlst_bar")
    _open_filters_panel(page)
    set_mode(page, "audit")
    show_plot(page, "mlst_bar")
    show_the_plots_table(page)                   # a figure is never a place for a step (D-1456): the step is written at the table the plot reads
    add_condition_step(page, "year", "gt", 1900, REASON, 1)      # 2
    assert len(_registers(app)) == 1

    page.reload()                                      # 3
    _open_app(page, app.url)
    assert page.locator(".nav-link:has-text('Quality Control')").count() == 0, "the reload opened a recipe by itself"
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    expect(page.locator("#home_session_list")).to_be_visible(timeout=60_000)
    assert page.locator(".nav-link:has-text('Quality Control')").count() == 0, "the list is shown with nothing loaded"

    page.locator(".spv-session-list-continue").first.click()      # 4
    # a session that holds audit steps opens in Audit mode (P-B5): no group tabs, one plot area with the plot the step was made for
    expect(page.locator("#home_mode input[value=audit]")).to_be_checked(timeout=OPENING_WAIT_MS)
    expect(page.locator(".spv-audit-plot-area")).to_contain_text("Plot shown:", timeout=OPENING_WAIT_MS)      # the default plot (the one the tab had), a figure is drawn
    expect(page.locator(".spv-audit-plot-area img, .spv-audit-plot-area svg").first).to_be_attached(timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    show_plot(page, "mlst_bar")      # the plot the step was made for: its figure is drawn and the step is in the right panel
    expect(page.locator("#plot_cell_mlst_bar img, #plot_cell_mlst_bar svg").first).to_be_attached(timeout=OPENING_WAIT_MS)
    page.wait_for_function("() => [...document.querySelectorAll('.spv-audit-reason')].length > 0", timeout=30_000)
    assert _reasons(page) == [REASON], _reasons(page)
    assert len(_registers(app)) == 1, "Continue made a second session"
