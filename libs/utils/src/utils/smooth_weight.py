# engine: python-plotnine (the methods of plotnine's smooth statistic, and which of them read a mapped weight)
"""A trend line never ignores a weight in silence (FOR_EVE item 428, D-1842).

One rule for two readers: the recipe checker (code PS10) and the plot factory refuse the same case. A layer that draws plotnine's
`stat_smooth` and reads a mapped `weight` is refused when its method does not use the weight. plotnine 0.15.4 (`stats/smoothers.py`):

- `lm`, `ols`, `wls` use it when a `formula` is written; without one they look for a column `weights` that does not exist. The plot
  factory writes the formula of the straight line itself (`STRAIGHT_LINE_FORMULA`), so these three always use the weight;
- `loess` uses it;
- `glm`, `gls`, `rlm`, `lowess`, `mavg`, `gpr` never use it;
- `auto` (used when no method is written) is `loess` below 1000 rows in every group and `glm` from there on: the data decide.

`libs/viz_factory/tests/test_smooth_weight.py` fails when an installed plotnine changes any of this.

# @deps
# provides: function:draws_smooth, function:ignored_weight_words, constant:STRAIGHT_LINE, constant:STRAIGHT_LINE_FORMULA, constant:USES_WEIGHT, constant:IGNORES_WEIGHT
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/src/viz_factory/plot_size.py
# doc: .claude/design/current_limits.md, .claude/design/recipe_format_spec.md
# @end_deps
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from utils.component_names import is_family, plotnine_name_of

STRAIGHT_LINE = ("lm", "ols", "wls")
STRAIGHT_LINE_FORMULA = "y ~ x"   # the model that the three fit when no formula is written
USES_WEIGHT = (*STRAIGHT_LINE, "loess")
IGNORES_WEIGHT = ("auto", "glm", "gls", "rlm", "lowess", "mavg", "gpr")


def draws_smooth(component: str, params: dict) -> bool:
    """True when a layer of a recipe computes `stat_smooth`: the two components of it, or a geom with `stat: smooth`."""
    name = plotnine_name_of(component)
    if name == "stat_smooth":
        return True
    if not is_family(component, "geom"):
        return False
    stat = params.get("stat")
    if stat is None:
        return name == "geom_smooth"
    return stat in ("smooth", "stat_smooth")


def ignored_weight_words(method: Any, column: Any) -> Optional[Tuple[str, str]]:
    """(what is wrong, what to write) when the smooth line of `method` would not use the mapped weight `column`; else None. PROVISIONAL words.

    None as `method` means that none is written. A method that plotnine does not know is left to plotnine, which refuses it."""
    method = "auto" if method is None else method
    if method not in IGNORES_WEIGHT:
        return None
    which = ("no method is written (`auto`), so plotnine chooses one by the number of rows: from 1,000 rows in a group on it is glm, which ignores a weight"
             if method == "auto" else f"the method {method} does not use a weight")
    what = (f"the trend line would ignore the weight '{column}': {which}. The figure would look as if rows with a large weight count more, "
            "and they do not")
    fix = ("write method: lm (a straight line) or method: loess (a smooth curve) in this layer, or take weight out of the mapping of the plot. "
           "A layer cannot have a mapping of its own: if another layer needs the weight, draw the trend line in a second plot without a weight")
    return what, fix
