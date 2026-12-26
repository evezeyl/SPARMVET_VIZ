"""The export report: the lineage diagram is still drawn when the render executes nothing (looked at in a browser).

The other tests of the report texts are in `test_export_report_texts.py`; this one is apart because it launches a browser.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_report_diagram_browser.py -q
"""
import pytest

from app.modules.qmd_text import mermaid_label
from app.tests.test_export_report_texts import _render, needs_quarto


@needs_quarto
def test_the_lineage_diagram_is_still_drawn_when_nothing_is_executed():
    """A `{mermaid}` cell is drawn by Quarto itself (a script in the page), not by an execution engine."""
    qmd = "\n".join(["---", "title: t", "format:", "  html:", "    self-contained: true", "---", "", "## Data Lineage", "", "```{mermaid}", "flowchart LR",
                     f'    a[("{mermaid_label("source one")} / source")] --> b["{mermaid_label("plot <one>")} / plot"]', "```", ""])
    folder, result = _render("mermaid", qmd, execute=False)
    assert result.returncode == 0, result.stderr[-500:]
    page = (folder / "report.html").read_text(encoding="utf-8")
    assert 'class="mermaid mermaid-js"' in page and "flowchart LR" in page   # the diagram source is in the page, for Quarto's own script
    playwright = pytest.importorskip("playwright.sync_api", reason="no browser library: the drawn diagram cannot be looked at")
    with playwright.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:  # no browser installed
            pytest.skip(f"no headless browser: {type(exc).__name__}")
        try:
            tab = browser.new_page()
            tab.goto(f"file://{folder / 'report.html'}")
            tab.wait_for_timeout(4000)
            assert tab.locator("svg").count() >= 1, "the diagram was not drawn"
            assert tab.locator("svg >> text=source one").count() >= 1 and tab.locator("svg >> text=plot #lt;one#gt;").count() + tab.locator("svg >> text=plot <one>").count() >= 1
        finally:
            browser.close()
