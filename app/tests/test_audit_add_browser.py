"""Add a tried audit step to the audit pipeline, in the browser (FLOW-2 of the new Audit flow; ledger D-0656, D-0662, D-0669, D-0670, D-0672, D-0302, D-0314).

Run:
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_add_browser.py -q
The checks that read the session file and the audit log need ghost save, which `qa` has off: they are in `test_audit_add_ghost_browser.py`, which starts its own app with it on.
That the app without the audit shows no Try and no Add is checked in `test_every_app_features_starts.py`.

# @deps
# consumes: app/handlers/trial_handlers.py (the panel, the marks, the reason, Add), app/handlers/audit_stack.py (the cards, the bin, the session save), app/modules/audit_add.py (the words), app/tests/test_audit_try_browser.py (the fixtures)
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0656, D-0662, D-0669, D-0670, D-0672)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy` (Audit mode), D-0778 to D-0783:
- tries a condition at ResFinder (tier 1); the centre lists the place and what the step does there; the RIGHT panel shows the counter, the one reason, the initials and "Confirm and add" at the place;
  the button is disabled and one line says why until a reason is typed; typing it keeps the trial; "Confirm and add" writes the step at that place and records "User verified" with its time: one notice,
  the trial is gone (its folder empty), the right panel lists the step with "Written at T1: ResFinder" and "User verified", the table shown says "Audited: Steps applied to Recipe" and has the rows an
  independent count gives, the plot built from it equals a fresh audit copy with the step appended; the session file (ghost save on) holds the step with its mark and its reason; the bin removes it and the
  session file no longer holds it;
- two places chosen: the step is written at ONE place first, the trial of the other place is recomputed, the counter says "written at 1 of 2 places", the reason is locked, the second place is confirmed
  too; a removal at one place keeps the step at the other;
- a double click adds the step once; changing the condition ends the trial; a Restore of the session brings the added step back with its mark, and does NOT bring back a step that was removed.

Mutation index (each seen failing): MUTATION W1 `_add_at` writes every place at once (headless test too); MUTATION W2 the Restore reads an older session file (the removal does not save).
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import ADDING_CLASS, confirm_and_add, preview_rows, show_place, set_mode, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.modules.audit_add import ADD_ADVICE
from app.modules.audit_tiers import tier_value
from app.tests.test_audit_try_browser import (AREA, app_dir, HEATMAP_PLACE, LAUNCH, NEEDS_AUDIT, PANEL, PLOT, RECIPE, back_to_a_clean_page, build_condition, build_list_condition, close_notices, enter_audit,  # noqa: F401
                                              listing, notices, press_try, ready, tables, trial_files, user_data, world)
from app.tests.test_lineage_view_browser import _line

REASON = "poor quality hits below the median identity"
CARDS = "#audit_nodes_tier3"
ADD_NOTICE = "Step added to the audit pipeline at"
ADD = "button[id^='place_add_']"


@pytest.fixture(scope="module", autouse=True)
def _the_test_process_bootloader_is_started_before_any_trial():
    """The first use of the Bootloader in THIS process removes every folder of `audit_trial` (its start-of-app clean-up, `steps_effect.clean_trials`), the live trial of the app under test included.
    Starting it here, before the first trial, keeps a test that reads the trial folder honest when it is run alone."""
    user_data()


def reason_box(page: Page):
    return page.locator("input[id^='trial_reason_']")


def remove_every_step(page: Page) -> None:
    for _ in range(5):
        wait_shiny(page, 60_000)    # a click while Shiny is busy can land on the busy overlay or on a card that is drawn again (found 2026-12-01 in a run of the whole file)
        buttons = page.locator("[id^='t3_delete_']")
        if not buttons.count():
            return
        buttons.first.click()
        wait_shiny(page, 60_000)


def try_at_resfinder(page: Page, tables) -> None:
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)


# Both clicks and the reading of the page happen before any answer of the server can be handled: one script, and the reading waits one timer turn only.
_PRESS_BOTH = """async () => {
    const buttons = () => [...document.querySelectorAll("button[id^='place_add_']")];
    const [first, second] = buttons();
    const words = () => [...document.querySelectorAll('.spv-step-adding')].map(e => e.textContent).join('');
    const before = [document.querySelectorAll('.spv-step-adding').length, words()];      // in the page, empty: a screen reader hears what is put in
    first.click();
    await new Promise(r => setTimeout(r, 0));
    const held = buttons().map(b => b.disabled);
    const line = words().includes('"Confirm and add" buttons work again');
    second.click();      // the other place, while the app works
    return {before, held, line};
}"""


@NEEDS_AUDIT
def test_from_the_click_until_the_answer_the_buttons_are_off_and_the_page_says_so(ready: Page, tables):
    """The add takes many seconds. Before, both buttons stayed on and nothing was said, and a press on the other place was dropped without a word (the places still pending are drawn under a new
    number when the first one is written)."""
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
    expect(page.locator(".spv-step-adding")).to_be_hidden()
    said = page.evaluate(_PRESS_BOTH)
    assert said == {"before": [1, ""], "held": [True, True], "line": True}, said
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Written at 1 of 2 places", timeout=90_000)
    expect(page.locator(ADD), "the other place is still pending: the press on it was not possible").to_have_count(1, timeout=60_000)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    expect(page.locator(".spv-step-adding")).to_be_hidden()
    wait_shiny(page, 60_000)
    expect(page.locator("[id^='t3_delete_']")).to_have_count(1, timeout=15_000)
    confirm_and_add(page, page.locator(ADD))
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    remove_every_step(page)
    show_place(page, "T1:Quality_metrics", keep_chosen=False)
    remove_every_step(page)


@NEEDS_AUDIT
def test_a_click_the_app_refuses_says_why_and_gives_the_button_back(ready: Page, tables):
    page = ready
    try_at_resfinder(page, tables)
    reason_box(page).fill("counted, never stored")      # words the app keeps for its own counting copies (`trial_guard.py`): the step is refused at the click
    reason_box(page).press("Tab")
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    button_id = page.locator(ADD).get_attribute("id")
    page.locator(ADD).focus()
    page.keyboard.press("Enter")
    page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=90_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Nothing was written", timeout=30_000)
    expect(page.locator(ADD)).to_be_enabled()
    assert _focused(page) == button_id, "the keyboard is where it was"
    assert not reason_box(page).evaluate("e => e.readOnly"), "the reason can be corrected"
    expect(page.locator(".spv-step-adding")).to_be_hidden()
    assert page.locator("[id^='t3_delete_']").count() == 0


def _focused(page: Page) -> str:
    return page.evaluate("() => document.activeElement === document.body ? 'body' : document.activeElement.id")


def _adding(page: Page) -> bool:
    return page.evaluate("(name) => document.documentElement.classList.contains(name)", ADDING_CLASS)


@NEEDS_AUDIT
def test_what_is_typed_while_the_add_runs_stays_with_its_place_and_the_keyboard_goes_on_from_there(ready: Page, tables):
    """The answer draws the boxes again. Before, the note of the other place and the initials typed while the app worked were gone, and the keyboard focus was nowhere."""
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
    notes = page.locator("input[id^='trial_note_']")
    initials = page.locator("input[id^='trial_initials_']")
    note_before = notes.nth(1).get_attribute("id")
    initials.fill("AB")      # the page knows earlier initials: what is typed during the add has to replace them
    initials.press("Tab")
    wait_shiny(page)
    page.locator(ADD).first.focus()
    page.keyboard.press("Enter")
    page.wait_for_function("() => document.querySelector(\"input[id^='trial_reason_']\").readOnly", timeout=5_000)
    assert [notes.nth(i).evaluate("e => e.readOnly") for i in (0, 1)] == [True, False], "the note of the place being written is held, the other one is not"
    initials.fill("JD")
    notes.nth(1).fill("asked Jane Doe")      # the person is now in this box
    assert _adding(page), "typed while the app worked; if not, the add was too fast for this test"
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Written at 1 of 2 places", timeout=90_000)
    wait_shiny(page, 60_000)
    expect(page.locator(ADD)).to_have_count(1, timeout=60_000)
    expect(notes).to_have_count(1)
    assert notes.get_attribute("id") != note_before, "the box is a new one"
    expect(notes).to_have_value("asked Jane Doe")
    expect(initials).to_have_value("JD")
    assert _focused(page) == notes.get_attribute("id"), "the person moved to the note of the other place and is still there"
    expect(page.locator(CARDS)).not_to_contain_text("asked Jane Doe")      # not on the step of the other place
    # the second add, with the keyboard and no move: the decision is complete, its boxes and button are gone, the focus goes to the Pipeline Audit panel
    page.locator(ADD).focus()
    page.keyboard.press("Enter")
    page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=90_000)
    assert _focused(page) == "audit_sidebar"
    wait_shiny(page, 60_000)
    show_place(page, "T1:Quality_metrics", keep_chosen=False)      # the cards are the steps of the item shown
    expect(page.locator(CARDS)).to_contain_text("Note at this place: asked Jane Doe", timeout=30_000)
    expect(page.locator(CARDS)).to_contain_text("JD)")                # the initials typed during the first add are on the second step
    show_place(page, "T1:ResFinder", keep_chosen=False)
    remove_every_step(page)
    show_place(page, "T1:Quality_metrics", keep_chosen=False)
    remove_every_step(page)


# The answer of an add draws the boxes again, and the page fills a new box one timer turn after Shiny has bound it. The answer "done" can be handled before that turn: here the turn is made late on purpose, so
# that order is met in every run and not only on a loaded machine. Only the timers that carry an input box are delayed (adding_step.js, `bound`).
_LATE_BOXES = """() => {
  window.__spvTimeout = window.setTimeout;
  window.setTimeout = function (f, t, ...a) { return window.__spvTimeout.call(window, f, !t && a[0] instanceof HTMLInputElement ? 3000 : t, ...a); };
}"""
_BOXES_ON_TIME = "() => { window.setTimeout = window.__spvTimeout; }"
# presses the one button left the moment the page holds it no longer, and keeps what the initials box showed at that press
_PRESS_AS_SOON_AS_IT_WORKS = """() => {
  let held = false;
  const seen = new MutationObserver(() => {
    if (document.documentElement.classList.contains('spv-step-adding-on')) { held = true; return; }
    const buttons = document.querySelectorAll("button[id^='place_add_']");
    if (!held || buttons.length !== 1 || buttons[0].disabled) return;
    seen.disconnect();
    window.__spvShownAtPress = document.querySelector("input[id^='trial_initials_']").value;
    buttons[0].click();
  });
  seen.observe(document.documentElement, {attributes: true, subtree: true, childList: true});
}"""


@NEEDS_AUDIT
@pytest.mark.parametrize("typed, leave", [("JD", True), ("JD", False), ("", True)], ids=["typed and left", "typed, still in the box", "emptied"])
def test_the_initials_typed_last_are_shown_and_recorded_when_the_new_box_is_filled_after_the_answer(ready: Page, tables, typed, leave):
    """The step being written gets what stood in the box at the press, the next one what the person typed last, and the box shows that."""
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
    box_before = initials.get_attribute("id")
    page.evaluate(_LATE_BOXES)
    try:
        page.locator(ADD).first.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("() => document.querySelector(\"input[id^='trial_reason_']\").readOnly", timeout=5_000)
        initials.press("Control+a")
        initials.press("Delete")
        initials.press_sequentially(typed)
        if leave:
            initials.press("Tab")
        assert _adding(page), "typed while the app worked; if not, the add was too fast for this test"
        page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=90_000)
        expect(page.locator(ADD)).to_have_count(1, timeout=60_000)
        assert initials.get_attribute("id") != box_before, "the box is a new one"
        expect(initials).to_have_value(typed, timeout=30_000)
        wait_shiny(page, 60_000)
    finally:
        page.evaluate(_BOXES_ON_TIME)
    confirm_and_add(page, page.locator(ADD))
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    for place, who in (("T1:ResFinder", "AB"), ("T1:Quality_metrics", typed)):
        show_place(page, place, keep_chosen=False)
        expect(page.locator("[id^='t3_delete_']")).to_have_count(1, timeout=30_000)
        for name in ("AB", "JD"):
            (expect(page.locator(CARDS)).to_contain_text if name == who else expect(page.locator(CARDS)).not_to_contain_text)(f"{name})")
        remove_every_step(page)


@NEEDS_AUDIT
def test_after_a_taken_add_the_focus_goes_to_the_note_of_the_place_still_pending_and_a_person_who_moved_is_left_alone(ready: Page, tables):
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
    page.locator(ADD).first.focus()
    page.keyboard.press("Enter")
    page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=90_000)
    note = page.locator("input[id^='trial_note_']")
    expect(note).to_be_focused(timeout=30_000)      # a text box: a second Enter writes nothing
    wait_shiny(page, 60_000)
    page.locator(ADD).focus()
    page.keyboard.press("Enter")
    page.locator("#shown_band_ui").click()      # the person goes elsewhere while the app works
    assert _adding(page)
    page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=90_000)
    assert _focused(page) == "body", "the person moved: the focus is not moved for them"
    wait_shiny(page, 60_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    remove_every_step(page)
    show_place(page, "T1:Quality_metrics", keep_chosen=False)
    remove_every_step(page)


@NEEDS_AUDIT
def test_a_changed_condition_ends_the_trial_and_the_reason_typed_is_kept_as_a_draft(ready: Page, tables):
    page = ready
    try_at_resfinder(page, tables)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    wait_shiny(page)
    close_notices(page)
    page.locator("#filter_remove_0").click()
    wait_shiny(page)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("The condition changed. The trial ended", timeout=15_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator("#trial_entry_ui")).to_contain_text("is not added yet. It would be written at", timeout=60_000)
    expect(page.locator("#trial_entry_ui .spv-trial-advice")).to_have_text(ADD_ADVICE)      # D-0094: purpose and advice where the step is added
    assert reason_box(page).input_value() == REASON, "the reason typed is a draft: it is not lost with the trial"
    page.locator("#trial_discard").click()
    wait_shiny(page)


@NEEDS_AUDIT
def test_a_box_the_user_opened_in_the_right_panel_stays_open_when_the_panel_is_drawn_again(ready: Page):
    """D-0502 and item 583 for the right panel: the user folds or opens the box of the first place of the item shown, then shows another item (the panel is drawn again with another set of
    places): the box is as the user left it. The earlier tests of this page added steps, which opens boxes, so the box is brought to each state by a click and not assumed. The boxes are the
    places of the path (`audit_tiers.tier_value`). MUTATION F1 (the folds are forgotten at each draw) fails here."""
    page = ready
    enter_audit(page)
    first, new = "T1:ResFinder_genes", HEATMAP_PLACE                      # the path of the named T2 is T1:ResFinder_genes and T2:hits_by_gene_count; the named T3 the plot reads adds T3:hits_no_hit_labelled
    box = lambda place: page.locator(f"#audit_tier_boxes > details[data-fold='{tier_value(place)}']")          # noqa: E731
    for want in (True, False):
        show_place(page, "T2:hits_by_gene_count", keep_chosen=False)
        expect(box(first)).to_be_attached(timeout=30_000)
        expect(box(new)).to_have_count(0)
        wait_shiny(page)
        if (box(first).get_attribute("open") is not None) != want:
            box(first).locator("> summary").click()
            wait_shiny(page)
        show_place(page, new, keep_chosen=False)                          # another item: the panel is drawn again, with one more place
        expect(box(new)).to_be_attached(timeout=30_000)
        wait_shiny(page)
        if want:
            expect(box(first)).to_have_attribute("open", "", timeout=10_000)
        else:
            expect(box(first)).not_to_have_attribute("open", "")


@NEEDS_AUDIT
def test_the_optional_note_of_a_place_is_typed_before_confirming_and_shown_on_the_card(ready: Page, tables):
    """D-0782 point 1: the box "Note for this place (optional)" sits at the place; what is typed there is on the card of the step at that place, beside the one reason."""
    page = ready
    remove_every_step(page)
    try_at_resfinder(page, tables)
    note_box = page.locator("input[id^='trial_note_']")
    expect(note_box).to_have_count(1)
    expect(page.locator("#trial_entry_ui")).to_contain_text("Note for this place (optional)")
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    note_box.fill("second plate, look again")
    note_box.press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    page.locator(ADD).click()
    wait_shiny(page, 60_000)
    expect(page.locator(CARDS)).to_contain_text("Note at this place: second plate, look again", timeout=30_000)
    expect(page.locator(CARDS)).to_contain_text(f"Reason: {REASON}")
    remove_every_step(page)
