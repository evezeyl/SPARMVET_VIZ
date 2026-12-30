"""The session file and the audit log after "Confirm and add", in the browser (the checks of `test_audit_add_browser.py` that need ghost save).

Why a file of its own: `qa`, the app features of every test run, has ghost save off, so these checks would be skipped there and guard nothing. This module starts its own app with
the `developer` app features (ghost save on), whatever the run is under.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_add_ghost_browser.py -q

# @deps
# consumes: app/handlers/trial_handlers.py (Add), app/handlers/audit_stack.py (the session save), app/modules/audit_log.py (the record), app/tests/test_audit_add_browser.py (the helpers), app/tests/test_audit_try_browser.py (the fixtures)
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0656, D-0662, D-0669, D-0670, D-0672)
# @end_deps
"""
import json

import polars as pl
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.modules.audit_log import EVENT_ADDED
from app.tests.browser_view import show_place, wait_preview_rows, wait_shiny
from app.tests.conftest import APP_PATH
from app.tests.test_audit_add_browser import (ADD, ADD_NOTICE, CARDS, REASON, _BOXES_ON_TIME, _LATE_BOXES, _PRESS_AS_SOON_AS_IT_WORKS, _adding, reason_box, remove_every_step, try_at_resfinder, _the_test_process_bootloader_is_started_before_any_trial)  # noqa: F401
from app.tests.test_audit_try_browser import (HEATMAP_PLACE, NEEDS_AUDIT, PANEL, RECIPE, app_dir, back_to_a_clean_page, build_list_condition, enter_audit, notices, press_try, ready, tables, trial_files, user_data, world)  # noqa: F401
from app.tests.test_lineage_view_browser import _line

# the module's own app: it takes the place of the `shiny_app` of conftest, for this module's `ready` page too
shiny_app = create_app_fixture(str(APP_PATH), scope="module", env={"SPARMVET_APP_FEATURES": "developer", "SHINY_TESTMODE": "1"})


def newest_session_steps() -> list:
    """The audit steps of the newest session file written in the user's folder (ghost save on), [] when there is none."""
    root = app_dir("sessions")
    files = sorted(root.glob("*/audits/*/audit_*.json"), key=lambda p: p.stat().st_mtime_ns) if root.is_dir() else []
    return json.loads(files[-1].read_text())["audit_pipeline"] if files else []


def session_file_count() -> int:
    root = app_dir("sessions")
    return len(list(root.glob("*/audits/*/audit_*.json"))) if root.is_dir() else 0


@NEEDS_AUDIT
def test_add_after_the_mark_and_the_reason_writes_the_step_and_it_equals_a_fresh_computation(ready: Page, tables, world):
    page = ready
    try_at_resfinder(page, tables)
    panel = page.locator(PANEL)
    entry = page.locator("#trial_entry_ui")
    expect(entry).to_contain_text("is not added yet. It would be written at")
    assert page.locator("input[id^='trial_verified_']").count() == 0, "D-0782: there is no separate tick"
    expect(page.locator(ADD)).to_be_disabled()
    expect(page.locator(".spv-trial-add")).to_contain_text("Write a reason to add this step")
    page.locator("input[id^='trial_initials_']").fill("AB")
    page.locator("input[id^='trial_initials_']").press("Tab")
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    expect(panel).to_be_visible()                                                       # typing the reason kept the trial
    assert trial_files(), "the trial's tables are in the trial's own folder until the step is added"
    sessions_before = session_file_count()
    page.locator(ADD).click()
    expect(page.locator("#shiny-notification-panel")).to_contain_text(f"{ADD_NOTICE}", timeout=60_000)      # read before the quiet page: the line stays 8 s
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Written at 1 of 1 place", timeout=30_000)
    wait_shiny(page, 60_000)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    assert trial_files() == [], "the trial's folder is empty after Add"
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=20_000)
    expect(page.locator(CARDS)).to_contain_text("User verified")
    expect(page.locator(CARDS)).to_contain_text("AB)")                                  # the initials typed once are on the card
    expect(page.locator(CARDS)).not_to_contain_text("PENDING")
    assert page.locator("#audit_pending_badge_ui").count() == 0 and page.locator(".audit-pending-badge").count() == 0, "FLOW-3: there is no Pending badge any more"
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    expect(page.locator("#shown_band_ui")).to_contain_text("Audited: Steps applied to Recipe")
    expect(page.locator("#shown_band_ui")).not_to_contain_text("TRIAL")
    audited = world.audit().place_lazy(RECIPE, "T1:ResFinder", [world.node(place="T1:ResFinder", params={"column": "identity", "op": "lt", "value": tables["threshold"], "na": "remove", "dtype": "Float64"})], world.plans)
    assert audited.collect().height == tables["kept_resfinder"], "the table shown equals a fresh computation of the audit copy with the step appended"
    show_place(page, HEATMAP_PLACE, keep_chosen=False)
    wait_preview_rows(page, tables["fresh_plot_after_resfinder_step"], timeout=60_000)   # the plot built from it equals a fresh audit copy with the step appended
    assert page.locator("#filter_remove_0").count() == 0, "the staged condition is cleared"
    steps = newest_session_steps()
    assert session_file_count() == sessions_before + 1, "one session file written by the Add"
    assert [(n["place"], n["reason"], n["user_verified"]) for n in steps if n["reason"] == REASON] == [("T1:ResFinder", REASON, True)]
    assert all(n.get("verified_at") for n in steps if n["reason"] == REASON) and all(n.get("applied_at") for n in steps if n["reason"] == REASON)
    assert [n.get("verified_by") for n in steps if n["reason"] == REASON] == ["AB"] and all(n.get("decision_places") == ["T1:ResFinder"] for n in steps if n["reason"] == REASON)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    page.locator("[id^='t3_delete_']").first.click()                                    # the bin of the step: as today
    wait_shiny(page)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    expect(page.locator(CARDS)).not_to_contain_text("Written at T1: ResFinder")
    assert [n for n in newest_session_steps() if n["reason"] == REASON] == [], "the removal saved the session: a Restore does not bring the step back"


@NEEDS_AUDIT
def test_two_places_are_written_one_at_a_time_with_one_reason_and_the_other_place_is_tried_again(ready: Page, tables):
    page = ready
    enter_audit(page)
    victim = tables["resfinder"]["sample_id"].drop_nulls().unique().sort()[0]
    show_place(page, "T1:ResFinder", keep_chosen=True)
    _line(page, "T1:Quality_metrics").click()
    wait_shiny(page)
    build_list_condition(page, "sample_id", "not_in", victim)
    press_try(page)
    panel = page.locator(PANEL)
    expect(panel).to_be_visible(timeout=60_000)
    entry = page.locator("#trial_entry_ui")
    expect(entry).to_contain_text("written at 0 of 2 places")
    expect(entry).to_contain_text("Nothing is written at a pending place")
    expect(page.locator(ADD)).to_have_count(2, timeout=15_000)          # the buttons are drawn by an output of their own: wait for them, a count taken at once raced it
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD).first).to_be_enabled(timeout=15_000)
    page.locator(ADD).first.click()                                                     # ONE place
    # the line stays some seconds and the page can compute longer than that: it is read BEFORE waiting for the quiet page (as in `browser_view.add_to_pipeline`)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Written at 1 of 2 places", timeout=90_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("recomputed on the new state", timeout=30_000)
    wait_shiny(page, 60_000)
    expect(entry).to_contain_text("written at 1 of 2 places")
    expect(page.locator(ADD), "the other place is still pending").to_have_count(1, timeout=15_000)
    assert reason_box(page).count() == 0 and REASON in entry.inner_text(), "the reason is locked: the same at every place"
    expect(page.locator("[id^='t3_delete_']"), "nothing is written at the pending place").to_have_count(1, timeout=15_000)
    mine = [n for n in newest_session_steps() if n["reason"] == REASON]
    assert len(mine) == 1 and sorted(mine[0]["decision_places"]) == ["T1:Quality_metrics", "T1:ResFinder"] and mine[0]["user_verified"] is True
    page.locator(ADD).first.click()                                                     # the other place
    wait_shiny(page, 60_000)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    expected = {"ResFinder": tables["resfinder"].filter(pl.col("sample_id") != victim).height, "Quality metrics": tables["quality"].filter(pl.col("sample_id") != victim).height}
    show_place(page, "T1:ResFinder", keep_chosen=True)
    wait_preview_rows(page, expected["ResFinder"], timeout=60_000)
    expect(page.locator(CARDS)).to_contain_text("User verified")
    show_place(page, "T1:Quality_metrics", keep_chosen=True)
    wait_preview_rows(page, expected["Quality metrics"], timeout=60_000)
    mine = [n for n in newest_session_steps() if n["reason"] == REASON]
    assert sorted((n["place"], n["user_verified"]) for n in mine) == [("T1:Quality_metrics", True), ("T1:ResFinder", True)]
    # BEFORE the removal the card says the step is written at two places and that the bin removes it at this one only (Eve 2026-12-01)
    expect(page.locator(CARDS)).to_contain_text("This step is written at 2 places", timeout=15_000)
    expect(page.locator(CARDS)).to_contain_text("remove it at each place")
    assert "written at 2 places" in (page.locator("[id^='t3_delete_']").first.get_attribute("title") or "")
    # removal at ONE place keeps the step at the other (D-0780, D-0790)
    page.locator("[id^='t3_delete_']").first.click()
    wait_shiny(page)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("this step until you remove it there", timeout=15_000)
    assert len([n for n in newest_session_steps() if n["reason"] == REASON]) == 1
    show_place(page, "T1:ResFinder", keep_chosen=False)                                   # the right panel lists the steps that reach the item shown: the other place is shown to be removed
    remove_every_step(page)
    assert [n for n in newest_session_steps() if n["reason"] == REASON] == []


@NEEDS_AUDIT
def test_initials_typed_while_the_add_runs_are_the_ones_in_the_session_file_and_the_audit_log(ready: Page, tables):
    """The record says who added a step, and a wrong name there is not seen on the screen. The second press is made by the page the moment the button works again, with the new boxes filled late
    (`_LATE_BOXES`): the box must show the newer initials at that press."""
    page = ready
    enter_audit(page)
    victim = tables["resfinder"]["sample_id"].drop_nulls().unique().sort()[0]
    show_place(page, "T1:ResFinder", keep_chosen=True)
    _line(page, "T1:Quality_metrics").click()
    wait_shiny(page)
    build_list_condition(page, "sample_id", "not_in", victim)
    press_try(page)
    expect(page.locator(ADD)).to_have_count(2, timeout=60_000)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD).first).to_be_enabled(timeout=15_000)
    initials = page.locator("input[id^='trial_initials_']")
    initials.fill("AB")
    initials.press("Tab")
    wait_shiny(page)
    page.evaluate(_LATE_BOXES)
    try:
        page.evaluate(_PRESS_AS_SOON_AS_IT_WORKS)
        page.locator(ADD).first.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.querySelector(\"input[id^='trial_reason_']\").readOnly", timeout=5_000)
        initials.fill("JD")
        assert _adding(page), "typed while the app worked; if not, the add was too fast for this test"
        page.wait_for_function("() => window.__spvShownAtPress !== undefined", timeout=90_000)
        assert page.evaluate("window.__spvShownAtPress") == "JD"
        expect(page.locator(PANEL)).to_have_count(0, timeout=90_000)
        wait_shiny(page, 60_000)
    finally:
        page.evaluate(_BOXES_ON_TIME)
    expected = [("T1:ResFinder", "AB"), ("T1:Quality_metrics", "JD")]
    assert [(step["place"], step["verified_by"]) for step in newest_session_steps()] == expected
    log = max(app_dir("logs").rglob("*.audit_log.jsonl"), key=lambda path: path.stat().st_mtime_ns)
    added = [record["who"] for record in map(json.loads, log.read_text().splitlines()) if record["event"] == EVENT_ADDED]
    assert added[-2:] == [who for _place, who in expected]
    show_place(page, "T1:ResFinder", keep_chosen=False)
    remove_every_step(page)
    show_place(page, "T1:Quality_metrics", keep_chosen=False)
    remove_every_step(page)


@NEEDS_AUDIT
def test_a_double_click_adds_the_step_once(ready: Page, tables):
    page = ready
    try_at_resfinder(page, tables)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    sessions_before = session_file_count()
    page.locator(ADD).dblclick()
    # the line stays 8 s and the page can compute longer than that after an add: it is read before waiting for the quiet page (as in the demo walk)
    expect(page.locator("#shiny-notification-panel")).to_contain_text(ADD_NOTICE, timeout=60_000)
    assert notices(page).count(ADD_NOTICE) == 1
    wait_shiny(page, 60_000)
    expect(page.locator("[id^='t3_delete_']")).to_have_count(1, timeout=15_000)
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    assert session_file_count() == sessions_before + 1 and len([n for n in newest_session_steps() if n["reason"] == REASON]) == 1


@NEEDS_AUDIT
def test_a_restore_brings_back_an_added_step_with_its_mark_and_not_a_removed_one(ready: Page, tables):
    page = ready
    try_at_resfinder(page, tables)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    page.locator(ADD).click()
    wait_shiny(page, 60_000)
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=30_000)
    from app.modules.session_manager import SessionManager
    from app.modules.session_manager import session_input_id_parts
    from app.src.bootloader import bootloader
    manager = SessionManager(bootloader.get_location("user_data"))
    newest = sorted((app_dir("sessions")).glob("*/audits/*/audit_*.json"), key=lambda p: p.stat().st_mtime_ns)[-1]
    key = json.loads(newest.read_text())["session_id"]
    safe = session_input_id_parts([s["session_id"] for s in manager.list_all_sessions()])[key]
    if not page.locator(f"#session_restore_{safe}").is_visible():
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        wait_shiny(page)
    page.locator(f"#session_restore_{safe}").click()
    wait_shiny(page, 60_000)
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=30_000)
    expect(page.locator(CARDS)).to_contain_text("User verified")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    page.locator("[id^='t3_delete_']").first.click()                                    # remove it: the session is saved without it
    wait_shiny(page)
    expect(page.locator("[id^='t3_delete_']")).to_have_count(0, timeout=15_000)
    page.locator(f"#session_restore_{safe}").click()
    wait_shiny(page, 60_000)
    expect(page.locator(CARDS)).not_to_contain_text("Written at T1: ResFinder")
    assert page.locator("[id^='t3_delete_']").count() == 0, "the removed step did not come back with a Restore"
