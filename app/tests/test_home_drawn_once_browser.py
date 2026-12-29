"""After a return to HOME no output that holds something the user can touch is drawn twice (DRAWN-TWICE, 2026-12-26).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=developer ./.venv/bin/python -m pytest app/tests/test_home_drawn_once_browser.py -q

What the user loses with a second draw: the browser first gives an output that is mounted again its LAST VALUE, and the app's own draw replaces it a moment later. What was typed, chosen or pressed
in between is wiped, and what is shown first can be older than what the user did since. The list of outputs is not typed here: it is every output the page puts a control into, read from the page.

MUTATION (seen failing, then restored): taking "trial_entry_ui" off `home_return.RETURN_OUTPUTS`; writing an empty list of filter rows over an empty one (the last test).

# @deps
# consumes: app/modules/home_return.py, app/src/www/return_state.js, app/tests/test_audit_save_restore_browser.py (dev_app, _open), app/tests/test_audit_add_browser.py, app/tests/test_audit_try_browser.py
# @end_deps
"""
import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_compare, set_mode, show_place, wait_shiny
from app.tests.test_audit_add_browser import ADD, CARDS, REASON, reason_box
from app.tests.test_audit_save_restore_browser import _open, dev_app  # noqa: F401
from app.tests.test_home_no_recipe_at_start_browser import _App, _deployment
from app.tests.test_audit_try_browser import PANEL, build_condition, build_list_condition, enter_audit, press_try, tables, world  # noqa: F401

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


# The draws of the theater itself (`#dynamic_tabs`), also those that hold no control.
COUNT_TABS = r"""
window.__tabs = 0; window.__right = 0;
new MutationObserver((records) => {
    const drawn = (id) => records.some(r => r.type === 'childList' && r.target.id === id);
    if (drawn('dynamic_tabs')) window.__tabs += 1;
    if (drawn('right_sidebar_content_ui')) window.__right += 1;
}).observe(document, {childList: true, subtree: true});
"""


def _settle(page: Page) -> None:
    """No output changed for 8 s and the app is not busy: every draw that follows from the last action has happened."""
    page.wait_for_function("() => Date.now() - window.__moved > 8000 && !document.documentElement.classList.contains('shiny-busy')", timeout=240_000)


def _go(page: Page, label: str) -> None:
    page.locator("#sidebar_nav").get_by_text(label).first.click()
    wait_shiny(page, 120_000)


# The values the app SENDS (the browser's copy of the last draw, given back to an output that is mounted again, raises no such event), and a mark on the outputs that are on the page before HOME is left.
MARK = """() => { window.__sent = {}; if (!window.__listening) { window.__listening = true; jQuery(document).on('shiny:value', (e) => { window.__sent[e.name] = (window.__sent[e.name] || 0) + 1; }); }
    document.querySelectorAll('[id]').forEach(el => { el.__before = true; }); }"""

# The outputs HOME has put back after a return (a new element) that hold a control of their own and were not sent by the app since HOME was left: what they show is the browser's old copy.
NOT_SENT = """() => [...document.querySelectorAll('[id]')].filter(el => !el.__before && [...el.classList].some(c => c.startsWith('shiny-') && c.endsWith('-output'))
    && [...el.querySelectorAll('input:not([type=hidden]), select, textarea, button, a.action-button, a.shiny-download-link, .nav-link[data-value]')]
        .some(c => c.parentElement.closest('[class*=shiny-][class*=-output]') === el)
    && !window.__sent[el.id]).map(el => el.id)"""

# Outputs that may be put back from the browser's copy, each with the reason why that copy cannot be older than what the user did. An id that ends with an underscore is a prefix.
SAFE_TO_PUT_BACK: dict[str, str] = {
    # The app keeps the last value it sent to an output also while HOME is away, so the copy is old only when the draw reads a choice isolated or a control holds what the user set after it.
    "notification_log_panel_ui": "the Alerts, drawn from the lines at every new one (also while hidden); the fold the user set is kept by the page (return_state.js), not by the draw",
    "recipe_line_ui": "buttons only, drawn when the line appears or goes",
    "recipe_guide_link_ui": "one link, drawn when what it says changes",
    "filter_rows_ui": "the added rows and their bins, drawn at every change of the rows",
    "filter_controls_ui": "buttons and a count, drawn at every change of the rows or of the mode",
    "data_import_ui": "a file box and empty places for other outputs, drawn when the recipe changes",
    "step_reach_line_ui": "a sentence and one button, drawn when the choice, the place or the steps change",
}


def _draws_of_a_return(page: Page, away: str = "Gallery") -> dict:
    """Leave HOME, come back, and count the draws of every output that holds a control; an output with a control that the app did not draw again fails here (unless named in SAFE_TO_PUT_BACK)."""
    page.evaluate(MARK)
    _go(page, away)
    _settle(page)
    page.evaluate("() => { window.__draws = {}; window.__moved = Date.now(); }")
    _go(page, "Home")
    _settle(page)
    old = [name for name in page.evaluate(NOT_SENT) if not any(name == s or (s.endswith("_") and name.startswith(s)) for s in SAFE_TO_PUT_BACK)]
    assert old == [], f"after {away}: put back from the browser's old copy, with a control: {old} (app/modules/home_return.py)"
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
    build_list_condition(page, "sample_id", "eq", "10001321")      # an Exploration filter left open (a row added, not applied)
    expect(page.locator("#filter_remove_0")).to_be_visible(timeout=30_000)
    page.locator("#fb_na").click()      # and the tick of the next row, set against its default
    wait_shiny(page)
    expect(page.locator("#fb_na")).to_be_checked()
    draws = _draws_of_a_return(page)
    assert {"system_tools_ui", "data_strip_ui", "session_management_ui"} <= set(draws), f"the count saw nothing of what it should see: {draws}"
    assert _twice(draws) == {}, "Exploration"
    expect(page.locator("#fb_na")).to_be_checked()
    expect(page.locator("#filter_remove_0")).to_be_visible(timeout=30_000)
    page.locator("#filter_reset").click()
    expect(page.locator("#filter_remove_0")).to_have_count(0, timeout=30_000)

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

    # the right panel with a step and a folded tier, and Compare on
    tier = page.locator("#audit_sidebar details[data-fold='audit_tier_T1_ResFinder']")
    tier.locator("> summary").click()
    expect(tier).not_to_have_attribute("open", "")
    show_place(page, "P:amr_heatmap", keep_chosen=False)      # Compare is offered where a plot is shown
    set_compare(page, True)
    expect(page.locator("[id$='_cmp_base'].shiny-plot-output").first).to_be_visible(timeout=60_000)
    draws = _draws_of_a_return(page, "Test Lab")
    assert _twice(draws) == {}, "Audit mode with Compare on and a folded tier"
    expect(tier).not_to_have_attribute("open", "")
    expect(page.locator("#audit_compare")).to_be_checked()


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


def test_a_change_of_the_table_shown_with_no_filter_row_does_not_draw_the_filter_buttons_again(page: Page, dev_app, tables):  # noqa: F811
    """A change of view empties the lists of filter rows. Emptying lists that are empty already is no change: nothing that reads them is drawn again (the buttons of the Filters panel, and the
    button Try mounted among them, were drawn again, so a press in that moment was lost)."""
    page.set_default_timeout(120_000)
    page.add_init_script(COUNT_DRAWS)
    _open(page, dev_app)
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    _settle(page)
    page.evaluate("() => { window.__draws = {}; window.__moved = Date.now(); }")
    show_place(page, "T1:Quality_metrics", keep_chosen=False)
    _settle(page)
    draws = page.evaluate("() => window.__draws")
    assert draws, "the count saw no draw at a change of the table shown"
    assert draws.get("filter_controls_ui", 0) == 0, draws


NAMED = "1_test_data_ST22_dummy"


@pytest.fixture(scope="module")
def named_app(tmp_path_factory):
    """The same app with a deployment that names the recipe HOME opens."""
    tmp_path = tmp_path_factory.mktemp("drawn_once_named")
    dep, _user = _deployment(tmp_path, "testing/recipes/", default_data_analysis_recipe=NAMED)
    app = _App(dep, tmp_path)
    app.env["SPARMVET_APP_FEATURES"] = "developer"
    with app:
        yield app


@pytest.mark.parametrize("fixture, chosen", [("named_app", NAMED), ("dev_app", "")], ids=["recipe named", "no recipe named"])
def test_the_tabs_are_drawn_once_when_the_page_opens(request, browser, fixture, chosen):
    """HOME-TABS-DRAWN-TWICE: the selector reaches the server after the first draw, with what the app already used (the named recipe, or none); nothing of the theater is drawn
    again for it, and nothing again for the user space. The page answers nothing by itself, so what is counted is the draw of the page as it opens."""
    app = request.getfixturevalue(fixture)
    context = browser.new_context()
    try:
        page = context.new_page()
        page.add_init_script(COUNT_DRAWS)
        page.add_init_script(COUNT_TABS)
        page.goto(app.url)
        page.wait_for_selector("#data_analysis_recipe_id", state="attached", timeout=240_000)
        _settle(page)
        assert page.evaluate("() => window.__tabs") == 1
        assert page.evaluate("() => window.__right") <= 1      # closed in Exploration, so not drawn at all today
        expect(page.locator("#data_analysis_recipe_id")).to_have_value(chosen)
    finally:
        context.close()
