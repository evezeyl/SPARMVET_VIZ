"""A column drop at a first-stage (T1) table place, in the browser, end to end (ledger D-0878, Q-049 b; D-0358, D-0861; qa app features).

# @deps
# consumes: app/handlers/step_bar_handlers.py, app/handlers/trial_handlers.py (_try_drop), app/modules/step_bar.py (try_state), app/handlers/home_theater.py (the column chooser at the item shown)
# doc: .claude/knowledge/decision_ledger.md (D-0878, D-0358, D-0861), .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy` (Audit mode):
- shows the table `QA_AMR_per_sample` at T1, deselects the column `overlap` in the column chooser, picks the kind "Drop columns" and presses Try: the panel says "drops 1 column" at that place; adds it
  with a reason; the preview then shows the audited table WITHOUT the column and the right panel lists the step;
- shows the table `ResFinder` at T1 and tries to drop `sample_id`, which a later join reads as a key: a notice on the screen gives the sentence of the rule and ends "Nothing was tried."; no trial
  panel exists; the next drop, of a column at another place, is tried (the refusal does not block the rest of the audit).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_drop_at_tables_browser.py -q
MUTATION (seen failing, then restored): `step_bar.DROP_PLACE_PREFIXES` is `("T3:",)` (the button Try stays off with "Show a table (T1 or T2) or a plot ..." at a T1 place).
"""
import os

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import add_to_pipeline, choose_kind, set_mode, show_place, wait_shiny
from app.tests.test_audit_one_plot_browser import _enter_audit, ready  # noqa: F401  (the fixture that opens the demo recipe on the AMR heatmap)
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
COLUMN = "overlap"
TABLE = "T1:QA_AMR_per_sample"


@pytest.fixture(autouse=True)
def back_to_exploration(request):
    yield
    if "ready" in request.fixturenames:
        page = request.getfixturevalue("ready")
        try:
            if page.locator("#trial_discard").count():
                page.locator("#trial_discard").click()
                wait_shiny(page)
            for b in page.locator("[id^='t3_delete_']").all():
                b.click()
                wait_shiny(page)
            set_mode(page, "exploration")
        except Exception:
            pass


def deselect(page: Page, column: str) -> None:
    page.evaluate("(c) => { const s = document.getElementById('preview_col_selector').selectize; s.removeItem(c); }", column)
    wait_shiny(page)


def header_names(page: Page) -> list:
    return [t.strip() for t in page.locator("#home_data_preview thead th").all_inner_texts()]


@NEEDS_AUDIT
def test_a_column_is_dropped_at_a_t1_table_from_the_bar_end_to_end(ready: Page):
    page = ready
    _enter_audit(page)
    show_place(page, TABLE, keep_chosen=False)
    expect(page.locator("#shown_band_ui")).to_contain_text("Shown: QA AMR per sample: Table, T1", timeout=30_000)
    wait_shiny(page)
    expect(page.locator("#home_data_preview thead")).to_contain_text(COLUMN, timeout=30_000)
    deselect(page, COLUMN)
    choose_kind(page, "drop")
    expect(page.locator(".spv-stepbar-drop")).to_contain_text(f"Drop the column: {COLUMN}", timeout=15_000)
    expect(page.locator("#step_try")).to_be_enabled(timeout=15_000)
    page.locator("#step_try").click()
    wait_shiny(page, 90_000)
    expect(page.locator(".spv-trial-panel")).to_contain_text("drops 1 column", timeout=60_000)
    add_to_pipeline(page, "no one reads the overlap of this table", expected_places=1)
    expect(page.locator("#audit_sidebar")).to_contain_text("Drop Column", timeout=20_000)
    expect(page.locator("#shown_band_ui")).to_contain_text("Audited: Steps applied", timeout=30_000)
    wait_shiny(page)
    assert COLUMN not in header_names(page), "the preview shows the audited table: the column is gone"
    assert "gene" in header_names(page), "the other columns are still there"


@NEEDS_AUDIT
def test_a_join_key_drop_at_a_t1_table_is_refused_with_the_reason_on_screen_and_the_next_step_still_works(ready: Page):
    page = ready
    _enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(page.locator("#shown_band_ui")).to_contain_text("Shown: ResFinder: Table, T1", timeout=30_000)
    wait_shiny(page)
    expect(page.locator("#home_data_preview thead")).to_contain_text("sample_id", timeout=30_000)
    deselect(page, "sample_id")
    choose_kind(page, "drop")
    expect(page.locator("#step_try")).to_be_enabled(timeout=15_000)
    page.locator("#step_try").click()
    wait_shiny(page, 90_000)
    notices = page.locator("#shiny-notification-panel")
    expect(notices).to_contain_text("Cannot drop 'sample_id' at ResFinder (Table, T1)", timeout=30_000)
    expect(notices).to_contain_text("key of a later join", timeout=5_000)
    expect(notices).to_contain_text("Nothing was tried.", timeout=5_000)
    expect(page.locator(".spv-trial-panel")).to_have_count(0)
    page.evaluate("() => document.querySelectorAll('#shiny-notification-panel .shiny-notification-close').forEach(b => b.click())")
    show_place(page, TABLE, keep_chosen=False)
    wait_shiny(page)
    expect(page.locator("#home_data_preview thead")).to_contain_text(COLUMN, timeout=30_000)
    deselect(page, COLUMN)
    choose_kind(page, "drop")
    expect(page.locator("#step_try")).to_be_enabled(timeout=15_000)
    page.locator("#step_try").click()
    wait_shiny(page, 90_000)
    expect(page.locator(".spv-trial-panel")).to_contain_text("drops 1 column", timeout=60_000)
