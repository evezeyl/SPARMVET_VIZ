"""The lines the app says about a figure, seen in HOME (D-1960, items 650, 689). Browser test.

Run (qa app features): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_figure_lines_browser.py -q

# @deps
# consumes: app/handlers/home_theater.py (plot_facts_<id>), app/modules/figure_notes.py (figure_audit_line), app/tests/test_audit_add_browser.py, app/tests/test_audit_try_browser.py
# doc: .claude/design/spaces/HOME.md, .claude/design/export_specification.md
# @end_deps

On the demo: a step added at a source table puts under the plot how many steps change the figure and what they removed (numbers, no id); taking the step back takes the line away.
MUTATION index: the line is not in `plot_facts_<id>` when `_audit_line_of` gives None.
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_plot, set_mode, show_place, show_plot, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_audit_add_browser import ADD, CARDS, REASON, reason_box, remove_every_step, try_at_resfinder, _the_test_process_bootloader_is_started_before_any_trial  # noqa: F401
from app.tests.test_audit_try_browser import NEEDS_AUDIT, PLOT, back_to_a_clean_page, ready, tables, world  # noqa: F401

FACTS = f"#plot_facts_{PLOT}"
LINE = "audit step"   # in the line for one step and for several


@NEEDS_AUDIT
def test_the_line_about_the_audit_steps_comes_with_the_step_and_goes_with_it(ready: Page, tables, world):
    page = ready
    try_at_resfinder(page, tables)
    reason_box(page).fill(REASON)
    reason_box(page).press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    page.locator(ADD).click()
    expect(page.locator(CARDS)).to_contain_text("Written at T1: ResFinder", timeout=60_000)
    wait_shiny(page, 90_000)
    show_plot(page, PLOT)
    wait_shiny(page, 90_000)
    facts = page.locator(FACTS)
    expect(facts).to_contain_text(f"1 {LINE} changes this figure. It removed ", timeout=90_000)
    assert not any(str(i) in facts.inner_text() for i in tables["resfinder"]["sample_id"].drop_nulls().unique()), "numbers only, never an id"
    assert facts.evaluate("e => e.scrollWidth <= e.clientWidth")
    set_mode(page, "exploration")
    open_plot(page, PLOT)
    wait_shiny(page, 90_000)
    expect(page.locator(FACTS)).not_to_contain_text(LINE)
    set_mode(page, "audit")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    remove_every_step(page)
    show_plot(page, PLOT)
    wait_shiny(page, 90_000)
    expect(page.locator(FACTS)).not_to_contain_text(LINE, timeout=60_000)
