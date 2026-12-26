"""Every way out that a refusal names is followed: the recipe is changed as the sentence says, the plot is drawn, and it shows the values of the table.

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/tests/test_false_plot.py (the small recipes)
# doc: .claude/design/current_limits.md
# @end_deps

`WAYS` holds one pattern for each way out and what a user does then. A sentence with words that no pattern knows fails here, so a new remedy cannot be written without following it.
"""
import ast
import copy
import datetime
import math
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import pytest
from matplotlib import pyplot as plt
from test_false_plot import refusal
from utils.recipe_check import _bars_on_an_uneven_axis
from viz_factory import false_plot
from viz_factory.viz_factory import VizFactory, draw_checked

DATES = [datetime.date(2020, month, 1) for month in (1, 2, 3, 4)]


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


class Case:
    """A small recipe that is refused, and what a user knows about it."""

    def __init__(self, table, mapping, *layers, hint="", keep=None):
        self.table, self.mapping, self.layers, self.hint, self.keep = table, mapping, list(layers), hint, keep   # keep: the rows that a filter step leaves

    def __repr__(self):
        return "-".join([str(one["name"]).removeprefix("plotnine_") + "".join(f"_{value}" for value in one["params"].values() if isinstance(value, str)) for one in self.layers] + [self.hint] * bool(self.hint))

    def changed(self, **new):
        other = copy.deepcopy(self)
        vars(other).update(new)
        return other

    def with_coordinate(self, coordinate):
        return self.changed(layers=[*self.layers, coordinate] if coordinate else self.layers)

    def plot(self):
        table = pl.DataFrame(self.table, strict=False)
        return VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": self.mapping, "layers": copy.deepcopy(self.layers)}}}, "p")

    # --- the parts of the recipe that a remedy changes
    def limits(self):
        """(axis, [low, high]) of the limits that the recipe writes."""
        for one in self.layers:
            for key, ends in one["params"].items():
                if key == "limits":
                    return re.match(r"plotnine_scale_([xy])", one["name"])[1], ends
                if one["name"] == "plotnine_lims":
                    return key, ends
        return None

    def without_limits(self):
        kept = [{**one, "params": {key: value for key, value in one["params"].items() if key != "limits"}} for one in self.layers if one["name"] != "plotnine_lims"]
        return self.changed(layers=kept)

    def new_limits(self, ends):
        axis, _ = self.limits()
        return self.changed(layers=[layer("lims", **{axis: ends}) if one["name"] == "plotnine_lims" else {**one, "params": {**one["params"], "limits": ends}} if "limits" in one["params"] else one
                                    for one in self.layers])

    def without(self, *kinds):
        return self.changed(layers=[one for one in self.layers if not one["name"].startswith(tuple(f"plotnine_{kind}" for kind in kinds))])

    def first(self, name=None, **params):
        head = {"name": name or self.layers[0]["name"], "params": {**({} if name else self.layers[0]["params"]), **params}}
        return self.changed(layers=[head, *self.layers[1:]])


# --- what a user does with each way out: (recipe as it is, the match) -> [(changed recipe, what must hold)] ----------------------------------------------------
SAME, ZOOM, VALUES, DRAWN = "the numbers of the plot without limits", "the same numbers, a part of the axis", "the values of the table", "drawn"


def zoomed(case, found):
    axis, ends = case.limits()
    free, component = case.without_limits(), re.findall(r"plotnine_coord_\w+", found[1])
    if "written from high to low" in found[1]:
        ends = ends[::-1]
    assert f"`{axis}lim`" in found[1]
    own = [one for one in free.layers if one["name"].startswith("plotnine_coord_")]
    if own:
        assert own[0]["name"] in component, "the zoom is written in the coordinate that the plot has"
        own[0]["params"][f"{axis}lim"] = ends
        return [(free, ZOOM)]
    assert component == ["plotnine_coord_cartesian"]
    return [(free.with_coordinate(layer("coord_cartesian", **{f"{axis}lim": ends})), ZOOM)]


def limits_as_written(case, found):
    if not found[1]:
        return []   # only "limits that hold every bar": both ends are passed, and the first remedy is to take them out
    ends = [None if end == "null" else float(end) for end in re.fullmatch(r"\[(.*), (.*)\]", found[1]).groups()]
    return [(case.new_limits(ends), SAME)]


def every_category(case, found):
    axis, _ = case.limits()
    return [(case.new_limits(sorted(set(case.table[case.mapping[axis]]))), DRAWN), (case.without_limits(), SAME)]


def another_scale(case, found):
    axis_or_colour = re.fullmatch(r"plotnine_scale_(\w+)_continuous", found[1])[1]
    kept = case.without(f"scale_{axis_or_colour}", *["coord_trans"] * bool(found[2]))
    low = min(value for column in case.table.values() for value in column if isinstance(value, float) and math.isfinite(value))
    return [(kept.changed(layers=[*kept.layers, layer(f"scale_{axis_or_colour}_continuous", trans=trans)]), VALUES) for trans in ("pseudo_log", *["sqrt"] * (low >= 0))]


def transformed_scale(case, found):
    axis = re.fullmatch(r"plotnine_scale_([xy])_continuous", found[1])[1]
    trans = next(one["params"][axis] for one in case.layers if one["name"] == "plotnine_coord_trans")
    kept = case.without("coord_trans")
    return [(kept.changed(layers=[*kept.layers, layer(f"scale_{axis}_continuous", trans=trans)]), DRAWN if found[2] else VALUES)]


def rows_left_out(case, found):
    inside = [case.keep(dict(zip(case.table, row))) for row in zip(*case.table.values())]
    assert any(inside) and not all(inside)
    return [(case.changed(table={name: [value for value, keep in zip(column, inside) if keep] for name, column in case.table.items()}), DRAWN)]


def plain(case):
    return case.without("scale_y", "coord_trans")


def added_up(case):
    keys = [name for name, column in case.table.items() if not isinstance(column[0], float) or name != case.mapping["y"]]
    return case.changed(table=pd.DataFrame(case.table).groupby(keys, as_index=False).sum().to_dict("list"))


def larger_groups(case, found):
    """The colour that splits the groups is taken out, and more rows are shown (each row again, between its x and the next one)."""
    more = case.changed(table={name: column + [value + 0.5 if name == "x" else value for value in column] for name, column in case.table.items()})
    more = more.changed(table={name: column + [value + 0.25 if name == "x" else value for value in column] for name, column in more.table.items()})
    merged = [(case.changed(mapping={key: column for key, column in case.mapping.items() if key != "color"}), DRAWN)] if found[1] else []
    return [(more, DRAWN), *merged]


def in_a_colour(case):
    """Several rows of one colour in one place are added up first, as the sentence says."""
    return added_up(case) if case.hint == "several rows" else case


def renamed(case, old, new):
    return case.changed(mapping={new if key == old else key: column for key, column in case.mapping.items()})


def without_role(case, role):
    return case.changed(mapping={key: column for key, column in case.mapping.items() if key != role})


def filled(values):
    """The empty cells filled with the first value that the column has."""
    first = next(value for value in values if value is not None)
    return [first if value is None else value for value in values]


def as_text(case, column):
    return case.changed(table={**case.table, column: [str(value) for value in case.table[column]]})


def without_weight(case):
    return case.changed(mapping={key: column for key, column in case.mapping.items() if key != "weight"})


def weighted_in_a_step(case):
    """The weighted mean of y for each x, made before the plot: what a step of the table gives."""
    weight, x, y = (case.mapping[key] for key in ("weight", "x", "y"))
    table = pl.DataFrame(case.table).group_by(x, maintain_order=True).agg(((pl.col(y) * pl.col(weight)).sum() / pl.col(weight).sum()).alias(y))
    return without_weight(case).changed(table=table.to_dict(as_series=False))


WAYS = [
    (r"write method: lm \(a straight line\) or method: loess \(a smooth curve\) in this layer:", lambda case, found: [(case.first(method=method), DRAWN) for method in ("lm", "loess")]),
    (r"(?:Or t|t)ake weight out of the mapping of the plot", lambda case, found: [(without_weight(case), DRAWN)]),
    (r"the line then uses this weight\.", lambda case, found: []),
    (r"A layer cannot have a mapping of its own: a weight that another layer needs weights the line too, if the method uses it\. For a line without a weight, "
     r"draw it in a second plot without a weight", lambda case, found: [(without_weight(case), DRAWN)]),
    (r"A layer cannot have a mapping of its own: if another layer needs the weight, draw the quantile lines in a second plot without a weight",
     lambda case, found: [(without_weight(case), DRAWN)]),
    (r", or calculate the weighted numbers in a step of the table \(for example the sum of value times weight and the sum of weight for each group\), and plot them without weight", lambda case, found: [(weighted_in_a_step(case), DRAWN)]),
    (r"; to draw weighted numbers, calculate the weighted numbers in a step of the table \(for example the sum of value times weight and the sum of weight for each group\), and plot them without weight", lambda case, found: [(weighted_in_a_step(case), DRAWN)]),
    (r"; to show the column, tie it to size or color",
     lambda case, found: [(without_weight(case).changed(mapping={**without_weight(case).mapping, channel: case.mapping["weight"]}), DRAWN) for channel in ("size", "color")]),
    (r"map a column of numbers as weight", lambda case, found: [(case.changed(mapping={**case.mapping, "weight": "y"}), DRAWN)]),
    (r"write method: lm \(a straight line\)", lambda case, found: [(case.first(method="lm"), DRAWN)]),
    (r"write se: false in this layer: the line is then drawn without a band(?:, and no group of the layer has one)?", lambda case, found: [(case.first(se=False), DRAWN)]),
    (r"write method: lm \(a straight line, and take method_args out of this layer\)",
     lambda case, found: [(case.changed(layers=[{**case.layers[0], "params": {"method": "lm"}}, *case.layers[1:]]), DRAWN)]),
    (r"make the groups larger \((take the colour, facet or group that splits them out of the plot, or )?show more rows\)", larger_groups),
    (r"give more rows a weight", lambda case, found: [(case.changed(table={**case.table, "w": [2.0] * len(case.table["w"])}), DRAWN)]),
    (r"take the limits of ([xy]) out of the recipe, so that the axis follows the data", lambda case, found: [(case.without_limits(), SAME)]),
    (r"To show only a part, use a zoom \((.*?)\), which (?:changes no number|takes nothing away)", zoomed),
    (r"or write limits that hold every bar(?: \(`(\[.*?\])`: that end follows the data\))?", limits_as_written),
    (r"write `(\[.*?\])` as the limits of [xy]: that end of the axis then follows the data", limits_as_written),
    (r"name every category in the limits of ([xy]), or take them out of the recipe", every_category),
    (r"To leave rows out on purpose, write a filter step before the plot", rows_left_out),
    (r"write another scale in the recipe \((\w+): `trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0\)( in the place of plotnine_coord_trans)?", another_scale),
    (r"look where the infinite value comes from \(a division by 0\?\)", lambda case, found: []),
    (r"write a step before the plot \(a filter that leaves these rows out, or a step that replaces the value\)\. In Audit mode of HOME, an audit step that leaves these rows out lets the plot be drawn"
     r"(\. Then use a plain axis for the stack: this axis does not keep its lengths)?",
     lambda case, found: [(plain(one) if found[1] else one, what) for one, what in rows_left_out(case, found)]),
    (r"use a plain axis for the (?:stack|bars)(?:: an axis with a logarithm, a square root or `pseudo_log` does not keep the lengths of its pieces)?", lambda case, found: [(plain(case), VALUES)]),
    (r"draw (?:them|bars) side by side \(`position: dodge`(?: in the layer)?\)", lambda case, found: [(in_a_colour(case).first(position="dodge"), VALUES)]),
    (r"draw points", lambda case, found: [(in_a_colour(case).first("plotnine_geom_point"), VALUES)]),
    (r"draw a line for each group \(plotnine_geom_line(, with `color` in the place of `fill`)?\)",
     lambda case, found: [((renamed(in_a_colour(case), "fill", "color") if found[1] else in_a_colour(case)).first("plotnine_geom_line"), VALUES)]),
    (r"write (color|fill) in the place of (color|fill)", lambda case, found: [(renamed(case, found[2], found[1]), DRAWN)]),
    (r"take (color|fill|group) out(?: of the mapping of the plot)?", lambda case, found: [(without_role(case, found[1]), DRAWN)]),
    (r"write as (color|fill) a column of texts \(a polars_cast step makes one from the numbers: each value then has shapes of its own\)",
     lambda case, found: [(as_text(case, case.mapping[found[1]]), DRAWN)]),
    (r"For another figure than the plain stack, first add up the rows of one colour in a step: several of them share one place", lambda case, found: []),   # `in_a_colour`
    (r"write `trans` in the scale of the axis \((\w+)\) and not in plotnine_coord_trans(: the statistic is then calculated from the transformed values)?", transformed_scale),
    (r"write another value in this layer", lambda case, found: [(case.changed(layers=[{**one, "params": {**one["params"], **{key: 1 for key in ("yintercept", "ymin") if key in one["params"]}}} for one in case.layers]), DRAWN)]),
    (r"make the column text, or ordered categories, in a step of the recipe", lambda case, found: [(as_text(case, case.mapping["x"]), DRAWN)]),
    (r"take out what writes the limits \(the layer plotnine_scale_([xy])_discrete, or [xy] in plotnine_lims\)", lambda case, found: [(case.without("scale", "lims"), DRAWN)]),
    (r"write a limit that this axis can hold(?:, above 0,)? or `null` for an end that follows the data",
     lambda case, found: [(case.new_limits([low, case.limits()[1][1]]), DRAWN) for low in (0.5, None)]),
    # --- an empty size of a box, violin or crossbar, and a size the scale does not give
    (r"write na_value in the scale of size \(add the layer (plotnine_scale_size_\w+) with na_value: ([\d.]+), or write na_value in the scale the recipe already has\)",
     lambda case, found: [(case.changed(layers=[*case.layers, layer(found[1].removeprefix("plotnine_"), na_value=float(found[2]))]), DRAWN)]),
    (r"fill the empty cells of '(\w+)' in a step of the recipe, or fill them in your data file if they are empty there",
     lambda case, found: [(case.changed(table={**case.table, found[1]: filled(case.table[found[1]])}), DRAWN)]),
    (r"take (size|alpha|shape|linetype|color|fill) out of the mapping of the plot", lambda case, found: [(without_role(case, found[1]), DRAWN)]),
    (r"the scale of (?:size|transparency|shape|line type|colour|fill colour) takes the values as they are \(identity\), so na_value does not fill them:", lambda case, found: []),
    (r"name every value in the scale of size",
     lambda case, found: [(case.changed(layers=[case.layers[0], layer("scale_size_discrete", limits=sorted(set(case.table[case.mapping["size"]])))]), DRAWN)]),
]


def ways_out_of(case, advice=None):
    """[(the words, [(changed recipe, what must hold)])]; every word of the fix belongs to one of `WAYS`. `advice`: a sentence of BLUEPRINT in the place of the refusal."""
    fix = advice or refusal(case.plot()).split(" Fix: ")[1]
    found, rest = [], fix
    for pattern, follow in WAYS:
        for match in re.finditer(pattern, rest):
            found.append((match[0], follow(case, match)))
        rest = re.sub(pattern, "", rest)
    assert re.sub(r"\b(or|and)\b|[\s,.]", "", rest) == "", f"no test follows these words: {rest!r} of {fix!r}"
    return found


def drawn(case):
    """The figure, the built plot: drawn as the app draws it."""
    plot = case.plot()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        built = copy.deepcopy(plot)   # before the draw: plotnine keeps the formula of quantile lines in the drawn figure, which then cannot be copied
        figure = draw_checked(plot)
        built._build()
    plt.close(figure)
    return figure, built


def numbers(built):
    data = built.layers[0].data
    if {"ymin", "ymax"} <= set(data):
        data = data[data["ymin"] != data["ymax"]]   # a bin with no rows is no bar
    data = data.sort_values(list(data.columns.intersection(["PANEL", "group", "x", "xmin", "y", "ymax"]))).reset_index(drop=True)
    return {ae: pd.to_numeric(data[ae]).to_numpy(float) for ae in data if ae in ("x", "y", "xmin", "xmax", "ymin", "ymax", "lower", "middle", "upper")}


def assert_the_same_numbers(built, reference):
    ours, theirs = numbers(built), numbers(reference)
    assert ours.keys() == theirs.keys()
    for ae in ours:
        np.testing.assert_allclose(ours[ae], theirs[ae], err_msg=ae)


def assert_a_part_of_the_axis(case, figure, built):
    zoom = next(one for one in case.layers if one["name"].startswith("plotnine_coord_") and {"xlim", "ylim"} & set(one["params"]))
    key = next(key for key in ("xlim", "ylim") if key in zoom["params"])
    scale = getattr(built.layout, f"panel_scales_{key[0]}")[0]
    low, high = sorted(float(one) for one in scale._trans.transform(pd.to_datetime(pd.Series(zoom["params"][key]))) if True) if isinstance(zoom["params"][key][0], datetime.date) else \
        sorted(scale._trans.transform(np.array(zoom["params"][key], float)))
    seen = sorted(getattr(figure.axes[0], f"get_{'yx'[key[0] == 'y'] if zoom['name'].endswith('flip') else key[0]}lim")())
    assert seen == pytest.approx([low - 0.05 * (high - low), high + 0.05 * (high - low)]), "the zoom shows what it was asked to show"


def assert_the_values_of_the_table(case, built):
    """What a layer shows for y (or the colour) is what the table holds: the total of the pieces, the tops of bars side by side, the points."""
    column = next((case.mapping[ae] for ae in ("color", "fill", "y") if ae in case.mapping and isinstance(case.table[case.mapping[ae]][0], float)), None)
    if column is None or built.layers[0].stat.__class__.__name__ != "stat_identity":
        return
    data, wanted = built.layers[0].data, np.array(case.table[column], float)
    if column == case.mapping.get("y"):
        shown = built.layout.panel_scales_y[0].inverse(data["y"].to_numpy(float))
        if type(built.layers[0].position).__name__ == "position_fill":
            wanted, shown = np.ones(2), pd.Series(shown).groupby(data["x"].to_numpy()).max()   # shares: each stack ends at 1
        if type(built.layers[0].position).__name__ == "position_stack":
            wanted, shown = pd.DataFrame(case.table).groupby(case.mapping["x"])[column].sum(), np.array(sorted(pd.Series(shown).groupby(data["x"].to_numpy()).max()))
        np.testing.assert_allclose(sorted(shown), sorted(wanted), atol=1e-9)
    else:
        assert not (set(data.get("color", ["-"])) | set(data.get("fill", ["-"]))) & {"#7F7F7F", "#7f7f7f"}, "no value has the grey of a missing one"


def follow_every_way(case, advice=None):
    ways = ways_out_of(case, advice)
    tried = [(words, one, what) for words, changes in ways for one, what in changes]
    assert tried, ways
    whole = drawn(case.without_limits())[1] if any(what in (SAME, ZOOM) for _, _, what in tried) else None
    for words, one, what in tried:
        try:
            figure, built = drawn(one)
        except Exception as error:
            raise AssertionError(f"the sentence says {words!r}, and then: {error}") from None
        if what in (SAME, ZOOM):
            assert_the_same_numbers(built, whole)
        if what == ZOOM:
            assert_a_part_of_the_axis(one, figure, built)
        if what == VALUES:
            assert_the_values_of_the_table(one, built)
    return " | ".join(words for words, _ in ways)


# --- limits, on every coordinate -----------------------------------------------------------------------------------------------------------------------------
SPREAD = {"x": [1.0, 2, 3, 4, 5, 6], "g": list("aaabbb"), "y": [2.0, 5, 12, 3, 4, 20], "lo": [1.0, 3, 9, 2, 3, 14], "hi": [3.0, 6, 13, 4, 5, 21], "d": [*DATES, datetime.date(2020, 5, 1), datetime.date(2020, 6, 1)]}
X_Y, G_Y, ENDS = {"x": "x", "y": "y"}, {"x": "g", "y": "y"}, {"x": "x", "ymin": "lo", "ymax": "hi"}


def y_limits(low, high, name="scale_y_continuous", **more):
    return layer(name, limits=[low, high], **more)


def low(top, column="y"):
    return lambda row: row[column] < top


PIECES = {"g": ["a", "a", "b"], "k": ["u", "v", "u"], "y": [10.0, 100, 50]}
IN_COLOUR = {"x": "g", "y": "y", "fill": "k"}
VALUES_OF_X = {"y": [1.0, 1, 1, 2, 2, 3, 8, 9]}
CUT = [
    Case(SPREAD, G_Y, layer("geom_boxplot"), y_limits(0, 15), keep=low(15)),
    Case(SPREAD, X_Y, layer("geom_smooth", method="lm", se=False), layer("scale_x_continuous", limits=[2, 5]), keep=lambda row: 2 <= row["x"] <= 5),
    Case(SPREAD, X_Y, layer("geom_col"), y_limits(0, 15), keep=low(15)),
    Case(SPREAD, ENDS, layer("geom_errorbar"), layer("scale_x_continuous", limits=[1, 6]), hint="its caps", keep=lambda row: 2 <= row["x"] <= 5),
    Case(SPREAD, X_Y, layer("geom_smooth", method="lm", se=False), y_limits(0, 15), keep=low(15)),
    Case(SPREAD, X_Y, layer("geom_smooth", method="lm"), y_limits(0, 30), hint="its band"),
    Case(SPREAD, X_Y, layer("geom_area"), y_limits(0, 15), keep=low(15)),
    Case(SPREAD, X_Y, layer("geom_area"), y_limits(1, 30), hint="its start"),
    Case(SPREAD, ENDS, layer("geom_ribbon"), y_limits(0, 15), keep=low(15, "hi")),
    Case(SPREAD, ENDS, layer("geom_errorbar"), y_limits(2, 15), keep=lambda row: row["lo"] >= 2 and row["hi"] <= 15),
    Case(SPREAD, X_Y, layer("geom_tile"), y_limits(2, 20), keep=lambda row: 2.5 <= row["y"] <= 19.5),
    Case(SPREAD, X_Y, layer("geom_tile"), layer("lims", x=[1, 6]), keep=lambda row: 2 <= row["x"] <= 5),
    Case(SPREAD, G_Y, layer("stat_summary", fun_data="mean_sdl", geom="errorbar"), y_limits(-1, 21)),
    Case(SPREAD, X_Y, layer("geom_col"), y_limits(1, 30), hint="the start"),
    Case(SPREAD, X_Y, layer("geom_col"), layer("lims", x=[1, 6]), hint="both ends", keep=lambda row: 2 <= row["x"] <= 5),
    Case(PIECES, IN_COLOUR, layer("geom_col"), y_limits(0, 105), keep=lambda row: row["k"] == "u"),
    Case(VALUES_OF_X, {"x": "y"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[0, 5]), keep=low(4)),
    Case(VALUES_OF_X, {"x": "y"}, layer("geom_density"), layer("scale_x_continuous", limits=[0, 5]), keep=low(4)),
    Case({**SPREAD, "y": [1.0, 10, 100, 2, 20, 1000]}, G_Y, layer("geom_boxplot"), y_limits(1, 500, "scale_y_log10"), keep=low(500)),
    Case(SPREAD, G_Y, layer("geom_boxplot"), y_limits(0, 15, "scale_y_reverse"), keep=low(15)),
    Case(SPREAD, X_Y, layer("geom_col"), y_limits(0, 15, "scale_y_reverse"), keep=low(15)),
    Case(SPREAD, X_Y, layer("geom_col"), y_limits(0, 15, "scale_y_sqrt"), keep=low(15)),
    Case(SPREAD, {"x": "d", "y": "y"}, layer("geom_smooth", method="lm", se=False), layer("scale_x_date", limits=[DATES[0], DATES[2]]), keep=lambda row: row["d"] <= DATES[2]),
    Case(SPREAD, G_Y, layer("geom_boxplot"), layer("scale_x_discrete", limits=["a"]), keep=lambda row: row["g"] == "a"),
    Case(SPREAD, G_Y, layer("geom_col"), layer("scale_x_discrete", limits=["a"]), keep=lambda row: row["g"] == "a"),
    Case(SPREAD, {"y": "g", "xmin": "lo", "xmax": "hi"}, layer("geom_errorbarh"), layer("scale_y_discrete", limits=["a"]), keep=lambda row: row["g"] == "a"),
]
COORDINATES = [None, layer("coord_flip"), layer("coord_cartesian"), layer("coord_fixed"), layer("coord_equal"), layer("coord_trans"), layer("coord_trans", y="sqrt"), layer("coord_trans", x="sqrt")]


def on_a_coordinate(one):
    return "none" if one is None else "_".join([one["name"][9:], *one["params"], *one["params"].values()])


@pytest.mark.parametrize("case", CUT, ids=repr)
def test_limits_that_cut(case):
    text = follow_every_way(case)
    assert ("take the limits" in text or "name every category" in text) and ("filter step" in text) == (case.keep is not None)


OWN_SCALES = [case for case in CUT if {"plotnine_scale_y_log10", "plotnine_scale_y_reverse", "plotnine_scale_x_date"} & {one["name"] for one in case.layers}]


@pytest.mark.parametrize("coordinate", COORDINATES[1:], ids=on_a_coordinate)
@pytest.mark.parametrize("case", CUT[:4] + OWN_SCALES, ids=repr)
def test_limits_that_cut_on_a_coordinate_of_the_plot(case, coordinate):
    """A second coordinate would take the place of the plot's own: a flipped plot would turn back, an axis with a logarithm would become plain."""
    if case.limits()[0] in coordinate["params"] and case.layers[1]["name"] in ("plotnine_scale_y_reverse", "plotnine_scale_x_date"):
        pytest.skip("not a plot: a square root of a turned axis or of a date")
    text = follow_every_way(case.with_coordinate(coordinate))
    assert ("use a zoom" in text) == (coordinate["name"] != "plotnine_coord_trans" and case.layers[0]["name"] != "plotnine_geom_col"), "a zoom of coord_trans shows what it is asked only on a plain axis"
    assert "coord_cartesian" not in text or coordinate["name"] == "plotnine_coord_cartesian"


# --- a sum that passes its limit by very little, more than rounding (rounding itself is drawn: test_limit_rounding.py) -----------------------------------------------------------------------------------------------------------------
PERCENT = {"g": ["a"] * 3, "k": list("uvw"), "y": [100 * n / 6 for n in (1, 4, 1)]}
OVER = {**PERCENT, "y": [PERCENT["y"][0], PERCENT["y"][1], PERCENT["y"][2] + 1e-10]}   # 100.0000000001: not rounding, and shown as 100 in six digits


@pytest.mark.parametrize("scale, name", [("scale_y_continuous", "geom_col"), ("scale_y_reverse", "geom_col"), ("scale_y_continuous", "geom_area")])
def test_a_percentage_that_adds_up_to_very_little_more_than_100(scale, name):
    table = OVER if name == "geom_col" else {"g": [1.0] * 3 + [2.0] * 3, "k": OVER["k"] * 2, "y": OVER["y"] * 2}
    case = Case(table, IN_COLOUR, layer(name), y_limits(0, 100, scale))
    text = refusal(case.plot())
    assert "the pieces of a stack add up to a little more than the limit, more than the app counts as rounding" in text
    assert "Fix: write `[0, null]` as the limits of y: that end of the axis then follows the data" in text and "filter" not in text and ("zoom" in text) == (name == "geom_area")
    follow_every_way(case)


def test_one_value_that_passes_its_limit_by_very_little():
    case = Case({"g": list("aab"), "y": [5.0, 100.0000000001, 7]}, G_Y, layer("geom_boxplot"), y_limits(0, 100))
    assert "past the limit by very little, more than the app counts as rounding" in refusal(case.plot())
    assert "`[0, null]`" in follow_every_way(case)
    assert "rounding" not in refusal(case.changed(table={**case.table, "y": [5.0, 100.001, 7]}).plot())
    one_bar = case.changed(layers=[layer("geom_col"), layer("lims", y=[0, 100])], table={"g": list("ab"), "y": [5.0, 100.0000000001]})
    assert "past the limit by very little, more than the app counts as rounding" in refusal(one_bar.plot()), "one bar in its place is no stack"
    follow_every_way(one_bar)


@pytest.mark.parametrize("low", [0.07, 0.3, 0.55])
def test_the_end_that_stays_is_written_as_the_recipe_writes_it(low):
    """The logarithm and back gives 0.07000000000000002 for the first one."""
    text = follow_every_way(Case({**SPREAD, "y": [2.0, 7, 8, 9, 10, 200]}, X_Y, layer("geom_col"), y_limits(low, 100, "scale_y_log10"), keep=lambda row: row["y"] < 100))
    assert f"`[{low}, null]`" in text


# --- stacks ----------------------------------------------------------------------------------------------------------------------------------------------------
LOG = layer("scale_y_log10")
AREAS = {"x": [1.0, 2, 3] * 2, "k": list("uuuvvv"), "y": [10.0, 20, 30, 1, 2, 3]}
COUNTS = {"y": [1.0, 1, 2, 2, 3] * 2, "k": ["u"] * 5 + ["v"] * 5}
TWICE = {"g": ["a"] * 4, "k": list("uuvv"), "y": [10.0, 20, 100, 200]}


STACKS = [
    (Case(PIECES, IN_COLOUR, layer("geom_col"), LOG), "side by side | draw points | plain axis"),
    (Case(PIECES, IN_COLOUR, layer("geom_col", position="fill"), LOG), "side by side | draw points | plain axis"),
    (Case(PIECES, IN_COLOUR, layer("geom_col"), layer("coord_trans", y="sqrt")), "side by side | draw points | plain axis"),
    (Case(PIECES, IN_COLOUR, layer("geom_col"), layer("coord_trans", y="log10")), "draw points | plain axis"),              # bars start at 0, and that has no place there
    (Case(TWICE, IN_COLOUR, layer("geom_col"), LOG, hint="several rows"), "side by side | draw points | plain axis | add up the rows"),
    (Case(AREAS, {**IN_COLOUR, "x": "x"}, layer("geom_area"), LOG), "a line for each group | plain axis"),                   # plotnine refuses to draw areas side by side
    (Case(AREAS, {**IN_COLOUR, "x": "x"}, layer("geom_area"), layer("coord_trans", y="log10")), "a line for each group | plain axis"),
    (Case(COUNTS, {"x": "y", "fill": "k"}, layer("geom_histogram", bins=3), LOG), "side by side | plain axis"),             # a count is in no column: there is no point to draw
    (Case(COUNTS, {"x": "y", "fill": "k"}, layer("geom_density", position="stack"), LOG), "plain axis"),
]


@pytest.mark.parametrize("case, ways", STACKS, ids=repr)
def test_a_stack_names_only_what_draws(case, ways):
    text = follow_every_way(case)
    assert all(way in text for way in ways.split(" | ")) and text.count(" | ") == ways.count(" | "), text


ON_AN_UNEVEN_AXIS = [
    (Case(PIECES, IN_COLOUR, layer("geom_col"), LOG), "bars side by side | draw points | plain axis for the stack"),
    (Case(PIECES, IN_COLOUR, layer("geom_col"), layer("coord_trans", y="sqrt")), "bars side by side | draw points | plain axis for the stack"),
    (Case(PIECES, IN_COLOUR, layer("geom_col"), layer("coord_trans", y="log10")), "draw points | plain axis for the stack"),
    (Case(AREAS, {**IN_COLOUR, "x": "x"}, layer("geom_area"), LOG), "a line for each group | plain axis for the stack"),
    (Case(COUNTS, {"x": "y", "fill": "k"}, layer("geom_histogram", bins=3), LOG), "bars side by side | plain axis for the stack"),
    (Case(COUNTS, {"x": "y", "fill": "k"}, layer("geom_density", position="stack"), LOG), "plain axis for the stack"),
    (Case(SPREAD, X_Y, layer("geom_col"), LOG), "draw points | plain axis for the bars"),
    (Case(SPREAD, X_Y, layer("geom_col"), layer("coord_trans", y="log10")), "draw points | plain axis for the bars"),
    (Case(VALUES_OF_X, {"x": "y"}, layer("geom_histogram", bins=3), layer("scale_y_sqrt")), "plain axis for the bars"),
]


@pytest.mark.parametrize("case, ways", ON_AN_UNEVEN_AXIS, ids=repr)
def test_the_advice_of_blueprint_names_only_what_draws(case, ways):
    """PS08 says before the draw what the refusal says at the draw."""
    [(_, message, suggestion)] = _bars_on_an_uneven_axis(case.layers, case.mapping)
    text = follow_every_way(case, advice=suggestion.removeprefix("Suggestion: "))
    assert all(way in text for way in ways.split(" | ")) and text.count(" | ") == ways.count(" | "), text
    if "the app refuses the plot:" in message:
        assert "no place for it" in refusal(case.plot())
    elif "stack" not in message:
        drawn(case)


# --- values that a scale has no place for ----------------------------------------------------------------------------------------------------------------------------
def above_0(row):
    return all(not isinstance(value, float) or 0 < value < math.inf for value in row.values())


ZERO, BELOW = {"g": list("abcd"), "y": [0.0, 1, 10, 100]}, {"g": list("abcd"), "y": [-5.0, 1, 10, 100]}
ENDLESS, BOTH = {"g": list("abcd"), "y": [math.inf, 1, 10, 100]}, {"g": list("abcd"), "y": [math.inf, 0.0, 10, 100]}
STACK_WITH_0, STACK_ENDLESS = {**PIECES, "g": ["a", "a", "b", "b"], "k": list("uvuv"), "y": [0.0, 5, 10, 100]}, {"g": list("aab"), "k": list("uvu"), "y": [10.0, 100, math.inf]}
BY_COLOUR = {"x": "g", "y": "g", "color": "y"}


NO_PLACE = [
    (Case(ZERO, G_Y, layer("geom_point"), LOG, keep=above_0), "write another scale in the recipe (plotnine_scale_y_continuous:"),
    (Case(BELOW, G_Y, layer("geom_point"), LOG, keep=above_0), "write another scale"),
    (Case(ZERO, {"x": "y", "y": "g"}, layer("geom_point"), layer("scale_x_log10"), keep=above_0), "(plotnine_scale_x_continuous:"),
    (Case(ZERO, BY_COLOUR, layer("geom_point"), layer("scale_color_continuous", trans="log10"), keep=above_0), "(plotnine_scale_color_continuous:"),
    (Case(ZERO, G_Y, layer("geom_point"), layer("coord_trans", y="log10"), keep=above_0), "in the place of plotnine_coord_trans"),
    (Case(ZERO, G_Y, layer("geom_col"), layer("coord_trans", y="log10"), keep=above_0), "in the place of plotnine_coord_trans"),
    (Case(ENDLESS, G_Y, layer("geom_point"), LOG, keep=above_0), "a division by 0?"),
    (Case(BOTH, G_Y, layer("geom_point"), LOG, keep=above_0), "a division by 0?"),                    # no axis holds an infinite value: another scale would be refused again
    (Case(STACK_WITH_0, IN_COLOUR, layer("geom_col"), LOG), "use a plain axis for the stack"),         # pseudo_log and sqrt hold the 0, and refuse the stack
    (Case(STACK_ENDLESS, IN_COLOUR, layer("geom_col"), LOG, keep=above_0), "Then use a plain axis for the stack"),
    (Case({"g": list("ab"), "k": list("uv"), "y": [0.0, 5]}, IN_COLOUR, layer("geom_col"), LOG, keep=above_0), "write another scale"),   # one piece in each place: no stack
    (Case({**ZERO, "y": [1.0, 2, 3, 4]}, G_Y, layer("geom_point"), layer("geom_hline", yintercept=0), LOG), "write another value in this layer"),
    (Case({**ZERO, "y": [1.0, 2, 3, 4]}, G_Y, layer("geom_point"), layer("annotate", geom="rect", xmin=1, xmax=2, ymin=-math.inf, ymax=2), LOG), "write another value in this layer"),
    (Case({"y": [1.0, 1, 9]}, {"x": "y"}, layer("geom_freqpoly", bins=4), LOG), "write another scale"),              # the statistic counts 0 rows in a bin
    (Case({"y": [1.0, 1, 9], "k": list("uvu")}, {"x": "y", "fill": "k"}, layer("geom_area", stat="bin", position="stack", bins=4), LOG), "use a plain axis for the stack"),
    (Case({"y": [1.0, 2, 3]}, {"x": "y"}, layer("stat_ecdf"), layer("coord_trans", y="log10")), "in the place of plotnine_coord_trans"),
    (Case({**ZERO, "y": [1.0, 2, 3, 4]}, G_Y, layer("geom_col"), layer("coord_trans", y="log10")), "write `trans` in the scale of the axis (plotnine_scale_y_continuous)"),
    (Case({"x": [0.3, 2, 3], "y": [1.0, 2, 3]}, X_Y, layer("geom_col"), layer("coord_trans", x="log10")), "write `trans` in the scale of the axis (plotnine_scale_x_continuous)"),
    (Case(SPREAD, X_Y, layer("geom_smooth", method="lm"), layer("coord_trans", y="log10")), "the statistic is then calculated from the transformed values"),
    (Case({**ZERO, "y": [1.0, 2, 3, 4]}, G_Y, layer("geom_point"), y_limits(0, 100, "scale_y_log10")), "write a limit that this axis can hold, above 0, or `null`"),
    (Case({**ZERO, "y": [1.0, 2, 3, 4]}, G_Y, layer("geom_point"), y_limits(-5, None, "scale_y_sqrt")), "write a limit that this axis can hold or `null`"),
]


@pytest.mark.parametrize("case, words", NO_PLACE, ids=repr)
def test_values_that_an_axis_has_no_place_for(case, words):
    assert words in follow_every_way(case)


def weights(*first):
    return {"x": [float(v) for v in range(1, 13)], "y": [2.0 * v + v % 3 for v in range(1, 13)], "w": [*first, *[2.0] * (12 - len(first))]}


WEIGHTED = {"x": "x", "y": "y", "weight": "w"}
WEIGHTS = [
    (Case(weights(), WEIGHTED, layer("geom_smooth", method="glm")), "method: loess"),
    (Case(weights(-1.0), WEIGHTED, layer("geom_smooth", method="lm"), keep=lambda row: row["w"] >= 0), "write a step before the plot"),
    (Case({**weights(*[0.0] * 6), "g": list("aaaaaabbbbbb")}, {**WEIGHTED, "color": "g"}, layer("geom_smooth", method="lm"), keep=lambda row: row["w"] > 0), "write a step before the plot"),
    (Case(weights(0.0), WEIGHTED, layer("geom_smooth", method="loess"), keep=lambda row: row["w"] > 0), "write method: lm (a straight line)"),
    (Case({**weights(), "w": ["a"] * 12}, WEIGHTED, layer("geom_smooth", method="lm")), "map a column of numbers as weight"),
    (Case(weights(*[2.0, 2.0], *[0.0] * 10), WEIGHTED, layer("geom_smooth", method="lm")), "write se: false"),
    (Case(weights(), WEIGHTED, layer("geom_quantile")), "draw the quantile lines in a second plot"),
    (Case(weights(*[2.0] * 4, *[None] * 8), WEIGHTED, layer("geom_smooth", method="loess")), "give more rows a weight"),
    (Case(weights(), WEIGHTED, layer("stat_summary", fun_data="mean_se")), "calculate the weighted numbers in a step of the table"),
    (Case(weights(), WEIGHTED, layer("geom_point")), "to show the column, tie it to size or color"),
]

FEW_ROWS = [
    (Case(weights(), {"x": "x", "y": "y"}, layer("geom_smooth", method="loess", span=0.4)), "make the groups larger"),
    (Case({"x": [8.6, 9.4, 23.7, 43.3, 58.2, 80.1], "y": [-23.3, 14.2, 30.1, 153.1, 120.9, 153.2]}, {"x": "x", "y": "y"}, layer("geom_smooth")),
     "write se: false"),
    (Case({**weights(), "g": list("aaaaaaabbbbb")}, {"x": "x", "y": "y", "color": "g"}, layer("geom_smooth", method_args={"degree": 2}, se=False, span=0.5)),
     "take method_args out"),
]


@pytest.mark.parametrize("case, words", FEW_ROWS, ids=repr)
def test_a_loess_line_of_too_few_rows(case, words):
    assert words in follow_every_way(case)


@pytest.mark.parametrize("case, words", WEIGHTS, ids=repr)
def test_a_weight_that_a_trend_line_cannot_use(case, words):
    assert words in follow_every_way(case)


# --- a column written as colour or fill that the figure would not show ----------------------------------------------------------------------------------------------
TWO_EACH = {"g": list("aabb"), "n": [1, 2, 1, 2], "y": [1.0, 2, 3, 4]}
ONE_GROUP_MIXED = {"g": list("aabb"), "n": [1, 1, 1, 2], "y": [1.0, 2, 3, 4]}
LOST_COLOUR = [
    (Case(TWO_EACH, {"x": "g", "fill": "n"}, layer("geom_bar")), "a column of texts | take fill out"),
    (Case(ONE_GROUP_MIXED, {"x": "g", "fill": "n"}, layer("geom_bar")), "a column of texts | take fill out"),
    (Case(TWO_EACH, {"x": "g", "y": "y", "fill": "g"}, layer("geom_line")), "write color in the place of fill | take fill out"),
    (Case(TWO_EACH, {"x": "n", "y": "y", "fill": "g"}, layer("geom_bin_2d")), "take fill out"),
]


NUMBERS_UNDER_NAMES = [Case({"n": [1, 2, 3], "y": [1.0, 2, 3]}, {"x": "n", "y": "y"}, layer("geom_col"), layer("scale_x_discrete", limits=["3", "2", "1"])),
                       Case({"n": [1, 2, 3], "y": [1.0, 2, 3]}, {"x": "n", "y": "y"}, layer("geom_col"), layer("lims", x=["3", "2", "1"]))]


@pytest.mark.parametrize("case", NUMBERS_UNDER_NAMES, ids=repr)
def test_limits_that_name_categories_for_numbers_name_what_draws(case):
    assert "take out what writes the limits" in follow_every_way(case)


@pytest.mark.parametrize("case, ways", LOST_COLOUR, ids=repr)
def test_a_lost_colour_names_only_what_draws(case, ways):
    text = follow_every_way(case)
    assert all(way in text for way in ways.split(" | ")) and text.count(" | ") == ways.count(" | "), text


SIZE_GROUPS = {"g": list("aabbcc"), "y": [1.0, 2, 3, 4, 5, 6], "lo": [0.0] * 6, "hi": [9.0] * 6}
EMPTY_SIZES = [
    (Case({**SIZE_GROUPS, "w": [None, None, 1.0, 1.0, 2.0, 2.0]}, {"x": "g", "y": "y", "ymin": "lo", "ymax": "hi", "size": "w"}, layer("geom_crossbar")),
     "write na_value in the scale of size"),
    (Case({**SIZE_GROUPS, "w": list("ppqqrr")}, {"x": "g", "y": "y", "size": "w"}, layer("geom_boxplot"), layer("scale_size_discrete", limits=["p", "q"])),
     "name every value in the scale of size"),
]


@pytest.mark.parametrize("case, words", EMPTY_SIZES, ids=repr)
def test_a_box_or_crossbar_without_a_size(case, words):
    assert words in follow_every_way(case)


IDENTITY = {"size": [1.0, 3.0, 2.0], "alpha": [0.2, 0.9, 0.5], "linetype": ["solid", "dashed", "solid"], "color": ["red", "blue", "red"], "fill": ["red", "blue", "red"]}
IDENTITY_GEOMS = {"size": ["geom_boxplot"], "alpha": ["geom_point", "geom_col", "geom_boxplot"], "linetype": ["geom_col", "geom_boxplot"],
                  "color": ["geom_col", "geom_boxplot"], "fill": ["geom_point", "geom_col", "geom_boxplot"]}
NINE = {"g": list("aaabbbccc"), "y": [1.0, 2.0, 4.0] * 3}
EMPTY_IDENTITIES = [
    Case({**NINE, "w": [one] * 3 + [two] * 3 + [None] * 3}, {"x": "g", "y": "y", look: "w"}, layer(geom), layer(f"scale_{look}_identity", **params), hint=hint)
    for look, (one, two, _) in IDENTITY.items() for geom in IDENTITY_GEOMS[look]
    for hint, params in (("", {}), ("na_value_written", {"na_value": one}))
]


@pytest.mark.parametrize("case", EMPTY_IDENTITIES, ids=repr)
def test_an_empty_cell_in_a_look_that_an_identity_scale_takes(case):
    text = follow_every_way(case)
    assert "fill the empty cells of 'w'" in text and "out of the mapping" in text, text
    assert "na_value does not fill them" in refusal(case.plot()) and "plotnine_scale" not in refusal(case.plot()).split(" Fix: ")[1]


def test_every_place_that_refuses_a_plot_has_a_case(monkeypatch):
    """A new refusal in false_plot.py without a case above fails here: nobody would have followed what it says."""
    written = [(node.lineno, node.end_lineno) for node in ast.walk(ast.parse(Path(false_plot.__file__).read_text(encoding="utf-8")))
               if isinstance(node, ast.Raise) and "FalsePlot(" in ast.unparse(node)]
    reached = set()

    class Seen(false_plot.FalsePlot):
        def __init__(self, *args, **named):
            reached.add(sys._getframe(1).f_lineno)
            super().__init__(*args, **named)

    monkeypatch.setattr(false_plot, "FalsePlot", Seen)
    for case in [*CUT, *(case for case, _ in STACKS + NO_PLACE + WEIGHTS + FEW_ROWS + LOST_COLOUR + EMPTY_SIZES), *NUMBERS_UNDER_NAMES]:
        refusal(case.plot())
    without = [first for first, last in written if not reached & set(range(first, last + 1))]
    assert len(written) > 5 and without == [], f"lines of false_plot.py with a refusal that no case here reaches: {without}"
