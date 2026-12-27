"""The condition "has a value" in the browser (D-1854): chosen in the filter box of HOME, tried, confirmed, read on the card and in the table.

What a person sees on the demo `1_test_data_ST22_dummy`, at tier 1 of ResFinder in Audit mode, on the text column `gene`: no value box and no tick for the rows with no value, one line saying that
an empty text stays, the trial saying how many rows go and for how many of them the table has no line (a line was added there to complete the ids), the card with the words of the step, and the table without those rows.

Run (qa app features): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_has_value_browser.py -q
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import add_to_pipeline, set_mode, show_place, try_staged, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
from app.tests.test_shiny_smoke import _choose_fb_op, _load_data_analysis_recipe, _open_filters_panel

REASON = "only the hits that name a gene are counted here"


@pytest.fixture(scope="module")
def expected(tmp_path_factory):
    """The tier 1 of ResFinder as the engine builds it: its rows, those with no gene, and for how many of these the table has no line (a line was added there to complete the ids)."""
    import polars as pl

    from app.modules.orchestrator import DataOrchestrator
    root = Path(__file__).resolve().parents[2]
    frame = DataOrchestrator(root / "testing" / "recipes").materialize_tier1(
        "1_test_data_ST22_dummy", "ResFinder", tmp_path_factory.mktemp("expected") / "ResFinder.parquet").collect()
    empty = frame.filter(pl.col("gene").is_null())
    return {"rows": frame.height, "empty": empty.height, "added": int(empty["ResFinder_not_in_original_data"].sum())}


def test_has_a_value_is_chosen_tried_added_and_read(page: Page, shiny_app: ShinyAppProc, expected):
    assert 0 < expected["added"] < expected["empty"] < expected["rows"], "control: the demo has rows with no gene, some of them added by the app"
    _load_data_analysis_recipe(page, shiny_app.url)
    _open_filters_panel(page)
    set_mode(page, "audit")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, expected["rows"], timeout=60_000)

    _choose_column_firmly(page, "gene")
    _choose_fb_op(page, "has_value")
    wait_shiny(page)
    expect(page.locator("#filter_na_text_ui")).to_contain_text("An empty text, or a text of only spaces, is a value: those rows stay.")
    expect(page.locator("#fb_value")).to_have_count(0)
    expect(page.locator("#fb_na")).to_have_count(0)
    page.locator("#filter_add_row").click()
    wait_shiny(page)
    expect(page.locator("#filter_rows_ui")).to_contain_text("has a value")
    try_staged(page)

    panel = page.locator(".spv-trial-panel")
    expect(panel).to_contain_text("gene has a value")
    right = page.locator("#audit_sidebar")
    expect(right).to_contain_text(f"removes {expected['empty']} rows of {expected['rows']}")
    expect(right).to_contain_text(f"{expected['added']} of them: table ResFinder has no line for them (a line was added there to complete the ids).")
    expect(right).not_to_contain_text("Keep the rows with no value in this column")

    add_to_pipeline(page, REASON, expected_places=1)

    expect(page.locator("#audit_nodes_tier3")).to_contain_text("gene has a value", timeout=20_000)
    expect(page.locator("#audit_nodes_tier3")).to_contain_text(REASON)
    wait_preview_rows(page, expected["rows"] - expected["empty"], timeout=60_000)
