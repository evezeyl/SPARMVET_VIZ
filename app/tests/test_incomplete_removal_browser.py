"""The note "incomplete removal" beside the sample counts, in the browser (questions 322, 367 and 412, D-1650; HOME, Audit mode, the demo recipe `1_test_data_ST22_dummy`).

What a person does and sees: with the tier 1 of ResFinder shown, a condition on `sample_id` (one sample left out) is added the one way (build the condition, Try, reason, Confirm and add); the right panel says "samples: N before, M
after" and, under it, short parts: in how many figures the rows still are, where to start removing them, the figures to look at (named, a click shows one) and what is known of the figures that show totals. The note is still there when another table is shown (it never just disappears). The demo data
hold no look-alike id, so that sentence is absent. After the step is removed (the bin of its card) the note is gone.

Run (qa app features: every flag on, ghost save off):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_incomplete_removal_browser.py -q

A figure named under "Look at" is a button: a click, or Enter, shows that figure, and the note stays. The full list is a fold that opens from the keyboard and keeps its state when the panel is drawn again. Mutation index (each seen failing): IB1 `audit_stack._incomplete_div` returns an empty span (no sentence on screen); IB2 the `details`
is drawn closed at every draw (the open state is not kept); IB3 the button
sends nothing (the figure is not shown); IB4 the note is hidden while a figure is shown.
"""
import re

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import demo_words, add_condition_step, set_mode, set_view, show_place
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.demo_data_files import demo_sample
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _open_filters_panel

REASON = "leave one sample out of the resistance genes for this check"
WORDS = demo_words()      # what the demo recipe calls what it counts
SAMPLE = demo_sample()      # a sample of every demo file: the helper fails when the data no longer holds it


@pytest.fixture
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url)
    _open_filters_panel(page)
    set_mode(page, "audit")
    set_view(page, "T3")
    yield page
    set_mode(page, "exploration")


def test_the_note_shows_the_figures_and_where_to_act_and_stays_when_the_table_changes(ready: Page):
    page = ready
    show_place(page, "T1:ResFinder", keep_chosen=False)
    add_condition_step(page, "sample_id", "ne", SAMPLE, REASON, expected_places=1)
    show_place(page, "T1:ResFinder")
    panel = page.locator("#audit_nodes_tier3")
    expect(panel.locator(".spv-audit-samples")).to_contain_text(f"{WORDS.plural}: 42 before, 41 after", timeout=30_000)
    note = panel.locator(".spv-audit-incomplete")
    expect(note.first).to_contain_text(f"Removed {WORDS.noun} still in 8 figures", timeout=30_000)
    lines = [line for line in note.first.inner_text().split("\n") if line]      # three short parts, each with a bold line; the places are a list
    assert lines[:2] == [f"Removed {WORDS.noun} still in 8 figures", "This can be right, for example for quality control."]
    assert lines[2] == f"The removed {WORDS.noun} may still be counted in 5 figures" and len(lines) > 5      # the multidrug figures count every tested sample, so a sample left out of ResFinder stays in their n
    assert "To remove them there too, start at T1: FastP; T1: Quast and 4 more" in lines and "Look at 4 figures" in lines and f"The app cannot tell if they hold the same {WORDS.noun}." in lines
    # ResFinder's own steps work over several rows (a row number) before the place where the removal is written,
    # so no figure with totals is proved not to count the removed sample: none is said not to count them
    assert f"1 figure shows totals: the app cannot tell if the removed {WORDS.noun} is counted in it." in lines
    assert not any("do not count" in line or "does not count" in line for line in lines)
    assert note.first.locator("li").count() == 0
    heads = note.first.locator(".spv-audit-incomplete-head")
    assert heads.all_inner_texts() == [f"Removed {WORDS.noun} still in 8 figures", f"The removed {WORDS.noun} may still be counted in 5 figures", "To remove them there too, start at", "Look at 4 figures"]
    assert heads.evaluate_all("els => els.map(e => getComputedStyle(e).fontWeight)") == ["700"] * 4
    expect(note).to_have_count(1)
    expect(panel.locator(".spv-audit-incomplete", has_text="look like one the audit removed")).to_have_count(0)
    # 367: the full list opens from the keyboard and stays open when the panel is drawn again
    full = panel.locator("details.spv-audit-places")
    expect(full.locator("li").first).not_to_be_visible()
    full.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(full.locator("li").first).to_be_visible()
    listed = full.locator("li").count()
    assert listed > 9      # figures that hold rows, places and the figures that cannot be checked
    expect(full).to_contain_text("exported as they are")
    expect(full).to_contain_text("the app cannot tell if their sample_id holds the same ids")
    expect(full.locator("button.spv-audit-figure")).to_have_count(18)      # 8 that hold rows, 5 counted, 4 to look at, 1 not known
    expect(full).to_contain_text(f"(1 row of 1 {WORDS.noun})")
    show_place(page, "T1:FastP", keep_chosen=False)
    expect(note.first).to_contain_text(f"Removed {WORDS.noun} still in 8 figures", timeout=30_000)     # 412: no step on this table, and no words of one: it does not vanish with the view
    expect(full.locator("li")).to_have_count(listed)
    expect(full.locator("li").first).to_be_visible()
    # and stays closed once she closes it
    full.locator("summary").click()
    expect(full.locator("li").first).not_to_be_visible()
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(full).to_have_count(1, timeout=30_000)
    expect(full.locator("li").first).not_to_be_visible()
    # the note sits under the counts line (the same panel, after it)
    assert page.evaluate("() => { const a = document.querySelector('#audit_nodes_tier3 .spv-audit-samples'); const b = document.querySelector('#audit_nodes_tier3 .spv-audit-incomplete'); return !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING); }")
    # a figure named in the note is shown by a click, and the note stays there
    link = note.first.locator("button.spv-audit-figure").first
    plot, name = link.get_attribute("data-place"), link.inner_text()
    link.click()
    expect(page.locator(f"#lineage_root .spv-lin-line[data-id='{plot}']")).to_have_class(re.compile(r"\bshown\b"), timeout=30_000)
    expect(page.locator("#audit_nodes_tier3 h6").first).to_contain_text(name.split(" (")[0], timeout=30_000)
    expect(note.first).to_contain_text(f"Removed {WORDS.noun} still in 8 figures", timeout=30_000)
    note.first.locator("button.spv-audit-figure").nth(1).focus()      # the second one opens from the keyboard
    page.keyboard.press("Enter")
    other = note.first.locator("button.spv-audit-figure").nth(1).get_attribute("data-place")
    expect(page.locator(f"#lineage_root .spv-lin-line[data-id='{other}']")).to_have_class(re.compile(r"\bshown\b"), timeout=30_000)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    # remove the step: the note goes with it
    page.locator("[id^='t3_delete_']").first.click()
    expect(panel.locator(".spv-audit-incomplete")).to_have_count(0, timeout=30_000)
