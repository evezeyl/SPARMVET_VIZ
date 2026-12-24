"""TEST_LAB can be switched on by the configuration files, in a setup that is not `developer` (D-1757).

# @deps
# consumes: config/app_features/pipeline-exploration-advanced.yaml, config/ui/sidebars/testlab_standard_left.yaml, config/ui/sidebars/testlab_standard_right.yaml, app/src/ui.py, app/handlers/home_theater.py
# @end_deps

The file of the test is a copy of `pipeline-exploration-advanced` with what the deployment guide says to set:
the flag `test_lab_enabled` and the two TEST_LAB side panels. No shipped file changes.
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, expect

from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_command, app_env

REPO = Path(__file__).resolve().parents[2]
SHIPPED = REPO / "config/app_features/pipeline-exploration-advanced.yaml"
DEPLOYMENT = "testing/deployments/pipeline_test.yaml"
OFF_PANELS = """  test_lab:
    left_sidebar:
      visible: false
      panels: []
    right_sidebar:
      visible: false
      panels: []
"""
ON_PANELS = """  test_lab:
    left_sidebar: !include ../ui/sidebars/testlab_standard_left.yaml
    right_sidebar: !include ../ui/sidebars/testlab_standard_right.yaml
"""


def _own_features_file(tmp_path: Path) -> Path:
    text = SHIPPED.read_text(encoding="utf-8")
    assert text.count("test_lab_enabled: false") == 1 and text.count(OFF_PANELS) == 1, "the shipped file changed: adapt this test"
    text = text.replace("test_lab_enabled: false", "test_lab_enabled: true").replace(OFF_PANELS, ON_PANELS)
    text = text.replace("!include ../ui/sidebars/", f"!include {REPO}/config/ui/sidebars/")
    path = tmp_path / "with-test-lab.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_a_setup_that_is_not_developer_switches_test_lab_on(page: Page, tmp_path):
    log = tmp_path / "server.log"
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=str(_own_features_file(tmp_path)),
                  SPARMVET_DEPLOYMENT=with_fresh_user_data(DEPLOYMENT, tmp_path))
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
            page.goto(url)
            expect(page.locator(".view-title-banner, .nav-link").first).to_be_visible(timeout=120_000)
            page.locator("#sidebar_nav").get_by_text("Test Lab").first.click(timeout=120_000)
            expect(page.locator(".spv-tl-screen")).to_have_count(1)
            expect(page.locator("#nav_sidebar #tl-steps_nav .spv-tl-node").first).to_be_visible(timeout=60_000)      # the menu of the tools
            expect(page.locator("#audit_sidebar #tl-right_view")).to_be_attached(timeout=60_000)      # the decisions of the open tool, with Undo
            expect(page.locator("#audit_sidebar")).to_be_visible()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    text = log.read_text()
    assert not any(marker in text for marker in ("Unhandled error", "Traceback", "ReactiveWarning")), text[-1500:]
