"""A line about rows not drawn knows its columns and cause, and "Show these rows" shows those rows in Audit mode and nothing else (D-1854, slices B and C).

The handler is run headless with fakes for Shiny's decorators; the figure is a real one of the plot engine. Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_show_rows.py -q
"""
from types import SimpleNamespace

import polars as pl
import pytest
from shiny import reactive, render

from app.handlers import home_theater
from app.handlers import plot_rows_handlers as P
from app.shared.plot_rows_line import Cause, plot_lines
from app.tests.home_harness import Home
from app.tests.test_kept_colours_home_export import _fresh_cache, world_of  # noqa: F401
from viz_factory.viz_factory import VizFactory

TABLE = pl.DataFrame({"sample_id": ["a", "b", "c", "d", "e"], "x": [1.0, 2.0, 3.0, 4.0, 5.0], "y": [1.0, None, 3.0, None, 5.0], "site": ["n", "n", "n", "n", "s"]})


def _plot(filters=()):
    entry = {"mapping": {"x": "x", "y": "y"}, "layers": [{"name": "plotnine_geom_point", "params": {}}], **({"filters": list(filters)} if filters else {})}
    return VizFactory().render(TABLE.lazy(), {"plots": {"p": entry}}, "p"), entry


def test_a_line_knows_the_columns_and_the_cause_of_its_rows():
    [line] = plot_lines(_plot()[0])
    assert line.rows == (1, 3) and line.causes == (Cause("no_value", ("y",)),)


class Page:
    """`define_plot_rows_server` with the values HOME hands it; the click is `input["show_rows_click"]`."""

    def __init__(self, monkeypatch, *, filters=(), audit=True, click_open=True):
        self.effects, self.outputs, self.notes, self.key, self.audit = {}, {}, [], ("one",), audit
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "Effect", lambda fn: self.effects.setdefault(fn.__name__, fn))
        monkeypatch.setattr(render, "ui", lambda fn: self.outputs.setdefault(fn.__name__, fn))
        figure, entry = _plot(filters)
        self.figure = figure
        picture = SimpleNamespace(figure=figure, not_drawn=tuple(plot_lines(figure)))
        built = SimpleNamespace(table=TABLE.lazy(), spec=entry)
        self.shown = reactive.Value(None)
        self.values = {"show_rows_click": ["r", "s", "p", 0]}
        inputs = type("Inputs", (), {"__getitem__": lambda _s, k: (lambda: self.values[k]), "show_rows_back": lambda _s: 1})()
        P.define_plot_rows_server(inputs, lambda fn: fn, None, shown_rows=self.shown, rows_key=lambda: self.key, figures={"p": (lambda: picture, lambda: built)},
                                  click_is_open=lambda clicked, p: click_open, notify=lambda words, **k: self.notes.append(words), in_audit=lambda: self.audit)

    def run(self, name):
        with reactive.isolate():
            self.effects[name]()

    def rows(self):
        with reactive.isolate():
            return P.shown_rows_now(self.shown, lambda: self.key)


def test_the_rows_of_the_line_are_shown_with_their_ids_and_the_total(monkeypatch):
    page = Page(monkeypatch)
    page.run("_show")
    record = page.rows()
    assert record.rows["sample_id"].to_list() == ["b", "d"] and record.total == 5 and record.rows.columns == TABLE.columns
    with reactive.isolate():
        said = str(page.outputs["shown_rows_ui"]())
    assert "Only 2 of the 5 rows" in said and P.BACK in said and not page.notes


def test_the_rows_are_those_of_the_table_after_the_filters_of_the_plot(monkeypatch):
    page = Page(monkeypatch, filters=[{"column": "sample_id", "op": "ne", "value": "a"}])
    page.run("_show")
    assert page.rows().rows["sample_id"].to_list() == ["b", "d"] and page.rows().total == 4


def test_the_way_back_and_any_change_end_the_view(monkeypatch):
    page = Page(monkeypatch)
    page.run("_show")
    page.run("_back")
    assert page.rows() is None
    page.run("_show")
    page.key = ("another",)      # plot, place, data, recipe, trial or mode: they are all in the key
    assert page.rows() is None, "never shown for another screen, even before the effect ran"
    page.run("_close_when_changed")
    page.key = ("one",)
    assert page.rows() is None, "and it does not come back with the screen"


@pytest.mark.parametrize("given", [{"audit": False}, {"click_open": False}])
def test_nothing_is_shown_outside_audit_mode_or_for_a_click_that_is_out_of_date(monkeypatch, given):
    page = Page(monkeypatch, **given)
    page.run("_show")
    assert page.rows() is None
    assert P.offered(False) is P.SHOW_ROWS_IN_EXPLORATION is False and P.offered(True)


def test_home_shows_the_named_rows_in_the_data_preview_and_drops_them_at_a_change(tmp_path, monkeypatch):
    handed = {}
    monkeypatch.setattr(home_theater, "define_plot_rows_server", lambda *a, **kw: handed.update(kw))
    home = Home(world_of(tmp_path), monkeypatch, view="T3", mode="audit", flags=("interactivity_enabled", "t3_sandbox_enabled"), subtab="subtab_p_table")
    with reactive.isolate():
        whole = home.outputs["home_data_preview"]().data
        key = handed["rows_key"]()
        handed["shown_rows"].set(P.ShownRows(key, pl.DataFrame({"only": [1, 2]}), 9, "line"))
        assert home.outputs["home_data_preview"]().data.columns == ["only"]
    home.set(mode="exploration")
    with reactive.isolate():
        assert handed["rows_key"]() != key
        assert "only" not in home.outputs["home_data_preview"]().data.columns and len(whole)
