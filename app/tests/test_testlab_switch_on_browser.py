"""TEST_LAB switched on by its flag alone, in a setup that is not `developer`, has its right panel, and Undo works there (D-1757, D-1888).

# @deps
# consumes: config/app_features/pipeline-exploration-simple.yaml, config/ui/sidebars/testlab_standard_right.yaml, app/src/ui.py, app/handlers/home_theater.py, app/tests/testlab_samples.py
# @end_deps

The file of the test is a copy of `pipeline-exploration-simple`, whose HOME has no right panel, with only the flag `test_lab_enabled` changed. No shipped file changes.
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, expect

from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_command, app_env
from app.tests.testlab_samples import write_example

REPO = Path(__file__).resolve().parents[2]
SHIPPED = REPO / "config/app_features/pipeline-exploration-simple.yaml"
DEPLOYMENT = "testing/deployments/pipeline_test.yaml"
OPENING_WAIT_MS = 120_000


def _own_features_file(tmp_path: Path) -> Path:
    text = SHIPPED.read_text(encoding="utf-8")
    assert text.count("test_lab_enabled: false") == 1, "the shipped file changed: adapt this test"
    text = text.replace("test_lab_enabled: false", "test_lab_enabled: true")
    text = text.replace("!include ../ui/sidebars/", f"!include {REPO}/config/ui/sidebars/")
    path = tmp_path / "with-test-lab.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait(page: Page) -> None:
    page.wait_for_timeout(300)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=OPENING_WAIT_MS)
    page.wait_for_timeout(300)


def _expect_no_right_panel(page: Page) -> None:
    """In HOME of this setup the panel takes no width: it is closed, not only empty."""
    page.wait_for_function("() => { const e = document.getElementById('audit_sidebar'); return !!e && e.getBoundingClientRect().width < 1; }", timeout=30_000)


def _decide_one_and_undo(page: Page, files: dict) -> None:
    page.set_input_files("#tl-files", [str(p) for p in files.values()])
    _wait(page)
    for i in range(3):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    cards = page.locator(".spv-tl-filecard")
    cards.nth(0).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(0).locator("input[type=radio]").check()
    _wait(page)
    cards.nth(1).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(2).locator("select").nth(2).select_option(index=1)
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    nav = page.locator("#nav_sidebar #tl-steps_nav")
    nav.locator(".spv-tl-node:has-text('3 Inside')").click()
    _wait(page)
    page.locator(".theater-container-main button.spv-tl-primary").click()
    _wait(page)
    nav.locator(".spv-tl-node:has-text('4 Items')").click()
    _wait(page)
    page.locator(".theater-container-main .spv-tl-choice").first.click()
    _wait(page)
    right = page.locator("#audit_sidebar")
    expect(right).to_contain_text("Decisions made: 1.")
    right.locator("button:has-text('Undo')").click()
    _wait(page)
    expect(right.locator(".spv-tl-decision")).to_have_count(0)


def test_the_flag_alone_gives_the_right_panel_and_undo_works(page: Page, tmp_path):
    log = tmp_path / "server.log"
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=str(_own_features_file(tmp_path)),
                  SPARMVET_DEPLOYMENT=with_fresh_user_data(DEPLOYMENT, tmp_path))
    files = write_example(tmp_path)
    with open(log, "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(60):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            page.set_viewport_size({"width": 1400, "height": 900})
            page.goto(url)
            expect(page.locator(".view-title-banner, .nav-link").first).to_be_visible(timeout=OPENING_WAIT_MS)
            _wait(page)
            toggle = page.locator("button.collapse-toggle[aria-controls='audit_sidebar']")
            expect(toggle).to_be_hidden()                                              # HOME of this setup has no right panel
            _expect_no_right_panel(page)
            page.locator("#sidebar_nav").get_by_text("Test Lab").first.click(timeout=OPENING_WAIT_MS)
            expect(page.locator("#nav_sidebar #tl-steps_nav .spv-tl-node").first).to_be_visible(timeout=60_000)
            expect(page.locator("#audit_sidebar #tl-right_view")).to_be_visible(timeout=60_000)
            expect(toggle).to_be_visible()
            _decide_one_and_undo(page, files)
            page.locator("#sidebar_nav").get_by_text("Home").first.click()
            _wait(page)
            expect(toggle).to_be_hidden()
            expect(page.locator("#audit_sidebar #tl-right_view")).to_be_hidden()
            _expect_no_right_panel(page)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    text = log.read_text()
    assert not any(marker in text for marker in ("Unhandled error", "Traceback", "ReactiveWarning")), text[-1500:]
