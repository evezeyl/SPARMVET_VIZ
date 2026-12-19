# engine: python-plotnine (replaces the shallow merge of the default parameters of every geom, stat and position of plotnine)
"""Every layer owns the dicts and lists among its parameters; no layer shares the default of its class.

Why: plotnine builds the parameters of a geom, a stat and a position as `DEFAULT_PARAMS | {kwargs}` (`plotnine/stats/stat.py`
line 77, `geoms/geom.py` line 90), a SHALLOW merge, so a dict default such as `stat_smooth.DEFAULT_PARAMS["method_args"]` is ONE
object for every layer of the process. The engine then writes into it while it draws (loess writes `surface` and `span`,
`stats/smoothers.py` lines 366-380; mavg writes `window`, `stats/stat_smooth.py` line 195), so every later smooth of the process
inherited the setting of an earlier one: a `method: lm` was refused, and a later loess or moving average could silently take the
span or window of another plot, a wrong picture without a word. A dict or list the recipe wrote is the recipe's own object: a
draw must not change it either.

What it does: `install_owned_defaults()` gives every plotnine geom, stat and position class that defines `DEFAULT_PARAMS` a dict
whose `|` returns a plain dict in which every dict, list and set value, from the default and from the arguments, is a deep copy.
The installed package is not edited; the class attribute is replaced when `viz_factory.viz_factory` is imported (as
`group_order.py` does). Comparisons of the defaults (`== {...}`, `**`) work as before. A plotnine class defined after the install
(a third-party extension) is not covered: `install_owned_defaults()` can be called again.

Consumed by: viz_factory/viz_factory.py (called at import). If deleted: the leak returns (`libs/viz_factory/tests/test_default_leak.py`).

# @deps
# provides: function:install_owned_defaults
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/tests/test_default_leak.py
# @end_deps
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

_MUTABLE = (dict, list, set)


def _owned(mapping: Any) -> dict:
    return {k: deepcopy(v) if isinstance(v, _MUTABLE) else v for k, v in dict.items(mapping)}


class OwnedDefaults(dict):
    """A dict of default parameters whose merge with the arguments hands out copies of the mutable values."""

    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        return {**_owned(self), **_owned(other)}

    def __ror__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        return {**_owned(other), **_owned(self)}


def _subclasses(root: type) -> set:
    found, stack = set(), [root]
    while stack:
        for sub in stack.pop().__subclasses__():
            if sub not in found:
                found.add(sub)
                stack.append(sub)
    return found


def install_owned_defaults() -> int:
    """Put `OwnedDefaults` on every geom, stat and position class that defines its own `DEFAULT_PARAMS`; returns how many it changed."""
    from plotnine.geoms.geom import geom
    from plotnine.positions.position import position
    from plotnine.stats.stat import stat

    changed = 0
    for root in (geom, stat, position):
        for cls in (root, *_subclasses(root)):
            current = cls.__dict__.get("DEFAULT_PARAMS")
            if isinstance(current, dict) and not isinstance(current, OwnedDefaults):
                cls.DEFAULT_PARAMS = OwnedDefaults(current)
                changed += 1
    return changed
