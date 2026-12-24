"""A key typed in the Claude tab is found in no file the app writes or gives out (D-1143, D-1857).

The whole app runs, on a deployment for several users with the API backend. A made-up key is typed in the Claude tab of BLUEPRINT and used: the real `anthropic`
library goes through a proxy of this computer that refuses every connection, so the question ends in an error and nothing reaches Claude. Then HOME gives an export
bundle and a session zip. The key is searched in both zips (member by member), in every file of the user folder and of the app's home folder, in the server's
log and in the page. A second made-up key is planted in the environment of the app: it signs nothing in and it is found nowhere either.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_typed_key_stays_out_browser.py -q
"""
import socket
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.subprocess_env import app_command, app_env
from app.tests.test_blueprint_helper_access import _CaptureServer
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _choose_recipe, _open_app, _wait_shiny

REPO = Path(__file__).resolve().parents[2]
TYPED = "TYPED-KEY-SENTINEL-443"
PLANTED = "PLANTED-KEY-SENTINEL-443"
RECIPE = "1_test_data_ST22_dummy"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _files(folder: Path) -> tuple[Path, Path]:
    """An app features file (developer, with the API as the only way to Claude) and a deployment for several users, both written for this run."""
    text = (REPO / "config" / "app_features" / "developer.yaml").read_text(encoding="utf-8")
    text = text.replace("!include ../ui/", f"!include {REPO}/config/ui/")
    assert "backends: [claude_cli]" in text
    features = folder / "typed_key.yaml"
    features.write_text(text.replace("backends: [claude_cli]", "backends: [claude_api]"), encoding="utf-8")
    deployment = folder / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "users": "many", "default_app_features": "developer",
                                          "locations": {"data_analysis_recipes": str(REPO / "testing" / "recipes"), "user_data": str(folder / "user"),
                                                        "gallery": str(REPO / "assets" / "gallery_data")},
                                          "runtime": {"python_interpreter": "python"}}), encoding="utf-8")
    return features, deployment


def _where(secret: str, folder: Path) -> list:
    """Every file under `folder`, and every member of every zip there, that holds `secret`."""
    found = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        if secret.encode() in path.read_bytes():
            found.append(str(path))
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                found += [f"{path}!{name}" for name in archive.namelist() if secret.encode() in archive.read(name)]
    return found


@pytest.fixture
def running(tmp_path):
    features, deployment = _files(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    port, proxy = _free_port(), _CaptureServer()
    env = app_env(SPARMVET_APP_FEATURES=str(features), SPARMVET_DEPLOYMENT=str(deployment), HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
                  ANTHROPIC_LOG="debug")
    env["ANTHROPIC_API_KEY"] = PLANTED
    for name in ("HTTP_PROXY", "ALL_PROXY", "http_proxy", "all_proxy", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_CUSTOM_HEADERS", "ANTHROPIC_BASE_URL"):
        env.pop(name, None)
    env.update(HTTPS_PROXY=proxy.url, https_proxy=proxy.url, NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    log = tmp_path / "server.log"
    with open(log, "w") as out:
        proc = subprocess.Popen(app_command(port), cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(90):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url, log, tmp_path, proxy
        finally:
            proc.terminate()
            proc.wait(timeout=60)
            proxy.close()


def _nav(page: Page, name: str) -> None:
    page.locator("#sidebar_nav").get_by_text(name).first.click()
    _wait_shiny(page, timeout=60_000)


def test_a_typed_key_is_in_no_export_no_session_no_log_and_no_page(page: Page, running):
    url, log, folder, proxy = running
    _open_app(page, url)
    _choose_recipe(page, RECIPE)

    # the key is typed and used; the question ends in an error
    _nav(page, "Blueprint Architect")
    page.click("#bp-start_new")
    _wait_shiny(page, timeout=60_000)
    data = folder / "isolates.tsv"
    data.write_text("isolate\tweight\n001\t1.5\n002\t2.5\n", encoding="utf-8")
    page.fill("#bp-new_id", "key_check")
    page.set_input_files("#bp-data_files", str(data))
    expect(page.locator("text=isolates.tsv").first).to_be_visible(timeout=30_000)
    page.select_option("#bp-idcol_isolates_tsv", "isolate")
    page.select_option("#bp-kind_isolates_tsv", "data")
    page.click("#bp-create_session")
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=90_000)
    page.click("a[data-value='Claude']")
    page.locator("#bp-helper_on").check()
    expect(page.locator("#bp-helper_key_state")).to_contain_text("No API key yet", timeout=30_000)      # the planted key is not the person's
    assert page.locator("#bp-helper_key_remember").count() == 0                                          # several users: no keyring
    page.fill("#bp-helper_key", TYPED)
    page.click("#bp-helper_key_use")
    expect(page.locator("#bp-helper_key_state")).to_contain_text("typed in this session", timeout=30_000)
    page.fill("#bp-helper_message", "Please explain the table.")
    page.click("#bp-helper_ask")
    expect(page.locator("#bp-helper_note")).to_contain_text("could not be reached", timeout=90_000)
    assert TYPED not in page.content() and PLANTED not in page.content()
    assert "CONNECT api.anthropic.com:443 HTTP/1.1" in proxy.lines, "the question was stopped at the proxy of this computer"

    # the two things HOME gives out
    _nav(page, "Home")
    page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).click()
    page.locator("#export_user_name").fill("autotest")
    with page.expect_download(timeout=OPENING_WAIT_MS) as bundle:
        page.locator("#export_bundle_download").click()
    bundle.value.save_as(str(folder / "bundle.zip"))
    page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
    page.wait_for_selector("#session_export_active", timeout=60_000)
    with page.expect_download(timeout=OPENING_WAIT_MS) as session_zip:
        page.locator("#session_export_active").click()
    session_zip.value.save_as(str(folder / "session.zip"))

    with zipfile.ZipFile(folder / "bundle.zip") as archive:
        assert any("/session/" in name or name.startswith("session/") for name in archive.namelist()), "the bundle holds its session part"
    with zipfile.ZipFile(folder / "session.zip") as archive:
        assert any(name.endswith("session.json") for name in archive.namelist())
    logged = log.read_text(encoding="utf-8", errors="replace")
    assert "127.0.0.1" in logged and "Please explain the table." in logged, "the library's own debug log was written, so the search of the log can fail"
    assert _where(RECIPE, folder), "the search looks inside the files"
    assert _where(TYPED, folder) == []
    assert _where(PLANTED, folder) == []
    assert TYPED not in page.content() and PLANTED not in page.content()
