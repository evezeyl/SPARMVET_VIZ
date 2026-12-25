"""Names for the values of a legend or an axis: a plain list is refused (FOR_EVE item 557, Eve 2026-12-25).

A list pairs its names with the values in the order the data happen to sort, so a new value in the data moves every name and nothing says so. The recipe says
which name belongs to which value: `labels: {value: name}`. A list beside `breaks` of the same length pairs the two in the recipe itself and is not refused
(whether it stays allowed is not decided). One rule and one wording for the recipe check and the drawing. All words are PROVISIONAL.
"""
# @deps
# provides: function:label_list_refusal
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/viz_factory.py
# @end_deps
from typing import Optional, Sequence, Tuple

from utils.component_names import scale_aesthetic

SHOWN = 8   # pairs or values written in one message


def _cut(items: list) -> str:
    return ", ".join(items[:SHOWN]) + (", ..." if len(items) > SHOWN else "")


def label_list_refusal(name: str, params: dict, values: Sequence = ()) -> Optional[Tuple[str, str]]:
    """(what is wrong, what to write instead) when the layer `name` gives the names of a scale as a plain list; None otherwise. `values` are the values
    of the data on that scale, when the caller has them."""
    labels = params.get("labels")
    if not isinstance(name, str) or not scale_aesthetic(name) or not isinstance(labels, (list, tuple)):
        return None
    breaks = params.get("breaks")
    if isinstance(breaks, (list, tuple)) and len(breaks) == len(labels) and labels:
        return None
    what = "labels is a list of names, and a list does not say which value each name belongs to"
    names = [repr(str(label)) for label in labels]
    if values and len(values) == len(labels):
        pairs = _cut([f"{value!r}: {label}" for value, label in zip(values, names)])
        fix = f"write each name with its value, for example labels: {{{pairs}}}, and check that each name stands at its own value"
    else:
        pairs = _cut([f"<value>: {label}" for label in names]) or "<value>: <name>"
        held = f" The values of the data are: {_cut([repr(v) for v in values])}." if values else ""
        fix = f"write each name with its value, labels: {{{pairs}}}.{held}"
    return what, fix
