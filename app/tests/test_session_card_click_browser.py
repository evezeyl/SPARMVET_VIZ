"""A click on a button of a session card reaches the app, also when the card has just been drawn again (RESTORE-CLICK-STALL).

The page sends what a control says one task after the control is bound. The cards used to send the NUMBER of clicks of each button: a card drawn again starts at 0, so a click made
before that 0 had left the page replaced it by 1, the number the app had handled already, and nothing happened and nothing was said. Each click now sends an event of its own (`_click_button`). The test makes that case by holding the page's
task queue at the moment the new button appears (what a long redraw does), and clicks at once.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_card_click_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import clear_notices, open_left_panel, wait_notice_said, wait_shiny
from app.tests.test_audit_save_restore_browser import _open, dev_app  # noqa: F401

ANSWERS_THE_SESSION_LIST = True

RESTORE_ANSWER = "Assembly session found"      # what a Restore of this session says: it has no saved audit steps

# The next time a button whose id starts with `prefix` is put on the page, the page's queue of tasks is held: what Shiny would send next stays in the page until the queue goes on.
HOLD = """(prefix) => {
  window.__held = false;
  const watch = new MutationObserver(() => {
    const button = document.querySelector(`button[id^='${prefix}']`);
    if (!button || button.dataset.spvOld) return;
    watch.disconnect();
    Shiny.shinyapp.taskQueue.enqueue(() => new Promise(done => { window.__release = done; }));
    window.__held = true;
  });
  document.querySelectorAll(`button[id^='${prefix}']`).forEach(b => { b.dataset.spvOld = '1'; });
  watch.observe(document.body, {childList: true, subtree: true});
}"""


def _session_panel(page: Page) -> None:
    open_left_panel(page, "Session", "#session_import_upload")


def _card_button(page: Page, prefix: str):
    button = page.locator(f"button[id^='{prefix}']").first
    expect(button).to_be_attached(timeout=30_000)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=button).first.locator(".accordion-button")
    if group.count() and group.get_attribute("aria-expanded") != "true":
        group.click()
    expect(button).to_be_visible()
    return button


def _click_on_a_card_drawn_again(page: Page, prefix: str) -> None:
    """Leave HOME and come back (the panel is drawn again), and click the button before the page has sent what the new card says."""
    page.evaluate(HOLD, prefix)
    page.locator("#sidebar_nav input[value=Gallery], a[data-value=Gallery]").first.click()
    page.wait_for_timeout(1_000)
    page.locator("#sidebar_nav input[value=Home], a[data-value=Home]").first.click()
    page.wait_for_function("() => window.__held", timeout=60_000)
    _card_button(page, prefix).click()
    page.wait_for_timeout(300)
    clear_notices(page)
    page.evaluate("() => window.__release()")
    wait_shiny(page, 120_000)


def test_delete_and_restore_answer_on_a_card_that_has_just_been_drawn_again(page: Page, dev_app):  # noqa: F811
    _open(page, dev_app)
    _session_panel(page)

    _card_button(page, "session_delete_s_").click()
    expect(page.locator("#session_delete_one_confirm")).to_be_visible(timeout=30_000)
    page.locator(".modal button:has-text('Cancel')").click()
    expect(page.locator("#session_delete_one_confirm")).to_have_count(0, timeout=30_000)
    _click_on_a_card_drawn_again(page, "session_delete_s_")
    expect(page.locator("#session_delete_one_confirm")).to_be_visible(timeout=30_000)
    page.locator(".modal button:has-text('Cancel')").click()
    expect(page.locator("#session_delete_one_confirm")).to_have_count(0, timeout=30_000)

    _session_panel(page)
    clear_notices(page)
    _card_button(page, "session_restore_").click()
    wait_notice_said(page, RESTORE_ANSWER, timeout=120_000)
    wait_shiny(page, 120_000)
    _click_on_a_card_drawn_again(page, "session_restore_")      # empties the record just before the held click leaves the page
    wait_notice_said(page, RESTORE_ANSWER, timeout=60_000)
