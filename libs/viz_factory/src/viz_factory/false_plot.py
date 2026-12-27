# engine: python-plotnine (reads the layers of a plotnine plot while it is built; knows its scales, its bars and coord_trans)
"""A plot that would show something the data does not say is refused and named.

# @deps
# provides: function:brewer_type, function:groups_without_a_colour, class:FalsePlot, class:Watch, function:weigh_the_trend_line, function:rows_without_weight, function:refuse_too_few_for_loess
# consumes: libs/viz_factory/src/viz_factory/label_pairing.py (_columns), libs/viz_factory/src/viz_factory/errors.py (Refused), libs/viz_factory/src/viz_factory/axis_limits.py, libs/utils/src/utils/smooth_weight.py, libs/utils/src/utils/weight_use.py, plotnine
# consumed_by: libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot), libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/kept_colours.py
# doc: .claude/design/current_limits.md, .claude/design/plot_config_cascade.md
# @end_deps

plotnine draws these plots without an error, and the picture is false:

- a value that a scale has no place for: a 0 on a log axis is half a point on the edge, a negative value is not there, an infinite value sits at the largest
  one. In a colour, a 0 on a log scale has the colour of the smallest value and a negative one the colour of a missing value;
- a bar that the limits of an axis leave out, or cut by a hair: it is not drawn, and reads as zero;
- a shape that a statistic calculates (a boxplot, a smooth line, a mean) when the limits of an axis leave rows out: plotnine calculates it without them, and the
  numbers it shows are not the numbers of the data;
- an area, a tile, an error bar or another shape with a size that the limits cut or leave out: a hole, or nothing at all, is drawn in its place;
- a column written as colour or fill that no layer would show, or that only some shapes of a layer would show (they read as missing values);
- pieces stacked on an axis that does not keep lengths (a logarithm): two pieces of the same value are not drawn with the same length;
- a trend line that ignores a mapped weight: the figure looks as if large weights count more, and they do not (`utils.smooth_weight`, the rule
  that the recipe check shares). The straight line, which plotnine draws without its weight when no formula is written, is given its formula
  (`weigh_the_trend_line`): it then uses the weight. A row with a weight of 0 is left out of its fit, as a row with an empty weight is (counted in,
  it would make the band too narrow). loess leaves rows with an empty weight out; a row of weight 0 is kept at 0 there, which loses the band, so it is
  refused only when a band is asked (leaving the row out would change the line). A weight that holds no numbers, too few rows for a loess
  curve, and a band that too few weighted rows cannot give, are refused. Only the groups that get a line are counted.

`Watch` compares what plotnine holds before and after each of its own steps, so none of its rules is copied: a value that was there and has no place after the
transformation of its scale; a bar that was whole and has no edge after the limits. What is no such case:

- a missing value (the cell is empty): it is counted and told (`rows_not_drawn.py`), and so are points outside the limits;
- an infinite value written in the recipe itself (`annotate`, a layer with its own data): it means "to the edge of the picture", where the axis has such an edge
  (a log axis has none for minus infinity: plotnine leaves the shape out, so that is refused);
- an infinite value that a statistic makes itself (an ECDF starts at minus infinity): only the values of the table and of the recipe count;
- a bin of a histogram with no rows on a log axis: there is no bar, and none is drawn.
"""
from __future__ import annotations

import datetime
import copy
import warnings
from typing import Iterator, Optional

import numpy as np
import pandas as pd
from mizani.transforms import identity_trans
from utils.component_names import plotnine_name_of, scale_aesthetic
from utils.plot_looks import unshown_looks
from utils.weight_use import ignored_weights
from viz_factory.label_pairing import _columns
from utils.smooth_weight import STRAIGHT_LINE, STRAIGHT_LINE_FORMULA, USES_WEIGHT, draws_smooth, ignored_weight_words, quantile_weight_words

from viz_factory.axis_limits import OneEnd, in_words, without_a_place
from viz_factory.errors import Refused

_BAR_EDGES = ("xmin", "xmax", "ymin", "ymax")
_POSITIONS = {"x", "y", *_BAR_EDGES, "xend", "yend", "xintercept", "yintercept", "lower", "middle", "upper"}


# What a statistic calculates from many rows, in the words of a user. A statistic that is in neither list is told by its own name and refused like these.
CALCULATED = {"stat_boxplot": "the boxplot", "stat_ydensity": "the violin", "stat_density": "the density", "stat_density_2d": "the density", "stat_pointdensity": "the number of neighbours of each point",
              "stat_smooth": "the smooth line", "stat_quantile": "the quantile lines", "stat_summary": "the summary", "stat_summary_bin": "the summary",
              "stat_count": "the counts", "stat_bin": "the counts", "stat_bin_2d": "the counts", "stat_bindot": "the counts", "stat_ecdf": "the cumulative curve",
              "stat_ellipse": "the ellipse", "stat_hull": "the hull", "stat_qq_line": "the line"}
# One mark for each row or place, which stays what it is without the others: such a row is counted and told (`rows_not_drawn.py`), as a point is (D-1510).
ONE_MARK_FOR_A_ROW = ("stat_identity", "stat_unique", "stat_sum", "stat_sina", "stat_qq")


# A shape with a size, in the words of a user, is refused when the limits cut it or leave it out (what the limits do to every component: test_limits_of_every_component.py):
# one that is drawn as one piece from many places, and a mark of its own, which plotnine does not draw when one of its ends is past a limit.
ONE_PIECE = {"geom_area": "the area", "geom_ribbon": "the ribbon", "geom_density": "the area", "geom_violin": "the violin", "geom_smooth": "the band of the smooth line",
             "geom_polygon": "the polygon"}
MARKS = {"geom_tile": "tile", "geom_raster": "cell", "geom_rect": "rectangle", "geom_bin_2d": "cell", "geom_errorbar": "error bar", "geom_errorbarh": "error bar",
         "geom_crossbar": "crossbar", "geom_linerange": "line range", "geom_pointrange": "point range", "geom_segment": "segment", "geom_spoke": "segment",
         "geom_boxplot": "boxplot"}


def looks_taken(*parts) -> set:
    """The looks that these geoms, statistics and positions of plotnine (classes or objects) say they take."""
    taken: set = set()
    for part in parts:
        for of in ("DEFAULT_AES", "REQUIRED_AES", "NON_MISSING_AES"):
            taken |= set(getattr(part, of, ()) or ())
        # geom_blank shows nothing and widens an axis to the values it is given; geom_rug reads x, y or both. Neither says so in its looks.
        if getattr(part, "__name__", type(part).__name__) in ("geom_blank", "geom_rug"):
            taken |= _POSITIONS
        # A geom with a setting `width` or `height` (a bar, a box, an error bar) takes a column of that name from the data too. Where the geom
        # moves its points at random (jitter), the setting is the size of the movement and no column is read.
        params = getattr(part, "DEFAULT_PARAMS", {})
        if params.get("position") != "jitter":
            taken |= {"width", "height"} & set(params)
    return taken


# A statistic that writes the width of each mark itself: a width tied to a column is lost on the way (measured on plotnine, `test_unshown_looks.py`).
_WRITES_ITS_WIDTH = ("stat_count", "stat_boxplot")


def looks_replaced(stat, params: dict) -> set:
    """The looks that the statistic `stat` (name) writes over, so that a column tied to them shows nothing. `params`: the settings of the layer."""
    if stat in _WRITES_ITS_WIDTH or (stat == "stat_bindot" and params.get("binaxis", "x") == "x"):
        return {"width"}
    return set()


def known_looks() -> set:
    """Every look that plotnine has: its aesthetics, and what a geom takes beside them (`ha`, `fontweight` ...)."""
    import plotnine
    from plotnine.mapping.aes import ALL_AESTHETICS
    return set(ALL_AESTHETICS).union(*(looks_taken(getattr(plotnine, name)) for name in dir(plotnine) if name.split("_")[0] in ("geom", "stat")))


def unshown_in(plot, mapping: dict) -> list:
    """(look, what, fix) for the looks of the mapping of the plot that no layer of it can show (`utils.plot_looks`)."""
    layers = [lay for lay in plot.layers if lay.inherit_aes]
    if not layers:
        return []
    taken = set().union(*(looks_taken(lay.geom, lay.stat, lay.position) - looks_replaced(type(lay.stat).__name__, lay.stat.params) for lay in layers))
    shapes = ", ".join(dict.fromkeys(type(lay.geom).__name__ for lay in layers))
    return list(unshown_looks(mapping, taken, known_looks(), shapes))


class FalsePlot(Refused):
    """The plot can be drawn, and would show something the data does not say. `empty_look`: the look whose empty cells the words name."""

    def __init__(self, what: str, fix: str, *, empty_look: Optional[str] = None, **named):
        self.empty_look = empty_look
        super().__init__(what, fix, **named)


COLOUR_ROLES = ("color", "fill")   # aes() writes `colour` as `color`


def _groups_holding(data: pd.DataFrame, role: str) -> set:
    """(panel, group) of the shapes that hold at least one value of the colour or the fill. A table with no row has no group."""
    if role not in data or "group" not in data:
        return set()
    held = data[data[role].notna()]
    return set(zip(held["PANEL"], held["group"]))


def _holds_text(column: pd.Series) -> bool:
    """A column that splits the rows into shapes of its own; a number or a date does not."""
    return not (pd.api.types.is_numeric_dtype(column) or pd.api.types.is_datetime64_any_dtype(column)) or pd.api.types.is_bool_dtype(column)


def _only_takes_it_out(role: str) -> str:
    return f"take {role} out of the mapping of the plot"


def _lost_shape_words(lay, role: str, text: bool) -> tuple:
    """Only a remedy that works for this figure is named (a column that is also an axis cannot be turned into a text)."""
    column, grouped = lay.mapping.get(role), lay.mapping.get("group") is not None
    why = ("group is written in the mapping, so the rows of one shape can hold different values of it" if text and grouped else
           "it holds numbers, and a number does not split the rows into shapes" if not text else
           "one shape of this layer is made from rows with different values of it")
    elsewhere = any(value == column for key, value in lay.mapping.items() if key not in (*COLOUR_ROLES, "group"))
    ways = []
    if text and grouped:
        ways.append("take group out of the mapping of the plot")
    elif not text and not grouped and not elsewhere:
        ways.append(f"write as {role} a column of texts (a polars_cast step makes one from the numbers: each value then has shapes of its own)")
    ways.append(_only_takes_it_out(role))
    return (f"the column '{column}' is the {role} of the plot, and {why}: a shape of this layer would be drawn without its colour, as if the value "
            "were missing", ", or ".join(ways))


def _ribbon_takes(lay, role: str, other: str) -> bool:
    """One ribbon (an area too) has one colour. A ribbon whose values are not at hand here is taken as one that would refuse."""
    if other in lay.geom.aes_params:   # the layer sets it itself: the mapping does not reach it
        return True
    return role in lay.data and "group" in lay.data and bool((lay.data.groupby(["PANEL", "group"])[role].nunique() <= 1).all())


def _no_such_colour_words(lay, layers, role: str, had: set) -> tuple:
    """A layer without a fill (or a colour). The other of the two is named only where it would be drawn."""
    from plotnine import geom_raster, geom_ribbon
    column, other = lay.mapping.get(role), "color" if role == "fill" else "fill"
    works = (other not in lay.mapping and (other in lay.geom.DEFAULT_AES or other in lay.geom.REQUIRED_AES)
             and _groups_holding(lay.data, role) >= had)   # the statistic keeps the column
    if works:   # the other name reaches every layer of the plot
        works = all(_ribbon_takes(each, role, other) for each in layers if isinstance(each.geom, geom_ribbon))
    if works and isinstance(lay.geom, geom_raster):
        works = not _holds_text(lay.data[role])
    fix = f"write {other} in the place of {role}, or {_only_takes_it_out(role)}" if works else _only_takes_it_out(role)
    return f"the column '{column}' is the {role} of the plot, and this layer has no {role}: nothing would show it", fix


def _present(column: pd.Series) -> np.ndarray:
    return column.notna().to_numpy()


def _finite(column) -> np.ndarray:
    return np.isfinite(pd.to_numeric(pd.Series(np.asarray(column)), errors="coerce").to_numpy(dtype=float, na_value=np.nan))


def _numbers(column) -> np.ndarray:
    return pd.to_numeric(pd.Series(np.asarray(column)), errors="coerce").to_numpy(dtype=float, na_value=np.nan)


def _kinds(values: np.ndarray) -> str:
    """'2 are 0, 1 is below 0': what the values without a place are, so that the user knows what to look for in the table."""
    infinite = np.isinf(values)
    counts = [(infinite, "infinite"), (values == 0, "0"), ((values < 0) & ~infinite, "below 0"), ((values > 0) & ~infinite, "above what this scale can hold")]
    return ", ".join(f"{found.sum():,} {'is' if found.sum() == 1 else 'are'} {word}" for found, word in counts if found.any())


# PROVISIONAL words. Every remedy that a sentence names is followed in test_every_remedy_works.py: a new one fails there until the test knows how to follow it.
_FILTER = ". To leave rows out on purpose, write a filter step before the plot"
_PLAIN = "use a plain axis for the stack"
_STEP = ("write a step before the plot (a filter that leaves these rows out, or a step that replaces the value). In Audit mode of HOME, an audit step that leaves "
         "these rows out lets the plot be drawn")


def _axis_of(ae: str) -> Optional[str]:
    return "y" if ae in ("lower", "middle", "upper") else ae if ae in "xy" else ae[0] if ae in _POSITIONS else None


def _scale_component(ae: str) -> str:
    return f"plotnine_scale_{_axis_of(ae) or ae}_continuous"


def _other_axis(ae: str, by_coordinate: bool = False) -> str:
    """coord_trans itself cannot take pseudo_log (plotnine 0.15.4 fails): the transformation goes in the scale."""
    return (f"write another scale in the recipe ({_scale_component(ae)}: `trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0)"
            + (" in the place of plotnine_coord_trans" if by_coordinate else ""))


def _place(scale_name: str, ae: str) -> str:
    axis = _axis_of(ae)
    return f"the {'' if scale_name == 'identity' else scale_name + ' '}" + (f"axis of {axis}" if axis else f"scale of {ae}")


def _named(lay, ae: str) -> str:
    mapped = lay.mapping.get(ae)
    return f"'{mapped}'" if isinstance(mapped, str) else ae


def _name_of(trans) -> str:
    return type(trans).__name__.removesuffix("_trans")


def _own_data(lay) -> bool:
    return isinstance(lay._data, pd.DataFrame)   # its values are written in the recipe (`annotate`, a reference line)


def _weighted_smooth(lay) -> bool:
    """The layer computes stat_smooth and reads a mapped weight (a weight written as a number of the layer is not in its data)."""
    from plotnine import stat_smooth
    return isinstance(lay.stat, stat_smooth) and "weight" in lay.data


def _lines_without_weight(data: pd.DataFrame, weights: np.ndarray) -> int:
    """How many groups (of each panel) plotnine would draw a line for, from rows of which fewer than 2 values of x have a weight above 0."""
    if not {"x", "y", "PANEL", "group"} <= set(data):
        return 0
    rows = data[["PANEL", "group", "x"]].assign(used=weights > 0)[_finite(data["x"]) & _finite(data["y"])]
    return sum(found["x"].nunique() >= 2 and found.loc[found["used"], "x"].nunique() < 2 for _, found in rows.groupby(["PANEL", "group"]))


def rows_without_weight(df: pd.DataFrame, mapping: dict, steps) -> list:
    """What to tell when a trend line is fitted without the rows whose weight is empty (or 0, for a straight line): one sentence for each kind of line."""
    column = mapping.get("weight")
    if column not in df:
        return []
    methods = {step.params.get("method") for step in steps if draws_smooth(step.name, step.params)}
    said = []
    empty = df[column].isna()
    unused = int((empty | (df[column] == 0)).sum())
    if methods & set(STRAIGHT_LINE) and unused:
        said.append(f"{unused:,} of {len(df):,} rows have no weight, or a weight of 0, in '{column}': the straight trend line is fitted without them. The "
                    "other layers of the plot still show these rows. The line is drawn over the whole x range of the rows, also where only rows without a "
                    "weight are.")
    if "loess" in methods and empty.any():
        said.append(f"{int(empty.sum()):,} of {len(df):,} rows have no weight in '{column}': the loess line is fitted without them and is drawn only over "
                    "the x values of the other rows. The other layers of the plot still show these rows.")
    return said


def _written_categories(scales):
    """The discrete scales for which the recipe writes a list of limits, with that list."""
    from plotnine.scales.scale_discrete import scale_discrete
    for scale in scales:
        if isinstance(scale, scale_discrete) and "identity" not in type(scale).__name__ and isinstance(scale.limits, (list, tuple)):
            yield scale, list(scale.limits)


def _not_named(values: pd.Series, limits: list):
    """Which of the values the limits do not name. No value is named only by an empty entry of the limits."""
    empty = values.isna().to_numpy()
    named = values.isin(limits).to_numpy() & ~empty
    if any(pd.api.types.is_scalar(one) and pd.isna(one) for one in limits):
        named |= empty
    return ~named


def _values_said(values: pd.Series) -> str:
    said = list(dict.fromkeys("no value" if pd.isna(value) else str(value) for value in values))
    return _first(said) if said != ["no value"] else "no value"


def outside_look_limits(df: pd.DataFrame, mappings: list, scales) -> list:
    """What to tell when the written limits of a colour, fill, shape or another look do not name every value: the axis places stay right,
    but the rows are drawn as a missing value or not at all. PROVISIONAL words."""
    said = []
    for scale, limits in _written_categories(scales):
        if scale.aesthetics[0] in ("x", "y"):
            continue
        for ae in scale.aesthetics:
            look = ae.replace("colour", "color")
            columns = [m[key] for m in mappings for key in m if key.replace("colour", "color") == look]
            for column in dict.fromkeys(c for c in columns if isinstance(c, str) and c in df.columns):
                out = _not_named(df[column], limits)
                if not out.any():
                    continue
                without = getattr(scale, "na_value", None)
                if look not in COLOUR_ROLES or without is None or str(without).lower() == "none":
                    drawn = "not drawn"
                else:
                    drawn = "drawn in the colour of a missing value (" + ("grey" if str(without).lower() == "#7f7f7f" else str(without)) + ")"
                count = int(out.sum())
                line = (f"{_rows(count, len(df))} of '{column}' ({_values_said(df[column][out])}) {'is' if count == 1 else 'are'} not in the limits "
                        f"written for {'colour' if look == 'color' else look}: {'it is' if count == 1 else 'they are'} {drawn}.")
                if line not in said:
                    said.append(line)
    return said


def brewer_type(name) -> Optional[str]:
    """The kind of a ColorBrewer palette ('seq', 'qual' or 'div'), None for a name that is none: plotnine finds a name only with its kind."""
    from mizani.palettes import brewer_pal
    for kind in ("seq", "qual", "div"):
        try:
            brewer_pal(kind, name)
        except (AttributeError, KeyError, ValueError):   # mizani says AttributeError for a name of another kind
            continue
        return kind
    return None


# A cell that is empty in the column of a look that plotnine cannot draw without a value (D-1972 reading, PROVISIONAL words): the look, the scale
# component that takes `na_value`, and a value that draws it rightly.
_NA_VALUES = {"size": "0.5", "shape": "x", "linetype": "dotted", "alpha": "0.3"}
_LOOK_WORDS = {"size": "size", "shape": "shape", "linetype": "line type", "alpha": "transparency", "color": "colour", "fill": "fill colour"}
COLOUR_LOOKS = ("color", "fill")   # an empty cell makes the draw fail only with an identity scale: the other scales have a colour for it
EMPTY_LOOKS = tuple(_NA_VALUES)
LINE_SHAPES = ("geom_boxplot", "geom_violin", "geom_crossbar")   # without a width they keep their fill and lose their lines, the median included


def _groups_of(df: pd.DataFrame, mapping: dict, empty: pd.Series) -> str:
    """'g: a, b', the groups (x, fill or colour) that the empty rows belong to; '' when none of them holds texts."""
    for key in ("x", "fill", "color"):
        column = mapping.get(key)
        if isinstance(column, str) and column in df.columns and _holds_text(df[column]):
            return f" ({column}: {_values_said(df[column][empty])})"
    return ""


def empty_look_words(df: pd.DataFrame, mapping: dict, look: str, identity: bool = False) -> tuple:
    """(what, fix) for a layer that cannot be drawn rightly because the column of `look` has no value in some rows. `identity`: the scale of the look takes
    the values as they are, and plotnine's identity scales do not use `na_value`, so it is not named. A recipe cannot give a layer a table of its own
    (`data`, see `parameters.LAYER_NOT_EXPOSED`), so the plot's table is the only one that can hold the empty cells."""
    column = mapping[look]
    empty = df[column].isna()
    kind = "continuous" if pd.api.types.is_numeric_dtype(df[column]) and look in ("size", "alpha") else "discrete"
    what = (f"the column '{column}' is the {_LOOK_WORDS[look]} of the figure, and it has no value in {_rows(int(empty.sum()), len(df))}"
            f"{_groups_of(df, mapping, empty)}: these shapes cannot be drawn correctly")
    if identity:
        way = f"the scale of {_LOOK_WORDS[look]} takes the values as they are (identity), so na_value does not fill them: fill"
    else:
        way = (f"write na_value in the scale of {_LOOK_WORDS[look]} (add the layer plotnine_scale_{look}_{kind} with na_value: {_NA_VALUES[look]}, "
               "or write na_value in the scale the recipe already has), or fill")
    fix = (f"{way} the empty cells of '{column}' in a step of the recipe, or fill them in your data file if they are empty there, "
           f"or take {look} out of the mapping of the plot")
    return what, fix


_NO_COLOUR = "#010203"   # stands for "the scale has no colour for this value" while a copy of the scale is asked; never drawn


def groups_without_a_colour(df: pd.DataFrame, mapping: dict, steps, scales, palette_name, palette_looks=frozenset(),
                            kept: Optional[dict] = None) -> list:
    """What to tell when a discrete colour or fill scale has no colour for some groups of the data (item 689): a palette or a list with fewer
    colours than groups, or a list by name that leaves a value out. plotnine draws those groups in the colour of a missing value without a word.
    The sentence names them as the legend does; nothing is written into the picture. PROVISIONAL words.

    Returns [(sentence, more)].

    A copy of the scale is trained with the column and asked for the colour of each value, so the answer is plotnine's own. A value outside the
    written `limits` of the scale is not judged here (its cause is the limits, not the number of colours).

    `palette_looks`: the looks ("fill", "color") whose scale the app added from `palette_name`; a scale of the plot's own layers is not named
    after the palette, which is not the list that is drawn.

    `kept`: {look: (colours by category, number of colours of the original)} of an audited figure that keeps the colours of the original
    (item 690, `kept_colours.py`): the copy of the scale is asked with those colours."""
    from plotnine.scales.scale_discrete import scale_discrete
    said = []
    for scale in scales:
        if not isinstance(scale, scale_discrete) or "identity" in type(scale).__name__:
            continue
        looks = dict.fromkeys(ae.replace("colour", "color") for ae in scale.aesthetics)
        for look in (ae for ae in looks if ae in ("fill", "color")):
            for column in _columns(look, mapping, steps):
                if column not in df.columns:
                    continue
                with warnings.catch_warnings():   # plotnine's own warnings go to the console only; ours says it to the user
                    warnings.simplefilter("ignore")
                    try:
                        sentence = _without_colour(df[column], scale, column, palette_name if look in palette_looks else None, look,
                                                   (kept or {}).get(look))
                    except Exception:   # noqa: BLE001 - a setting plotnine cannot use: it is refused when the plot is drawn, which names it
                        continue
                if sentence and sentence not in said:
                    said.append(sentence)
    return said


def _without_colour(values: pd.Series, scale, column: str, palette_name, look: str, kept: Optional[tuple] = None) -> Optional[tuple]:
    """(the sentence under the figure, with what a reader must know; what the recipe maker is told beside it) for one column on one scale; None when every value of the data has a colour."""
    trial = copy.deepcopy(scale)
    trial.na_value = _NO_COLOUR
    if kept is not None:
        trial.palette = lambda n: kept[0]
    trial.train(values)
    limits = [value for value in trial.final_limits if not pd.isna(value)]
    present = set(values.dropna())
    shown = [value for value in limits if value in present]
    if not shown:
        return None
    mapped = trial.map(pd.Series(shown, dtype=values.dtype))
    without = [value for value, colour in zip(shown, mapped) if str(colour).lower() == _NO_COLOUR]
    if not without:
        return None
    breaks = list(trial.get_breaks())
    labels = dict(zip(breaks, trial.get_labels(breaks) or []))
    names = ", ".join(_name_in_marks(labels.get(value, value)) for value in without[:5]) + (f" and {len(without) - 5:,} more" if len(without) > 5 else "")
    colours = None if kept is not None else trial.palette(len(limits))   # every place of the scale; `shown`: the groups the data has
    na = scale.na_value
    hidden = na is None or str(na).lower() == "none"
    colour = None if hidden else "grey" if str(na).lower() == "#7f7f7f" else str(na)
    first = "Not shown" if hidden else f"Shown in {colour}"
    groups = f"{len(shown)} group{'' if len(shown) == 1 else 's'} of the column {column}"
    more = []
    if isinstance(colours, dict):
        sentence = f"{first}, because the list of colours does not name them: {names} (no colour for {len(without)} of {groups})."
    else:
        have = kept[1] if kept is not None else sum(colour is not None for colour in list(colours)[:len(limits)])
        counted = f"{have} colour{'' if have == 1 else 's'}"
        if kept is not None:    # the groups left out are those the original figure had no colour for
            sentence = f"{first}, because the list of colours of the original figure is too short: {names} (column {column})."
            more.append(f"The list has {counted}.")
        elif have < len(shown):
            sentence = f"{first}, because the list of colours is too short: {names} ({counted} for {groups})."
        else:   # values that no row holds take colours too: the groups alone would not explain it
            sentence = (f"{first}, because the list of colours is too short: {names} "
                        f"({counted} for {len(limits)} values of the column {column}, {len(shown)} of them in the data).")
    if palette_name and type(scale).__name__.endswith(("_manual", "_brewer")):
        more.append(f"The colours are those of the palette '{palette_name}'.")
    if not hidden:      # said under the figure, so that the report and the notes file hold it too: the reader would take every mark of this colour for one of the named groups
        if values.isna().any():
            apart = ("colour does not tell them from this group" if len(without) == 1
                     else "colour does not tell these groups apart, nor tell them from the rows with no value")
            sentence += f" The rows with no value in the column {column} are {colour} too: {apart}."
        else:
            sentence += (f" {colour.capitalize()} is also the colour of a missing value"
                         + ("." if len(without) == 1 else ", and colour does not tell these groups apart."))
    return sentence, " ".join(more)


def _name_in_marks(value, width: int = 60) -> str:
    """A name in quotation marks, a long one shortened. `repr` takes the other marks for a name with an apostrophe, so two names never run together."""
    text = str(value)
    return repr(text if len(text) <= width else text[:width - 3] + "...")
def weigh_the_trend_line(lay) -> None:
    """Makes one smooth layer of one plot use its mapped weight as it is told to the user; the library is not changed.

    plotnine 0.15.4 looks for a column `weights` in a straight line without a formula, and ignores the weight: with the formula of that same line it uses
    it. A weight of 0 becomes empty there, so that the row counts neither in the fit nor in the band. loess stops at an empty weight: such rows are taken out."""
    if not _weighted_smooth(lay):
        return
    method = lay.stat.params["method"]
    if method in STRAIGHT_LINE:
        if not lay.stat.params["formula"]:
            lay.stat.params = {**lay.stat.params, "formula": STRAIGHT_LINE_FORMULA}
        if (lay.data["weight"] == 0).any():
            lay.data = lay.data.assign(weight=lay.data["weight"].astype(float).mask(lay.data["weight"] == 0))
    elif method == "loess" and lay.data["weight"].isna().any():
        lay.data = lay.data[lay.data["weight"].notna()]


def _kind_of(column: pd.Series) -> str:
    if isinstance(column.dtype, pd.CategoricalDtype):
        return "categories"
    return "dates or times" if column.dtype.kind in "mM" else "text"


def _in_a_line(data: pd.DataFrame) -> np.ndarray:
    """The rows of the groups (of each panel) that plotnine draws a line for: at least 2 values of x. A group with one row gets no line and no band."""
    if not {"x", "y", "PANEL", "group"} <= set(data):
        return np.zeros(len(data), dtype=bool)
    usable = _finite(data["x"]) & _finite(data["y"])
    values = data["x"].where(usable).groupby([data["PANEL"], data["group"]]).transform("nunique")
    return usable & (values >= 2).to_numpy()


def _draws_without_a_band(rows, arguments: dict) -> bool:
    """Whether skmisc fits these rows when no band is asked. Tried, not counted: with x in even steps it often fails at the smallest number.

    Without a band no run without end was seen (measured 2026-12-25, rows from the smallest number up).
    """
    from skmisc.loess import loess
    x = _numbers(rows["x"])
    try:
        model = loess(x, _numbers(rows["y"]), _numbers(rows["weight"]) if "weight" in rows else None, **arguments)
        model.fit()
        model.predict(np.linspace(x.min(), x.max(), 80), stderror=False)
    except ValueError:
        return False
    return True


def refuse_too_few_for_loess(lay, index: int) -> None:
    """Refuse a loess curve that skmisc 0.5.3 would never finish, or that would end the whole app, before it is asked to fit (RAN 2026-12-25).

    A group with a line (2 or more values of x) needs, with `span` the share of the rows and `degree` the curve (2 unless written):
    - with a band (`se: true`), (degree + 4) / span rows: 8 by default. With fewer, the calculation of the band ran without end with some data
      (and drew with other data, so the number of rows is the only thing that can be judged beforehand);
    - without a band, (degree + 2) / span rows: 6 by default. With fewer, skmisc stops, and with no row in a neighbourhood it ends the program.
    Rows are counted after those without x or y are left out; with a weight and a band, those with a weight above 0."""
    from plotnine import stat_smooth
    if not isinstance(lay.stat, stat_smooth) or not {"x", "y", "PANEL", "group"} <= set(lay.data):
        return
    params = lay.stat.params
    data = lay.data[_finite(lay.data["x"]) & _finite(lay.data["y"])]
    if not len(data):
        return
    method = params["method"]
    if method == "auto":   # the choice of stat_smooth.setup_params, made here before it is made there
        method = "loess" if data["group"].value_counts().max() < 1000 else "glm"
    if method != "loess":
        return
    arguments = params["method_args"]
    span, degree, band = min(float(arguments.get("span", params["span"])), 1.0), int(arguments.get("degree", 2)), bool(params["se"])
    if span <= 0:
        return   # skmisc refuses it
    without_band = int(np.ceil((degree + 2) / span - 1e-9))
    needed = int(np.ceil((degree + 4) / span - 1e-9)) if band else without_band
    weighted = band and "weight" in data
    used = data[[name for name in ("PANEL", "group", "x", "y", "weight") if name in data]].assign(used=_numbers(data["weight"]) > 0 if weighted else True)
    groups = [rows for _, rows in used.groupby(["PANEL", "group"]) if rows["x"].nunique() >= 2]
    counts = [int(rows["used"].sum()) for rows in groups]
    small = [rows for rows in groups if rows["used"].sum() < needed]
    few = [int(rows["used"].sum()) for rows in small]
    if not few:
        return
    column = lay.mapping.get("weight") or "weight"
    rows = f"rows with a weight above 0 in '{column}'" if weighted else "rows"
    what = (f"{len(few):,} of the {len(counts):,} groups of the trend line have fewer than {needed} {rows} (the smallest has {min(few):,}): too few for a "
            f"smooth curve (loess{', which the method auto chooses below 1,000 rows' if params['method'] == 'auto' else ''})"
            + (" and its band, and the calculation could run without end" if band else ""))
    ways = []
    fit = {**arguments, "span": float(arguments.get("span", params["span"]))}
    if band and min(few) >= without_band and all(_draws_without_a_band(rows, fit) for rows in small):
        ways.append("write se: false in this layer: the line is then drawn without a band, and no group of the layer has one")
    if not (weighted and min(few) <= 2):   # a straight line has no band for 2 weighted rows either
        ways.append("write method: lm (a straight line" + (", and take method_args out of this layer" if arguments else "") + ")")
    if weighted:
        ways.append("give more rows a weight")
    ways.append("make the groups larger (" + ("take the colour, facet or group that splits them out of the plot, or " if len(counts) > 1 else "") + "show more rows)")
    raise FalsePlot(what, ", ".join(ways[:-1]) + ", or " * (len(ways) > 1) + ways[-1], layer_index=index)


def _groups_without_a_band(lay, weights: np.ndarray) -> int:
    """How many groups (of each panel) that get a line have no more rows with a weight above 0 than the straight line (or the written formula) has
    numbers to fit."""
    from patsy import dmatrices
    data = lay.data
    if not {"x", "y", "PANEL", "group"} <= set(data):
        return 0
    formula = lay.stat.params["formula"] or STRAIGHT_LINE_FORMULA
    count = 0
    for _, rows in data[(weights > 0) & _in_a_line(data)].groupby(["PANEL", "group"]):
        try:
            _, design = dmatrices(formula, rows, eval_env=lay.stat.environment.to_patsy_env())
        except Exception:   # noqa: BLE001 - a formula that cannot be read is refused by plotnine, in the next step
            return 0
        count += len(design) <= np.linalg.matrix_rank(np.asarray(design))
    return count


class _NoPlace:
    """The values of one layer that a scale has no place for, column by column. `by_coordinate`: it is the transformation of plotnine_coord_trans and not of a scale."""

    def __init__(self, index: int, lay, by_coordinate: bool = False):
        self.index, self.lay, self.by_coordinate, self.clauses, self.infinite, self.ae, self.stack, self.from_0 = index, lay, by_coordinate, [], False, None, False, False

    def look(self, ae: str, before: pd.Series, after, trans) -> None:
        bad = _present(before) & ~_finite(after)
        if not bad.any():
            return
        values = _numbers(before)[bad]
        if _own_data(self.lay) and np.isinf(_numbers(after)[bad]).all() and np.isinf(values).all():
            return
        self.infinite |= bool(np.isinf(values).any())
        self.ae = self.ae or ae
        if ae == "y":
            self.stack |= not _keeps_lengths(trans) and _pieces(self.lay, _numbers(before)) is not None
            self.from_0 |= self.by_coordinate and _is_length(self.lay) and not np.isfinite(trans.transform(np.array([0.0]))).all()   # each bar starts at 0
        who = "the recipe writes a value for" if _own_data(self.lay) else f"{bad.sum():,} of {len(before):,} rows hold a value in"
        self.clauses.append(f"{who} {_named(self.lay, ae)} that {_place(_name_of(trans), ae)} has no place for ({_kinds(values)})")

    def refuse(self) -> None:
        if not self.clauses:
            return
        what, other = "; ".join(self.clauses), _other_axis(self.ae, self.by_coordinate) if self.clauses else ""
        if _own_data(self.lay):
            raise FalsePlot(what, "write another value in this layer" + ("" if self.infinite else ", or " + other), layer_index=self.index)
        if self.infinite:   # no axis holds it
            fix = "look where the infinite value comes from (a division by 0?), and " + _STEP + (f". Then {_PLAIN}: this axis does not keep its lengths" if self.stack else "")
        elif self.stack:
            fix = f"{_PLAIN}: an axis with a logarithm, a square root or `pseudo_log` does not keep the lengths of its pieces"
        else:
            fix = other if self.from_0 else f"{other}, or {_STEP}"
        raise FalsePlot(what, fix, layer_index=self.index)


def _calculates(lay, ae: str) -> bool:
    """The statistic of the layer makes the values of this aesthetic; they are not in the table."""
    from plotnine import aes
    return ae in aes(**lay.stat.DEFAULT_AES)._calculated | lay.mapping._calculated


def _calculated_shape(lay) -> Optional[str]:
    """What the statistic of the layer calculates from many rows, in words; None when each row keeps its own mark."""
    name = type(lay.stat).__name__
    return None if name in ONE_MARK_FOR_A_ROW else CALCULATED.get(name, f"what {name} calculates")


def _shape(lay) -> Optional[str]:
    name = type(lay.geom).__name__
    return ONE_PIECE.get(name) or MARKS.get(name)


def _keeps_lengths(trans) -> bool:
    """A piece of a stack has the same length wherever it sits: true on a plain or reversed axis, not with a logarithm or a square root."""
    low, middle, high = trans.transform(np.array([0.1, 0.2, 0.3]))
    return bool(np.isclose(middle - low, high - middle))


def _is_length(lay) -> bool:
    """A bar or an area: it is as long as its value (geom_area is a geom_ribbon, geom_density a geom_area)."""
    from plotnine import geom_ribbon
    return _is_bar(lay) or isinstance(lay.geom, geom_ribbon)


def _pieces(lay, values: np.ndarray) -> Optional[bool]:
    """Two pieces of the layer lie on one another: None when not, else whether some rows of ONE colour share a place too. `values`: the y of the table.

    What is above 0 is stacked upwards and what is below 0 downwards; a piece of 0 has no length. Rows of one group that look the same are one bar with the right total."""
    from plotnine import position_stack   # position_fill is one too
    if not isinstance(lay.position, position_stack) or not _is_length(lay) or not {"x", "PANEL"} <= set(lay.data):
        return None
    looks = [ae for ae in ("group", "fill", "color", "alpha", "linetype") if ae in lay.data]
    rows = lay.data[["PANEL", "x", *looks]].assign(side=np.sign(values))[np.isfinite(values) & (values != 0)]
    pieces = rows.drop_duplicates()
    return len(pieces) < len(rows) if pieces.duplicated(["PANEL", "x", "side"]).any() else None


def _instead_of_a_stack(lay, several_rows: bool, from_0: bool) -> str:
    """What draws the same numbers: an area cannot be drawn side by side, and a number that a statistic makes is in no column for a point or a line."""
    given = not _calculates(lay, "y")
    ways = [] if from_0 or not _is_bar(lay) else ["draw them side by side (`position: dodge` in the layer)"]
    line = "draw a line for each group (plotnine_geom_line" + (", with `color` in the place of `fill`)" if lay.mapping.get("fill") is not None else ")")
    ways += [] if not given else ["draw points"] if _is_bar(lay) else [line]
    first = "" if not several_rows or not given else ". For another figure than the plain stack, first add up the rows of one colour in a step: several of them share one place"
    return ", ".join([*ways, f"or {_PLAIN}" if ways else _PLAIN]) + first


def _padding(lay, ae: str) -> np.ndarray:
    """The two ends that an ECDF adds, at minus and plus infinity: they carry its line to the edges of the picture and are no values."""
    from plotnine import stat_ecdf
    if not isinstance(lay.stat, stat_ecdf) or "x" not in lay.data:
        return np.zeros(len(lay.data), dtype=bool)
    return np.isinf(_numbers(lay.data["x"]))


def _is_bar(lay) -> bool:
    from plotnine import geom_bar   # geom_col and geom_histogram are geom_bar too
    return isinstance(lay.geom, geom_bar)


def _continuous(scales, data: pd.DataFrame) -> Iterator[tuple]:
    for scale in scales:
        if _is_number_scale(scale):
            for ae in scale.aesthetics:
                if ae in data:
                    yield scale, ae


class Watch:
    """What the layers hold after each step of plotnine, kept until the next step can be compared with it."""

    def __init__(self, coordinate=None):
        self.coordinate = coordinate
        self.table: dict = {}    # layer index -> the position columns before the statistic: the values of the table
        self.placed: dict = {}   # layer index -> the position columns of a layer with bars or another shape, on their axes and before any limit
        self.ends: dict = {}     # layer index -> the ends of each bar or shape, before the limits
        self.coloured: dict = {}   # layer index -> {color or fill: the shapes that hold a value of it before the statistic}
        self.texts: set = set()    # (layer index, color or fill) that holds texts

    # --- a weight that a trend line would ignore, or cannot be fitted with
    @staticmethod
    def ignored_weight(layers) -> None:
        from plotnine import stat_quantile
        weighted = [(index, lay) for index, lay in enumerate(layers) if lay.mapping.get("weight") is not None]
        for found, what, fix in ignored_weights([type(lay.stat).__name__.split("_", 1)[1] for _, lay in weighted],
                                                weighted[0][1].mapping["weight"] if weighted else None):
            raise FalsePlot(what, fix, layer_index=weighted[found][0])
        for index, lay in enumerate(layers):
            column = lay.mapping.get("weight")
            if isinstance(lay.stat, stat_quantile) and column is not None:
                raise FalsePlot(*quantile_weight_words(column), layer_index=index)
            if not _weighted_smooth(lay):
                continue
            method, column = lay.stat.params["method"], column or "weight"
            if not pd.api.types.is_numeric_dtype(lay.data["weight"]):
                raise FalsePlot(f"the weight '{column}' holds {_kind_of(lay.data['weight'])}, not numbers: a weight is one number for each row",
                                "map a column of numbers as weight, or take weight out of the mapping of the plot", layer_index=index)
            words = ignored_weight_words(method, column)
            if words:
                raise FalsePlot(*words, layer_index=index)
            if method not in USES_WEIGHT:
                continue   # a method that plotnine does not know: it refuses it
            weights = _numbers(lay.data["weight"])
            bad = (weights < 0) | np.isinf(weights)
            if bad.any():   # plotnine stops too, and names the formula or the method as the fault
                raise FalsePlot(f"{bad.sum():,} of {len(weights):,} rows hold a weight in '{column}' that is below 0 or infinite: a trend line cannot be fitted with it",
                                _STEP, layer_index=index)
            zero = int(((weights == 0) & _in_a_line(lay.data)).sum())
            if method == "loess" and zero and lay.stat.params["se"]:
                raise FalsePlot(f"{zero:,} of {len(weights):,} rows hold a weight of 0 in '{column}': the loess line loses its band with it, and leaving these "
                                "rows out would give another line", "write method: lm (a straight line), or write se: false in this layer: the line is then "
                                f"drawn without a band, and no group of the layer has one, or {_STEP}", layer_index=index)
            unfitted = _lines_without_weight(lay.data, weights)
            if unfitted:   # plotnine stops with an unreadable error when all are empty
                raise FalsePlot(f"{unfitted:,} of the groups of the trend line have fewer than 2 values of x with a weight above 0 in '{column}' (the others are 0 "
                                "or empty): no line can be fitted there, and plotnine would draw a wrong one or stop", _STEP, layer_index=index)
            if method in STRAIGHT_LINE and lay.stat.params["se"]:
                bare = _groups_without_a_band(lay, weights)
                if bare:
                    raise FalsePlot(f"{bare:,} of the groups of the trend line have no more rows with a weight above 0 in '{column}' than the line has numbers "
                                    "to fit (2 for a straight line): no band can be calculated", "write se: false in this layer: the line is then drawn "
                                    "without a band", layer_index=index)

    # --- values that a scale has no place for
    @staticmethod
    def written_ends(scales) -> None:
        for scale in scales:
            bad = without_a_place(scale)
            if bad:
                ae, trans = scale.aesthetics[0], _name_of(scale._trans)
                known = [_shown(value) for value in bad if np.isfinite(value)]
                raise FalsePlot(f"the recipe writes {'the limit ' + ' and '.join(known) if known else 'a limit'} for {ae}, and {_place(trans, ae)} has no place for it",
                                "write a limit that this axis can hold" + (", above 0," if trans.startswith("log") else "") + " or `null` for an end that follows the data",
                                asked_by=lambda name, params, ae=ae: _writes_limits(name, params, ae))

    def transform(self, layers, scales, transform) -> None:
        before = [{ae: lay.data[ae].copy() for _, ae in _continuous(scales, lay.data)} for lay in layers]
        self.coloured = {index: {role: _groups_holding(lay.data, role) for role in COLOUR_ROLES if role in lay.mapping}
                         for index, lay in enumerate(layers)}
        self.texts = {(index, role) for index, lay in enumerate(layers) for role in COLOUR_ROLES if role in lay.data and _holds_text(lay.data[role])}
        self.outside_limits(layers, scales)
        transform()
        for index, (lay, columns) in enumerate(zip(layers, before)):
            found = _NoPlace(index, lay)
            for scale, ae in _continuous(scales, lay.data):
                found.look(ae, columns[ae], lay.data[ae], scale._trans)
            found.refuse()
            if _is_bar(lay) or _shape(lay) or _calculated_shape(lay):
                self.placed[index] = lay.data[[ae for ae in lay.data if ae in _POSITIONS]].copy()

    @staticmethod
    def outside_limits(layers, scales) -> None:
        """A value that the written limits of a discrete x or y do not name: plotnine gives it the place with the number of rows as its number,
        so it is drawn at the place of another value (on top of its bar), or not at all. Which of the two depends only on how many rows there are."""
        for scale, limits in _written_categories(scales):
            axis = scale.aesthetics[0]
            if axis not in ("x", "y"):
                continue
            for index, lay in enumerate(layers):
                for ae in (ae for ae in scale.aesthetics if ae in lay.data):
                    values = lay.data[ae]
                    if values.dtype.kind in "iuf":
                        # A column of numbers is not placed by the list: each number stands at the place with that number. A layer with its own
                        # positions (a reference line, `annotate`) does not take the mapping of the plot and writes places on purpose.
                        if ae == axis and lay.inherit_aes and isinstance(lay.mapping.get(ae), str):
                            raise FalsePlot(f"the limits written for {axis} ({_first(limits)}) name categories, and the column '{lay.mapping[ae]}' holds numbers: "
                                            "plotnine would put each number at the place with that number, under the name of another value",
                                            f"make the column text, or ordered categories, in a step of the recipe, or take out what writes the limits (the layer "
                                            f"plotnine_scale_{axis}_discrete, or {axis} in plotnine_lims)",
                                            asked_by=lambda name, params, axis=axis: _writes_limits(name, params, axis))
                        continue
                    if values.dtype.kind not in "ObUS":
                        continue
                    out = _not_named(values, limits)
                    if not out.any():
                        continue
                    column = lay.mapping.get(ae)
                    rows = f"{_rows(int(out.sum()), len(values))} of " + (f"'{column}'" if isinstance(column, str) else f"the values of {ae}")
                    raise FalsePlot(f"the limits written for {axis} ({_first(limits)}) leave out {rows} ({_values_said(values[out])}): plotnine would "
                                    "draw them at the place of another value, on top of what is there, or not at all",
                                    f"name every category in the limits of {axis}, or take them out of the recipe"
                                    + (_FILTER if out.sum() < len(values) else ""), asked_by=lambda name, params, axis=axis: _writes_limits(name, params, axis))

    def computed(self, layers, scales) -> None:
        """After the statistics: a count of 0 on a log axis is a line to the edge. A bar of 0 is no bar."""
        for index, lay in enumerate(layers):
            for scale, ae in _continuous(scales, lay.data):
                if not _calculates(lay, ae) or (_is_bar(lay) and ae in ("x", "y")):
                    continue
                endless = np.isinf(_numbers(lay.data[ae])) & ~_padding(lay, ae)
                if endless.any():
                    raise FalsePlot(f"{endless.sum():,} of {len(lay.data):,} values that the statistic calculates for {ae} are 0 or infinite, and "
                                    f"{_place(_name_of(scale._trans), ae)} has no place for them",
                                    _PLAIN if ae == "y" and _pieces(lay, _numbers(scale._trans.inverse(_numbers(lay.data["y"])))) is not None else _other_axis(ae), layer_index=index)
        self.lost_colour(layers)

    # --- a column written as colour or fill that the figure would not show (FOR_EVE item 559)
    def lost_colour(self, layers) -> None:
        """Judged from what the statistic left in each layer. A layer that loses the colour of all its shapes is fine when another layer shows it (points under
        one trend line); shapes of which only some lose it are not: they are read as missing values."""
        from plotnine import geom_blank, geom_smooth
        for role in COLOUR_ROLES:
            shown, lost = False, None
            for index, lay in enumerate(layers):
                had = self.coloured.get(index, {}).get(role)
                if not had or isinstance(lay.geom, geom_blank) or not len(lay.data):
                    continue
                column = lay.mapping.get(role)
                bandless = role == "fill" and isinstance(lay.geom, geom_smooth) and not lay.stat.params.get("se")   # only the band takes the fill
                if bandless or (role not in lay.geom.DEFAULT_AES and role not in lay.geom.REQUIRED_AES):
                    lost = lost or (index, _no_such_colour_words(lay, layers, role, had))
                    continue
                if role in lay.stat.DEFAULT_AES and role not in lay.mapping._calculated:   # plotnine puts its own count in the column's place
                    raise FalsePlot(f"this layer colours by a count or a density of rows that it calculates itself, and the legend would name it '{column}'",
                                    f"take {role} out of the mapping of the plot", layer_index=index)
                held = _groups_holding(lay.data, role)
                missing = had if role not in lay.data else (set(zip(lay.data["PANEL"], lay.data["group"])) & had) - held
                if not missing:
                    shown = True
                elif held:
                    raise FalsePlot(*_lost_shape_words(lay, role, (index, role) in self.texts), layer_index=index)
                else:
                    lost = lost or (index, _lost_shape_words(lay, role, (index, role) in self.texts))
            if lost and not shown:
                raise FalsePlot(*lost[1], layer_index=lost[0])

    def widths(self, layers, table: pd.DataFrame, scales=()) -> None:
        """A box, violin or crossbar with no value of the size has no lines: a dark block without its median reads as a result."""
        for index, lay in enumerate(layers):
            column = lay.mapping.get("size")
            if not (isinstance(column, str) and column in table.columns and "size" in lay.data):
                continue
            if type(lay.geom).__name__ not in LINE_SHAPES:
                continue
            drawn = lay.data[[ae for ae in lay.geom.REQUIRED_AES if ae in lay.data]].notna().all(axis=1)   # a row without its place draws nothing with any size
            if not lay.data.loc[drawn, "size"].isna().any():
                continue
            if table[column].isna().any():
                identity = any("identity" in type(scale).__name__ and "size" in scale.aesthetics for scale in scales)
                raise FalsePlot(*empty_look_words(table, dict(lay.mapping), "size", identity), layer_index=index, empty_look="size")
            raise FalsePlot(f"the scale of size gives no size to some values of '{column}': these shapes cannot be drawn correctly",
                            "name every value in the scale of size, or take size out of the mapping of the plot", layer_index=index)

    def coordinates(self, plot) -> None:
        """`coord_trans` transforms the finished picture, the start of every bar at 0 included: one value without a place empties the whole panel."""
        from plotnine import coord_trans
        if not isinstance(plot.coordinates, coord_trans):
            return
        for index, lay in enumerate(plot.layers):
            found, table = _NoPlace(index, lay, by_coordinate=True), self.table.get(index, lay.data)
            for scale, trans in ((plot.layout.panel_scales_x[0], plot.coordinates.trans_x), (plot.layout.panel_scales_y[0], plot.coordinates.trans_y)):
                for ae in scale.aesthetics:
                    if ae in lay.mapping and ae in table:
                        found.look(ae, table[ae], trans.transform(table[ae]), trans)
                if found.clauses:
                    continue
                for ae in scale.aesthetics:
                    if ae not in lay.data:
                        continue
                    bad = _finite(lay.data[ae]) & ~_finite(trans.transform(lay.data[ae]))   # already infinite (the ends of an ECDF): no value
                    if not bad.any():
                        continue
                    where = f"{_place(_name_of(trans), ae)} (plotnine_coord_trans)"
                    if ae in _BAR_EDGES or not _calculates(lay, ae):
                        raise FalsePlot(f"the shapes of this layer {'start at' if ae in _BAR_EDGES else 'reach'} {_shown(_numbers(lay.data[ae])[bad][0])}, and {where} has no place for it: the picture would be empty",
                                        f"write `trans` in the scale of the axis ({_scale_component(ae)}) and not in plotnine_coord_trans"
                                        + (": the statistic is then calculated from the transformed values" if _calculated_shape(lay) else ", or draw points"), layer_index=index)
                    raise FalsePlot(f"{bad.sum():,} of {len(bad):,} values that the statistic calculates for {ae} have no place on {where}", _other_axis(ae, by_coordinate=True), layer_index=index)
            found.refuse()

    # --- rows and bars that the limits leave out
    def cut_before_the_statistic(self, layers, layout) -> None:
        self.table = {index: lay.data[[ae for ae in lay.data if ae in _POSITIONS]].copy() for index, lay in enumerate(layers)}
        for index, columns in self.placed.items():
            lay = layers[index]
            shape, bars = _calculated_shape(lay), _is_bar(lay)
            reads = lay.stat.REQUIRED_AES | lay.stat.NON_MISSING_AES | ({"y"} if type(lay.stat).__name__ == "stat_density_2d" else set())   # it needs y and does not say so
            needed = [ae for ae in columns if bars or (ae in reads if shape else ae in lay.geom.REQUIRED_AES)]
            used = columns[needed].notna().all(axis=1).to_numpy()   # a row with an empty cell is not in the calculation anyway
            for loss in _Loss.of_each_axis(lay, needed, columns, lay.data, used | bars, len(columns), layout):
                if shape and not (bars and type(lay.stat).__name__ in ("stat_count", "stat_bin")):
                    self._refuse_shape(shape, loss)
                if bars:
                    self._refuse_bars(loss, "row", "the bars do not show them")
                self._refuse_cut(loss, rows=True)

    def stacked(self, layers, scales) -> None:
        """Before the pieces are put on one another: two of them in one place, on an axis where their lengths cannot be compared."""
        from plotnine import coord_trans
        for index, lay in enumerate(layers):
            if "y" not in lay.data:
                continue
            kinds = [scale._trans for scale, ae in _continuous(scales, lay.data) if ae == "y"]
            values = _numbers(lay.data["y"])
            several = _pieces(lay, kinds[0].inverse(values) if kinds else values)
            if several is None:
                continue
            by_coordinate = [self.coordinate.trans_y] if isinstance(self.coordinate, coord_trans) else []
            for trans in kinds + by_coordinate:
                if not _keeps_lengths(trans):
                    from_0 = any(not np.isfinite(one.transform(np.array([0.0]))).all() for one in by_coordinate)   # a bar starts at 0, which this coordinate has no place for
                    raise FalsePlot(f"this layer stacks its pieces, and a stack adds up lengths, which {_place(_name_of(trans), 'y')} does not keep: two pieces of the same value would get "
                                    "different lengths", _instead_of_a_stack(lay, several, from_0), layer_index=index)

    def edges(self, layers) -> None:
        for index in self.placed:
            lay = layers[index]
            if _is_bar(lay) and set(_BAR_EDGES) <= set(lay.data):
                self.ends[index] = lay.data[list(_BAR_EDGES)].copy()
            elif _shape(lay):
                line = {"y"} if type(lay.geom).__name__ == "geom_smooth" else set()   # its line is a line: only the band has a size
                self.ends[index] = lay.data[[ae for ae in lay.data if ae in _POSITIONS - line]].copy()

    def cut_after_the_statistic(self, layers, layout) -> None:
        for index, before in self.ends.items():
            after, lay = layers[index].data, layers[index]
            if not _is_bar(lay):
                for loss in _Loss.of_each_axis(lay, list(before), before, after, True, len(before), layout):
                    self._refuse_cut(loss, rows=False)
                continue
            holds = _present(before["ymin"]) & _present(before["ymax"]) & (before["ymin"] != before["ymax"]).to_numpy()
            for loss in _Loss.of_each_axis(lay, _BAR_EDGES, before, after, holds, int(holds.sum()), layout):
                self._refuse_bars(loss, "bar", "plotnine does not draw a bar that is not wholly inside: it would read as 0")

    def _zoom(self, axis: str, reversed_axis: bool) -> str:
        """The zoom that the coordinate of THIS plot can do; a second coordinate would take its place, and turn a flipped plot back. '' when it has none."""
        from plotnine import coord_fixed, coord_flip, coord_trans
        ends, coordinate = f"`{axis}lim`" + (" written from high to low" if reversed_axis else ""), self.coordinate
        if isinstance(coordinate, coord_trans):   # plotnine 0.15.4 shows another part of the axis, or none, when the coordinate or the scale transforms it or holds dates
            return ""
        if isinstance(coordinate, coord_flip):
            where = f"{ends} in plotnine_coord_flip, the coordinate of this plot"
        elif isinstance(coordinate, coord_fixed):
            where = f"{ends} in the coordinate of this plot, plotnine_coord_fixed or plotnine_coord_equal"
        else:
            where = f"plotnine_coord_cartesian with {ends}"
        return f"To show only a part, use a zoom ({where}), which "

    def _follow_the_data(self, loss: "_Loss", zoom_does: str, filter_step: bool = True) -> str:
        """`zoom_does`: what a zoom would leave as it is; "" names no zoom (a zoom cuts a bar without a sign)."""
        axis = loss.axis
        if not loss.numbers:
            fix = f"name every category in the limits of {axis}, or take them out of the recipe"
        else:
            zoom = self._zoom(axis, loss.is_reversed()) if zoom_does else ""
            fix = (f"write `{loss.free_end()}` as the limits of {axis}: that end of the axis then follows the data" if loss.by_rounding and loss.free_end()
                   else f"take the limits of {axis} out of the recipe, so that the axis follows the data") + (f". {zoom}{zoom_does}" if zoom else "")
        return fix + (_FILTER if filter_step and not loss.by_rounding and loss.count < loss.of else "")   # all of them are cut (a bar that starts at 0): no filter helps

    def _refuse_shape(self, shape: str, loss: "_Loss") -> None:
        raise FalsePlot(f"the limits written for {loss.axis} ({_ends(loss.scale)}) leave out {_rows(loss.count, loss.of)} of {loss.where()}, and {shape} would be "
                        "calculated without them" + (": the plot would show a number that is not the number of the data" if loss.numbers else ""),
                        self._follow_the_data(loss, "changes no number"), asked_by=lambda name, params: _writes_limits(name, params, loss.axis))

    def _refuse_cut(self, loss: "_Loss", *, rows: bool) -> None:
        """`rows`: rows of the table are past the limits; else an end that plotnine made (the side of a tile, the top of a stack, a point of a curve) is."""
        lay, name = loss.lay, type(loss.lay.geom).__name__
        if name in ONE_PIECE:
            what = (f"leave out {_rows(loss.count, loss.of)} of {loss.where()}, and" if rows else f"cut what lies {loss.where(named=False)}:") + f" {ONE_PIECE[name]} would not be whole"
        else:
            mark = MARKS[name]
            what = (f"leave out {_rows(loss.count, loss.of)} ({loss.where(brackets=False)})" if rows else
                    f"cut {_rows(loss.count, loss.of, mark)} ({loss.where(named=False)})") + f": plotnine does not draw {'an' if mark[0] in 'aeiou' else 'a'} {mark} whole when one of its ends is past a limit"
        raise FalsePlot(f"the limits written for {loss.axis} ({_ends(loss.scale)}) {what}", self._follow_the_data(loss, "takes nothing away", filter_step=rows or not _calculated_shape(lay)),
                        asked_by=lambda name, params: _writes_limits(name, params, loss.axis))

    def _refuse_bars(self, loss: "_Loss", one: str, so: str) -> None:
        if not loss.numbers or loss.by_rounding and loss.free_end():
            fix = self._follow_the_data(loss, "")
        else:
            free = loss.free_end()
            fix = (f"take the limits of {loss.axis} out of the recipe, so that the axis follows the data, or write limits that hold every bar"
                   + (f" (`{free}`: that end follows the data)" if free else "") + (_FILTER if loss.count < loss.of else ""))
        raise FalsePlot(f"the limits written for {loss.axis} ({_ends(loss.scale)}) leave out {_rows(loss.count, loss.of, one)} ({loss.where(named=False)}), and {so}", fix,
                        asked_by=lambda name, params: _writes_limits(name, params, loss.axis))


class _Loss:
    """What the limits of one axis took from one layer: how many rows or shapes, both ends together, and where they were."""

    def __init__(self, lay, axis: str, count: int, of: int, layout, outside: dict):
        self.lay, self.axis, self.count, self.of, self.outside = lay, axis, count, of, outside   # outside: {aesthetic: its values that are past a limit}
        self.scale = getattr(layout, f"panel_scales_{axis}")[0]
        self.numbers = _is_number_scale(self.scale)
        self.by_rounding = self.numbers and self._is_a_hair()

    @classmethod
    def of_each_axis(cls, lay, aesthetics, before: pd.DataFrame, after: pd.DataFrame, among, of: int, layout) -> Iterator["_Loss"]:
        """`among`: the rows that count. A value that is in `before` and not in `after` is past a limit."""
        for axis in "yx":
            gone = {ae: _present(before[ae]) & ~_present(after[ae]) & among for ae in aesthetics if _axis_of(ae) == axis}
            gone = {ae: found for ae, found in gone.items() if found.any()}
            if gone:
                yield cls(lay, axis, int(np.logical_or.reduce(list(gone.values())).sum()), of, layout, {ae: before.loc[found, ae] for ae, found in gone.items()})

    def _all(self) -> np.ndarray:
        found = _numbers(pd.concat(list(self.outside.values())))
        return found[np.isfinite(found)]

    def _sides(self) -> tuple:
        """(some are below the lower limit, some are above the upper one), on the transformed axis."""
        low, high = sorted(self.scale.final_limits)
        return bool((self._all() < low).any()), bool((self._all() > high).any())

    def _is_a_hair(self) -> bool:
        """Every one of them is past its limit by less than a billionth of the axis: percentages that add up to 100.00000000000001."""
        low, high = sorted(self.scale.final_limits)
        past = np.maximum(low - self._all(), self._all() - high)
        return bool(len(past)) and bool((past < 1e-9 * (high - low)).all())

    def is_reversed(self) -> bool:
        """The axis runs from the high end to the low end: the two numbers of a zoom are then written in that order (`utils.axis_zoom`)."""
        if not self.numbers:
            return False
        ends = self.scale.inverse(np.asarray(sorted(self.scale.final_limits)))
        return bool(ends[0] > ends[-1])

    def free_end(self) -> Optional[str]:
        """`[0, null]`: the limits of the recipe with a free end where the values are; None when they are past both. No key: a scale writes `limits`, plotnine_lims the axis."""
        below, above = self._sides()
        if below and above or isinstance(self.scale.limits, OneEnd):
            return None
        ends = self.scale.inverse(np.asarray(sorted(self.scale.final_limits)))
        exact = isinstance(self.scale._trans, identity_trans) or not isinstance(ends[0], (float, np.floating))
        low, high = (_written(end if exact else float(f"{end:.15g}")) for end in sorted(ends))   # a logarithm and back: 5.000000000000001
        reverse = ends[0] > ends[-1]
        return f"[null, {high}]" if below != reverse else f"[{low}, null]"

    def where(self, named: bool = True, brackets: bool = True) -> str:
        """'v' (at 12): the column and the place of what is lost, in the numbers of the table: the user can write limits that hold them."""
        if self.by_rounding:
            seen = {None: f"at {_written(self.scale.inverse(self._all())[0])}: " + ("the pieces of a stack add up to a little more than the limit"
                                                                                  if self.axis == "y" and _stacks(self.lay, next(iter(self.outside.values())).index) else "past the limit by very little")
                    + ", more than the app counts as rounding"}
        elif named:
            seen = {ae: _seen(self.scale, values) for ae, values in self.outside.items()}
        else:
            seen = {None: _seen(self.scale, pd.concat(list(self.outside.values())))}
        if not named:
            return seen.popitem()[1]
        if None in seen:
            seen = {next(iter(self.outside)): seen[None]}
        return ", ".join(f"{_named(self.lay, ae)} " + (f"({text})" if brackets else text if self.numbers else f"without {text}") for ae, text in seen.items())


def _stacks(lay, rows) -> bool:
    """One of these rows is a piece of a stack: another one has the same place."""
    from plotnine import position_stack
    return isinstance(lay.position, position_stack) and _is_length(lay) and bool(lay.data.duplicated(["PANEL", "x"], keep=False)[rows].any())


def _rows(count: int, of: int, one: str = "row") -> str:
    return f"{count:,} of {of:,} {one}" + ("" if of == 1 else "s")


def _writes_limits(name: str, params: dict, axis: str) -> bool:
    return (scale_aesthetic(name) == axis and "limits" in params) or (plotnine_name_of(name) == "lims" and axis in params) or plotnine_name_of(name) == f"{axis}lim"


def _shown(value) -> str:
    return f"{float(value):,.6g}" if isinstance(value, (int, float, np.number)) else _date(value)


def _written(value) -> str:
    """A value as a recipe writes it, every digit kept."""
    return f"{float(value)!r}".removesuffix(".0") if isinstance(value, (int, float, np.number)) else _date(value)


def _date(value) -> str:
    """'2020-01-31', or '2020-01-31 14:05' when it has a time; the zone is written when it is not UTC."""
    if not isinstance(value, datetime.datetime):
        return str(value)
    if (value.hour, value.minute, value.second, value.microsecond) == (0, 0, 0, 0):
        return f"{value:%Y-%m-%d}"
    zone = value.utcoffset()
    return value.replace(tzinfo=None if not zone else value.tzinfo).isoformat(" ", "seconds" if value.second else "minutes")


def _is_number_scale(scale) -> bool:
    from plotnine.scales.scale_continuous import scale_continuous
    return isinstance(scale, scale_continuous)


def _ends(scale) -> str:
    if _is_number_scale(scale):
        return in_words(scale, _shown)
    return _first(scale.final_limits)


def _seen(scale, outside: pd.Series) -> str:
    """Where the bars are, in the numbers of the table: the user can write limits that hold them."""
    if not _is_number_scale(scale):
        return _first(dict.fromkeys(outside))
    values = _numbers(outside)
    values = values[np.isfinite(values)]
    low, high = (_shown(end) for end in scale.inverse(np.asarray([values.min(), values.max()])))
    return f"at {low}" if low == high else f"from {low} to {high}"


def _first(values, most: int = 5) -> str:
    values = [f"'{value}'" for value in values]
    return ", ".join(values[:most]) + (f" and {len(values) - most:,} more" if len(values) > most else "")
