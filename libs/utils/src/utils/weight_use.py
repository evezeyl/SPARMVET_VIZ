"""A mapped weight is used, or the plot is refused (item 576, D-1842; PROVISIONAL words). The trend line has its own rule (`utils.smooth_weight`).

One rule for two readers: the recipe check (code PS12) and the plot factory refuse the same cases with the same words.

- A layer whose statistic calculates a number without the weight is refused: the figure would look weighted and is not.
- A density, a violin and a box figure are refused (item 666): the library takes a weight there, but the smoothing width and the
  quartiles do not follow it as the repeated rows would.
- A layer that draws the rows as they are (points, lines, columns ...) is refused when no layer of the plot uses the weight. Beside a layer
  that does (bars with their labels), it has nothing to use it for.

`libs/viz_factory/tests/test_weight_use.py` fails when an installed plotnine changes which statistic a geom uses or whether a statistic reads a weight.

# @deps
# provides: function:statistic_of, function:ignored_weights, constant:CANNOT_FOLLOW_WEIGHT, constant:READS_WEIGHT, constant:CALCULATES_WITHOUT_WEIGHT, constant:GEOM_STATISTICS
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/false_plot.py
# doc: .claude/design/current_limits.md, .claude/design/recipe_format_spec.md
# @end_deps
"""
from __future__ import annotations

from typing import Any, Iterator, Optional, Tuple

from utils.component_names import is_family, plotnine_name_of

READS_WEIGHT = ("bin", "bin_2d", "bindot", "count", "quantile", "smooth", "sum")   # quantile is refused by its own rule
# the statistic -> what of its picture does not follow the weight, with its verb
CANNOT_FOLLOW_WEIGHT = {"boxplot": "the quartiles of the box do not follow", "density": "the smoothing of the curve does not follow",
                        "ydensity": "the smoothing of the violin does not follow"}
CALCULATES_WITHOUT_WEIGHT = ("density_2d", "ecdf", "ellipse", "pointdensity", "qq", "qq_line", "sina", "summary", "summary_bin")
# the statistic a geom of plotnine computes when none is written; a geom that is not named draws the rows as they are (`identity`)
GEOM_STATISTICS = {"bar": "count", "bin2d": "bin_2d", "bin_2d": "bin_2d", "boxplot": "boxplot", "count": "sum", "density": "density",
                   "density_2d": "density_2d", "dotplot": "bindot", "freqpoly": "bin", "histogram": "bin", "pointdensity": "pointdensity",
                   "qq": "qq", "qq_line": "qq_line", "quantile": "quantile", "sina": "sina", "smooth": "smooth", "violin": "ydensity"}

_IN_A_STEP = ("calculate the weighted numbers in a step of the table (for example the sum of value times weight and the sum of weight for each "
              "group), and plot them without weight")


def statistic_of(component: str, params: dict) -> Optional[str]:
    """The statistic a layer computes, without `stat_`; None for a component that is no layer of data (a scale, a theme ...)."""
    name = plotnine_name_of(component)
    if is_family(component, "stat"):
        statistic = name.split("_", 1)[1]
    elif is_family(component, "geom"):
        written = params.get("stat")
        statistic = written if isinstance(written, str) else GEOM_STATISTICS.get(name[len("geom_"):], "identity")
        statistic = statistic.removeprefix("stat_")
    else:
        return None
    return "bin_2d" if statistic == "bin2d" else statistic


def ignored_weights(layers: list, column: Any) -> Iterator[Tuple[int, str, str]]:
    """(index in `layers`, what, fix) for every layer of one plot that would leave the mapped weight `column` out.

    `layers`: the statistic (`statistic_of`) of every layer that reads the weight of the plot, None for a component that is no layer."""
    used = any(statistic in READS_WEIGHT for statistic in layers)
    for index, statistic in enumerate(layers):
        if statistic in CANNOT_FOLLOW_WEIGHT:
            yield (index, f"the weight '{column}' is refused here: {CANNOT_FOLLOW_WEIGHT[statistic]} the weight, so the figure would not show "
                          "what the weighted rows give",
                   "repeat the rows in a step of the recipe (a row with weight 3 written 3 times) and take weight out of the mapping of the plot, "
                   "or draw a count or a bar")
        elif statistic in CALCULATES_WITHOUT_WEIGHT:
            yield (index, f"the weight '{column}' would be left out: this layer calculates its numbers without a weight. The figure would look as if rows "
                          "with a large weight count more, and they do not",
                   f"take weight out of the mapping of the plot, or {_IN_A_STEP}")
        elif statistic is not None and statistic not in READS_WEIGHT and not used:
            yield (index, f"the weight '{column}' does nothing: this layer draws the rows as they are, and no layer of this plot uses a weight",
                   f"take weight out of the mapping of the plot; to show the column, tie it to size or color; to draw weighted numbers, {_IN_A_STEP}")
