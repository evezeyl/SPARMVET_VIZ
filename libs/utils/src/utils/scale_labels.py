"""Names for the values of a legend or an axis: a plain list is refused (FOR_EVE item 557, Eve 2026-12-25).

A list pairs its names with the values in the order the data happen to sort, so a new value in the data moves every name and nothing says so. The recipe says
which name belongs to which value: `labels: {value: name}`. A list beside `breaks` of the same length pairs the two in the recipe itself and is not refused
(whether it stays allowed is not decided). One rule and one wording for the recipe check and the drawing. All words are PROVISIONAL.
"""
# @deps
# provides: function:label_list_refusal, function:names_by_value, function:yaml_written
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/list_params.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/label_pairing.py
# @end_deps
import json
from typing import Optional, Sequence, Tuple

from utils.component_names import scale_aesthetic

SHOWN = 8   # names or values written in one message


def yaml_written(value) -> str:
    """A value or a name as it is typed in a recipe, so that YAML reads it back as it is: a line break is written `\\n` in double quotes."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    return json.dumps(text, ensure_ascii=not text.replace("\n", " ").replace("\t", " ").replace("\r", " ").isprintable())


def names_by_value(names: Sequence) -> str:
    """`{<value 1>: "name", ...}`: the form to write, with a place for each value. The app pairs no name with a value: the order of a figure is not the order
    of the values (an ordered column, written `limits`), and a line that is copied must not swap names."""
    return "{" + ", ".join(f"<value {place}>: {yaml_written(name)}" for place, name in enumerate(names[:SHOWN], start=1)) + "}"


def label_list_refusal(name: str, params: dict, values: Sequence = ()) -> Optional[Tuple[str, str]]:
    """(what is wrong, what to write instead) when the layer `name` gives the names of a scale as a plain list; None otherwise. `values` are the values
    of the data on that scale, when the caller has them: they are listed, never paired with a name."""
    labels = params.get("labels")
    if not isinstance(name, str) or not scale_aesthetic(name) or not isinstance(labels, (list, tuple)):
        return None
    breaks = params.get("breaks")
    if isinstance(breaks, (list, tuple)) and len(breaks) == len(labels) and labels:
        return None
    what = "labels is a list of names, and a list does not say which value each name belongs to"
    fix = ("write each name with the value it belongs to, with the value in the place of <value 1>, <value 2>: labels: "
           + names_by_value(labels or ["name"]))
    if len(labels) > SHOWN:
        fix += f" (and {len(labels) - SHOWN} more)"
    if values:
        fix += ". The values of the data are: " + ", ".join(yaml_written(value) for value in values[:SHOWN]) + (", ..." if len(values) > SHOWN else "")
    return what, fix
