"""Every shipped app features file starts the app and renders the Home page without a server error.

Why: until 2026-11-07 the two app features meant for researchers (standalone, pipeline-exploration-advanced)
ended on a blank page because a state object was only created in developer mode; the browser suite ran
under `qa` only, so nothing noticed. Each app features is launched here with a deployment that suits it.
It also checks what each setup switches off (`_check_what_the_app_features_hides`): these checks stand here because this file starts every setup in every test run.
Browser test: needs Playwright and takes about 15 s per app features.
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_command, app_env
from playwright.sync_api import Page, expect
from app.tests.browser_view import PROGRESS
from app.tests.test_shiny_smoke import _open_filters_panel

REPO = Path(__file__).resolve().parents[2]
LOCAL = "testing/deployments/local.yaml"
PIPELINE = "testing/deployments/pipeline_test.yaml"
# The opening of the default recipe blocks the server (a stated limit, D-1303, task OPENING-BLOCKS-THE-SERVER): the banner took 34-44 s under
# load 9-13, the same on c5de238a and on dev (measured 2026-12-15). A 40 s wait failed by chance, so both waits for the opening use this budget.
OPENING_WAIT_MS = 120_000
CASES = [
    ("developer", LOCAL),
    ("qa", LOCAL),
    ("standalone", LOCAL),
    ("pipeline-exploration-advanced", PIPELINE),
    ("pipeline-exploration-simple", PIPELINE),
    ("pipeline-static", PIPELINE),
    ("demo-vetinst", "testing/deployments/demo-vetinst.yaml"),
    ("web-demo", "testing/deployments/web-demo.yaml"),
]
# app features whose blueprint_enabled flag is on: the Blueprint Architect tab must exist and open
WITH_BLUEPRINT = {"developer", "qa", "standalone"}
SERVER_ERRORS = ("Unhandled error", "Traceback", "ReactiveWarning")


def _wait_opening_done(page: Page, timeout_s: int = 180) -> None:
    """Waits until the recipe opening has ended: the page is not busy and no progress notification is shown, for 3 checks in a row.

    Why: the opening runs on the event-loop thread of the app, which answers a stop signal only after it ends. The opening
    shows a Shiny progress notification while it works and the page is `shiny-busy` until its answer arrives; this holds for
    every app features file, also the non-interactive ones that have no `#data_view` to wait for.
    """
    idle_js = f"""() => !document.documentElement.classList.contains('shiny-busy')
        && document.querySelectorAll('{PROGRESS}').length === 0"""
    stable = 0
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        stable = stable + 1 if page.evaluate(idle_js) else 0
        if stable >= 3:
            return
        time.sleep(1)
    raise AssertionError(f"the recipe opening did not end within {timeout_s} s")


class _PlainLoader(yaml.SafeLoader):
    """Reads an app features file as it is: the `!include` of the sidebar files is not followed, the flags do not need it."""


_PlainLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


def _flags(app_features: str) -> dict:
    return yaml.load((REPO / "config" / "app_features" / f"{app_features}.yaml").read_text(encoding="utf-8"), Loader=_PlainLoader)["flags"]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_every_shipped_app_features_is_covered():
    shipped = {p.stem for p in (REPO / "config/app_features").glob("*.yaml")}
    assert shipped == {name for name, _ in CASES}


# The files that hide the template selector (app_features_scoping_guide.md section 3). Named here, not read from the file: a file that loses `visible: false` must fail.
SELECTOR_HIDDEN = ("pipeline-static", "pipeline-exploration-simple", "demo-vetinst", "web-demo")


def _check_what_the_app_features_hides(page: Page, app_features: str, interactive: bool, audit: bool) -> None:
    """What a setup switches off is not on the page at all (ADR-071): the right panel, the Gallery, the template selector and, without the audit, everything that makes or shows an audit step.

    Checked here, where the app of each setup is started, so that it runs in every test run: a test that waits for the run to be launched under one setup is skipped under `qa`."""
    settings = yaml.load((REPO / "config" / "app_features" / f"{app_features}.yaml").read_text(encoding="utf-8"), Loader=_PlainLoader)
    if app_features in ("pipeline-static", "pipeline-exploration-simple"):
        assert page.locator("#audit_sidebar").count() == 0, "a right panel that is switched off still takes its place on the page"
    gallery = page.locator("#sidebar_nav").get_by_role("tab", name="Gallery", exact=True)
    assert gallery.count() == (1 if settings["flags"].get("gallery_enabled") else 0), "the Gallery tab does not follow gallery_enabled"
    if app_features in SELECTOR_HIDDEN:
        assert page.locator("#nav_accordion").get_by_text("Data analysis templates").count() == 0, "the template selector is hidden in this setup"
    if audit:
        return
    if interactive:
        _open_filters_panel(page)
        page.locator("#filter_add_row").wait_for(state="attached", timeout=30_000)          # the panel where Try would stand is drawn: absence below means something
    for selector in ("#home_mode", "#shown_band_ui", "#acc_lineage", "#lineage_root", ".spv-stepbar", "#step_try", "#step_try_drop", "button[id^='place_add_']",
                     "#trial_discard", "#trial_entry_ui .spv-trial-entry", ".spv-trial-panel"):
        assert page.locator(selector).count() == 0, f"{selector} exists without the audit"
    bar = page.locator("#step_bar_ui")
    assert bar.count() == 0 or bar.inner_text().strip() == "", "the step bar holds something without the audit"


@pytest.mark.parametrize("app_features, deployment", CASES)
def test_app_features_renders_home_without_server_error(page: Page, tmp_path, app_features, deployment):
    log = tmp_path / "server.log"
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=app_features, SPARMVET_DEPLOYMENT=with_fresh_user_data(deployment, tmp_path))
    if deployment == LOCAL:
        # D2 (D-0741): the local deployment names no recipe and its selector is visible, so HOME opens on the empty choice and builds nothing; this test is about
        # the Home that is built, so the run names the recipe (the empty choice has its own browser test: test_home_no_recipe_at_start_browser.py)
        env["SPARMVET_DATA_ANALYSIS_RECIPE"] = "1_test_data_ST22_dummy"
    with open(log, "w") as out:
        proc = subprocess.Popen(app_command(port),
                                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(60):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            page.goto(url)
            # the data analysis recipe title banner or a plot group tab proves that Home was built
            expect(page.locator(".view-title-banner, .nav-link").first).to_be_visible(timeout=OPENING_WAIT_MS)
            # F-26 / PROCESSING-ISSUES-RENAME-1: the regression this guards against is a real one —
            # processing_issues_ui (then pipeline_issues_ui) was defined but never mounted in any
            # app features, for every app features, since the original commit. Left sidebar, not
            # right, so this must hold even for pipeline-static (no right sidebar at all).
            # the banner is drawn before the left sidebar is: wait for the output (a condition), then check it is there once. An immediate count() saw 0
            # in a long loaded run (2026-12-01) and passed alone; an output that is never mounted still fails, after the wait.
            expect(page.locator("#processing_issues_ui"), "Processing Issues output must be mounted in every app features (left sidebar, never gated)").to_have_count(1, timeout=60_000)
            # 2026-11-08: Alerts moved from the right sidebar to the left (between Navigation
            # and the accordion) for the same reason — pipeline-static/pipeline-exploration-simple
            # have no right sidebar at all.
            expect(page.locator("#notification_log_panel_ui"), "Alerts output must be mounted in every app features (left sidebar, never gated)").to_have_count(1, timeout=60_000)
            # slice B: the header strip. The data choice exists with interactivity; the mode switch only with the audit on; Compare only in
            # Audit mode (so never in the first view of a setup). simple: Exploration without a switch; static: no strip.
            flags = _flags(app_features)
            interactive, audit = bool(flags.get("interactivity_enabled")), bool(flags.get("t3_sandbox_enabled"))
            # the default recipe of the demo opens (30 tables, 20 plots drawn once, D-0326) before the strip is drawn: a long wait, as in test_shiny_smoke
            expect(page.locator("#data_view")).to_have_count(1 if interactive else 0, timeout=OPENING_WAIT_MS)
            assert page.locator("#home_mode").count() == (1 if interactive and audit else 0), "the mode switch follows the audit flag"
            assert page.locator("#audit_compare").count() == 0, "Compare is not shown in Exploration"
            print(f"HEADER {app_features}: data choice={interactive} mode switch={interactive and audit}")
            _wait_opening_done(page)
            time.sleep(4)
            _check_what_the_app_features_hides(page, app_features, interactive, audit)
            # D-1334 (EXPORT-IMPORT-SWITCH-PER-SETUP): each import control exists only when its panel exists AND its own switch is on (off means not created)
            want_bundle = bool(flags.get("export_enabled")) and bool(flags.get("bundle_import_enabled", True))
            want_zip = bool(flags.get("session_management_enabled")) and bool(flags.get("session_zip_import_enabled", True))
            # wait for the panel itself first (a condition), so that "0" means "the panel is there without the control", not "the panel is not drawn yet"
            # (the output of a closed accordion panel is not drawn: open each panel that the setup has)
            accordion = page.locator("#nav_accordion")
            if flags.get("export_enabled"):
                accordion.get_by_text("Reproducibility bundle", exact=True).click()
                expect(page.locator("#export_user_name")).to_have_count(1, timeout=60_000)
            if flags.get("session_management_enabled"):
                accordion.get_by_text("Session", exact=True).click()
                expect(page.locator(".upload-row, #session_delete_all_btn, :text('No saved sessions')").first).to_be_attached(timeout=60_000)
            expect(page.locator("#import_bundle_upload"), "the bundle import control does not follow bundle_import_enabled").to_have_count(1 if want_bundle else 0)
            expect(page.locator("#session_import_upload"), "the session zip import control does not follow session_zip_import_enabled").to_have_count(1 if want_zip else 0)
            tab = page.get_by_text("Blueprint Architect", exact=True)
            if app_features in WITH_BLUEPRINT:
                tab.first.click()
                expect(page.locator("#bp-start_new")).to_be_visible(timeout=20_000)      # the new BLUEPRINT screen (BP-S18)
                time.sleep(3)
            else:
                assert tab.count() == 0, "the Blueprint Architect tab is shown although blueprint_enabled is off"
            # the new TEST_LAB screen (TL9a): positive inclusion (ADR-071), no element of it unless test_lab_enabled is on; with it on, it exists once and opens
            want_testlab = bool(flags.get("test_lab_enabled"))
            expect(page.locator(".spv-tl-screen"), "the TEST_LAB screen does not follow test_lab_enabled").to_have_count(1 if want_testlab else 0)
            if want_testlab:
                page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
                expect(page.locator("#nav_sidebar #tl-steps_nav .spv-tl-node").first).to_be_visible(timeout=60_000)      # the menu is in the frame's left panel (TL9b)
                expect(page.locator("#tl-menu"), "the menu of TEST_LAB").to_have_count(1)
            else:
                assert page.locator("[id^='tl-']").count() == 0 and page.get_by_text("Prepare files for HOME").count() == 0
                assert page.locator("#tl_dummy_ui, #tl_anon_ui").count() == 0, "an earlier tool of TEST_LAB exists with the flag off"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
                pytest.fail("the app did not stop within 60 s after the stop signal (it was killed)")
    text = log.read_text()
    assert not any(marker in text for marker in SERVER_ERRORS), text[-1500:]
