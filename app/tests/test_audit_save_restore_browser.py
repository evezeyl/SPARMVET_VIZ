"""A user adds an audit step through the UI, the app saves it, and after a page reload the user restores the session from its card: the step is back (D-0302, D-0312).

Why an app of its own: the save on "Add to audit pipeline" is written only when `automation.ghost_save.enabled` is true (`home_theater._save_session_after_step`), and the `qa` app features
file sets it false (`config/app_features/qa.yaml`), so under `qa` no save is written on Add and a Restore has nothing to restore (the tests of `test_audit_add_browser.py` that need it are
skipped under qa). This test starts its own app under the `developer` app features (ghost save on) with a deployment of its own, whose user folder is a new temporary one, so it starts with no
stored session and runs under the same `SPARMVET_APP_FEATURES=qa` command as the rest of the suite.

What it checks, in the browser: Try a condition at ResFinder, a reason, "Confirm and add"; the session file of THIS app's folder holds the step with its reason and its mark; a new page (a reload)
starts with no step; Restore from the card in the Session panel brings the step back with its place and its mark, and the table shown has the rows an independent count gives.

Mutation index (seen failing): MUTATION R1 `_save_session_after_step` returns None (no save on Add): the session file is not written and the test fails.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_save_restore_browser.py -q
"""
import json

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_plot, set_mode, show_place, wait_preview_rows, wait_shiny
from app.tests.test_audit_add_browser import ADD, ADD_NOTICE, CARDS, REASON, reason_box
from app.tests.test_audit_try_browser import PANEL, RECIPE, build_condition, enter_audit, press_try, tables, world  # noqa: F401
from app.tests.test_home_no_recipe_at_start_browser import _App, _deployment
from app.tests.test_shiny_smoke import _choose_recipe, _open_app, _open_filters_panel, _wait_shiny


ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of the template and opens none by itself; `_open` starts a new session by hand (example_data_page.py)


@pytest.fixture(scope="module")
def dev_app(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("save_restore_app")
    dep, user = _deployment(tmp_path, "testing/recipes/")
    app = _App(dep, tmp_path)
    app.env["SPARMVET_APP_FEATURES"] = "developer"          # ghost save on
    with app:
        app.user = user
        yield app


def _saves(user) -> list:
    root = user / "SPARMVET-VIZ_APP" / "sessions"
    return sorted(root.glob("*/audits/*/audit_*.json"), key=lambda p: p.stat().st_mtime_ns) if root.is_dir() else []


def _open(page: Page, app) -> None:
    _open_app(page, app.url)
    _choose_recipe(page, RECIPE)
    # D-1058: with a session of the template stored, HOME lists it and opens none by itself; this module starts a new session (the example data question is answered by the harness),
    # so a reload does not bring the saved step back; the Restore of the card does (below)
    page.wait_for_function("() => document.querySelector('#home_session_list') || document.querySelector('#home_groups_nav .nav-link')", timeout=180_000)
    if page.locator("#home_session_list").count():
        page.locator("#session_list_new").click()
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=180_000)
    _wait_shiny(page, 120_000)
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
    _wait_shiny(page)


def test_an_added_step_is_saved_and_restored_from_the_session_card_after_a_reload(page: Page, dev_app, tables):
    _open(page, dev_app)
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    assert _saves(dev_app.user) == [], "nothing is saved by a trial"
    page.locator(ADD).click()
    # the line stays some seconds and the page can compute longer than that: it is read BEFORE waiting for the quiet page (as in `browser_view.add_to_pipeline`)
    expect(page.locator("#shiny-notification-panel")).to_contain_text(ADD_NOTICE, timeout=90_000)
    wait_shiny(page, 60_000)
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=30_000)
    # the save on Add (D-0302): one file, holding the step with its place, its reason and its mark
    saves = _saves(dev_app.user)
    assert len(saves) == 1, saves
    steps = json.loads(saves[-1].read_text())["audit_pipeline"]
    assert [(n["place"], n["reason"], n["user_verified"]) for n in steps] == [("T1:ResFinder", REASON, True)]
    [saved] = [r.parent.name for r in (dev_app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json")]
    # a new page: the view starts with no step
    _open(page, dev_app)
    set_mode(page, "exploration")
    wait_shiny(page)
    set_mode(page, "audit")
    wait_shiny(page)
    assert page.locator("[id^='t3_delete_']").count() == 0, "a reload does not bring the step back by itself"
    # Restore from the card
    restore = page.locator(f"button[id^='session_restore_'][id*='{saved}']")      # item 633: the new session stands beside the saved one, each with its card
    if restore.count() == 0 or not restore.first.is_visible():
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        wait_shiny(page)
    expect(restore).to_have_count(1, timeout=30_000)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=restore).first.locator(".accordion-button")
    if group.count() and group.get_attribute("aria-expanded") != "true":
        group.click()
    restore.first.click()
    wait_shiny(page, 60_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=30_000)
    expect(page.locator(CARDS)).to_contain_text("User verified")
    expect(page.locator(CARDS)).to_contain_text(REASON)
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    assert page.locator("[id^='t3_delete_']").count() == 1
