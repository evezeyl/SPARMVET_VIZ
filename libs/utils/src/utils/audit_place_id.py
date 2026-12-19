"""The id and the name of the place "steps for this plot" (D-1514, D-1612): one place a plot owns, written in a TABLE beside the named T3 it comes from, that only the audit writes.

A plot entry never holds steps. When a step is added for ONE plot only, the audit recipe gets such a place and only that plot's `from:` changes; the other plots of the shared place keep
theirs. This module is the ONE spelling of its id (HOME's audit and the audit copy writer both ask it): `audit_place_id(plot_id)`, `is_audit_place_id(name)`, `plot_of_audit_place(name)`.

# @deps
# provides: function:audit_place_id, function:is_audit_place_id, function:plot_of_audit_place, constant:AUDIT_PLACE_PREFIX, constant:AUDIT_PLACE_LABEL
# consumed_by: libs/utils/src/utils/recipe_tiers.py (plot_steps_places), libs/utils/src/utils/step_for_one_plot.py, libs/utils/src/utils/recipe_check.py, app/modules/audit_places.py
# @end_deps
"""
from __future__ import annotations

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


def plot_of_audit_place(name: str) -> str:
    """The plot id an audit place was made for. ValueError for a name that is not the id of an audit place."""
    if not is_audit_place_id(name):
        raise ValueError(f"{name!r} is not the id of a place made by the audit")
    return name[len(AUDIT_PLACE_PREFIX):]
