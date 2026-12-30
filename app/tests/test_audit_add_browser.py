"""Add a tried audit step to the audit pipeline, in the browser (FLOW-2 of the new Audit flow; ledger D-0656, D-0662, D-0669, D-0670, D-0672, D-0302, D-0314).

Run, with ghost save ON for the session checks (the checks that need it are skipped under `qa`, where ghost save is off):
    PYTHONPATH=. SPARMVET_APP_FEATURES=developer ./.venv/bin/python -m pytest app/tests/test_audit_add_browser.py -q
and for the last test `SPARMVET_DATA_ANALYSIS_RECIPE=1_test_data_ST22_dummy SPARMVET_APP_FEATURES=pipeline-exploration-simple` (no audit: no Try, no Add).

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
import json
import os
from pathlib import Path

import polars as pl
import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import ADDING_CLASS, confirm_and_add, preview_rows, show_place, set_mode, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.modules.audit_log import EVENT_ADDED
from app.modules.audit_tiers import tier_value
from app.tests.test_audit_try_browser import (AREA, app_dir, HEATMAP_PLACE, LAUNCH, NEEDS_AUDIT, PANEL, PLOT, RECIPE, back_to_a_clean_page, build_condition, build_list_condition, close_notices, enter_audit,  # noqa: F401
                                              listing, notices, press_try, ready, tables, trial_files, user_data, world)
from app.tests.test_lineage_view_browser import _line
from app.tests.test_shiny_smoke import _open_filters_panel, _wait_shiny

GHOST = LAUNCH != "qa"
NEEDS_GHOST = pytest.mark.skipif(not GHOST, reason="ghost save is off under qa: run with SPARMVET_APP_FEATURES=developer")
REASON = "poor quality hits below the median identity"
CARDS = "#audit_nodes_tier3"
ADD_NOTICE = "Step added to the audit pipeline at"
ADD = "button[id^='place_add_']"


@pytest.fixture(scope="module", autouse=True)
def _the_test_process_bootloader_is_started_before_any_trial():
    """The first use of the Bootloader in THIS process removes every folder of `audit_trial` (its start-of-app clean-up, `steps_effect.clean_trials`), the live trial of the app under test included.
    Starting it here, before the first trial, keeps a test that reads the trial folder honest when it is run alone."""
    user_data()


def newest_session_steps() -> list:
    """The audit steps of the newest session file written in the user's folder (ghost save on), [] when there is none."""
    root = app_dir("sessions")
    files = sorted(root.glob("*/audits/*/audit_*.json"), key=lambda p: p.stat().st_mtime_ns) if root.is_dir() else []
    return json.loads(files[-1].read_text())["audit_pipeline"] if files else []


def session_file_count() -> int:
    root = app_dir("sessions")
    return len(list(root.glob("*/audits/*/audit_*.json"))) if root.is_dir() else 0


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
    if GHOST:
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
    if GHOST:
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
    if GHOST:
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
    if GHOST:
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
    if GHOST:
        assert len([n for n in newest_session_steps() if n["reason"] == REASON]) == 1
    show_place(page, "T1:ResFinder", keep_chosen=False)                                   # the right panel lists the steps that reach the item shown: the other place is shown to be removed
    remove_every_step(page)
    if GHOST:
        assert [n for n in newest_session_steps() if n["reason"] == REASON] == []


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
@NEEDS_GHOST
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
    if GHOST:
        assert session_file_count() == sessions_before + 1 and len([n for n in newest_session_steps() if n["reason"] == REASON]) == 1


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
    assert reason_box(page).input_value() == REASON, "the reason typed is a draft: it is not lost with the trial"
    page.locator("#trial_discard").click()
    wait_shiny(page)


@NEEDS_AUDIT
@NEEDS_GHOST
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


@pytest.mark.skipif(LAUNCH != "pipeline-exploration-simple", reason="run with SPARMVET_APP_FEATURES=pipeline-exploration-simple")
def test_without_the_audit_there_is_no_add(page: Page, shiny_app: ShinyAppProc):
    page.goto(shiny_app.url)
    page.wait_for_selector("#nav_accordion", timeout=30_000)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=120_000)
    _wait_shiny(page)
    _open_filters_panel(page)
    page.locator("#filter_add_row").wait_for(state="attached", timeout=30_000)
    for element in ("#step_try", "button[id^='place_add_']", "#trial_discard", "#trial_entry_ui .spv-trial-entry"):
        assert page.locator(element).count() == 0, element
    expect(page.locator(".spv-trial-panel")).to_have_count(0)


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
