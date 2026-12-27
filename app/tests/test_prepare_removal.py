"""The prepared step "has a value" (D-1854, slice D): which lines offer it, and that it removes no row the line does not count.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_prepare_removal.py -q
"""
import io

import matplotlib
import polars as pl
import pytest

from app.modules.prepare_removal import removable_columns
from app.shared.plot_rows_line import plot_lines
from utils.filter_values import HAS_VALUE, filter_condition
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

TABLE = pl.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0], "y": [1.0, None, 3.0, float("nan"), 5.0, 2.0]})
POINT = {"name": "plotnine_geom_point", "params": {}}
LINE = {"name": "plotnine_geom_line", "params": {}}
LIMITS = {"name": "plotnine_scale_y_continuous", "params": {"limits": [0, 6]}}


def _figure(table=TABLE, layers=(POINT,), filters=()):
    entry = {"mapping": {"x": "x", "y": "y"}, "layers": list(layers), **({"filters": list(filters)} if filters else {})}
    return VizFactory().render(table.lazy(), {"plots": {"p": entry}}, "p")


def _png(plot) -> bytes:
    out = io.BytesIO()
    plot.save(out, format="png", width=4, height=3, dpi=60, verbose=False)
    return out.getvalue()


def _with_value(table, column):
    return table.filter(filter_condition(column, HAS_VALUE, None, table.schema[column]))


def test_a_point_figure_offers_the_empty_column_and_the_step_removes_exactly_the_rows_of_the_line():
    [line] = plot_lines(_figure())
    assert line.can_remove == ("y",) and removable_columns(line, TABLE, TABLE.lazy()) == ("y",)
    left = _with_value(TABLE, "y")
    assert TABLE.height - left.height == len(line.rows) == 2
    assert plot_lines(_figure(left)) == []


def test_the_figure_after_the_step_draws_the_same_marks():
    assert _png(_figure(layers=(POINT, LIMITS))) == _png(_figure(_with_value(TABLE, "y"), layers=(POINT, LIMITS)))


def test_two_empty_columns_are_two_offers_and_each_removes_only_its_own_rows():
    table = pl.DataFrame({"x": [1.0, None, 3.0, 4.0], "y": [1.0, 2.0, None, 4.0]})
    [line] = plot_lines(_figure(table))
    assert set(removable_columns(line, table, table.lazy())) == {"x", "y"}
    for column in ("x", "y"):
        assert _with_value(table, column).height == 3


@pytest.mark.parametrize("layers", [(LINE,), (POINT, LINE)], ids=["a line", "points and a line"])
def test_a_line_that_is_broken_at_the_empty_value_offers_nothing(layers):
    lines = plot_lines(_figure(layers=layers))
    assert lines and all(line.can_remove == () for line in lines), [line.text for line in lines]


def test_a_row_that_another_layer_draws_is_not_offered():
    layers = (POINT, {"name": "plotnine_geom_vline", "params": {"xintercept": 2}}, {"name": "plotnine_geom_rug", "params": {"sides": "b"}})
    lines = plot_lines(_figure(layers=layers))
    assert lines and all(line.can_remove == () for line in lines), [line.text for line in lines]


def test_rows_lost_for_another_cause_offer_nothing():
    [line] = plot_lines(_figure(layers=(POINT, {"name": "plotnine_scale_y_continuous", "params": {"limits": [0, 3]}})))
    assert "limit" in line.text and line.can_remove == ()


def test_a_step_that_would_remove_more_than_the_line_counts_is_not_offered():
    plot = _figure(filters=[{"column": "x", "op": "ne", "value": 2.0}])      # an empty row the plot keeps out of the figure is still in the table of the place
    [line] = plot_lines(plot)
    drawn_from = TABLE.filter(pl.col("x") != 2.0)
    assert len(line.rows) == 1 and line.can_remove == ("y",) and removable_columns(line, drawn_from, TABLE.lazy()) == ()
