"""The report of an export holds the sentence about the grey groups that HOME holds (item 689). The names are those of the drawn figure:
`libs/viz_factory/tests/test_groups_without_colour_named.py` tests that."""
import matplotlib
import polars as pl

matplotlib.use("Agg")

from app.handlers.export_handlers import report_warning_lines
from app.modules.plot_issue_reporter import figure_sentence, plot_warning_text
from viz_factory.checked_plot import plot_warnings
from viz_factory.viz_factory import VizFactory


def test_the_report_holds_the_sentence_that_home_holds():
    table = pl.DataFrame({"g": [f"t{i:02d}" for i in range(5)], "y": [1.0] * 5})
    spec = {"mapping": {"x": "g", "y": "y", "fill": "g"}, "layers": [{"name": "plotnine_geom_col"}], "palette": "three"}
    plot = VizFactory(palette_registry={"three": ["#111111", "#222222", "#333333"]}).render(table, {"plots": {"p": spec}}, "p")
    home = [figure_sentence(w.problem) for w in plot_warnings(plot)]
    report = "\n".join(report_warning_lines([{"problem": w.problem} for w in plot_warnings(plot)]))
    assert home == ["Shown in grey, because the list of colours is too short: 't03', 't04' (3 colours for 5 groups of the column g). Grey is also the colour of a missing value, and colour does not tell these groups apart."]
    assert "t03" in report and "t04" in report and "Suggestion" not in report
    assert "colour does not tell these groups apart" in report
    alerts = plot_warning_text(plot_warnings(plot)[0])
    assert alerts.startswith(f"Plot 'p': {home[0]} Suggestion: ") and "Grey is also the colour of a missing value" in alerts
