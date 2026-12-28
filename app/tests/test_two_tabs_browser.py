"""Item 665 in the app, with two tabs on one session: no step is lost.

What the design expects (stated before the run), with ghost save on (developer): tab 1 starts a session, tab 2 continues it. Both try a condition. Tab 1 adds its step. Tab 2 clicks "Confirm and add": nothing is
written, a question says that the session was changed somewhere else, the reason it typed stays. "Load the newest state" shows tab 1's step, the condition is tried again with the same reason, and "Confirm and add"
then saves BOTH steps. Tab 1, now older, clicks the bin of its step: nothing is removed, the same question; and neither export is made from its older list.

MUTATIONS: `_add_at` without `refuses_changed` and the writer without `_refuse_changed` -> the newest save holds tab 2's step only; no `_hold_trial` -> the step is not tried again.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_two_tabs_browser.py -q
"""
import io
import json
import os
import zipfile
from pathlib import Path

from playwright.sync_api import Page, expect

from app.tests.browser_view import open_plot, show_place, wait_preview_rows, wait_shiny
from app.tests.test_audit_add_browser import ADD, reason_box
from app.tests.test_audit_save_restore_browser import _open, _saves, dev_app  # noqa: F401
from app.tests.test_audit_try_browser import PANEL, RECIPE, build_condition, enter_audit, press_try, tables, world  # noqa: F401
from app.tests.test_shiny_smoke import _choose_recipe, _open_app, _open_filters_panel, _wait_shiny

ANSWERS_THE_SESSION_LIST = True      # this module clicks the buttons of the list by hand
DIALOG = ".modal-content"
CHANGED = "This session was changed somewhere else"
# Clicks "Not now" 50 ms after the question appears and keeps its words. A dialog that fades in ignores this click (DIALOG-CLICK-LOST).
CLOSE_AT_ONCE = """() => {
  delete window.__question;
  const seen = new MutationObserver(() => {
    const button = document.querySelector('.modal-footer [data-bs-dismiss]');
    if (!button) return;
    seen.disconnect();
    setTimeout(() => { window.__question = document.querySelector('.modal-content').innerText; button.click(); }, 50);
  });
  seen.observe(document.body, {childList: true, subtree: true});
}"""


def _steps(user) -> list:
    return json.loads(_saves(user)[-1].read_text())["audit_pipeline"]


def _assert_only_the_refusal(data: bytes) -> None:
    """A refused export downloads a zip whose one member says why: no file of the session, under `session/` or anywhere else."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:      # an empty download is not a zip: it fails here
        assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"], archive.namelist()
        assert "no export was made" in archive.read("EXPORT_NOT_CREATED.txt").decode("utf-8")


def _continue_the_session(page: Page, app) -> None:
    _open_app(page, app.url)
    _choose_recipe(page, RECIPE)
    page.wait_for_selector("#home_session_list", timeout=180_000)
    page.locator(".spv-session-list-continue").first.click()
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=180_000)
    _wait_shiny(page, 120_000)
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
    _wait_shiny(page)


def _try(page: Page, tables, threshold: float, reason: str) -> None:
    page.bring_to_front()
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", threshold)
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    reason_box(page).fill(reason)
    reason_box(page).press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=30_000)


def test_the_second_tab_does_not_save_over_the_first_and_keeps_what_was_typed(page: Page, browser, dev_app, tables):  # noqa: F811
    for stale in _saves(dev_app.user):
        stale.unlink()
    _open(page, dev_app)
    second = browser.new_context().new_page()      # another tab: its own page connection, so its own session manager in the app
    _continue_the_session(second, dev_app)

    _try(page, tables, tables["threshold"], "reason of tab one")
    _try(second, tables, tables["threshold"] - 1.0, "reason of tab two")
    page.bring_to_front()
    page.locator(ADD).click()
    wait_shiny(page, 90_000)
    assert [s["reason"] for s in _steps(dev_app.user)] == ["reason of tab one"]
    saved = len(_saves(dev_app.user))

    second.bring_to_front()
    second.locator(ADD).click()
    expect(second.locator(DIALOG)).to_contain_text(CHANGED, timeout=60_000)
    assert len(_saves(dev_app.user)) == saved and [s["reason"] for s in _steps(dev_app.user)] == ["reason of tab one"]
    expect(reason_box(second)).to_have_value("reason of tab two")
    if os.environ.get("SPARMVET_PICTURES"):
        second.screenshot(path=os.path.join(os.environ["SPARMVET_PICTURES"], "changed_elsewhere_question.png"))

    second.locator("#session_load_newest").click()
    expect(second.locator(DIALOG)).to_have_count(0, timeout=60_000)
    wait_shiny(second, 120_000)
    expect(second.locator(PANEL)).to_be_visible(timeout=90_000)
    expect(reason_box(second)).to_have_value("reason of tab two", timeout=60_000)
    expect(second.locator(ADD)).to_be_enabled(timeout=60_000)
    if os.environ.get("SPARMVET_PICTURES"):
        second.screenshot(path=os.path.join(os.environ["SPARMVET_PICTURES"], "changed_elsewhere_tried_again.png"))
    second.locator(ADD).click()
    wait_shiny(second, 90_000)
    for _ in range(120):      # the save comes after the figures of the step are measured: on a loaded machine the page is not yet busy when it is first asked
        if len(_steps(dev_app.user)) == 2:
            break
        second.wait_for_timeout(500)
    assert sorted(s["reason"] for s in _steps(dev_app.user)) == ["reason of tab one", "reason of tab two"]

    page.bring_to_front()      # tab one is the older one now: its bin removes nothing
    saved = len(_saves(dev_app.user))
    page.wait_for_selector("[id^='t3_delete_']", state="attached", timeout=60_000)
    page.evaluate("() => document.querySelectorAll('#audit_nodes_tier3 details').forEach(d => d.open = true)")
    page.evaluate(CLOSE_AT_ONCE)      # a quick user: "Not now" the moment the question is on the page
    page.locator("[id^='t3_delete_']").first.click()
    page.wait_for_function("() => window.__question !== undefined", timeout=60_000)
    assert CHANGED in page.evaluate("() => window.__question")
    expect(page.locator(DIALOG)).to_have_count(0, timeout=30_000)
    assert len(_saves(dev_app.user)) == saved and len(_steps(dev_app.user)) == 2

    for panel, button in (("Session", "#session_export_active"), ("Reproducibility bundle", "#export_bundle_download")):      # nor is the older list given out in an export
        page.locator("#nav_accordion .accordion-button").filter(has_text=panel).first.click()
        wait_shiny(page)
        with page.expect_download(timeout=90_000) as download:
            page.locator(button).click()
        data = Path(download.value.path()).read_bytes()
        expect(page.locator(DIALOG)).to_contain_text("no export was made", timeout=60_000)
        _assert_only_the_refusal(data)
        page.locator(DIALOG).get_by_text("Not now").click()
        expect(page.locator(DIALOG)).to_have_count(0, timeout=30_000)      # one question for one refusal: none comes back
    second.context.close()
