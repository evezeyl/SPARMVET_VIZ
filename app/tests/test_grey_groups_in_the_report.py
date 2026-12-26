"""The export report holds the sentence about the grey groups that HOME holds (item 689).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_grey_groups_in_the_report.py -q

# @deps
# consumes: app/handlers/export_handlers.py (report_warning_lines), app/modules/plot_issue_reporter.py (plot_warning_text), libs/viz_factory/src/viz_factory/viz_factory.py
# @end_deps
"""
import matplotlib
import polars as pl

from app.handlers.export_handlers import report_warning_lines
from app.modules.plot_issue_reporter import plot_warning_text
from viz_factory.checked_plot import plot_warnings
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")


def test_the_report_holds_the_sentence_that_home_holds():
    table = pl.DataFrame({"g": [f"t{i:02d}" for i in range(5)], "y": [1.0] * 5})
    spec = {"mapping": {"x": "g", "fill": "g"}, "palette": "three", "layers": [{"name": "plotnine_geom_bar"}]}
    plot = VizFactory(palette_registry={"three": ["#111111", "#222222", "#333333"]}).render(table, {"plots": {"p": spec}}, "p")
    home = [plot_warning_text(w) for w in plot_warnings(plot)]
    report = "\n".join(report_warning_lines([{"text": text} for text in home]))
    assert "t03" in home[0] and "t04" in home[0] and "t03" in report and "t04" in report
