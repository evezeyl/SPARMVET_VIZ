"""The error a plot shows in its own place is readable (demo walk 2026-12-05, finding 1; D-0766: "the plot shows its own error in its place").

# @deps
# consumes: app/modules/plot_error_figure.py (readable_error, error_figure), libs/utils/src/utils/build_failure.py (engine_text_without_plan)
# consumed_by: -
# doc: .claude/knowledge/decision_ledger.md (D-0766), .claude/rules/rules_data_engine.md#1
# @end_deps

What the design expects (stated before the run, D-0561): the text of a plot that cannot be built is the engine's own reason on a few lines; the plan dump of Polars is not shown;
no line runs over the edge of the picture (the first word of the old text was cut: it was one long line centred in a small figure); an error with a tip shows its tip.

Mutation index (each seen failing): MUTATION F1 `error_figure` writes the text on one line (no wrapping) -> the width test fails; MUTATION F2 the plan marker is not cut -> the plan test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plot_error_figure.py -q
"""
import matplotlib
matplotlib.use("Agg")
import polars as pl
import pytest

from app.modules.plot_error_figure import error_figure, readable_error
from utils.errors import SPARMVET_Error


def polars_error():
    lf = pl.LazyFrame({"a": [1, 2]}).with_columns(b=pl.col("a") * 2).filter(pl.col("L5O_value_of_a_rather_long_column_name") > 1)
    with pytest.raises(Exception) as caught:
        lf.collect()
    return caught.value


def test_the_plan_of_the_engine_is_not_shown_and_its_reason_is():
    text = readable_error(polars_error())
    assert 'the column "L5O_value_of_a_rather_long_column_name" is not in the table' in text and 'the closest names first: "a", "b"' in text
    assert "Resolved plan" not in text and "FAILED HERE" not in text and "WITH_COLUMNS" not in text and "\n" not in text


def test_a_text_without_a_plan_is_kept_and_a_tip_is_added_once():
    class WithTip(SPARMVET_Error):
        pass
    error = WithTip("The column is not there.", tip="Check the spelling in the recipe.")
    text = readable_error(error)
    assert text.count("Check the spelling in the recipe.") == 1 and text.startswith("The column is not there.")
    assert readable_error("plain text") == "plain text"


def test_a_very_long_text_is_cut_with_dots():
    assert readable_error("x " * 2000, limit=100).endswith("...") and len(readable_error("x " * 2000, limit=100)) <= 104


def _lines_inside(figure):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    canvas = FigureCanvasAgg(figure)
    canvas.draw()
    renderer = canvas.get_renderer()
    width = figure.bbox.width
    assert figure.texts, "the picture holds the text"
    for text in figure.texts:
        box = text.get_window_extent(renderer)
        assert box.x0 >= 0 and box.x1 <= width, (box.x0, box.x1, width, text.get_text()[:80])


def test_no_line_of_the_error_picture_runs_over_its_edge():
    """The old picture was ONE long line centred in the figure: its first word was cut at the left edge. Every text of the new one lies inside the figure."""
    reason = readable_error(polars_error())
    long_line = "Column 'L5O' not found during the computation of the table, which the opening could not build for the plot. " * 3
    for text in (reason, long_line):
        figure = error_figure("Data error", text)
        _lines_inside(figure)
    shown = " ".join(t.get_text() for t in error_figure("Data error", reason).texts)
    assert shown.startswith("Data error") and "the column" in shown and "Resolved plan" not in shown


def test_the_first_word_of_a_long_reason_is_on_the_picture_whole():
    reason = "Column 'L5O' not found during the computation of the table. " * 6
    figure = error_figure("Data error", reason)
    assert "Column 'L5O' not found" in "".join(t.get_text() for t in figure.texts).replace("\n", " ")
