"""HOME, in a browser (developer app features): what happens to an action when the page loses its connection (RECONNECT-RESEND-UNTESTED). The action is done once or not at all, never twice.

As built: the app does not allow a page to connect again (`session.allow_reconnect` is never called), so a page that lost its connection sends nothing again. It shows Shiny's grey cover, and the
user loads the page again.

The cut is made in the page, at one of two moments:
- "at once": the socket is closed right after the message of the click (or of the end of the upload) is handed to it. The app may drop an action it has not taken up yet (seen: it does), so here the
  test asks for at most one, and that what is stored is what the log says;
- "once the app acts": the socket is closed at the first progress message the app sends back. The action is then done exactly once.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_lost_connection_browser.py -q

# @deps
# consumes: app/handlers/trial_handlers.py ("Confirm and add"), app/handlers/session_handlers.py (the import of a session zip), app/modules/audit_log.py, app/tests/test_home_no_recipe_at_start_browser.py (_App)
# @end_deps
"""
from __future__ import annotations

import json
import shutil
import time

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.modules import audit_log
from app.modules.session_manager import SessionManager
from app.tests.browser_view import open_left_panel, open_plot, set_mode, show_plot, show_the_plots_table, stage_condition, try_staged
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _open_filters_panel, _wait_shiny

RECIPE = "1_test_data_ST22_dummy"
REASON = "a step added while the connection was lost"
COVER = "#shiny-disconnected-overlay"
ADD_CLICK = r'place_add_\d+_\d+:shiny\.action":\s*1\b'
UPLOAD_START = r'"method":\s*"uploadInit"'
UPLOAD_END = r'"method":\s*"uploadEnd"'
PROGRESS = r'^\{"progress"'


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("lost_connection")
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


@pytest.fixture
def fresh(app):
    """No stored session and no audit log before the test."""
    for folder in (app.user / "SPARMVET-VIZ_APP" / "sessions", app.user / "SPARMVET-VIZ_APP" / "logs" / "audit_logs"):
        shutil.rmtree(folder, ignore_errors=True)
    return app


def _cut_after(page: Page, pattern: str, answer: str = "") -> None:
    """From now on: the socket of the page closes right after a message that matches `pattern` is handed to it; with `answer`, at the first message of the app after it that matches `answer`.
    What the page tries to send is kept in `window.__spvSent`."""
    page.evaluate("""([pattern, answer]) => { const socket = Shiny.shinyapp.$socket; const send = socket.send.bind(socket); const receive = socket.onmessage; let armed = false; window.__spvSent = [];
        socket.send = (data) => { send(data); window.__spvSent.push(String(data));
            if (new RegExp(pattern).test(String(data))) { if (answer) armed = true; else socket.close(); } };
        socket.onmessage = (event) => { receive.call(socket, event); if (armed && new RegExp(answer).test(String(event.data))) socket.close(); }; }""", [pattern, answer])


def _sent(page: Page, pattern: str) -> int:
    return page.evaluate("(pattern) => window.__spvSent.filter(d => new RegExp(pattern).test(d)).length", pattern)


def _page_is_cut_off_and_stays_so(page: Page) -> None:
    """The grey cover is on the page and Shiny has planned no new connection: nothing can be sent again."""
    expect(page.locator(COVER)).to_be_attached(timeout=60_000)
    assert page.evaluate("() => [Shiny.shinyapp.$socket, Shiny.shinyapp.$allowReconnect, Shiny.shinyapp.scheduledReconnect === undefined]") == [None, False, True]


def _records(app, event: str) -> list[dict]:
    folder = app.user / "SPARMVET-VIZ_APP" / "logs" / "audit_logs"
    found = []
    for log in sorted(folder.glob(f"*{audit_log.LOG_SUFFIX}")) if folder.is_dir() else []:
        found += [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    return [r for r in found if r.get("event") == event]


def _until(said, what: str, timeout: float = 120) -> None:
    end = time.monotonic() + timeout
    while not said():
        assert time.monotonic() < end, f"the app did not {what} in {timeout} s"
        time.sleep(0.2)


def _app_is_quiet(page: Page, app) -> None:
    """A second page is served only when the app has finished what the first one asked: its event loop does one thing at a time."""
    other = page.context.browser.new_page()
    try:
        other.goto(app.url)
        _open_app(other, app.url)
    finally:
        other.close()


def _reasons(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('.spv-audit-reason')].map(e => e.textContent).filter(t => t.startsWith('Reason: ')).map(t => t.slice(8))")


def _try_a_step(page: Page, app) -> None:
    """Open the demo template, try one condition in Audit mode and type its reason: the button "Confirm and add" is ready."""
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)      # the page answers "Continue" to the example-data question
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    open_plot(page, "mlst_bar")
    _open_filters_panel(page)
    set_mode(page, "audit")
    show_plot(page, "mlst_bar")
    show_the_plots_table(page)
    stage_condition(page, "year", "gt", 1900)
    try_staged(page)
    box = page.locator("input[id^='trial_reason_']")
    box.fill(REASON)
    box.press("Tab")
    _wait_shiny(page)
    expect(page.locator("button[id^='place_add_']").first).to_be_enabled(timeout=15_000)


def _come_back(page: Page, app) -> None:
    """Load the page again and continue the session."""
    page.reload()
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    page.wait_for_selector(".spv-audit-plot-area, .nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _stored_with_the_reason(app) -> bool:
    root = app.user / "SPARMVET-VIZ_APP" / "sessions"
    return any(REASON.encode() in p.read_bytes() for p in root.rglob("*") if p.is_file())


@pytest.mark.parametrize("answer", ["", PROGRESS], ids=["at-once", "once-the-app-acts"])
def test_a_step_whose_click_was_sent_when_the_connection_dropped_is_added_at_most_once(page: Page, fresh, answer):
    app = fresh
    _try_a_step(page, app)
    _cut_after(page, ADD_CLICK, answer)
    page.locator("button[id^='place_add_']").first.click()
    _page_is_cut_off_and_stays_so(page)
    if answer:
        _until(lambda: _records(app, audit_log.EVENT_ADDED) and _stored_with_the_reason(app), "add the step")
    page.locator("button[id^='place_add_']").first.dispatch_event("click")      # the user presses again on the page that is cut off
    _app_is_quiet(page, app)

    assert _sent(page, ADD_CLICK) == 1, "the page handed the click over again"
    added = len(_records(app, audit_log.EVENT_ADDED))
    assert added == 1 if answer else added <= 1, _records(app, audit_log.EVENT_ADDED)
    _come_back(page, app)
    assert _stored_with_the_reason(app) == bool(added), "the stored session and the audit log do not say the same"
    if added:
        expect(page.locator("#home_mode input[value=audit]")).to_be_checked(timeout=OPENING_WAIT_MS)      # a session with a step opens in Audit mode
        show_plot(page, "mlst_bar")
        page.wait_for_function("() => document.querySelectorAll('.spv-audit-reason').length > 0", timeout=30_000)
        assert _reasons(page) == [REASON]
    assert len(_records(app, audit_log.EVENT_ADDED)) == added
    assert _records(app, audit_log.EVENT_REMOVED) == []


def test_a_click_made_after_the_connection_dropped_does_nothing_and_the_page_says_it_is_cut_off(page: Page, fresh):
    app = fresh
    _try_a_step(page, app)
    _cut_after(page, r"^$")
    page.evaluate("() => Shiny.shinyapp.$socket.close()")
    _page_is_cut_off_and_stays_so(page)
    page.locator("button[id^='place_add_']").first.dispatch_event("click")
    _app_is_quiet(page, app)

    assert _records(app, audit_log.EVENT_ADDED) == []
    page.reload()
    _open_app(page, app.url)
    expect(page.locator(COVER)).to_have_count(0)
    assert _records(app, audit_log.EVENT_ADDED) == []


@pytest.mark.parametrize("cut_at, answer, least, most", [(UPLOAD_END, PROGRESS, 1, 1), (UPLOAD_END, "", 0, 1), (UPLOAD_START, "", 0, 0)],
                         ids=["once-the-app-acts", "at-once", "before-the-file-is-sent"])
def test_an_upload_cut_off_is_done_at_most_once(page: Page, fresh, tmp_path, cut_at, answer, least, most):
    app = fresh
    _open_app(page, app.url)
    page.locator("#data_analysis_recipe_id").select_option(RECIPE)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    manager = SessionManager(app.user)
    (stored,) = [p for p in manager.root.glob("s_*") if p.is_dir()]
    sid = stored.name
    zip_path = tmp_path / "session.zip"
    # a session that has a log: the zip carries it, and the import goes on with ONE line "imported" (D-1318; a zip with no log gets no line)
    audit_log.AuditLog(audit_log.log_path(app.user / "SPARMVET-VIZ_APP" / "logs" / "audit_logs", sid)).append(audit_log.EVENT_OPENED, {})
    zip_path.write_bytes(manager.export_session_zip(sid))
    page.goto("about:blank")      # no page holds the session while it is deleted
    manager.delete_session(sid)
    assert not (manager.root / sid).exists()

    _open_app(page, app.url)
    open_left_panel(page, "Session")
    page.wait_for_selector("#session_import_upload", state="attached", timeout=15_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    _cut_after(page, cut_at, answer)
    page.set_input_files("#session_import_upload", str(zip_path))
    _page_is_cut_off_and_stays_so(page)
    if least:
        _until(lambda: _records(app, audit_log.EVENT_IMPORTED), "import the session")
    _app_is_quiet(page, app)

    assert _sent(page, cut_at) == 1, "the page sent the upload again"
    imported = len(_records(app, audit_log.EVENT_IMPORTED))
    assert least <= imported <= most, _records(app, audit_log.EVENT_IMPORTED)
    assert [p.name for p in manager.root.glob("s_*") if p.is_dir()] == ([sid] if imported else []), "a session folder without its line in the log, or the other way round"
    if imported:
        assert [e["kind"] for e in manager.read_register(sid)["events"]].count("imported") == 1
