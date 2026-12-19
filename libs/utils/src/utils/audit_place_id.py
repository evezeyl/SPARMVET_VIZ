"""The id and the name of the place "steps for this plot" (D-1514, D-1612): one place a plot owns, written in a TABLE beside the named T3 it comes from, that only the audit writes.

A plot entry never holds steps. When a step is added for ONE plot only, the audit recipe gets such a place and only that plot's `from:` changes; the other plots of the shared place keep
theirs. This module is the ONE spelling of its id (HOME's audit and the audit copy writer both ask it): `audit_place_id(plot_id)`, `is_audit_place_id(name)`, `plot_of_audit_place(name)`,
`is_place_id_of_plot(name, plot_id, taken)`. Whether a place of a recipe WAS made by the audit, and for which plot: `step_for_one_plot.made_by_the_audit_for`.

# @deps
# provides: function:audit_place_id, function:is_audit_place_id, function:plot_of_audit_place, function:is_place_id_of_plot, constant:AUDIT_PLACE_PREFIX, constant:AUDIT_PLACE_LABEL
# consumed_by: libs/utils/src/utils/recipe_tiers.py (plot_steps_places), libs/utils/src/utils/step_for_one_plot.py, libs/utils/src/utils/recipe_check.py, app/modules/audit_places.py
# @end_deps
"""
from __future__ import annotations

import re
from typing import Container

AUDIT_PLACE_PREFIX = "audit_for_"          # PROVISIONAL spelling: says the audit made it; a person's recipe may not use it (AU05)
AUDIT_PLACE_LABEL = "steps for this plot"  # PROVISIONAL words: the display name of the place in the map and the lists


def audit_place_id(plot_id: str) -> str:
    """The id of the place that holds the audit steps of ONE plot: `audit_for_<plot id>`. Unique (a plot id is unique in its recipe, D-0771) and a valid place id whenever the plot id is."""
    if not isinstance(plot_id, str) or not plot_id:
        raise ValueError("a plot id is a non-empty text")
    return AUDIT_PLACE_PREFIX + plot_id


def is_audit_place_id(name: object) -> bool:
    """True when `name` has the form of the id of a place made by the audit for one plot."""
    return isinstance(name, str) and name.startswith(AUDIT_PLACE_PREFIX) and len(name) > len(AUDIT_PLACE_PREFIX)


def is_place_id_of_plot(name: object, plot_id: str, taken: Container[str]) -> bool:
    """True when `name` is the id of the place of this plot: `audit_for_<plot>`, or that id with `_2`, `_3`, ... when `taken` (the ids of the recipe's places) holds it already. A plot id may itself
    end in `_2`, so the id alone does not say the plot: ask it of the plot that reads the place."""
    if not isinstance(name, str) or not isinstance(plot_id, str) or not plot_id:
        return False
    wanted = audit_place_id(plot_id)
    return name == wanted or (wanted in taken and re.fullmatch(re.escape(wanted) + r"_([2-9]|[1-9][0-9]+)", name) is not None)


def plot_of_audit_place(name: str) -> str:
    """The plot id in the id of an audit place, read from the text only (with the number, when the id has one; in a recipe ask `step_for_one_plot.made_by_the_audit_for`).
    ValueError for a name that is not the id of an audit place."""
    if not is_audit_place_id(name):
        raise ValueError(f"{name!r} is not the id of a place made by the audit")
    return name[len(AUDIT_PLACE_PREFIX):]
