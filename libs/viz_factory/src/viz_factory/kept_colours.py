# engine: python-plotnine (reads the trained scales of a built plot and replaces their palette)
"""The audited figure keeps the colours of the original (item 690).

# @deps
# provides: function:colour_key, function:kept_palettes, function:keep_in_build
# consumes: libs/viz_factory/src/viz_factory/label_pairing.py (_columns), libs/viz_factory/src/viz_factory/false_plot.py (_name_in_marks)
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/plot_size.py, libs/viz_factory/tests/test_kept_colours.py
# doc: .claude/design/plot_config_cascade.md#52-palettes
# @end_deps

A discrete colour scale gives its colours by the place of a category among the categories of the data, so a figure with one category less gives
its colours to other categories. Here the colour of each category is read from the BUILT original plot, and the scale of the audited plot is
given those colours by name. Only the palette of the scale changes: the data, the order of the bars, of the stack, of the axes and of the legend,
and the categories the legend shows are what they were. Nothing is stored and no name is written in a recipe: the original is built again.
"""
from __future__ import annotations

import copy
import hashlib
import warnings
from typing import Optional

import pandas as pd
from matplotlib.colors import to_rgb
from viz_factory.false_plot import _name_in_marks
from viz_factory.label_pairing import _columns

LOOKS = ("fill", "color")
_NO_COLOUR = "#010203"   # stands for "no colour for this category" while a scale is asked; never drawn
_CLOSE = 45               # two colours whose red, green and blue all differ by less than this (of 255) are told as close
KEPT_ORIGINALS = 128      # how many originals a factory remembers the colours of; the one used longest ago is dropped


def original_mark(table, data_analysis_recipe: dict, plot_id: str, seed_pin, columns: dict) -> str:
    """One text for everything the colours of an original figure are read from: the rows of its table and the settings. Another row, another
    order, another colour setting or another plot entry gives another text, so what is remembered never has to be told to forget."""
    mark = hashlib.sha256(repr((plot_id, seed_pin, sorted(columns.items()), data_analysis_recipe, table.schema)).encode())
    mark.update(table.hash_rows().to_numpy().tobytes())
    return mark.hexdigest()


def discrete_columns(df: pd.DataFrame, mapping: dict, steps) -> dict:
    """{look: column} of the colour and fill columns that get separate colours: text, true or false, or a category type. Numbers and dates get
    a continuous scale, which this does not change."""
    found = {}
    for look in LOOKS:
        for column in _columns(look, mapping, steps):
            if column in df.columns and (df[column].dtype.kind in "Ob" or isinstance(df[column].dtype, pd.CategoricalDtype)):
                found[look] = column
                break
    return found


def colour_key(plot, columns: dict) -> dict:
    """{look: {"colours": {category: colour, None for no colour}, "palette", "count"}} of the built original `plot`, for the looks of `columns`.
    A list that names its values (`{a: red}`) keeps its colours by itself and is left out."""
    from plotnine.scales.scale_discrete import scale_discrete
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if not len(plot.data):
            raise ValueError("the original table has no row")   # plotnine gives an empty plot categories of its own
        built = copy.deepcopy(plot)
        # Speed only: plotnine groups the rows of a text column about three times faster when it holds Python objects; the order of the categories is the same.
        built.data = built.data.astype({name: object for name, dtype in built.data.dtypes.items() if isinstance(dtype, pd.StringDtype)})
        built._build()
        found = {}
        for scale in built.scales:
            if not isinstance(scale, scale_discrete) or "identity" in type(scale).__name__:
                continue
            for look in {ae.replace("colour", "color") for ae in scale.aesthetics} & set(columns):
                categories = [value for value in scale.final_limits if not pd.isna(value)]
                if not categories or isinstance(scale.palette(len(categories)), dict):
                    continue
                asked = copy.copy(scale)
                asked.na_value = _NO_COLOUR
                colours = asked.map(pd.Series(categories, dtype=object))
                palette = list(scale.palette(len(categories)))[:len(categories)]
                found[look] = {"colours": {value: None if str(colour) == _NO_COLOUR else colour for value, colour in zip(categories, colours)},
                               "palette": scale.palette, "count": sum(isinstance(colour, str) for colour in palette)}
    return found


_COMPUTED_FILL = ("bin_2d", "bin2d", "hex", "density_2d")   # geoms and stats that colour by a number they compute, without a column being mapped


def may_colour_by_number(df: pd.DataFrame, mapping: dict, steps) -> bool:
    """Whether the plot can have a colour scale of numbers (a number or date column for colour or fill, a computed one): the cheap test that decides whether the two figures are built to compare."""
    for look in LOOKS:
        for column in _columns(look, mapping, steps):
            if column not in df.columns or not (df[column].dtype.kind in "Ob" or isinstance(df[column].dtype, pd.CategoricalDtype)):
                return True
    return any(word in step.name for step in steps for word in _COMPUTED_FILL) or "after_stat" in repr((mapping, [step.params for step in steps]))


def number_ranges(plot) -> dict:
    """{look: (lowest, highest)} of the colour and fill scales of numbers of the built `plot` (the range the colours stand for)."""
    from plotnine.scales.scale_continuous import scale_continuous
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if not len(plot.data):
            raise ValueError("the table has no row")
        built = copy.deepcopy(plot)
        built._build()
        found = {}
        for scale in built.scales:
            if isinstance(scale, scale_continuous):
                for look in {ae.replace("colour", "color") for ae in scale.aesthetics} & set(LOOKS):
                    found[look] = tuple(float(limit) for limit in scale.final_limits)
    return found


def ranges_differ(one: dict, other: dict) -> bool:
    """Whether a look the two figures both colour by numbers stands for another range."""
    same = lambda a, b: a == b or (a != a and b != b)   # noqa: E731 - not-a-number equals itself here
    return any(not all(same(a, b) for a, b in zip(one[look], other[look])) for look in set(one) & set(other))


def _farthest(candidates: list, used: list) -> str:
    """The candidate farthest from every used colour (the first of equals), so that a new category does not look like an old one."""
    def distance(colour):
        return min((sum((a - b) ** 2 for a, b in zip(to_rgb(colour), to_rgb(other))) for other in used), default=0.0)
    return max(candidates, key=distance)


def _new_colours(entry: dict, new: list) -> dict:
    """{category: colour} for the categories the original does not have, from the same palette, never a colour of the original; a category
    for which none is left has no entry (it is drawn as a missing value)."""
    used = [colour for colour in entry["colours"].values() if colour is not None]
    taken = {str(colour).lower() for colour in used}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        offered = list(entry["palette"](len(entry["colours"]) + len(new)))
        try:   # a palette that is a colour map (viridis, the standard colours) has colours between those it gives for a few categories
            offered += list(entry["palette"](64))
        except Exception:   # noqa: BLE001 - a palette that cannot be asked for so many: its own colours only
            pass
    free = list(dict.fromkeys(colour for colour in offered if isinstance(colour, str) and colour.lower() not in taken))
    given = {}
    for value in new:
        if not free:
            break
        given[value] = _farthest(free, used + list(given.values()))
        free.remove(given[value])
    return given


def _close(colour, used: list) -> bool:
    return any(max(abs(a - b) for a, b in zip(to_rgb(colour), to_rgb(other))) * 255 < _CLOSE for other in used)


def kept_palettes(key: dict, df: pd.DataFrame, columns: dict) -> tuple:
    """({look: {category: colour}}, sentences) for the audited table `df`: the colours of the original for the categories it has, a free
    colour or none for the others; the sentences name the others. PROVISIONAL words."""
    palettes, said = {}, []
    for look, entry in key.items():
        column = columns.get(look)
        if column is None:
            continue
        new = sorted((value for value in df[column].dropna().unique() if value not in entry["colours"]), key=str)
        given = _new_colours(entry, new) if new else {}
        palettes[look] = {**{value: colour for value, colour in entry["colours"].items() if colour is not None}, **given}
        for values, what in (([v for v in new if v in given], ("gets a colour that no category of the original figure has",
                                                                "get colours that no category of the original figure has")),
                             ([v for v in new if v not in given], ("has no colour: none of the palette is left",
                                                                    "have no colour: none of the palette is left"))):
            if not values:
                continue
            one = len(values) == 1
            names = ", ".join(_name_in_marks(value) for value in values[:5]) + (f" and {len(values) - 5:,} more" if len(values) > 5 else "")
            line = f"Not in the original figure, in the column '{column}': {names}. {'It ' if one else 'They '}{what[0 if one else 1]}."
            if line not in said:
                said.append(line)
        near = [value for value in new if value in given and _close(given[value], [c for c in entry["colours"].values() if c is not None])]
        if near:
            names = ", ".join(_name_in_marks(value) for value in near[:5]) + (f" and {len(near) - 5:,} more" if len(near) > 5 else "")
            line = f"In the column '{column}', the colour of {names} is close to a colour of the original figure: read the legend."
            if line not in said:
                said.append(line)
    return palettes, said


def keep_in_build(plot, scales) -> None:
    """Between the training and the mapping of the scales of a build: give each colour and fill scale the colours kept for it."""
    palettes: Optional[dict] = getattr(getattr(plot, "_sparmvet", None), "kept_colours", None)
    if not palettes:
        return
    from plotnine.scales.scale_discrete import scale_discrete
    for scale in scales:
        if not isinstance(scale, scale_discrete) or "identity" in type(scale).__name__:
            continue
        for look in {ae.replace("colour", "color") for ae in scale.aesthetics} & set(palettes):
            scale.palette = lambda n, colours=palettes[look]: colours
