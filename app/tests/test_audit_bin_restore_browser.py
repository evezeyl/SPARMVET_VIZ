"""Restore of a session with one-plot steps, in the browser (FROM-ONEPLOT-TRIAL, review of the bin).

- the band of a restored session counts the steps that are applied (2 steps: "2 audit steps are applied");
- the card of a step for one plot is one card, not also a line of the recipe's own steps (a line of the step under "The recipe writes no steps of its own here");
- a session saved with a step at a place the recipe does not have (made before the bin checked, or imported) opens: the step has a card with its bin and the sentence that says why it is not applied,
  the other places are as they are, and removing it gets the user out (D-0102: the audited tables wait for it to go).

The app runs with the `developer` features (the session is saved at each step; `qa` saves nothing).

# @deps
# consumes: app/tests/test_shiny_step_order.py (the staged app, its helpers), app/handlers/audit_stack.py, app/handlers/home_theater.py (the band)
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_bin_restore_browser.py -q
"""
import json

import pytest
from playwright.sync_api import Page, expect

import app.tests.test_shiny_step_order as steps_module
from app.modules.session_manager import audit_steps_hash
from app.tests.browser_view import add_condition_step, open_left_panel, show_place, wait_shiny
from app.tests.test_shiny_smoke import _wait_shiny
from app.tests.test_shiny_smoke import _open_filters_panel, _wait_session_groups_open
from app.tests.test_shiny_step_order import WORK, _alerts, _drop_step, _filter_step, _start

MADE = "T2:audit_for_per_year"


@pytest.fixture()
def developer_app():
    """The staged app of the step-order tests, started with the `developer` features (ghost save on), on a folder of user data with no session: each test starts its own app, because a session of the one before would be offered at the start."""
    import shutil
    shutil.rmtree(WORK / "user", ignore_errors=True)
    original = steps_module.app_env
    steps_module.app_env = lambda **kw: original(**{**kw, "SPARMVET_APP_FEATURES": "developer"})
    try:
        yield from steps_module.staged_app.__wrapped__()
    finally:
        steps_module.app_env = original
        shutil.rmtree(WORK / "user", ignore_errors=True)      # the sessions of this app are not offered to the tests of the next file


def _restore(page: Page, url: str) -> None:
    page.goto(url)
    _wait_shiny(page, 60_000)
    page.wait_for_selector(".spv-session-list-continue, #home_groups_nav .nav-link, #home_mode", timeout=90_000)
    wait_shiny(page, 120_000)
    if not page.locator("[id^='session_restore_']").first.is_visible():
        open_left_panel(page, "Session")
        items = page.locator("#session_groups_accordion .accordion-button")
        for k in range(items.count()):
            if "collapsed" in (items.nth(k).get_attribute("class") or ""):
                items.nth(k).click()
                wait_shiny(page)
    _wait_session_groups_open(page, "restore")      # the app can be quiet while a group still folds, and a press then reaches no button
    page.locator("[id^='session_restore_']").first.click()
    wait_shiny(page, 120_000)
    page.wait_for_timeout(1500)
    wait_shiny(page, 120_000)


def _audit_files():
    return sorted((WORK / "user" / "SPARMVET-VIZ_APP" / "sessions").glob("*/audits/*/audit_*.json"))


def test_a_restored_session_counts_its_steps_and_a_step_for_one_plot_is_one_card(page: Page, developer_app):
    _start(page, developer_app)
    _filter_step(page, 1)
    _drop_step(page, 2)
    _restore(page, developer_app)
    expect(page.locator(".spv-shown-band")).to_contain_text("2 audit steps are applied", timeout=30_000)
    show_place(page, MADE, keep_chosen=False)
    panel = page.locator("#audit_nodes_tier3").inner_text()
    assert page.locator("#audit_nodes_tier3 .audit-node-tier2").count() == 0, panel      # the place was made by the step: the recipe has no line of its own there
    assert page.locator("#audit_nodes_tier3 [id^='t3_delete_']").count() == 2


def test_a_session_saved_with_a_step_at_a_place_the_recipe_does_not_have_opens_with_a_way_out(page: Page, developer_app):
    """The state the bin used to leave: the step that made the place is gone, the later step is saved. The session is made by the app and its save is edited (and its checksum written again, as the app would)."""
    _start(page, developer_app)
    _filter_step(page, 1)
    _drop_step(page, 2)
    show_place(page, MADE, keep_chosen=False)
    _open_filters_panel(page)
    add_condition_step(page, "year", "ne", 2000, "year 2000 is not needed", expected_places=1)
    newest = _audit_files()[-1]
    save = json.loads(newest.read_text(encoding="utf-8"))
    save["audit_pipeline"] = [n for n in save["audit_pipeline"] if n.get("node_type") != "drop_column"]
    save["audit_steps_sha256"] = audit_steps_hash(save["audit_pipeline"], save.get("plot_overrides") or {})
    newest.write_text(json.dumps(save), encoding="utf-8")
    _restore(page, developer_app)
    # the step has a card and its bin whatever is shown, with the sentence that says why it is not applied
    panel = page.locator("#audit_nodes_tier3")
    expect(panel).to_contain_text("Steps that cannot be placed", timeout=30_000)
    expect(panel).to_contain_text("is not in the recipe now")
    orphan_bin = panel.locator(".spv-audit-orphans button[id^='t3_delete_']")
    expect(orphan_bin).to_have_count(1)
    # D-0102: a step the app cannot apply is refused, so the audited tables wait for it to go (the alerts say which step); the way out is the bin
    orphan_bin.click()
    wait_shiny(page, 90_000)
    expect(panel).not_to_contain_text("Steps that cannot be placed", timeout=30_000)
    show_place(page, "T1:t", keep_chosen=False)
    expect(page.locator("#home_data_preview thead")).to_contain_text("score", timeout=30_000)
    assert "cannot be built" not in page.locator("#home_data_preview").inner_text()
