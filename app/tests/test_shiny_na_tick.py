"""The tick "keep the rows with no value" of the HOME filter dialog (NA-RULE-63 part 2, Eve 2026-11-14), in the browser.

Recipe `1_test_data_ST22_dummy`, plot "QA Sequence Type Missing" (table QA_ST_with_NA: one row per sample, `ST` read from the Summary file, where "-" is no value). The numbers of rows are
counted from that file, so that new demo data do not leave an old number here.
The tick is shown, preselected by operator (`!=` keeps, `=` removes), says what it does with the counts, and
flipping it changes the rows the filter leaves in the table.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_na_tick.py -q
"""

import csv
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import preview_rows, wait_preview_rows
from app.tests.conftest import shiny_app  # noqa: F401 - re-exports the fixture
from app.tests.test_shiny_smoke import (
    _choose_recipe, _open_app, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny,
)

_SUMMARY = Path(__file__).resolve().parents[2] / "testing" / "data" / "1_test_data_ST22_dummy" / "test_data_Summary_20260307_105756.tsv"


def _st_counts() -> tuple:
    """(rows, rows with ST 93, rows with no ST) of the file the table is read from."""
    with _SUMMARY.open(newline="") as handle:
        st = [row["Sequence Type"] for row in csv.DictReader(handle, delimiter="\t")]
    return len(st), st.count("93"), st.count("-")


def _rows_in_grid(page: Page) -> int:
    """The rows the data preview says its table has (its badge, D-0488)."""
    return preview_rows(page)


def _pick_value(page: Page, value: str) -> None:
    page.locator("#fb_value-selectized").fill(value)
    page.keyboard.press("Enter")
    _wait_shiny(page)


def _wait_rows(page: Page, n: int) -> None:
    wait_preview_rows(page, n, 15_000)


def test_the_tick_is_preselected_by_operator_and_flipping_it_changes_the_rows(page: Page, shiny_app: ShinyAppProc):
    total, equal, missing = _st_counts()
    assert equal and missing, "the filter below needs rows with ST 93 and rows with no ST"
    _open_app(page, shiny_app.url)
    _choose_recipe(page, "1_test_data_ST22_dummy")
    page.locator(".nav-link:has-text('QA canaries')").first.click()
    _wait_shiny(page)
    page.locator(".nav-link:has-text('QA Sequence Type Missing')").first.click()
    _wait_shiny(page)
    _open_filters_panel(page)
    _wait_for_fb_col_option(page, "ST")
    page.locator("#fb_col").select_option("ST")
    _wait_shiny(page)
    # the form has taken the column: the box holds it and the text under the tick names it (computed by the server for that column)
    page.wait_for_function(
        "() => document.getElementById('fb_col').value === 'ST' && (document.getElementById('filter_na_text_ui') || {innerText: ''}).innerText.includes(' ST')",
        timeout=10_000)
    assert _rows_in_grid(page) == total

    # the tick is shown, preselected by operator: `!=` keeps, `=` removes; the counts are on the table the filter acts on
    page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'ne')", timeout=15_000)
    page.locator("#fb_op").select_option("ne")
    _wait_shiny(page)
    expect(page.locator("#fb_op")).to_have_value("ne")
    expect(page.locator("#fb_na")).to_be_checked(timeout=5_000)
    expect(page.locator("#filter_na_text_ui")).to_contain_text(f"{missing} rows have no value in ST: they are kept")
    expect(page.locator("#filter_na_text_ui")).to_contain_text("kept because the box is ticked")   # the warning for != on a column with missing values
    page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'eq')", timeout=15_000)
    page.locator("#fb_op").select_option("eq")
    _wait_shiny(page)
    expect(page.locator("#fb_op")).to_have_value("eq")
    expect(page.locator("#fb_na")).not_to_be_checked(timeout=5_000)
    expect(page.locator("#filter_na_text_ui")).to_contain_text(f"{missing} rows have no value in ST: they are removed")

    # `= 93` with the preselected tick (remove): the rows with 93; then the tick flipped (keep): those and the rows with no value
    _pick_value(page, "93")
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)
    expect(page.locator("#filter_rows_ui")).to_contain_text("rows with no ST records are removed")
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    _wait_rows(page, equal)
    # D-0383: the right panel is empty in Exploration; the applied filter is read in the LEFT panel, in its row
    expect(page.locator("#filter_rows_ui")).to_contain_text("rows with no ST records are removed")
    assert page.locator("#filter_inventory_ui").count() == 0
    page.locator("#filter_remove_0").click()
    _wait_shiny(page)
    _wait_rows(page, total)

    page.locator("#fb_na").check()
    _wait_shiny(page)
    expect(page.locator("#filter_na_text_ui")).to_contain_text("they are kept")
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_rows_ui")).to_contain_text("rows with no ST records are kept", timeout=5_000)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    # keep adds the rows with no value, and the badge says a filter is on
    expect(page.locator("#home_data_preview_badge .spv-view-note", has_text="preview filter")).to_be_visible(timeout=15_000)
    assert _rows_in_grid(page) == equal + missing
    expect(page.locator("#filter_rows_ui")).to_contain_text("rows with no ST records are kept")
    page.locator("#filter_remove_0").click()
    _wait_shiny(page)


def _set_tick(page: Page) -> None:
    """The tick set against the default of "=" (which removes the rows with no value)."""
    expect(page.locator("#fb_na")).not_to_be_checked(timeout=15_000)
    page.locator("#fb_na").check()
    _wait_shiny(page)
    expect(page.locator("#fb_na")).to_be_checked()


def test_the_tick_belongs_to_one_condition_and_a_visit_to_another_space_keeps_it(page: Page, shiny_app: ShinyAppProc):
    _open_app(page, shiny_app.url)
    _choose_recipe(page, "1_test_data_ST22_dummy")
    page.locator(".nav-link:has-text('QA canaries')").first.click()
    _wait_shiny(page)
    page.locator(".nav-link:has-text('QA Sequence Type Missing')").first.click()
    _wait_shiny(page)
    _open_filters_panel(page)
    _wait_for_fb_col_option(page, "ST")
    page.locator("#fb_col").select_option("ST")
    _wait_shiny(page)
    page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'eq')", timeout=15_000)
    page.locator("#fb_op").select_option("eq")
    _wait_shiny(page)

    # a click draws nothing: the box on the page is the same element afterwards (marked once the form has come to rest)
    page.wait_for_timeout(2_000)
    _wait_shiny(page)
    page.evaluate("() => { document.getElementById('fb_na').dataset.mark = '1'; }")
    _set_tick(page)
    assert page.evaluate("() => document.getElementById('fb_na').dataset.mark") == "1"

    # a visit to another user space keeps it
    for space in ("Gallery", "Home"):
        page.locator("#sidebar_nav").get_by_text(space).first.click()
        _wait_shiny(page)
        page.wait_for_timeout(2_000)
    _open_filters_panel(page)
    expect(page.locator("#fb_na")).to_be_checked(timeout=30_000)
    expect(page.locator("#fb_col")).to_have_value("ST")

    # another column with the same operator, and back: the default each time
    page.locator("#fb_col").select_option("sample_id")
    _wait_shiny(page)
    expect(page.locator("#fb_op")).to_have_value("eq")
    expect(page.locator("#fb_na")).not_to_be_checked(timeout=15_000)
    page.locator("#fb_col").select_option("ST")
    _wait_shiny(page)

    # Reset
    _set_tick(page)
    page.locator("#filter_reset").click()
    _wait_shiny(page)
    expect(page.locator("#fb_na")).not_to_be_checked(timeout=15_000)

    # "+ Add": the row holds the tick, and the form, which still shows the same condition, keeps it
    _set_tick(page)
    _pick_value(page, "93")
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_rows_ui")).to_contain_text("rows with no ST records are kept", timeout=10_000)
    _wait_shiny(page)
    expect(page.locator("#fb_na")).to_be_checked()
