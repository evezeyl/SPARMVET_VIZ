"""A click on a button of a session card reaches the app, also when the card has just been drawn again (RESTORE-CLICK-STALL).

The page sends what a control says one task after the control is bound. The cards used to send the NUMBER of clicks of each button: a card drawn again starts at 0, so a click made
before that 0 had left the page replaced it by 1, the number the app had handled already, and nothing happened and nothing was said. `app/src/www/button_count.js` keeps the number per button id, so a button drawn again goes on counting. It covers every action button of
the page; the session panel is where the case is made here: buttons read as a count (card Restore and Delete) and one read as an event (Delete All). Also: the keyboard, a disabled button,
and one double click that changes something once. The test makes that case by holding the page's
task queue at the moment the new button appears (what a long redraw does), and clicks at once.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_card_click_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import clear_notices, notices_said, open_left_panel, refuse_error_notices, set_mode, show_place, stage_condition, try_staged, wait_notice_said, wait_shiny
from app.tests.test_audit_add_browser import ADD, CARDS
from app.tests.test_audit_save_restore_browser import RECIPE, _open, dev_app  # noqa: F401
from app.tests.test_shiny_smoke import _choose_recipe, _wait_session_groups_open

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
    _wait_session_groups_open(page, prefix)      # a press during the fold reaches no button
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

    # Delete All is read as an event of its count (`reactive.event`), not compared with the count before
    _session_panel(page)
    delete_all = page.locator("#session_delete_all_btn")
    delete_all.click()
    expect(page.locator("#session_delete_all_confirm")).to_be_visible(timeout=30_000)
    page.locator(".modal button:has-text('Cancel')").click()
    expect(page.locator("#session_delete_all_confirm")).to_have_count(0, timeout=30_000)
    _click_on_a_card_drawn_again(page, "session_delete_all_btn")
    expect(page.locator("#session_delete_all_confirm")).to_be_visible(timeout=30_000)
    page.locator(".modal button:has-text('Cancel')").click()
    expect(page.locator("#session_delete_all_confirm")).to_have_count(0, timeout=30_000)

    # the keyboard: Enter and Space press the button, which keeps its name
    _session_panel(page)
    delete = _card_button(page, "session_delete_s_")
    expect(delete).to_have_accessible_name("Delete Session")
    for key in ("Enter", "Space"):
        delete.press(key)
        expect(page.locator("#session_delete_one_confirm")).to_be_visible(timeout=30_000)
        page.locator(".modal button:has-text('Cancel')").click()
        expect(page.locator("#session_delete_one_confirm")).to_have_count(0, timeout=30_000)


# Two clicks before the app has answered the first: the worst double click
TWICE = "button => { button.click(); button.click(); }"


def _sessions(app) -> set:
    return {p.parent.name for p in (app.user / "SPARMVET-VIZ_APP" / "sessions").glob("*/session.json")}


def test_a_double_click_adds_one_step_removes_it_once_and_a_disabled_button_sends_nothing(page: Page, dev_app):  # noqa: F811
    _open(page, dev_app)
    set_mode(page, "audit")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    stage_condition(page, "identity", "lt", 99.0)
    try_staged(page)
    add = page.locator(ADD)
    expect(add).to_have_count(1)
    expect(add).to_be_disabled()      # no reason typed yet
    add.evaluate(TWICE)
    box = page.locator("input[id^='trial_reason_']")
    box.fill("one double click")
    box.press("Tab")
    wait_shiny(page)
    expect(page.locator(f"{CARDS} [id^='t3_delete_']")).to_have_count(0)
    expect(add).to_be_enabled(timeout=15_000)
    add.evaluate(TWICE)
    wait_shiny(page, 90_000)
    bins = page.locator(f"{CARDS} [id^='t3_delete_']")
    expect(bins).to_have_count(1, timeout=60_000)
    expect(page.locator(".spv-trial-panel")).to_have_count(0)
    refuse_error_notices(page)

    clear_notices(page)
    bins.evaluate(TWICE)
    wait_shiny(page, 90_000)
    expect(bins).to_have_count(0, timeout=60_000)
    refuse_error_notices(page)


def test_a_double_click_makes_one_new_session_and_deletes_it_once(page: Page, dev_app):  # noqa: F811
    before = _sessions(dev_app)      # the tests above left at least one: HOME lists it and opens none by itself
    assert before
    _open(page, dev_app)             # "Start a new session", answered by `_open`
    one_more = _sessions(dev_app)
    page.reload()
    wait_shiny(page)
    _open_the_list = page.locator("#data_analysis_recipe_id")
    expect(_open_the_list).to_be_attached(timeout=60_000)
    _choose_recipe(page, RECIPE)
    page.locator("#session_list_new").evaluate(TWICE)
    page.wait_for_selector("#home_groups_nav .nav-link", timeout=180_000)
    wait_shiny(page, 120_000)
    made = _sessions(dev_app) - one_more
    assert len(made) == 1, f"one double click made {len(made)} sessions"

    _session_panel(page)
    [new] = made
    _card_button(page, f"session_delete_{new}").click()
    clear_notices(page)
    page.locator("#session_delete_one_confirm").evaluate(TWICE)
    wait_shiny(page, 120_000)
    assert _sessions(dev_app) == one_more
    wait_notice_said(page, "Session deleted")
    assert len(notices_said(page, "Session deleted")) == 1, notices_said(page, "Session deleted")
    # the deleted session held the view's data: HOME asks again which data to use, the page answers "Continue", and with several earlier sessions on these data the app opens none and says so (D-1339)
    wait_notice_said(page, "Several sessions of the template", timeout=120_000)
    wait_shiny(page, 120_000)
    errors = page.locator("#shiny-notification-panel .shiny-notification-error").all_inner_texts()
    assert len(errors) <= 1 and all("Several sessions of the template" in e for e in errors), errors      # none other; the expected one goes by itself after some seconds
    assert len(notices_said(page, "Several sessions of the template")) == 1, notices_said(page, "Several sessions of the template")
    assert _sessions(dev_app) == one_more, "no session is made or removed by that answer"
