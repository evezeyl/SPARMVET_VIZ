"""A text where plotnine takes a list: the one rule, read by the recipe checker and by the plot factory (D-0051, ADR-106 V3 and V4).

`limits: abc` on a discrete axis is read by plotnine letter by letter (a, b, c) and a wrong picture is drawn without a word. Which parameters take a list
and no text is read from plotnine's own annotation of each parameter (`viz_factory.arguments.list_only_catalog`); this module judges a written value
against that set and words the refusal. It names no parameter and no component.

# @deps
# provides: function:text_for_list
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/utils/tests/test_list_params.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-106
# @end_deps
"""
from __future__ import annotations

from typing import Any, Iterable, Optional, Tuple


def _list_form(key: str, value: str) -> str:
    plain = value and not any(c in value for c in ",:[]{}#&*!|>'\"%@`") and value == value.strip()
    return f"write {key}: [{value}]" if plain else f"write {key}: [\"{value}\"]"


def text_for_list(component: str, key: str, value: Any, list_only: Iterable[str]) -> Optional[Tuple[str, str]]:
    """(problem, fix) when `value` is a text written for the parameter `key` of `component` and `key` is one that takes a list and no text, else None.
    A number, null, a list or a mapping is not judged here. PROVISIONAL words."""
    if not isinstance(value, str) or key not in set(list_only):
        return None
    return (f"{key} is the text {value!r}, but {component} takes a list there: plotnine would read the text letter by letter and draw a different picture",
            _list_form(key, value) + " (a list with one item)")
