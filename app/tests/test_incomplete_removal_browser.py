"""The sentence "incomplete removal" beside the sample counts, in the browser (question 322, D-1650; HOME, Audit mode, the demo recipe `1_test_data_ST22_dummy`).

What a person does and sees: with the tier 1 of ResFinder shown, a condition on `sample_id` (one sample left out) is added the one way (build the condition, Try, reason, Add to audit pipeline); the right panel
says "samples: N before, M after" and, under it, that the same condition would still remove rows at other places that hold the column and feed plots the step does not reach (sentence a). The demo data hold no
look-alike id, so sentence (b) is absent: the two sentences are separate. After the step is removed (the bin of its card) the sentence is gone.

Run (qa app features: every flag on, ghost save off):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_incomplete_removal_browser.py -q

The note also says what to do and which places it does not name, counts the places not checked, and holds the full list in a fold that opens from the keyboard and keeps its state when the panel is drawn again.\n\nMutation index (each seen failing): MUTATION IB1 `audit_stack._incomplete_div` returns an empty span (no sentence on screen); IB2 the `details` is drawn closed at every draw (the open state is not kept).
"""
import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import add_condition_step, set_mode, set_view, show_place
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _open_filters_panel

REASON = "leave one sample out of the resistance genes for this check"
SAMPLE = "10668076"        # a sample id of the demo ResFinder table (tests of place_samples count the demo's ids)


@pytest.fixture
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url)
    _open_filters_panel(page)
    set_mode(page, "audit")
    set_view(page, "T3")
    yield page
    set_mode(page, "exploration")


def test_sentence_a_shows_beside_the_counts_after_a_step_and_not_the_look_alike_sentence(ready: Page):
    page = ready
    show_place(page, "T1:ResFinder", keep_chosen=False)
    add_condition_step(page, "sample_id", "ne", SAMPLE, REASON, expected_places=1)
    show_place(page, "T1:ResFinder")
    panel = page.locator("#audit_nodes_tier3")
    expect(panel.locator(".spv-audit-samples")).to_contain_text("samples: 42 before, 41 after", timeout=30_000)
    sentence = panel.locator(".spv-audit-incomplete")
    expect(sentence.first).to_contain_text("The same condition", timeout=30_000)
    expect(sentence.first).to_contain_text("would still remove rows at")
    expect(sentence.first).to_contain_text("where no audit step is written")
    expect(panel.locator(".spv-audit-incomplete", has_text="look like one the audit removed")).to_have_count(0)      # the demo data hold no look-alike id: sentence (b) is absent
    # 366, 368 and the open point: the action, the limit and the places not checked are said (15 places of the demo, the first 12 read)
    expect(panel.locator(".spv-audit-incomplete", has_text="3 places were not checked")).to_have_count(1)
    expect(panel.locator(".spv-audit-incomplete", has_text="one of those places at a time")).to_have_count(1)
    expect(panel.locator(".spv-audit-incomplete", has_text="exported as they are")).to_have_count(1)
    # 367: the full list opens from the keyboard and stays open when the panel is drawn again
    full = panel.locator("details.spv-audit-places")
    expect(full.locator("li").first).not_to_be_visible()
    full.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(full.locator("li")).to_have_count(15)
    expect(full.locator("li").first).to_be_visible()
    show_place(page, "T1:FastP", keep_chosen=False)
    expect(panel.locator(".spv-audit-incomplete")).to_have_count(0, timeout=30_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(full.locator("li").first).to_be_visible(timeout=30_000)
    # and stays closed once she closes it
    full.locator("summary").click()
    expect(full.locator("li").first).not_to_be_visible()
    show_place(page, "T1:FastP", keep_chosen=False)
    expect(panel.locator(".spv-audit-incomplete")).to_have_count(0, timeout=30_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(full).to_have_count(1, timeout=30_000)
    expect(full.locator("li").first).not_to_be_visible()
    # the sentence sits under the counts line (the same panel, after it)
    assert page.evaluate("() => { const a = document.querySelector('#audit_nodes_tier3 .spv-audit-samples'); const b = document.querySelector('#audit_nodes_tier3 .spv-audit-incomplete'); return !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING); }")
    # remove the step: the sentence goes with it
    page.locator("[id^='t3_delete_']").first.click()
    expect(panel.locator(".spv-audit-incomplete")).to_have_count(0, timeout=30_000)
