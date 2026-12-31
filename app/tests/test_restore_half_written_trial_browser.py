"""A Restore while a trial is written at some places and pending at others, in the browser (D-1706, Eve 2026-12-23, FOR_EVE/QUESTIONS.md item 315).

What a person does and sees, on the demo `1_test_data_ST22_dummy` (Audit mode):
- tries a step at two places and writes it at ONE (the other stays pending), then presses Restore on the session card: the question "1 place has no step. Leave it out?" is shown;
- "Keep going" closes it, restores nothing and the trial is still there with its pending place;
- Restore again, "Leave them out": the trial ends and the Restore runs once (one result line);
- a trial written at every place is no half-written state: the trial is gone, and Restore asks nothing.
The list "Continue" of the template is not clicked here (its panel needs a recipe list with sessions): it goes through the same function as the card (`session_handlers._restore_asking`, headless test `test_restore_half_written_trial.py`); the card is the click tested here.

Run (one file, through the runner): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --memory-max 4G -- ./.venv/bin/python -m pytest app/tests/test_restore_half_written_trial_browser.py -q

# @deps
# consumes: app/tests/test_audit_add_browser.py (its helpers and fixtures), app/handlers/session_handlers.py, app/handlers/trial_handlers.py, app/modules/restore_gate.py
# doc: .claude/knowledge/decision_ledger.md (D-1706, D-0782)
# @end_deps
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import clear_notices, confirm_and_add, notices_said, open_left_panel, show_place, wait_shiny
from app.tests.test_audit_add_browser import ADD, NEEDS_AUDIT, PANEL, REASON, reason_box
from app.tests.test_audit_try_browser import back_to_a_clean_page, build_list_condition, enter_audit, press_try, ready, tables, world  # noqa: F401
from app.tests.test_lineage_view_browser import _line
from app.tests.test_shiny_smoke import _wait_session_groups_open

QUESTION = "has no step. Leave it out?"


def _try_at_two_places(page: Page, tables) -> None:
    enter_audit(page)
    victim = tables["resfinder"]["sample_id"].drop_nulls().unique().sort()[0]
    show_place(page, "T1:ResFinder", keep_chosen=True)
    _line(page, "T1:Quality_metrics").click()
    wait_shiny(page)
    build_list_condition(page, "sample_id", "not_in", victim)
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    expect(page.locator(ADD)).to_have_count(2, timeout=15_000)


def _write_one_place(page: Page) -> None:
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD).first).to_be_enabled(timeout=15_000)
    confirm_and_add(page, page.locator(ADD).first)
    expect(page.locator(ADD)).to_have_count(1, timeout=15_000)


def _press_restore(page: Page) -> None:
    card = page.locator("[id^='session_restore_']").first
    if not card.is_visible():
        open_left_panel(page, "Session")
        items = page.locator("#session_groups_accordion .accordion-button")
        for k in range(items.count()):
            if "collapsed" in (items.nth(k).get_attribute("class") or ""):
                items.nth(k).click()
                wait_shiny(page)
    _wait_session_groups_open(page, "restore")      # the app can be quiet while a group still folds, and a press then reaches no button
    card.click()
    wait_shiny(page, 60_000)


@NEEDS_AUDIT
def test_restore_with_a_half_written_trial_asks_and_keep_going_changes_nothing_and_leave_them_out_restores(ready: Page, tables):
    page = ready
    _try_at_two_places(page, tables)
    _write_one_place(page)
    _press_restore(page)
    modal = page.locator(".modal-dialog")
    expect(modal).to_contain_text(QUESTION, timeout=15_000)
    clear_notices(page)
    page.locator("#leave_pending_no").click()
    wait_shiny(page)
    expect(modal).to_have_count(0, timeout=15_000)
    expect(page.locator(PANEL)).to_be_visible()
    expect(page.locator(ADD)).to_have_count(1)
    page.wait_for_timeout(2000)      # a pause that cannot be a wait for a state: a Restore that should not run would start after the dialog closed
    wait_shiny(page, 60_000)
    # A Restore says one line with "restored" in it ("Session restored", or "... nothing was restored" when the session has no save). The record holds it even after it has gone.
    assert notices_said(page, "estored") == [], "Keep going restores nothing"
    _press_restore(page)
    expect(modal).to_contain_text(QUESTION, timeout=15_000)
    clear_notices(page)
    page.locator("#leave_pending_yes").click()
    wait_shiny(page, 60_000)
    expect(page.locator(PANEL)).to_have_count(0, timeout=20_000)
    page.wait_for_function("() => window.__seenNotices.some(t => t.includes('estored'))", timeout=30_000)
    wait_shiny(page, 60_000)
    assert len(notices_said(page, "estored")) == 1, "one result line: the record sees the line a Restore does say"

@NEEDS_AUDIT
def test_restore_with_a_trial_written_everywhere_asks_nothing(ready: Page, tables):
    page = ready
    _try_at_two_places(page, tables)
    _write_one_place(page)
    confirm_and_add(page, page.locator(ADD).first)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    _press_restore(page)
    expect(page.locator(".modal-dialog")).to_have_count(0)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("estored", timeout=30_000)
