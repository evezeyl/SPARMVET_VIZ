"""The sentence under a figure whose table has no row, in the browser (question 117 A, item 680).

Run:
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_no_row_sentence_browser.py -q

# @deps
# consumes: app/handlers/home_theater.py (the output plot_facts_<plot>), app/tests/test_audit_try_browser.py (the fixtures)
# @end_deps

A step is tried that leaves no row in ResFinder: the bar plot of resistance genes per sample shows empty axes, and the line under it says so and why. Before the step the line is not there.
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import show_place, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_audit_try_browser import (NEEDS_AUDIT, PANEL, back_to_a_clean_page, build_condition, enter_audit, press_try, ready,  # noqa: F401
                                              tables, world)

PLOT = "qa_amr_genes_per_sample"
SENTENCE = "This table has no row, so there is nothing to draw."


@NEEDS_AUDIT
def test_the_line_under_a_figure_of_no_row_says_so_and_why(ready: Page):
    page = ready
    enter_audit(page)
    show_place(page, f"P:{PLOT}")
    line = page.locator(f"#plot_facts_{PLOT}")
    expect(line).not_to_contain_text(SENTENCE)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    build_condition(page, "identity", "lt", 0.0)
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    show_place(page, f"P:{PLOT}")
    wait_shiny(page, 60_000)
    expect(line).to_contain_text(f"{SENTENCE} After the step you are trying, no row is left.", timeout=30_000)
