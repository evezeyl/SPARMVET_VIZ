"""From a problem of the check to the form that fixes it (design round 2, section 5, "From a problem to its form"; slice BP-S14).

The checker names the place of a problem as a path: keys joined by dots and 1-based indexes in brackets (`joins.j.ingredients[2]`,
`data_schemas.Summary.tier1.steps[3].column`). The form node is the deepest ELEMENT of the recipe specification on that path (a table, a join, a group, a plot, a
tier, a step, a layer, a field of a table) that exists in the recipe, with the field of that element the problem is about and, for a list, the item. A path
that names something that does not exist (a missing key, an index past the end, an id nobody wrote) opens its parent element with the field marked as missing.
The walk is driven by the `keys:` block of the specification (`recipe_spec.yaml`), so a new element of the format needs no change here.

Pure: no Shiny, no disk. Consumed by: `app/blueprint/check_service.py`, the screen (slice S18).

# @deps
# provides: function:parse_path, function:form_node, class:FormNode
# consumes: libs/utils/src/utils/recipe_check.py (spec)
# consumed_by: app/blueprint/check_service.py, app/tests/test_blueprint_problem_form.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 5)
# @end_deps
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple, Union

from utils.recipe_check import spec

Part = Union[str, int]

_INDEX = re.compile(r"^(.*?)((?:\[\d+\])+)$")


@dataclass(frozen=True)
class FormNode:
    """The node a problem opens. `path`: the element's place in the recipe in `utils.recipe_edit`'s form (keys, and 0-based indexes). `element`: its kind in the
    specification (`top`, `schema`, `join`, `group`, `plot`, `tier`, `field`, `layer`, `step`, ...). `field`: the key of the element the problem is about, or None
    when it is about the element as a whole. `item`: the 0-based index in the list `field` holds, or None. `missing`: the path named something that is not in the
    recipe (the form opens the parent, the field marked)."""
    path: Tuple[Part, ...]
    element: str
    field: Optional[str] = None
    item: Optional[int] = None
    missing: bool = False


def parse_path(path: str) -> List[Part]:
    """The checker's path as parts: a key is text, an index is a 0-based int (the checker counts from 1). '' is the whole recipe. A key that holds a dot is not split
    inside brackets; a path of the form `file:keys` (the set check, X5) has its file part dropped."""
    if not path:
        return []
    if ":" in path.split(".")[0] and "[" not in path.split(":")[0]:
        path = path.split(":", 1)[1]
    parts: List[Part] = []
    for chunk in path.split("."):
        if not chunk:
            continue
        found = _INDEX.match(chunk)
        if found:
            if found.group(1):
                parts.append(found.group(1))
            parts.extend(int(n) - 1 for n in re.findall(r"\[(\d+)\]", found.group(2)))
        else:
            parts.append(chunk)
    return parts


def _get(value: Any, part: Part) -> Tuple[bool, Any]:
    if isinstance(part, int):
        if isinstance(value, list) and 0 <= part < len(value):
            return True, value[part]
        return False, None
    if isinstance(value, dict) and part in value:
        return True, value[part]
    return False, None


def form_node(raw: Any, path: str) -> FormNode:
    """The form node of the problem at `path` of the recipe `raw` (the recipe with its fragments resolved, `utils.recipe_loader.load_recipe`)."""
    elements = spec()["elements"]
    parts = parse_path(path)
    element, here, value = "top", (), raw
    i = 0
    while i < len(parts):
        key = parts[i]
        if isinstance(key, int) or not isinstance(value, dict):
            break
        body = elements.get(element) or {}
        described = (body.get("keys") or {}).get(key)
        # `tier3` and `layers` are keys of a plot entry that the `keys:` block of `plot` lists; a key the element does not describe is a field of it
        if described is None:
            return FormNode(here, element, key, _index_after(parts, i + 1), missing=key not in value)
        kind = described["kind"]
        found, child = _get(value, key)
        if not found:
            return FormNode(here, element, key, None, missing=True)
        if kind == "element":
            element, here, value, i = described["element"], here + (key,), child, i + 1
        elif kind == "elements":
            if i + 1 >= len(parts):
                return FormNode(here, element, key)
            ident = parts[i + 1]
            ok, grandchild = _get(child, ident)
            if not ok:
                return FormNode(here, element, key, None, missing=True)
            element, here, value, i = described["element"], here + (key, ident), grandchild, i + 2
        elif kind in ("element_list", "steps"):
            if i + 1 >= len(parts) or not isinstance(parts[i + 1], int):
                return FormNode(here, element, key)
            ok, item = _get(child, parts[i + 1])
            if not ok:
                return FormNode(here, element, key, None, missing=True)
            element = described["element"] if kind == "element_list" else "step"
            here, value, i = here + (key, parts[i + 1]), item, i + 2
        else:
            # a scalar, a list of texts, the ingredients, params: the element's own field; an index after it is its item
            item_index = _index_after(parts, i + 1)
            if item_index is not None:
                ok, _ = _get(child, item_index)
                if not ok:
                    return FormNode(here, element, key, None, missing=True)
            return FormNode(here, element, key, item_index)
    # the path ended on an element (or went below one that has no keys of its own, like a step's parameter)
    if i < len(parts) and isinstance(value, dict) and element in ("step", "layer"):
        key = parts[i]
        return FormNode(here, element, str(key) if not isinstance(key, int) else None, None, missing=isinstance(key, str) and key not in value)
    return FormNode(here, element)


def _index_after(parts: List[Part], i: int) -> Optional[int]:
    return parts[i] if i < len(parts) and isinstance(parts[i], int) else None
