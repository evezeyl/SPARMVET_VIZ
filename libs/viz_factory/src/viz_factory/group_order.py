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

A second function is replaced for the same rule (D-1326): for a column the recipe declares as an ordered category (an `Enum`, a pandas categorical),
plotnine gives the missing values the code 0, the FIRST group, which is stacked at the TOP of a bar, while the legend ends with `nan`. When the
recipe sets an order and says nothing about the missing values, they go last, as for text (`ordered_id_var`). The order of the categories stays the
recipe's. A column with no missing value takes plotnine's own function unchanged, and a column that is entirely missing has no order to give.

What this does NOT touch: the recipe decides first (D-1299). A recipe that declares the order of the levels (an `Enum` column, a `limits`
of a scale layer) or that names its missing values (a `polars_fill_null` step) never reaches this fallback for that part: an `Enum` column is
a pandas categorical, keeps its order and only its missing values move to the end, and a column with no missing value sorts without the fallback.

"""
from __future__ import annotations

from collections import defaultdict
from itertools import chain
from typing import Any, Sequence

import pandas as pd
import plotnine._utils as plotnine_utils

# plotnine's own functions, kept before the replacement so that a test can read their source (a guard: it fails when plotnine changes them)
ORIGINAL_MULTITYPE_SORT = plotnine_utils.multitype_sort
ORIGINAL_ID_VAR = plotnine_utils._id_var

# @deps
# provides: function:ordered_multitype_sort, function:ordered_id_var, function:install_deterministic_groups
# consumes: plotnine._utils.multitype_sort and plotnine._utils._id_var (replaced by the functions here), pandas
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


def ordered_id_var(x: Any, drop: bool = False) -> list[int]:
    """plotnine's `_id_var`, except that the missing values of a categorical column (an `Enum`) get the LAST group, not the first (D-1326).

    Only the case `categorical, drop=True, with a missing value` is changed (the case of a layer: `ninteraction(data[disc], drop=True)`); every
    other case is plotnine's own function. The categories keep the order the recipe declared.
    """
    if drop and len(x) > 0 and isinstance(x, pd.Series) and isinstance(x.dtype, pd.CategoricalDtype) and x.isna().any():
        x = x.cat.remove_unused_categories()
        codes = x.cat.codes.to_numpy()
        last = len(x.cat.categories) + 1
        return [int(c) + 1 if c >= 0 else last for c in codes]
    return ORIGINAL_ID_VAR(x, drop)


def install_deterministic_groups() -> None:
    """Make plotnine use `ordered_multitype_sort`. Safe to call more than once; fails loudly when plotnine no longer has the function."""
    if not hasattr(plotnine_utils, "multitype_sort"):
        raise ImportError(
            "plotnine no longer has plotnine._utils.multitype_sort, which orders the groups of a plot that holds a missing value. "
            "Check whether this plotnine orders them the same way in every process, then update viz_factory/group_order.py.")
    if not hasattr(plotnine_utils, "_id_var"):
        raise ImportError(
            "plotnine no longer has plotnine._utils._id_var, which gives the group numbers of a plot. "
            "Check where this plotnine puts the missing values of an ordered category, then update viz_factory/group_order.py.")
    plotnine_utils.multitype_sort = ordered_multitype_sort
    plotnine_utils._id_var = ordered_id_var
