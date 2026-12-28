"""The warning about a line that is in a data file twice, on the page (D-0747): a copy of the demo data with one line of a table written again.

Run (one process): PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_repeated_lines_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests import gate_stage as g
from app.tests.gate_stage import wait_shiny

TABLE_FILE = "test_data_ResFinder_20260307_105756.tsv"


def test_a_line_written_twice_is_named_above_the_tabs_and_blocks_nothing(page: Page, tmp_path):
    with g.running_app(tmp_path) as (url, log):
        data = g.WORK / "data" / g.STAGE / TABLE_FILE
        lines = data.read_text().rstrip("\n").split("\n")
        data.write_text("\n".join(lines + [lines[1]]) + "\n")
        page.goto(url)
        page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=240_000)
        wait_shiny(page, 120_000)
        warning = page.locator("#id_warning_ui .spv-id-warning")
        expect(warning).to_be_visible(timeout=60_000)
        said = f"Table 'ResFinder': 2 lines of the file are the same as another line in every column, in 1 group(s) (lines 2 and {len(lines) + 1})."
        assert said in warning.inner_text(), warning.inner_text()
        expect(page.get_by_text(said).first).to_be_visible()
        expect(page.locator("#dynamic_tabs img").first).to_be_visible(timeout=60_000)
        assert "Traceback" not in log.read_text()
