# engine: python-plotnine (replaces one private plotnine function that orders the groups of a plot)
"""The same order of the groups in every process, with the missing values last (D-1299, D-0004, D-1284).

Why this file exists: plotnine gives every layer a `group` from the interaction of its discrete columns (`plotnine._utils.ninteraction`,
`_id_var`). For a text column it first tries `sorted(set(x))`. When the column holds text AND a missing value (NaN or None) the sort raises
TypeError and plotnine falls back to `multitype_sort(list(set(x)))` (`plotnine/_utils/__init__.py`, the lines that read `levels = ...`).
That function lists the types in the order in which it meets them, and the order of a `set` of texts depends on Python's hash seed
(`PYTHONHASHSEED`). So the group of the missing values was the first one in about one process of six and the last one in the others,
and the stacked bar showed the segment of the missing values at the top or at the bottom while the table was identical.

The order here does not depend on the hash seed: numbers first, then the other types by their type name, each type sorted (the real values in
code order, D-1284), and the missing values last. The last group is the one stacked at the bottom of a bar and the grey `nan` entry at the
end of the legend, which is what the picture showed in most processes (the order of the legend and of the stack agree).

What this does NOT touch: the recipe decides first (D-1299). A recipe that declares the order of the levels (an `Enum` column, a `limits`
of a scale layer) or that names its missing values (a `polars_fill_null` step) never reaches this fallback for that part: an `Enum` column is
a pandas categorical and takes plotnine's categorical path, and a column with no missing value sorts without the fallback.

"""
from __future__ import annotations

from collections import defaultdict
from itertools import chain
from typing import Any, Sequence

import pandas as pd
import plotnine._utils as plotnine_utils

# @deps
# provides: function:ordered_multitype_sort, function:install_deterministic_groups
# consumes: plotnine._utils.multitype_sort (replaced by the function here), pandas
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py (installs it at import), libs/viz_factory/tests/test_missing_values_order.py
# doc: .claude/design/plot_config_cascade.md section 6.4, .claude/rules/rules_viz_factory.md section 8
# @end_deps


def _is_missing(value: Any) -> bool:
    """A scalar that is NaN, None, pandas NA or NaT: the values the plot shows as the grey `nan`."""
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def ordered_multitype_sort(arr: Sequence[Any]) -> list[Any]:
    """The levels of a column that holds more than one type (text and a missing value, or numbers and text), in one order for every process.

    Numbers first, then the other types by type name, each sorted (text by code order); the missing values come last, NaN before None.
    The input may come from a `set`, so its order is never used.
    """
    types: dict[Any, list[Any]] = defaultdict(list)
    missing: list[Any] = []
    for value in arr:
        if _is_missing(value):
            missing.append(value)
        elif isinstance(value, (int, float, complex)):
            types["number"].append(value)
        else:
            types[type(value)].append(value)
    # "number" sorts before any type name; the type name is the tie-break for the other types
    ordered_types = sorted(types, key=lambda t: (0, "") if t == "number" else (1, t.__module__ + "." + t.__qualname__))
    missing.sort(key=lambda m: (0, "") if isinstance(m, float) else (1, type(m).__qualname__))
    return list(chain.from_iterable(sorted(types[t]) for t in ordered_types)) + missing


def install_deterministic_groups() -> None:
    """Make plotnine use `ordered_multitype_sort`. Safe to call more than once; fails loudly when plotnine no longer has the function."""
    if not hasattr(plotnine_utils, "multitype_sort"):
        raise ImportError(
            "plotnine no longer has plotnine._utils.multitype_sort, which orders the groups of a plot that holds a missing value. "
            "Check whether this plotnine orders them the same way in every process, then update viz_factory/group_order.py.")
    plotnine_utils.multitype_sort = ordered_multitype_sort
