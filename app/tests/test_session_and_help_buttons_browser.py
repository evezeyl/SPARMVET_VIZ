"""HOME and GALLERY, in a browser (developer app features): the buttons that no browser test had clicked (BUTTONS-NO-BROWSER-CLICK).

1. "?" in the left panel (`btn_help_ws`) opens the quick help of the user space that is open.
2. "Cancel" of "This session already exists" (`session_import_cancel`, D-0281) writes nothing.
3. "Replace" of the same question (`session_import_replace`) puts the imported session in the place of the stored one.

The template is ST22 with its example data, in the demo deployment, in a fresh user folder.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_and_help_buttons_browser.py -q

# @deps
# consumes: app/handlers/home_theater.py (_show_workspace_help), app/handlers/session_handlers.py (_finish_import, _answer_import), app/tests/test_home_no_recipe_at_start_browser.py (_App)
# @end_deps
"""
from __future__ import annotations

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.modules.session_manager import SessionManager, make_audit_step
from app.tests.browser_view import open_left_panel
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

RECIPE = "1_test_data_ST22_dummy"
REASON = "a step written after the zip was made"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("session_buttons")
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


def _files(user) -> dict:
    root = user / "SPARMVET-VIZ_APP"
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_the_help_button_shows_the_help_of_the_user_space_that_is_open(page: Page, app):
    _open_app(page, app.url)
    title = page.locator(".modal-title")
    body = page.locator(".modal-body")

    page.locator("#btn_help_ws").click()
    expect(title).to_have_text("Home — Help", timeout=15_000)
    expect(body).to_contain_text("The mode and the header strip")
    page.locator(".modal-footer button", has_text="Close").click()
    expect(page.locator(".modal-dialog")).to_have_count(0, timeout=15_000)

    page.locator("#sidebar_nav a[data-value='Gallery']").click()
    _wait_shiny(page, OPENING_WAIT_MS)
    page.locator("#btn_help_ws").click()
    expect(title).to_have_text("Gallery — Help", timeout=15_000)
    expect(body).to_contain_text("curated browser of visualization examples")
    expect(body).not_to_contain_text("The mode and the header strip")
    page.locator(".modal-footer button", has_text="Close").click()
    expect(page.locator(".modal-dialog")).to_have_count(0, timeout=15_000)


def test_cancel_writes_nothing_and_replace_puts_the_imported_session_in_the_place_of_the_stored_one(page: Page, app, tmp_path):
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)      # the page answers "Continue" to the example-data question: the app makes the session
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    manager = SessionManager(app.user)
    (register,) = [p for p in manager.root.glob("s_*") if p.is_dir()]
    sid = register.name
    zip_path = tmp_path / "session.zip"
    zip_path.write_bytes(manager.export_session_zip(sid))
    # the stored session now holds a step that the zip does not have
    recipe_sha = manager.read_register(sid)["data_analysis_recipe_sha256"]
    step = make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, REASON, place="T2:samples_with_era")
    manager.write_t3_ghost(sid, [step], {}, recipe_sha256=recipe_sha)

    def holds_the_step() -> bool:
        return any(REASON.encode() in data for name, data in _files(app.user).items() if name.startswith("sessions/"))

    assert holds_the_step()
    open_left_panel(page, "Session")
    page.wait_for_selector("#session_groups_accordion", timeout=15_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    before = _files(app.user)
    dialog = page.locator(".modal-dialog")

    # Cancel
    page.set_input_files("#session_import_upload", str(zip_path))
    expect(dialog).to_contain_text("This session already exists", timeout=30_000)
    page.locator("#session_import_cancel").click()
    expect(dialog).to_have_count(0, timeout=15_000)
    _wait_shiny(page)
    expect(page.locator(".shiny-notification", has_text="Imported")).to_have_count(0)
    after = _files(app.user)
    assert sorted(after) == sorted(before), "Cancel added or removed a file"
    assert [n for n in before if before[n] != after[n]] == [], "Cancel changed a file"

    # Replace
    page.set_input_files("#session_import_upload", str(zip_path))
    expect(dialog).to_contain_text("This session already exists", timeout=30_000)
    page.locator("#session_import_replace").click()
    expect(dialog).to_have_count(0, timeout=15_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("replaced the stored session", timeout=30_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    assert not holds_the_step(), "the stored session is still there: the step written after the zip is in it"
    assert [p.name for p in manager.root.glob("s_*") if p.is_dir()] == [sid], "Replace keeps one session with the same id"
    assert "imported" in [e["kind"] for e in manager.read_register(sid)["events"]]
