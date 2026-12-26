"""After a return to HOME no output that holds something the user can touch is drawn twice (DRAWN-TWICE, 2026-12-26).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=developer ./.venv/bin/python -m pytest app/tests/test_home_drawn_once_browser.py -q

What the user loses with a second draw: the browser first gives an output that is mounted again its LAST VALUE, and the app's own draw replaces it a moment later. What was typed, chosen or pressed
in between is wiped, and what is shown first can be older than what the user did since. The list of outputs is not typed here: it is every output the page puts a control into, read from the page.

MUTATION (seen failing, then restored): taking "trial_entry_ui" off `home_return.RETURN_OUTPUTS`.

# @deps
# consumes: app/modules/home_return.py, app/src/www/return_state.js, app/tests/test_audit_save_restore_browser.py (dev_app, _open), app/tests/test_audit_add_browser.py, app/tests/test_audit_try_browser.py
# @end_deps
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_mode, show_place, wait_shiny
from app.tests.test_audit_add_browser import ADD, CARDS, REASON, reason_box
from app.tests.test_audit_save_restore_browser import _open, dev_app  # noqa: F401
from app.tests.test_audit_try_browser import PANEL, build_condition, enter_audit, press_try, tables, world  # noqa: F401

ANSWERS_THE_SESSION_LIST = True      # `_open` starts a new session by hand

# One draw is one replacement of the content of an output element (the changes inside it, for example a selectize being set up, are not counted). `__moved` is the last such change anywhere.
COUNT_DRAWS = r"""
window.__draws = {}; window.__moved = Date.now();
const isOutput = (el) => el && el.id && el.classList && [...el.classList].some(c => c.startsWith('shiny-') && c.endsWith('-output'));
const CONTROLS = 'input:not([type=hidden]), select, textarea, button, a.action-button, a.shiny-download-link, .nav-link[data-value]';
new MutationObserver((records) => {
  const seen = new Set();
  for (const r of records) if (r.type === 'childList' && isOutput(r.target)) seen.add(r.target);
  if (seen.size) window.__moved = Date.now();
  for (const el of seen) if (el.querySelector(CONTROLS)) window.__draws[el.id] = (window.__draws[el.id] || 0) + 1;
}).observe(document, {childList: true, subtree: true});
"""


def _settle(page: Page) -> None:
    """No output changed for 8 s and the app is not busy: every draw that follows from the last action has happened."""
    page.wait_for_function("() => Date.now() - window.__moved > 8000 && !document.documentElement.classList.contains('shiny-busy')", timeout=240_000)


def _go(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    wait_shiny(page, 120_000)


def _draws_of_a_return(page: Page, away: str = "Gallery") -> dict:
    """Leave HOME, come back, and count the draws of every output that holds a control."""
    _go(page, away)
    _settle(page)
    page.evaluate("() => { window.__draws = {}; window.__moved = Date.now(); }")
    _go(page, "Home")
    _settle(page)
    return page.evaluate("() => window.__draws")


def _open_every_left_panel(page: Page) -> None:
    heads = page.locator("#nav_accordion > .accordion-item > .accordion-header > .accordion-button")
    for i in range(heads.count()):
        if heads.nth(i).get_attribute("aria-expanded") != "true":
            heads.nth(i).click()
    wait_shiny(page, 120_000)


def _twice(draws: dict) -> dict:
    return {name: n for name, n in draws.items() if n > 1}


def test_after_a_return_no_output_with_a_control_is_drawn_twice(page: Page, dev_app, tables):  # noqa: F811
    page.set_default_timeout(120_000)
    page.add_init_script(COUNT_DRAWS)
    _open(page, dev_app)
    _open_every_left_panel(page)

    set_mode(page, "exploration")
    draws = _draws_of_a_return(page)
    assert {"system_tools_ui", "data_strip_ui", "session_management_ui"} <= set(draws), f"the count saw nothing of what it should see: {draws}"
    assert _twice(draws) == {}, "Exploration"

    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=30_000)
    initials = page.locator("input[id^='trial_initials_']")
    initials.fill("ZZ")
    initials.press("Tab")
    note = page.locator("input[id^='trial_note_']").first
    note.fill("a note on this place")
    note.press("Tab")
    wait_shiny(page)
    draws = _draws_of_a_return(page)
    assert {"trial_entry_ui", "trial_places_ui", "trial_panel_ui"} <= set(draws), f"the trial is not on the page after the return: {draws}"
    assert _twice(draws) == {}, "Audit mode with a trial open"
    expect(reason_box(page)).to_have_value(REASON)
    expect(initials).to_have_value("ZZ")
    expect(note).to_have_value("a note on this place")

    page.locator(ADD).click()
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=60_000)
    draws = _draws_of_a_return(page, "Blueprint Architect")
    assert "audit_nodes_tier3" in draws, f"the card of the step is not on the page after the return: {draws}"
    assert _twice(draws) == {}, "Audit mode with a step added"
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder")


# Each picture of a plot that is put into the page, with what the server had sent for that output since `__mark` (0: the picture is the browser's copy of the last draw, made in the other mode).
WATCH_PICTURES = r"""
window.__sent = {}; window.__pictures = []; window.__moved = Date.now();
new MutationObserver((records) => {
  window.__moved = Date.now();
  for (const r of records) for (const n of r.addedNodes) {
    if (n.nodeType !== 1) continue;
    for (const img of (n.tagName === 'IMG' ? [n] : n.querySelectorAll('img'))) {
      const out = img.closest('[id^=plot_group_]');
      if (out) window.__pictures.push([out.id, window.__sent[out.id] || 0]);
    }
  }
}).observe(document, {childList: true, subtree: true});
document.addEventListener('DOMContentLoaded', () => { jQuery(document).on('shiny:value', (e) => { window.__sent[e.name] = (window.__sent[e.name] || 0) + 1; }); });
"""


def test_after_a_change_of_mode_no_picture_of_the_other_mode_is_shown_first(page: Page, dev_app, tables):  # noqa: F811
    """The plot is mounted again at a change of mode. The browser must not fill it with its copy of the last draw: that is the figure of the OTHER mode under the new one's name."""
    page.set_default_timeout(120_000)
    page.add_init_script(WATCH_PICTURES)
    _open(page, dev_app)
    for mode in ("audit", "exploration", "audit"):
        _settle(page)
        page.evaluate("() => { window.__sent = {}; window.__pictures = []; window.__moved = Date.now(); }")
        set_mode(page, mode)
        _settle(page)
        pictures = page.evaluate("() => window.__pictures")
        assert pictures, f"no plot was drawn after the change to {mode}"
        assert [p for p in pictures if p[1] == 0] == [], f"after the change to {mode}: a picture was shown before the app sent one"
