"""No line in the audit log, no audit step, in the browser (item 577): "Confirm and add" with a log that cannot be written asks "Try again" or "Cancel" and changes nothing.

Run:
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_log_first_browser.py -q

# @deps
# consumes: app/modules/log_wait.py (the question), app/handlers/log_wait_handlers.py, app/handlers/trial_handlers.py (the line first), app/tests/test_audit_add_browser.py (the helpers)
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
import json
import os
from pathlib import Path

from playwright.sync_api import Page, expect

from app.modules.session_choice import NEW_WORDS_NO_UPLOAD
from app.tests.browser_view import set_mode, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_audit_add_browser import (ADD, CARDS, REASON, reason_box, remove_every_step, try_at_resfinder)
from app.tests.test_audit_try_browser import (NEEDS_AUDIT, PANEL, app_dir, back_to_a_clean_page, ready, tables, user_data, world)  # noqa: F401
from app.tests.test_shiny_smoke import _open_filters_panel

MODAL = ".modal-dialog"


def log_folder() -> Path:
    folder = app_dir("audit_logs")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def set_writable(folder: Path, writable: bool) -> None:
    for path in folder.iterdir():
        os.chmod(path, 0o644 if writable else 0o444)
    os.chmod(folder, 0o755 if writable else 0o555)


def added_lines() -> int:
    return sum(1 for path in log_folder().glob("*.audit_log.jsonl") for line in path.read_text(encoding="utf-8").splitlines() if json.loads(line)["event"] == "step_added")


@NEEDS_AUDIT
def test_a_log_that_cannot_be_written_asks_and_adds_the_step_only_after_try_again(ready: Page, tables):
    page = ready
    folder = log_folder()
    before = added_lines()
    try_at_resfinder(page, tables)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    set_writable(folder, False)
    try:
        page.locator(ADD).click()
        modal = page.locator(MODAL)
        expect(modal).to_contain_text("Waiting for the audit log", timeout=30_000)
        expect(modal).to_contain_text("The audit log could not be written")
        expect(page.locator(CARDS)).not_to_contain_text("Written at T1: ResFinder")
        page.locator("#log_wait_cancel").click()
        expect(modal).to_have_count(0, timeout=15_000)
        expect(page.locator(PANEL)).to_be_visible()                 # the trial, the reason and the place stay
        expect(reason_box(page)).to_have_value(REASON)
        page.locator(ADD).click()
        expect(modal).to_contain_text("Waiting for the audit log", timeout=30_000)
        set_writable(folder, True)
        page.locator("#log_wait_retry").click()
        wait_shiny(page, 60_000)
        expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=30_000)
        expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
        wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
        assert added_lines() == before + 1, "one line for the one step, none for the tries that failed"
    finally:
        set_writable(folder, True)
        remove_every_step(page)


@NEEDS_AUDIT
def test_a_damaged_log_names_start_a_new_session_and_a_step_can_be_added_there(ready: Page, tables):
    """The walk: a log that is cut, the notice, the button it names in the Session panel, the step tried again in the new session and added there, in a log of its own."""
    page = ready
    try:
        try_at_resfinder(page, tables)
        reason_box(page).fill(REASON)
        reason_box(page).press("Tab")
        wait_shiny(page)
        page.locator(ADD).click()                                   # the log of this session exists now
        expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=60_000)
        log = max(log_folder().glob("*.audit_log.jsonl"), key=lambda p: p.stat().st_mtime_ns)      # the one the add just wrote
        before = set(log_folder().glob("*.audit_log.jsonl"))
        log.write_bytes(log.read_bytes()[:-20])                     # cut inside its last line
        page.locator("button[id^=t3_delete_]").first.click()                             # a removal needs a line too
        modal = page.locator(MODAL)
        expect(modal).to_contain_text("The audit log is damaged", timeout=30_000)
        expect(modal).to_contain_text(f'Use "{NEW_WORDS_NO_UPLOAD}" in the Session panel')
        page.locator("#log_wait_cancel").click()
        expect(modal).to_have_count(0, timeout=15_000)
        page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
        wait_shiny(page)
        button = page.locator("#session_panel_new")
        expect(button).to_have_text(NEW_WORDS_NO_UPLOAD)
        button.click()
        wait_shiny(page, 120_000)
        expect(page.locator(CARDS)).not_to_contain_text("Written at T1: ResFinder", timeout=60_000)
        set_mode(page, "exploration")      # the page stays in Audit mode after the new session, and the walk below starts from Exploration
        _open_filters_panel(page)
        try_at_resfinder(page, tables)
        reason_box(page).fill(REASON)
        reason_box(page).press("Tab")
        wait_shiny(page)
        page.locator(ADD).click()
        expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=60_000)
        new = set(log_folder().glob("*.audit_log.jsonl")) - before
        assert len(new) == 1 and "step_added" in new.pop().read_text(encoding="utf-8"), "the new session has a log of its own"
    finally:
        remove_every_step(page)
