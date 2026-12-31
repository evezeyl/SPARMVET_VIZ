"""The prepared step "has a value" (D-1854, slice D): which lines offer it, and that it removes no row the line does not count.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_prepare_removal.py -q
"""
import dataclasses
import io
import json
from types import SimpleNamespace

import matplotlib
import matplotlib.pyplot as plt
import polars as pl
import pytest
import yaml
from shiny import reactive

from app.handlers import plot_rows_handlers as P
from app.modules.audit_try import KIND_DROP, KIND_FILTER
from app.modules.prepare_removal import removable_columns, step_condition
from app.modules.session_manager import make_audit_step
from app.modules.t3_audit_engine import audit_params_from_row
from app.handlers.trial_handlers import RECALCULATED as P_RECALCULATED
from app.shared.plot_rows_line import NO_REMOVAL_OF_CAUSE, _removal_of, plot_lines
from app.tests.test_trial_panel_dependencies import _record, _set, _world
from transformer.data_wrangler import DataWrangler
from utils.errors import VisualizationError
from utils.filter_values import HAS_VALUE, filter_condition
from utils.missing_values import keep_missing
from utils.t3_translator import translate_t3_node
from viz_factory.checked_plot import draw_checked
from viz_factory import rows_not_drawn as rnd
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
    assert line.can_remove == ("y",) and removable_columns(line, TABLE, TABLE.lazy()) == (("y",), "")
    left = _with_value(TABLE, "y")
    assert TABLE.height - left.height == len(line.rows) == 2
    assert plot_lines(_figure(left)) == []


def test_on_a_plain_scatter_the_figure_after_the_step_draws_the_same_marks():
    assert _png(_figure(layers=(POINT, LIMITS))) == _png(_figure(_with_value(TABLE, "y"), layers=(POINT, LIMITS)))


def test_two_empty_columns_are_two_offers_and_each_removes_only_its_own_rows():
    table = pl.DataFrame({"x": [1.0, None, 3.0, 4.0], "y": [1.0, 2.0, None, 4.0]})
    [line] = plot_lines(_figure(table))
    assert set(removable_columns(line, table, table.lazy())[0]) == {"x", "y"}
    for column in ("x", "y"):
        assert _with_value(table, column).height == 3


@pytest.mark.parametrize("layers", [(LINE,), (POINT, LINE)], ids=["a line", "points and a line"])
def test_a_line_that_is_broken_at_the_empty_value_offers_nothing(layers):
    one_gap = pl.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0], "y": [1.0, 2.0, None, 4.0, 5.0, 6.0]})      # no point is left alone: the empty value is the only cause
    lines = plot_lines(_figure(one_gap, layers=layers))
    assert lines and all(line.can_remove == () and line.no_removal == "broken" for line in lines), [line.text for line in lines]


def test_a_row_that_another_layer_draws_is_not_offered():
    layers = (POINT, {"name": "plotnine_geom_vline", "params": {"xintercept": 2}}, {"name": "plotnine_geom_rug", "params": {"sides": "b"}})
    lines = plot_lines(_figure(layers=layers))
    assert lines and all(line.can_remove == () and line.no_removal == "layer" for line in lines), [line.text for line in lines]


def test_rows_lost_for_another_cause_offer_nothing():
    low = {"name": "plotnine_scale_y_continuous", "params": {"limits": [0, 3]}}
    [line] = plot_lines(_figure(pl.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, 2.0, 9.0]}), layers=(POINT, low)))
    assert "limit" in line.text and line.can_remove == () and line.no_removal == "value"
    [line] = plot_lines(_figure(pl.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, None, 9.0]}), layers=(POINT, low)))
    assert line.can_remove == () and line.no_removal == "reasons"


def test_a_step_that_would_remove_more_than_the_line_counts_is_not_offered():
    plot = _figure(filters=[{"column": "x", "op": "ne", "value": 2.0}])      # an empty row the plot keeps out of the figure is still in the table of the place
    [line] = plot_lines(plot)
    drawn_from = TABLE.filter(pl.col("x") != 2.0)
    assert len(line.rows) == 1 and line.can_remove == ("y",) and removable_columns(line, drawn_from, TABLE.lazy()) == ((), "more")


class Button:
    """`define_prepare_removal_server` with the values HOME hands it, on the figure of `TABLE`; the plot "p" reads the place "T1:t"."""

    def __init__(self, monkeypatch, *, shown="P:p", chosen=(), audit=True, trial=None, rows=(), table=TABLE, layers=(POINT,)):
        self.effects, self.notes, self.stamp, self.shown = {}, [], ("recipe", "data"), shown
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "Effect", lambda fn=None, **k: self.effects.setdefault(fn.__name__, fn) if fn else (lambda f: self.effects.setdefault(f.__name__, f)))
        monkeypatch.setattr(P, "request_to_show", lambda place, *a: SimpleNamespace(place=place, problem=""))
        figure = _figure(table, layers=layers)
        picture = SimpleNamespace(figure=figure, not_drawn=tuple(plot_lines(figure)))
        built = SimpleNamespace(table=table.lazy(), spec={})
        number = next(i for i, line in enumerate(picture.not_drawn) if "y" in line.can_remove and ("cannot show" in line.text or table is TABLE))
        values = {P.PREPARE_CLICK: ["r", "s", "p", number, "y"], "lineage_chosen": list(chosen)}
        inputs = type("Inputs", (), {"__getitem__": lambda _s, k: (lambda: values[k])})()
        self.pending, self.trial = reactive.Value(list(rows)), reactive.Value(trial)
        item = SimpleNamespace(get=lambda: self.shown, set=self._show)
        self.offer = P.define_prepare_removal_server(
            inputs, lambda fn: fn, None, pending_filters=self.pending, shown_item=item, trial_state=self.trial, in_audit=lambda: audit,
            figures={"p": (lambda: picture, lambda: built)}, click_is_open=lambda *a: True, notify=lambda words, **k: self.notes.append(words),
            open_graph=lambda: SimpleNamespace(plot_from=lambda p: "T1:t"), lineage_calc=lambda: ("lineage", ""), table_at=lambda place: table.lazy(),
            shown_place=lambda: self.shown, view_key=lambda: ("view", self.shown), stamp=lambda: self.stamp, safe_input=lambda i, k, d=None: values.get(k, d),
            place_name=lambda place: "t: T1")

    def _show(self, place):
        self.shown = place

    def run(self, *names):
        for name in names:
            with reactive.isolate():
                self.effects[name]()

    def rows(self):
        with reactive.isolate():
            return self.pending.get()


def test_the_button_shows_the_table_of_the_figure_and_stages_the_condition_and_does_nothing_else(monkeypatch):
    button = Button(monkeypatch)
    button.run("_prepare")
    assert button.shown == "T1:t" and button.rows() == [], "staged only when the table is shown, after the old conditions are cleared"
    button.run("_stage")
    [row] = button.rows()
    assert (row["column"], row["op"], row["view"]) == ("y", HAS_VALUE, ("view", "T1:t"))
    assert "Nothing is removed yet" in button.notes[-1] and "t: T1" in button.notes[-1]


@pytest.mark.parametrize("given, words", [({"rows": [{"column": "x"}]}, "already being built"), ({"chosen": ["T1:other"]}, "Other places are chosen"),
                                          ({"trial": object()}, "being tried")])
def test_nothing_is_prepared_over_a_condition_other_places_or_a_trial(monkeypatch, given, words):
    button = Button(monkeypatch, **given)
    button.run("_prepare", "_stage")
    assert button.rows() == list(given.get("rows", ())) and words in button.notes[-1] and button.shown == "P:p"


def test_nothing_is_prepared_outside_audit_mode_or_when_what_it_was_true_of_changed_on_the_way(monkeypatch):
    outside = Button(monkeypatch, audit=False)
    outside.run("_prepare", "_stage")
    assert outside.rows() == [] and not outside.notes
    button = Button(monkeypatch)
    button.run("_prepare")
    button.stamp = ("recipe", "other data")
    button.run("_stage")
    assert button.rows() == [] and "cannot be prepared" in button.notes[-1]


def test_a_prepared_condition_is_taken_away_when_it_is_no_longer_true_and_a_users_own_stays(monkeypatch):
    button = Button(monkeypatch)
    button.run("_prepare", "_stage")
    own = {"column": "x", "op": "gt", "value": 1}
    with reactive.isolate():
        button.pending.set(button.rows() + [own])
    button.run("_take_away_when_no_longer_true")
    assert len(button.rows()) == 2
    button.stamp = ("recipe", "data", "one more audit step")
    with reactive.isolate():
        button.trial.set(object())
    button.run("_take_away_when_no_longer_true")
    assert len(button.rows()) == 2, "a trial ends by itself; the effect looks again after it"
    with reactive.isolate():
        button.trial.set(None)
    button.run("_take_away_when_no_longer_true")
    assert button.rows() == [own] and "taken away" in button.notes[-1]


def _made(**change) -> pl.DataFrame:
    """Eight rows; row 3 has no `y`, and `change` says what else only that row holds."""
    columns = {"x": [float(i) for i in range(8)], "y": [float(i + 1) for i in range(8)], "c": ["a", "b"] * 4, "f": ["p"] * 4 + ["q"] * 4}
    columns["y"][3] = None
    for name, value in change.items():
        columns[name][3] = value
    return pl.DataFrame(columns)


FACET = {"name": "plotnine_facet_wrap", "params": {"facets": "f"}}
CHANGING = {"jittered points": (_made(), {"x": "x", "y": "y"}, ({"name": "modif_geom_jitter", "params": {"width": 0.4, "height": 0.4}},)),
            "an only category": (_made(c="z"), {"x": "c", "y": "y"}, (POINT,)),
            "a panel": (_made(f="r"), {"x": "x", "y": "y"}, (POINT, FACET)),
            "an extreme of x": (_made(x=40.0), {"x": "x", "y": "y"}, (POINT,))}


@pytest.mark.parametrize("case", CHANGING)
def test_where_the_step_changes_the_other_marks_the_trial_box_says_that_it_can(monkeypatch, case):
    table, mapping, layers = CHANGING[case]
    entry = {"mapping": mapping, "layers": list(layers)}

    def figure(frame):
        return VizFactory().render(frame.lazy(), {"plots": {"p": entry}}, "p")

    [line] = plot_lines(figure(table))
    assert removable_columns(line, table, table.lazy()) == (("y",), ""), "the step is offered"
    assert _png(figure(table)) != _png(figure(_with_value(table, "y"))), "and the figure is not the same after it"
    prepared = _trial_entry(monkeypatch, {**ROW, "prepared": ("recipe",)})
    assert P_RECALCULATED in prepared and "place_add" not in prepared, "said by Confirm and add, whose buttons are an output of their own"
    assert P_RECALCULATED not in _trial_entry(monkeypatch, ROW), "a condition the user built herself is not told it"


ROW = {"column": "y", "op": "has_value", "value": None, "dtype": "Float64", "na": "remove"}


def _trial_entry(monkeypatch, row) -> str:
    world = _world(monkeypatch)
    with reactive.isolate():
        world.pending.set([row])
    _set(world, _record(world))
    with reactive.isolate():
        return str(world.found["trial_entry_ui"]())


@pytest.mark.parametrize("why, words", [("broken", "a gap at these rows"), ("layer", "another layer draws"), ("reasons", "more than one reason"),
                                        ("more", "more rows than are counted"), ("trial", "being tried"), ("", "cannot tell")])
def test_where_no_step_can_be_prepared_one_line_says_why(why, words):
    [line] = P.prepare_buttons(["r", "s"], "p", 0, (), why)
    assert words in str(line) and "spv-no-prepare" in str(line) and "<button" not in str(line)


def test_a_button_names_its_column_when_the_line_has_more_than_one_empty_column():
    assert P.PREPARE in str(P.prepare_buttons(["r", "s"], "p", 0, ("y",), "")[0])
    assert "no value in y" in str(P.prepare_buttons(["r", "s"], "p", 0, ("y",), "", of_several=True)[0])


@pytest.mark.parametrize("cause", rnd._ORDER)
def test_every_cause_of_rows_not_drawn_has_its_own_answer_about_the_step(cause):
    assert cause in NO_REMOVAL_OF_CAUSE, "a new cause needs its line: add it to NO_REMOVAL_OF_CAUSE and, when it has a code of its own, to WHY_NO_STEP"
    layer = SimpleNamespace(kind=rnd.ROWS, broken=())
    found = _removal_of(layer, [SimpleNamespace(cause=cause, columns=("y",), rows=(1,))])
    if cause == rnd.NO_VALUE:
        assert found == {"can_remove": ("y",)}
        return
    why = found["no_removal"]
    assert "can_remove" not in found and why in P.WHY_NO_STEP
    assert why == {rnd.NO_COLOUR: "colour", rnd.EMPTY_PANEL: "panel", rnd.OTHER: "other"}.get(cause, "value")
    assert ("not missing a value" in P.WHY_NO_STEP[why]) == (why == "value"), "rows without a value are never told to have one"


def test_rows_with_no_value_for_the_colour_are_told_so():
    table = pl.DataFrame({"x": [1.0, 2.0, 3.0], "y": [1.0, 2.0, 3.0], "g": ["a", None, "b"]})
    entry = {"mapping": {"x": "x", "y": "y", "color": "g"}, "layers": [POINT, {"name": "plotnine_scale_color_discrete", "params": {"na_value": "none"}}]}
    [line] = plot_lines(VizFactory().render(table.lazy(), {"plots": {"p": entry}}, "p"))
    assert line.causes[0].kind == rnd.NO_COLOUR and line.can_remove == () and line.no_removal == "colour", line.text
    assert "nothing has to be removed" in P.why_no_step(line.no_removal, one=True)
    assert "no colour" not in P.why_no_step(line.no_removal), "the line says it already: the reason says why no step is offered"


@pytest.mark.parametrize("scale", [{"name": "plotnine_scale_y_continuous", "params": {"limits": [0, 2]}}, {"name": "plotnine_scale_y_log10", "params": {}}], ids=["above a limit", "a log axis"])
def test_a_calculated_shape_is_not_said_to_be_partly_drawn(scale):
    table = pl.DataFrame({"g": ["a", "a", "a", "b"], "w": [1.0, 1.0, 1.0, 0.0]})
    entry = {"mapping": {"x": "g", "weight": "w"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}, scale]}
    lines = plot_lines(VizFactory().render(table.lazy(), {"plots": {"p": entry}}, "p"))
    assert lines, "a bar is not drawn"
    for line in lines:
        assert line.no_removal != "partly" and "part of these rows" not in P.why_no_step(line.no_removal), (line.text, line.no_removal)


def test_a_step_that_would_empty_rows_the_line_does_not_count_is_said_to_remove_more():
    table = pl.DataFrame({"y": [1.0, None, None]})
    line = SimpleNamespace(can_remove=("y",), rows=(1,), no_removal="", keep=())
    assert removable_columns(line, table, table.lazy()) == ((), "more")
    drawn = pl.DataFrame({"y": [1.0, 2.0]})      # every empty value is outside the filter of the plot
    assert removable_columns(line, drawn, table.lazy()) == ((), "more")


@pytest.mark.parametrize("kind, told", [(KIND_FILTER, True), (KIND_DROP, False)])
def test_only_the_trial_of_the_condition_says_that_the_figure_is_calculated_again(monkeypatch, kind, told):
    world = _world(monkeypatch)
    with reactive.isolate():
        world.pending.set([{**ROW, "prepared": ("recipe",)}])
    _set(world, dataclasses.replace(_record(world), kind=kind))
    with reactive.isolate():
        assert (P_RECALCULATED in str(world.found["trial_entry_ui"]())) is told


@pytest.mark.parametrize("why", sorted(P.WHY_NO_STEP))
def test_one_row_is_this_row_and_more_are_these_rows(why):
    one, more = P.why_no_step(why, one=True), P.why_no_step(why)
    assert "these rows" not in one and "{" not in one + more and "this row" not in more


def test_the_buttons_of_a_line_with_one_row_name_one_row():
    assert "Show this row<" in str(P.show_rows_button(["r", "s"], "p", 0, one=True)) and "Show these rows<" in str(P.show_rows_button(["r", "s"], "p", 0))
    assert "removes this row<" in str(P.prepare_buttons(["r", "s"], "p", 0, ("y",), "", one=True)[0])
    assert "removes the row with no value in y<" in str(P.prepare_buttons(["r", "s"], "p", 0, ("y",), "", of_several=True, one=True)[0])


# -- a figure that is refused for values an axis has no place for (D-1859) ------------------------------------------------

INF = float("inf")
LOG = {"name": "plotnine_scale_y_log10", "params": {}}
SQRT = {"name": "plotnine_scale_y_sqrt", "params": {}}
REFUSED = [(value, extra, geom) for geom in (POINT, LINE) for value, extra in
           [(0.0, (LOG,)), (-1.0, (LOG,)), (INF, (LOG,)), (-INF, (LOG,)), (-1.0, (SQRT,)), (-INF, (SQRT,)), (INF, ()), (-INF, ())]]


def _refused_table(value) -> pl.DataFrame:
    """One value the axis may refuse, one empty value, one NaN and four that any axis holds."""
    return pl.DataFrame({"x": [float(i) for i in range(1, 8)], "y": [2.0, value, 3.0, None, float("nan"), 5.0, 1.0]})


def _draws(figure) -> bool:
    try:
        plt.close(draw_checked(figure))
    except VisualizationError:
        return False
    return not getattr(figure._sparmvet, "shown_as_message", False)


@pytest.mark.parametrize("value, extra, geom", REFUSED, ids=[f"{v}-{e[0]['name'].split('_')[-1] if e else 'linear'}-{g['name'].split('_')[-1]}" for v, e, g in REFUSED])
def test_a_refused_figure_offers_a_step_that_removes_the_refused_row_alone_and_then_it_is_drawn(value, extra, geom):
    table = _refused_table(value)
    assert not _draws(_figure(table, layers=(geom, *extra))), "the figure is refused, or the test is about nothing"
    lines = plot_lines(_figure(table, layers=(geom, *extra)))
    [line] = [line for line in lines if line.rows == (1,)]
    assert "cannot show" in line.text and removable_columns(line, table, table.lazy()) == (("y",), ""), line.text
    op, chosen, closed = step_condition(line, "y", table)
    left = table.filter(keep_missing(filter_condition("y", op, chosen, table.schema["y"], closed), "y", "keep"))
    assert left.height == table.height - 1 and left["y"].null_count() == 1 and left["y"].is_nan().sum() == 1, "the rows without a value stay"
    assert _draws(_figure(left, layers=(geom, *extra)))


@pytest.mark.parametrize("value, extra", [(0.0, (LOG,)), (INF, ()), (-INF, (LOG,))], ids=["zero on log", "infinite", "minus infinite on log"])
def test_the_step_of_a_refused_figure_is_the_same_after_it_is_saved_and_written_as_a_recipe(monkeypatch, value, extra):
    """Staged by the button, sent as an audit step, saved as JSON (session), written as YAML (audit recipe) and applied by the recipe's own action."""
    table = _refused_table(value)
    button = Button(monkeypatch, table=table, layers=(POINT, *extra))
    button.run("_prepare", "_stage")
    [row] = button.rows()
    node = make_audit_step("filter_row", audit_params_from_row(row), reason="no place on the axis", primary_key_warning=False)
    node = json.loads(json.dumps(node))
    steps = yaml.safe_load(yaml.safe_dump(translate_t3_node(node)))
    left = DataWrangler().run(table.lazy(), steps).collect()
    assert left.height == table.height - 1 and _draws(_figure(left, layers=(POINT, *extra))), steps


def test_a_step_that_no_operator_writes_exactly_is_not_offered():
    """A column that holds a refused value and, outside the figure's rows, one that the condition would also remove."""
    table = _refused_table(INF)
    lines = plot_lines(_figure(table, layers=(POINT,)))
    [line] = [line for line in lines if line.rows == (1,)]
    more = pl.concat([table, pl.DataFrame({"x": [8.0], "y": [-INF]})])
    assert removable_columns(line, table, more.lazy()) == ((), "more")


# -- a statistic that fails on the refused value, a plot that is not counted, another axis transformation (D-1859) ---------


def _figure_of(mapping: dict, table: pl.DataFrame, layers):
    return VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")


def _geom(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


PSEUDO = _geom("scale_y_continuous", trans="pseudo_log")


@pytest.mark.parametrize("mapping, layers", [
    ({"x": "y"}, (_geom("geom_histogram"),)),
    ({"x": "y"}, (_geom("geom_freqpoly"),)),
    ({"x": "y"}, (_geom("geom_dotplot"),)),
    ({"x": "x", "y": "y"}, (POINT, PSEUDO)),
], ids=["histogram", "freqpoly", "dot plot", "pseudo_log"])
@pytest.mark.parametrize("value", [INF, -INF], ids=["infinite", "minus infinite"])
def test_an_infinite_value_has_its_row_and_its_step_whatever_the_statistic_does(mapping, layers, value):
    table = _refused_table(value)
    assert not _draws(_figure_of(mapping, table, layers))
    [line] = [line for line in plot_lines(_figure_of(mapping, table, layers)) if "cannot show" in line.text]
    assert line.rows == (1,) and removable_columns(line, table, table.lazy()) == (("y",), ""), line.text
    op, chosen, closed = step_condition(line, "y", table)
    left = table.filter(keep_missing(filter_condition("y", op, chosen, table.schema["y"], closed), "y", "keep"))
    assert left.height == table.height - 1 and _draws(_figure_of(mapping, left, layers))


def test_a_count_that_fails_for_another_reason_still_says_that_it_could_not_count():
    """No row is refused: the sentence about the count stays."""
    table = pl.DataFrame({"y": [1.0, 2.0, 3.0]})
    [line] = plot_lines(_figure_of({"x": "y"}, table, (_geom("geom_dotplot"),)))
    assert "could not count" in line.text and line.why_not_counted


# -- a polygon: its rows are its corners ------------------------------------------------------------------------------------

CORNERS = pl.DataFrame({"x": [0.0, 4.0, 4.0, 2.0, 0.0], "y": [0.0, 0.0, 4.0, None, 4.0]})


@pytest.mark.parametrize("layers", [(_geom("geom_polygon"),), (_geom("geom_polygon"), POINT)], ids=["alone", "with points"])
def test_no_removal_is_offered_in_a_figure_with_a_polygon(layers):
    lines = [line for line in plot_lines(_figure_of({"x": "x", "y": "y"}, CORNERS, layers)) if line.rows]
    assert lines and all(removable_columns(line, CORNERS, CORNERS.lazy()) == ((), "polygon") for line in lines), lines
    [said] = P.prepare_buttons(["r", "s"], "p", 0, (), "polygon", one=True)
    assert "corner of a polygon, and without this row the shape can be another one" in str(said)
