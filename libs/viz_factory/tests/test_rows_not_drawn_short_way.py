"""The short way ("no row can be lost") says True only for what is proven: a walk over every geom, statistic and position.

# @deps
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/plot_rows_cases.py
# doc: .claude/knowledge/decision_ledger.md (D-1508 to D-1513)
# @end_deps

A wrong True would tell a scientist nothing while rows are missing, so the function has a list of what is proven and this
is the proof. Every registered geom is combined with every registered statistic and position, as a recipe can. Where the
short way says True, the plot is built on complete tables that are made to lose rows (an x whose values are all 0, a group
of one row, equal values, values that cancel, one row in all, a panel that is empty), and two witnesses must agree that
nothing goes: the count, and plotnine's own warnings "Removed N rows". A third witness, the drawn picture, is asked for every
geom that is counted at all: no mark may lie outside its panel.
"""
import warnings

import numpy as np
import pandas as pd
import plotnine
import pytest
from plot_rows_cases import outside_their_panel, removed_by_plotnine
from plotnine import aes, facet_grid, facet_null, facet_wrap, ggplot, guides, scale_x_continuous, scale_y_continuous
from utils.component_names import is_family, plotnine_name_of
from viz_factory import rows_not_drawn as counting
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.rows_not_drawn import nothing_can_be_lost, rows_not_drawn


def registered(family):
    return sorted({plotnine_name_of(name) for name in COMPONENT_SCHEMAS if is_family(name, family)})


def complete(x, y, group, panel):
    """A table without an empty value, with a column for everything a geom can ask for."""
    data = pd.DataFrame({"x": x, "y": y, "group": group, "panel": panel})
    return data.assign(name=data["x"].astype(int).astype(str), ymin=data["y"] - 1, ymax=data["y"] + 1, xmin=data["x"] - 1, xmax=data["x"] + 1,
                       xend=data["x"] + 1, yend=data["y"] + 1, lower=data["y"], middle=data["y"], upper=data["y"] + 1, angle=.3, radius=2.0,
                       label="L", sample=data["y"], half=["p", "q"] * (len(data) // 2) + ["p"] * (len(data) % 2))


# one panel for each way to lose a row without an empty value; the axes are free, so that no panel helps another one
MANY = complete(x=[1.0, 1, 2, 2, 5, 1, 2, 3, 4, 4, 4, 4, 1, 1, 2], y=[0.0, 0, 3, 7, 6, 2, 4, 3, 5, 5, 5, 5, 2, -2, 4],
                group=["a", "b", "a", "b", "a", "a", "b", "c", "a", "a", "b", "b", "a", "a", "c"],
                panel=["zeros"] * 4 + ["single"] + ["one of each"] * 3 + ["equal"] * 4 + ["cancel"] * 3)
TABLES = {
    "each in its panel": (MANY, lambda: facet_wrap("panel", scales="free")),
    "panels without a row": (MANY.iloc[:8], lambda: facet_grid("panel", "group")),
    "one row": (complete([1.0], [3.0], ["a"], ["p"]), facet_null),
    "all zero": (complete([0.0] * 4, [0.0] * 4, list("aabb"), ["p"] * 4), facet_null),
}
SETTINGS = {"stat_summary": {"fun_data": "mean_se"}, "stat_summary_bin": {"fun_data": "mean_se", "bins": 3}, "stat_bin": {"bins": 3},
            "stat_bindot": {"binwidth": 1}, "stat_smooth": {"method": "lm"}}
OWN_Y = ("stat_count", "stat_bin", "stat_bindot", "stat_density", "stat_ecdf")   # they make the y themselves


def asked(kind) -> set:
    return {name for one in kind.REQUIRED_AES for name in ((one,) if isinstance(one, str) else one)}


def plot_of(geom, stat, position, table, names_on_x):
    """The plot, or None when plotnine does not take the combination (a recipe cannot write it either)."""
    data, facet = TABLES[table]
    made, kind = getattr(plotnine, geom), getattr(plotnine.stats, stat, None) or getattr(plotnine, stat)
    mapped = {name: name for name in asked(made if stat == "stat_identity" else kind) if name in data.columns}
    if stat in OWN_Y:
        mapped.pop("y", None)
    if names_on_x and "x" in mapped and "xend" not in mapped:   # names and numbers do not go on one axis
        mapped["x"] = "name"
    if "fill" not in kind.DEFAULT_AES:   # a statistic that makes the fill itself takes no other
        mapped["fill"] = "group"
    try:
        return ggplot(data, aes(**mapped)) + made(stat=stat, position=position, **SETTINGS.get(stat, {})) + facet()
    except Exception:
        return None


def says_nothing_is_lost(plot) -> bool:
    count = rows_not_drawn(plot)
    if not count.known or any(one.losses or one.marks_lost or one.at_edge or one.hidden_by_zoom or one.partly for one in count.layers):
        return False
    return removed_by_plotnine(plot) == [(0, 0)] * len(plot.layers)


@pytest.mark.parametrize("geom", registered("geom"))
def test_true_is_said_only_where_no_row_goes(geom):
    wrong, proven = [], set()
    if counting.GEOMS.get(geom) == "nothing" or geom in ("geom_hline", "geom_vline", "geom_abline"):
        return   # they draw no row of the table
    for stat in registered("stat"):
        for position in registered("position"):
            plot = plot_of(geom, stat, position, "one row", False)
            if plot is None or not nothing_can_be_lost(plot):
                continue
            kind, place = type(plot.layers[0].stat).__name__, type(plot.layers[0].position).__name__
            if (kind, place) in proven:
                continue   # a second name of the same class
            proven.add((kind, place))
            for table in TABLES:
                for names_on_x in (False, True) if "each" in table else (False,):
                    plot = plot_of(geom, stat, position, table, names_on_x)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        if not nothing_can_be_lost(plot) or not says_nothing_is_lost(plot):
                            wrong.append((stat, position, table, names_on_x, rows_not_drawn(plot)))
    assert wrong == []
    name = getattr(plotnine, geom).__name__
    assert proven == {(stat, place) for (stat, one), places in counting._PROVEN.items() if one == name for place in places}, (
        "the list names something that this walk did not reach")


# --- the edge of the panel: the drawn picture is the judge ----------------------------------------------------------------
# A mark can be in the data to the end and still be cut off by the edge of its panel; neither the count nor plotnine sees it.
_N, _rng = 80, np.random.default_rng(1)
_CROWD = complete(_rng.normal(5, 2, _N).round(1), _rng.normal(5, 2, _N).round(1), _rng.choice(list("abc"), _N), ["p"] * _N).assign(
    angle=_rng.uniform(0, 6, _N), radius=_rng.uniform(1, 5, _N))
ONLY_MAPPED = {"geom_hline": {"yintercept": "y"}, "geom_vline": {"xintercept": "x"}, "geom_rug": {"x": "x", "y": "y"}}   # they draw what is mapped
COUNTED = [geom for geom in registered("geom") if counting.GEOMS.get(geom, "nothing") != "nothing" and geom not in counting._CUT_OFF]


@pytest.mark.parametrize("geom", COUNTED)
def test_no_mark_of_a_counted_geom_lies_outside_its_panel(geom, monkeypatch):
    """With its own statistic at every position, whatever the short way says; a geom that fails here belongs in `_CUT_OFF`."""
    monkeypatch.setitem(TABLES, "crowd", (_CROWD, facet_null))
    stat = getattr(plotnine, geom).DEFAULT_PARAMS["stat"]
    stat = stat if str(stat).startswith("stat_") else f"stat_{stat}"
    no_space = [scale_x_continuous(expand=(0, 0)), scale_y_continuous(expand=(0, 0))]
    cases = [(position, "crowd", no_space) for position in registered("position")]
    cases += [("identity", "crowd", []), ("identity", "each in its panel", []), ("identity", "each in its panel", no_space)]
    if geom == "geom_raster":   # one cell for every step of the grid: for values that are not on a grid the picture fills the memory
        cases = [("identity", "each in its panel", scales) for scales in ([], no_space)]
    cut, drawn = [], 0
    for position, table, scales in cases:
        plot = plot_of(geom, stat, position, table, False)
        if geom in ONLY_MAPPED:
            data, facet = TABLES[table]
            plot = ggplot(data, aes(**ONLY_MAPPED[geom])) + getattr(plotnine, geom)(aes(**ONLY_MAPPED[geom])) + facet()
        if plot is None:
            continue
        plot = plot + guides(fill="none")
        if stat in ("stat_density_2d", "stat_bin_2d"):   # their list of what they need has no y
            plot.mapping["y"] = "y"
        for scale in scales:
            plot = plot + scale
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            count = rows_not_drawn(plot)
            if not count.known:   # also what plotnine cannot build
                continue
            marks, lost = outside_their_panel(plot)
        drawn += marks > 0
        # a violin without a width is given to matplotlib with no place at all: the count must have said so
        said = sum(gone.marks for gone in count.layers[0].marks_lost) // 1024 if geom == "geom_violin" else 0   # 1024 points make one
        if lost > said:
            cut.append((position, table, len(scales), marks, lost))
    assert cut == [] and drawn > 1, (cut, drawn)
