"""Exploration: Apply in the Filters panel changes the data preview of the table viewed (D-0310, D-0327, D-0311, D-0505, D-0506) - the instances Eve runs.

Found 2026-12-06 (demo): under `pipeline_test` + `pipeline-exploration-simple`, Apply did not change the preview. The app runs in a process of its own
with a fresh user folder (never the shipped deployment's `user_data`).

# @deps
# consumes: app/handlers/filter_and_audit_handlers.py (_filter_apply), app/handlers/home_theater.py (_applied_for_view), app/tests/test_filters_cleared_on_recipe_change.py (helpers), app/tests/fresh_user_data.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_exploration_apply_browser.py -q
"""
from __future__ import annotations

import re
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_plot, set_view
from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_filters_cleared_on_recipe_change import _count_settled, _count_settled_below, _row_count, _stage_sample_filter
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_filters_panel, _wait_shiny

REPO = Path(__file__).resolve().parents[2]
INSTANCES = [
    ("testing/deployments/pipeline_test.yaml", "pipeline-exploration-simple"),
    ("testing/deployments/pipeline_test.yaml", "pipeline-exploration-advanced"),
    ("testing/deployments/pipeline_test.yaml", "developer"),
    ("testing/deployments/local.yaml", "developer"),
]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(params=INSTANCES, ids=[Path(i[0]).stem + "-" + i[1] for i in INSTANCES])
def app_url(request, tmp_path):
    deployment, features = request.param
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES=features, SPARMVET_DEPLOYMENT=with_fresh_user_data(deployment, tmp_path))
    with open(tmp_path / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        url = f"http://127.0.0.1:{port}/"
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=20)


@pytest.fixture
def user_dir(app_url, tmp_path) -> Path:
    return tmp_path / "user" / "SPARMVET-VIZ_APP"


def _activity(user_dir: Path) -> tuple:
    """What the app writes when it works: the newest write under the stored tables, the registers' revisions, the size of the audit logs. All equal twice = idle."""
    def newest(folder: Path) -> float:
        files = [f.stat().st_mtime_ns for f in folder.rglob("*") if f.is_file()] if folder.is_dir() else []
        return max(files, default=0)
    registers = tuple(sorted(f.stat().st_mtime_ns for f in user_dir.glob("sessions/s_*/session.json")))
    logs = tuple(sorted(f.stat().st_size for f in user_dir.glob("logs/audit_logs/*")))
    return newest(user_dir / "tables"), newest(user_dir / "audit_tables"), registers, logs


def _assert_idle(page: Page, user_dir: Path, what: str, settle_s: int = 90) -> None:
    """After `what` the app settles: within `settle_s` seconds two samples 10 s apart are equal (the work one action legitimately causes ends; a reactive loop rebuilds tables
    and rewrites the register without end), and then they stay equal for 20 s more."""
    _wait_shiny(page, 120_000)
    previous = _activity(user_dir)
    # a wrong folder would make every sample equal and the test pass without looking: the app has built tables and made its register by now
    assert previous[0] > 0 and previous[2], f"nothing under {user_dir}: the test looks at the wrong folder ({previous})"
    deadline = time.time() + settle_s
    while True:
        page.wait_for_timeout(10_000)
        now = _activity(user_dir)
        if now == previous:
            break
        previous = now
        assert time.time() < deadline, f"the app is still building or writing {settle_s} s after {what}: a reactive loop"
    page.wait_for_timeout(20_000)
    assert _activity(user_dir) == previous, f"the app wrote again after settling after {what}"
    assert not page.evaluate("() => document.documentElement.classList.contains('shiny-busy')"), f"the page stays busy after {what}"


def _start(page: Page, url: str) -> None:
    page.goto(url)
    # either the recipe selector (the full instance, empty choice) or the opened recipe shows: a fixed wait raced the start of the page (the selector came at 5 s)
    page.wait_for_selector("#data_analysis_recipe_id, #data_view", timeout=120_000)
    if page.locator("#data_analysis_recipe_id").count() and not page.locator("#data_view").count():
        _choose_recipe(page, "1_test_data_ST22_dummy")        # the full instance opens on the empty choice (D-0741)
    try:
        page.wait_for_selector("#data_view", timeout=240_000)
    except Exception:
        print("PAGE TEXT:", page.locator("body").inner_text()[:1500])
        raise
    _wait_shiny(page, OPENING_WAIT_MS)
    _open_filters_panel(page)
    set_view(page, "T3")
    _wait_shiny(page, 30_000)


def test_apply_changes_the_preview_and_reset_brings_it_back(page: Page, app_url: str):
    _start(page, app_url)
    unfiltered = _row_count(page)
    _stage_sample_filter(page)
    assert _row_count(page) == unfiltered, "staged only: nothing changes before Apply"
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    filtered = _count_settled_below(page, unfiltered)
    assert 1 <= filtered < unfiltered, f"Apply did not change the preview: {unfiltered} -> {filtered}"
    page.locator("#filter_apply").click()          # Apply twice: the same result
    _wait_shiny(page)
    assert _count_settled(page, filtered) == filtered
    page.locator("#filter_reset").click()
    _wait_shiny(page)
    assert _count_settled(page, unfiltered) == unfiltered


def test_a_table_change_clears_the_applied_filter_with_a_notice(page: Page, app_url: str):
    """D-0311: the viewed table changes (T3 -> T1 of another view key) -> filters removed, notice. Needs the key to exist in the instance with no selector."""
    _start(page, app_url)
    unfiltered = _row_count(page)
    _stage_sample_filter(page)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    assert _count_settled_below(page, unfiltered) < unfiltered
    set_view(page, "T1")
    _wait_shiny(page, 30_000)
    expect(page.locator("#filter_remove_0")).to_have_count(0, timeout=10_000)
    expect(page.locator(".shiny-notification").first).to_be_visible(timeout=10_000)


def test_apply_with_no_rows_changes_nothing(page: Page, app_url: str):
    _start(page, app_url)
    unfiltered = _row_count(page)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    assert _count_settled(page, unfiltered) == unfiltered


def test_the_app_goes_idle_after_apply_and_after_export(page: Page, app_url: str, user_dir: Path):
    _start(page, app_url)
    _assert_idle(page, user_dir, "opening")
    _stage_sample_filter(page)
    page.locator("#filter_apply").click()
    _assert_idle(page, user_dir, "Apply")
    if not page.locator("#export_bundle_download").is_visible():
        page.locator("#nav_accordion .accordion-button", has_text="Reproducibility bundle").first.click()
        _wait_shiny(page)
    try:
        expect(page.locator("#export_user_name")).to_be_visible(timeout=10_000)
    except AssertionError:
        print("PANELS:", page.locator("#nav_accordion .accordion-button").all_inner_texts())
        raise
    page.locator("#export_user_name").fill("autotest")
    stored = {f: f.stat().st_mtime_ns for f in (user_dir / "tables").rglob("*") if f.is_file()}
    # ready means: not grey AND the link has its address (D-0270); a press before that downloads nothing, or the page instead of the bundle
    button = page.locator("#export_bundle_download")
    expect(button).to_have_attribute("href", re.compile(r"download/export_bundle_download"), timeout=120_000)
    expect(button).not_to_have_class(re.compile("export-not-ready"), timeout=120_000)
    started = time.time()
    with page.expect_download(timeout=240_000) as info:
        page.locator("#export_bundle_download").click()
    info.value.path()          # waits until the bundle has been delivered whole
    rewritten = [f.name for f, t in stored.items() if f.exists() and f.stat().st_mtime_ns != t]
    print(f"EXPORT took {time.time() - started:.0f} s, stored tables {len(stored)}, rewritten by it {len(rewritten)}")
    _assert_idle(page, user_dir, "Export")
