"""Every registered component: the count is given or refused by name, its watched build is plotnine's own build, and the pictures agree with it.

# @deps
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/plot_rows_cases.py, libs/viz_factory/tests/test_every_yaml_example_renders.py (a table and a recipe for each component)
# doc: .claude/knowledge/decision_ledger.md (D-1508 to D-1513)
# @end_deps

Two proofs. For every component: the data of the build that is watched equals the data of a build that is not, so a
change inside plotnine that the hooks do not survive fails here. For every geom and statistic: an empty, a NaN and an
infinite value in each column it maps, judged by the picture. Taking away the rows that are counted as not drawn must
not change one pixel, and taking away a row that is counted as drawn must change the picture. The pictures are the slow
part of this file: 3 min 39 s of 5 min 10 s (one process, 2026-12-24, 1-minute load about 10).
"""
import copy
import warnings

import numpy as np
import pandas as pd
import plotnine
import polars as pl
import pytest
from plot_rows_cases import INF, NAN, XY, layer, less_than_plotnine_says, make, picture
from test_every_yaml_example_renders import KNOWN_DEFECTS, TABLE, recipe_of
from utils.component_names import is_family, plotnine_name_of
from viz_factory import rows_not_drawn as counting
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.rows_not_drawn import nothing_can_be_lost, rows_not_drawn
from viz_factory.viz_factory import VizFactory


# --- every component: known, and the same build -----------------------------------------------------------------------
def with_holes(table, columns):
    """An empty, a NaN and an infinite value in each number column, an empty one in the others, never two in one row."""
    row = 3
    for name in columns:
        holes = [None, NAN, INF] if table[name].dtype == pl.Float64 else [None]
        values = table[name].to_list()
        for hole in holes:
            values[row] = hole
            row += 1
        table = table.with_columns(pl.Series(name, values, dtype=table[name].dtype, strict=False))
    return table


def build_of(plot):
    """The data of the layers after plotnine's own build of a copy, or the error."""
    twin = copy.deepcopy(plot)
    twin._sparmvet = None
    twin.refuse_false = False   # the infinite values of `with_holes`
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            twin._build()
        except Exception as error:
            return error
    return [one.data for one in twin.layers]


# A dot plot is refused by name: its panel cuts off dots, and how many is known only in the picture.
CUT_OFF = {"plotnine_geom_dotplot", "plotnine_stat_bindot"}
# With an empty cell this one fails in plotnine's own build too, so there is no picture and no count (with its error).
NO_BUILD = {"plotnine_scale_linetype_manual": "'float' object is not iterable"}
# One value that is empty or infinite takes other rows away with it: the rows stacked on an infinite one, the whole
# density, the whole raster on an uneven grid. Those rows have a value, so their cause is "other".
# The examples of the line type scales draw lines: a line type splits the line, and a part with one row left is no line.
SPOILED_BY_ANOTHER_ROW = {"plotnine_geom_col", "plotnine_geom_density_2d", "plotnine_stat_density_2d", "plotnine_geom_raster",
                          "plotnine_scale_linetype", "plotnine_scale_linetype_discrete", "plotnine_scale_linetype_identity"}


# they change the words and the look of the page, and never touch the data of a layer: nothing to compare
NO_DATA = ("theme", "element", "labs", "xlab", "ylab", "ggtitle", "guide", "guides", "watermark")
WITH_DATA = [name for name in sorted(COMPONENT_SCHEMAS) if name not in KNOWN_DEFECTS and not is_family(name, *NO_DATA)]


@pytest.mark.parametrize("name", WITH_DATA)
def test_the_watched_build_is_the_build_of_plotnine(name, monkeypatch):
    recipe = recipe_of(name)
    mapped = list(dict.fromkeys(recipe["plots"]["p"]["mapping"].values()))
    plot = VizFactory().render(with_holes(TABLE, mapped).lazy(), recipe, "p")
    kept = []
    make_copy = counting._copy_to_watch
    monkeypatch.setattr(counting, "_copy_to_watch", lambda one: kept.append(make_copy(one)) or kept[-1])
    count = rows_not_drawn(plot)
    if name in CUT_OFF:
        assert not count.known and count.why_unknown in counting._CUT_OFF.values()
        return
    expected = build_of(plot)
    if name in NO_BUILD:
        assert isinstance(expected, Exception) and NO_BUILD[name] in str(expected)
        assert not count.known
        return
    assert not isinstance(expected, Exception), expected
    assert count.known, count.why_unknown
    copies = 4 if "margins" in name else 1   # a margin of the rows and one of the columns: each row is drawn four times
    assert less_than_plotnine_says(plot, count, copies) == []
    for watched, own in zip(kept[0].layers, expected, strict=True):
        pd.testing.assert_frame_equal(watched.data.drop(columns=counting.ROW, errors="ignore"), own)
    for one in count.layers:
        assert not set(one.rows) & {row for loss in one.at_edge for row in loss.rows}
        assert any(loss.cause == counting.OTHER for loss in one.losses) == (name in SPOILED_BY_ANOTHER_ROW), one.losses


def test_the_short_way_agrees_with_the_watched_build_for_every_component():
    """On a table with no empty value: where the short way says that nothing is lost, the watched build finds nothing."""
    answered, wrong = 0, []
    for name in WITH_DATA:
        plot = VizFactory().render(TABLE.lazy(), recipe_of(name), "p")
        if nothing_can_be_lost(plot):
            answered += 1
            count = rows_not_drawn(plot)
            if not count.known or any(one.losses or one.marks_lost or one.at_edge or one.hidden_by_zoom for one in count.layers):
                wrong.append((name, count))
    assert wrong == []
    assert answered > 100, "the short way answers for most plots, else it spares nothing"


# --- every geom and statistic: the picture is the judge ---------------------------------------------------------------
N, HOLE = 12, 4
_rng = np.random.RandomState(3)
_x = np.round(_rng.permutation(N) * 8.0 + _rng.rand(N) * 4, 2)
_y = np.round(_rng.rand(N) * 60 + 20, 2)
# rows 0 and 1 hold the ends of both axes and row 4 lies in the middle, so that taking a row away does not move an axis
_x[[0, 1, HOLE]], _y[[0, 1, HOLE]] = (0, 99, 40.3), (5, 95, 50.5)
_num, _w = _rng.rand(N) + .5, _rng.rand(N) * .5 + 1
_num[[0, 1]] = .4, 1.6
T = pl.DataFrame({
    "x": _x, "y": _y, "g": ["a", "b"] * 6, "lo": _y - 7, "hi": _y + 9, "xlo": _x - 3, "xhi": _x + 4, "xe": _x + 5, "ye": _y + 6,
    "lab": list("ABCDEFGHIJKL"), "num": _num, "cat": ["p", "q", "r"] * 4, "w": _w,
    "ang": _rng.rand(N) * 3, "rad": _rng.rand(N) * 9 + 4, "gx": [1.0, 2, 3, 4] * 3, "gy": [1.0] * 4 + [2.0] * 4 + [3.0] * 4,
})
_SPAN, _WIDE = {"x": "x", "ymin": "lo", "ymax": "hi"}, {"x": "g", "y": "y"}
MAPPING = {
    **dict.fromkeys(("geom_bar", "stat_count"), {"x": "g"}),
    **dict.fromkeys(("geom_histogram", "geom_freqpoly", "geom_density", "stat_bin", "stat_density", "stat_ecdf"), {"x": "x"}),
    **dict.fromkeys(("geom_violin", "geom_boxplot", "geom_sina", "stat_boxplot", "stat_ydensity", "stat_sina", "stat_summary"), _WIDE),
    **dict.fromkeys(("geom_errorbar", "geom_linerange", "geom_ribbon"), _SPAN),
    **dict.fromkeys(("geom_crossbar", "geom_pointrange"), {**_SPAN, "y": "y"}),
    **dict.fromkeys(("geom_qq", "geom_qq_line", "stat_qq", "stat_qq_line"), {"sample": "y"}),
    **dict.fromkeys(("geom_text", "geom_label"), {**XY, "label": "lab"}),
    "geom_col": {**XY, "width": "w"}, "geom_tile": {**XY, "width": "w", "height": "w"},
    "geom_errorbarh": {"y": "y", "xmin": "xlo", "xmax": "xhi"}, "geom_rect": {"xmin": "xlo", "xmax": "xhi", "ymin": "lo", "ymax": "hi"},
    "geom_segment": {**XY, "xend": "xe", "yend": "ye"}, "geom_spoke": {**XY, "angle": "ang", "radius": "rad"},
    "geom_raster": {"x": "gx", "y": "gy", "fill": "num"},
}
PARAMS = {
    **dict.fromkeys(("geom_smooth", "stat_smooth"), {"method": "lm"}),
    **dict.fromkeys(("geom_histogram", "geom_freqpoly", "stat_bin"), {"bins": 6}), **dict.fromkeys(("geom_bin_2d", "geom_bin2d", "stat_bin_2d", "stat_bin2d"), {"bins": 5}),
    **dict.fromkeys(("geom_sina", "stat_sina"), {"maxwidth": 0, "random_state": 1}), **dict.fromkeys(("geom_quantile", "stat_quantile"), {"quantiles": [.5]}),
    # thick lines: of a line on the edge of the panel only half can be seen
    **dict.fromkeys(("geom_linerange", "geom_errorbar", "geom_errorbarh", "geom_crossbar", "geom_segment", "geom_spoke"), {"size": 3}),
    # jitter and sina without any random shift: a row that is taken away would otherwise move every other point
    "geom_jitter": {"width": 0, "height": 0, "random_state": 1},
    "stat_summary": {"fun_data": "mean_se"}, "stat_summary_bin": {"fun_data": "mean_se", "bins": 6},
}
# these draw no row of the table
NO_ROWS = {"geom_blank", "geom_hline", "geom_vline", "geom_abline", "stat_function"}
# (aesthetic, column, values) that are added to the mapping of a geom that draws one mark for each row
STYLES = [("color", "num", (None, INF)), ("fill", "cat", (None,)), ("size", "num", (None, INF)), ("alpha", "num", (None,)),
          ("linetype", "cat", (None,)), ("shape", "cat", (None,))]
WEIGHTS = [("weight", "w", (None, INF)), ("color", "cat", (None,))]
# the picture of these does not have to change with every row they use: a hull or a median can stay the same
STAYS = {"stat_hull", "geom_quantile", "geom_boxplot"}


def parts_of(name):
    """The names of the geom and the statistic of a plotnine geom_* or stat_*."""
    made = getattr(plotnine, name)
    if name.startswith("geom_"):
        stat = made.DEFAULT_PARAMS.get("stat", "identity")
        return made.__name__, stat if str(stat).startswith("stat_") else f"stat_{stat}"
    return f"geom_{made.DEFAULT_PARAMS['geom']}", made.__name__


def judged_names():
    """Every geom, and every statistic that no geom of the list uses by itself: a second name would draw the same marks."""
    names = {plotnine_name_of(name) for name in COMPONENT_SCHEMAS if is_family(name, "geom", "stat") and name not in CUT_OFF} - NO_ROWS
    by_parts = {parts_of(name): name for name in sorted(names, reverse=True)}
    used = {stat for (_, stat), name in by_parts.items() if name.startswith("geom_")}
    return sorted(name for (_, stat), name in by_parts.items() if name.startswith("geom_") or stat not in used)


def holed(column, value):
    values = T[column].to_list()
    values[HOLE] = value
    return T.with_columns(pl.Series(column, values, dtype=T[column].dtype, strict=False))


def cases_of(name):
    mapping = MAPPING.get(name, XY)
    geom, stat = parts_of(name)
    for aesthetic, column in mapping.items():
        # an empty category has a place of its own on the axis, so taking its row away changes the axis: the case table has it
        for value in (None, INF) if T[column].dtype == pl.Float64 else (None,) if aesthetic not in ("x", "y") else ():
            yield f"{aesthetic}={value}", holed(column, value), mapping
    traced = stat in counting._TRACED
    known = set(getattr(plotnine, geom)().aesthetics()) | ({"weight"} if stat != "stat_summary" else set())
    for aesthetic, column, values in STYLES if traced else WEIGHTS:
        if aesthetic in known and aesthetic not in mapping:
            grouped = {"group": "g"} if counting.GEOMS[geom] not in ("mark", "rug") else {}
            for value in values:
                if aesthetic == "size" and value is None and geom in counting._WORDS:
                    continue   # counted, and a speck stays where the word was, so the picture does change without the row (test_rows_not_drawn.py)
                yield f"{aesthetic}:{column}={value}", holed(column, value), {**mapping, **grouped, aesthetic: column}


def judge(name, table, mapping):
    """What is wrong with the count of one plot, judged by its pictures; None when nothing is."""
    # no axis, frame or grid: a mark on the edge of the panel would hide under the frame, and the pictures are made faster
    drawn = [layer(name, **PARAMS.get(name, {})), layer("theme_void")]

    def picture_without(rows):
        return picture(make(table.with_row_index("i").filter(~pl.col("i").is_in(rows)).drop("i"), mapping, *drawn))

    plot = make(table, mapping, *drawn)
    count, short = rows_not_drawn(plot), nothing_can_be_lost(plot)
    try:
        full = picture(plot)
    except Exception:
        return None   # the user sees the error in place of the picture: there is nothing to judge
    if not count.known:
        return None if "weight" in count.why_unknown else f"not counted: {count.why_unknown}"
    one = count.layers[0]
    if short and (one.losses or one.marks_lost):
        return "the short way says that nothing is lost"
    # a gap closes when its row is taken away: only the rows that leave no gap can be judged by a picture
    lost = [row for loss in one.losses if one.kind != counting.GAP or loss.cause == counting.ALONE for row in loss.rows]
    same = lambda other: other.shape == full.shape and np.array_equal(other, full)
    if lost and len(lost) < N - 1 and not same(picture_without(lost)):
        return f"the rows {lost} are counted as not drawn, and the picture changes without them"
    if HOLE not in one.rows and name not in STAYS and same(picture_without([HOLE])):
        return f"row {HOLE} is counted as drawn, and the picture is the same without it"
    return None


@pytest.mark.parametrize("name", judged_names())
def test_the_picture_agrees_with_the_count(name):
    wrong = {case: found for case, table, mapping in cases_of(name) if (found := judge(name, table, mapping))}
    assert not wrong, "\n".join(f"{case}: {found}" for case, found in wrong.items())
