"""A text where plotnine takes a list: the one rule, read by the recipe checker and by the plot factory (D-0051, ADR-106 V3 and V4).

`limits: abc` on a discrete axis is read by plotnine letter by letter (a, b, c) and a wrong picture is drawn without a word. Which parameters take a list
and no text is read from plotnine's own annotation of each parameter (`viz_factory.arguments.list_only_catalog`); this module judges a written value
against that set and words the refusal. It names no parameter; one component is named for the wording of its fix.

# @deps
# provides: function:text_for_list
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/tests/test_text_where_a_list_is_meant.py, app/tests/test_text_where_a_list_is_meant_recipe.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-106
# @end_deps
"""
from __future__ import annotations

import json
from typing import Any, Iterable, Optional, Tuple

import yaml

from utils.strict_yaml import load_no_shortcuts
from utils.component_names import scale_aesthetic
from utils.scale_labels import names_by_value


def _list_form(key: str, value: str) -> str:
    """`write key: [value]`, quoted when YAML would read the plain text as something else (2020, 1.10, yes, null, ~, a date, a colon, a quote mark): decided by a
    round trip, so that what the user copies into the recipe is the same text."""
    plain = f"[{value}]"
    try:
        same = load_no_shortcuts(plain) == [value]
    except yaml.YAMLError:      # (ShortcutError is one) a text that YAML would read as an anchor, an alias or a merge key is quoted too
        same = False
    return f"write {key}: " + (plain if same else f"[{json.dumps(value, ensure_ascii=False)}]")


def text_for_list(component: str, key: str, value: Any, list_only: Iterable[str]) -> Optional[Tuple[str, str]]:
    """(problem, fix) when `value` is a text written for the parameter `key` of `component` and `key` is one that takes a list and no text, else None.
    A number, null, a list or a mapping is not judged here. PROVISIONAL words."""
    if not isinstance(value, str) or key not in set(list_only):
        return None
    return (f"{key} is the text {value!r}, but {component} takes a list there: plotnine would read the text letter by letter and draw a different picture",
            _fix(component, key, value))


def _fix(component: str, key: str, value: str) -> str:
    # plotnine fails on a list of one value in `plotnine_lims`, so `write x: [cb]` would be wrong advice there
    if component == "plotnine_lims":
        return f"write {key}: [first, second], a list of two or more values (plotnine_lims cannot take one)"
    if key == "labels" and scale_aesthetic(component):   # a list of names is refused too (`utils.scale_labels`)
        return ("write each name with its value, not as a text in quotes and not as a list, with the value in the place of <value 1>, <value 2>: labels: "
                + names_by_value(["name 1", "name 2"]))
    return _list_form(key, value)
