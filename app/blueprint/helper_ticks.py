"""The ticks of a proposal of BLUEPRINT's Claude helper (D-1970, which refines D-1913 and D-1917).

What it is for. A proposal changes the recipe and its texts. The person takes the changes to the recipe together, with one tick, and every text (heading,
sentence, explanation, label and the other sentences of the recipe) with a tick of its own, so that a sentence that is not true can be refused without
losing the rest. This module splits a reviewed proposal into these two kinds and builds the proposal of what is ticked; that proposal goes through the same
review and the same one change as any other (`helper_proposal.review`, `apply_reviewed`). Nothing is written here and Shiny is not used.

How. The recipe before and after the proposal are compared in memory; a text that differs is one item. The changes are everything else. With the changes
taken, an unticked text is put back as it was; without them, a ticked text is written on the recipe as it is, when its place exists there.

PROVISIONAL (the builder's; the owner has not seen them): every tick is on at the start; every sentence; which keys of a recipe are texts (TEXT_KEYS,
NAME_MAPS and the `labs` layer). The one-page sheet of D-1913 is not built, so there are no sheet lines.

# @deps
# provides: class:TextItem, class:Parts, function:split, function:chosen, function:label, function:left_over
# consumes: libs/utils/src/utils/recipe_edit.py (apply_in_memory, SetValue, AddKey, RemoveKey), libs/utils/src/utils/component_names.py (is_family), libs/utils/src/utils/old_words.py (step_signature), app/blueprint/helper_proposal.py (Proposal, ProposedEdit)
# consumed_by: app/blueprint/helper_tab.py, app/tests/test_blueprint_helper_ticks.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 7.2), .claude/knowledge/decision_ledger.md (D-1970)
# @end_deps
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from typing import Any, Collection, Dict, List, Optional, Tuple

from app.blueprint.helper_proposal import Proposal, ProposedEdit
from utils.component_names import is_family
from utils.old_words import step_signature
from utils.recipe_edit import AddKey, RemoveKey, SetValue, apply_in_memory

TEXT_KEYS = ("ui_label", "description", "why", "comment", "subtitle", "figure_caption", "figure_remarks", "meaning")
NAME_MAPS = ("column_descriptions", "labels")          # {column: a text}: each entry is a text of its own
# Containers whose keys are names of the person's columns or aesthetics, never texts of the recipe.
_NAMES = ("named_exprs", "named_aggs", "mapping", "taxonomy", "filters")

Path = Tuple[Any, ...]


@dataclass(frozen=True)
class TextItem:
    """One text the proposal writes, changes or removes. `path` is where it stands in the recipe after the proposal (for a removed one, where it would
    stand), `before_path` where the same place is now (None: the proposal makes the place). `old` None: the text is new; `new` None: it is removed."""
    path: Path
    before_path: Optional[Path]
    old: Any
    new: Any


@dataclass(frozen=True)
class Parts:
    proposal: Proposal
    before: Any                      # the recipe now, resolved
    after: Any                       # the recipe after the whole proposal
    texts: Tuple[TextItem, ...]
    changes: bool                    # the proposal changes something that is not a text


def _is_text(value: Any) -> bool:
    return isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))


def _is_labs(node: dict) -> bool:
    name = node.get("name")
    return isinstance(name, str) and isinstance(node.get("params"), dict) and is_family(name, "labs")


def _slots(node: dict) -> Dict[Path, Any]:
    """{path below `node`: text} of the texts that stand directly on this element."""
    found: Dict[Path, Any] = {(key,): node[key] for key in TEXT_KEYS if key in node and _is_text(node[key])}
    for name in NAME_MAPS:
        if isinstance(node.get(name), dict):
            found.update({(name, key): value for key, value in node[name].items() if _is_text(value)})
    if _is_labs(node):
        found.update({("params", key): value for key, value in node["params"].items() if _is_text(value)})
    return found


def _bare(node: Any) -> Any:
    """`node` without its texts, to compare what is left."""
    if isinstance(node, list):
        return [_bare(v) for v in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        if key in TEXT_KEYS and _is_text(value):
            continue
        if key in NAME_MAPS or (key == "params" and _is_labs(node)):
            continue
        out[key] = value if key in _NAMES else _bare(value)
    return out


def _key(node: Any) -> str:
    return json.dumps(_bare(node), sort_keys=True, default=str)


def _pairs(before: list, after: list) -> Dict[int, int]:
    """{position after: position before} of the items of a list that are the same element: equal apart from texts (a moved one too), else the same action or name
    in a stretch that was changed."""
    olds, news = [_key(v) for v in before], [_key(v) for v in after]
    pairs: Dict[int, int] = {}
    changed = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, olds, news, autojunk=False).get_opcodes():
        if tag == "equal":
            pairs.update({j: i for i, j in zip(range(i1, i2), range(j1, j2))})
        elif tag == "replace":
            changed.append((range(i1, i2), range(j1, j2)))
    free = [i for i in range(len(before)) if i not in pairs.values()]
    for j in range(len(after)):                                        # a moved element
        i = next((i for i in free if j not in pairs and olds[i] == news[j]), None)
        if i is not None:
            pairs[j] = i
            free.remove(i)
    for gone, came in changed:
        for j in came:
            kind = _kind(after[j])
            i = next((i for i in gone if i in free and j not in pairs and _kind(before[i]) == kind), None)
            if i is not None:
                pairs[j] = i
                free.remove(i)
    return pairs


def _kind(node: Any) -> Any:
    return (node.get("action"), node.get("name")) if isinstance(node, dict) else type(node).__name__


def _compare(before: Any, after: Any, path: Path, before_path: Optional[Path], out: List[TextItem]) -> None:
    if isinstance(after, list):
        old = before if isinstance(before, list) else []
        pairs = _pairs(old, after)
        for j, value in enumerate(after):
            i = pairs.get(j)
            _compare(None if i is None else old[i], value, path + (j,), None if i is None else before_path + (i,), out)
        return
    if not isinstance(after, dict):
        return
    held = before if isinstance(before, dict) else None
    now, then = _slots(after), _slots(held) if held is not None else {}
    for slot in list(now) + [s for s in then if s not in now]:
        if now.get(slot) != then.get(slot):
            out.append(TextItem(path + slot, None if held is None else before_path, then.get(slot), now.get(slot)))
    for key, value in after.items():
        if key in NAME_MAPS or key in _NAMES or (key == "params" and _is_labs(after)) or (key in TEXT_KEYS and _is_text(value)):
            continue
        inner = held.get(key) if held is not None else None
        _compare(inner, value, path + (key,), None if inner is None else before_path + (key,), out)


def _slot_length(path: Path) -> int:
    return 2 if len(path) > 1 and path[-2] in NAME_MAPS + ("params",) else 1


def _get(value: Any, path: Path) -> Any:
    for part in path:
        value = value[part]
    return value


def _holds(value: Any, path: Path) -> bool:
    try:
        _get(value, path)
    except (KeyError, IndexError, TypeError):
        return False
    return True


def _write(recipe: Any, holder: Path, slot: Path, value: Any) -> List[Any]:
    """The edits that give the text at `holder` + `slot` the value `value` (None: no text) in `recipe`, and do them on `recipe`."""
    edits: List[Any] = []
    full = holder + slot
    if value is None:
        if _holds(recipe, full):
            edits.append(RemoveKey(full))
            if len(slot) == 2 and slot[0] in NAME_MAPS and len(_get(recipe, full[:-1])) == 1:
                edits.append(RemoveKey(full[:-1]))                      # no empty mapping is left behind
    elif _holds(recipe, full):
        edits.append(SetValue(full, value))
    elif len(slot) == 2 and not _holds(recipe, full[:-1]):
        edits.append(AddKey(holder, slot[0], {slot[1]: value}))
    else:
        edits.append(AddKey(full[:-1], full[-1], value))
    for edit in edits:
        updated = apply_in_memory(recipe, [edit])
        recipe.clear()
        recipe.update(updated)
    return edits


def split(recipe: Any, proposal: Proposal) -> Parts:
    """The texts of the proposal and whether it changes anything else. `recipe` is the recipe now, `proposal` a reviewed one (its edits can be placed)."""
    before = copy.deepcopy(recipe)
    after = apply_in_memory(recipe, [item.edit for item in proposal.edits])
    texts: List[TextItem] = []
    _compare(before, after, (), (), texts)
    bare = copy.deepcopy(after)
    for item in texts:                                                  # the proposal with every text put back
        cut = len(item.path) - _slot_length(item.path)
        if item.before_path is None:
            _write(bare, item.path[:cut], item.path[cut:], None)
        else:
            _write(bare, item.path[:cut], item.path[cut:], item.old)
    return Parts(proposal, before, after, tuple(texts), bare != before)


def chosen(parts: Parts, take_changes: bool, taken: Collection[int]) -> Proposal:
    """The proposal of what is ticked: the changes (all or none) and the texts whose numbers are in `taken`. A text whose place only the changes make is
    left out when they are not taken."""
    edits: List[ProposedEdit] = []
    if parts.changes and take_changes:
        edits = list(parts.proposal.edits)
        recipe = copy.deepcopy(parts.after)
        for n, item in enumerate(parts.texts):
            if n not in taken:
                cut = len(item.path) - _slot_length(item.path)
                old = None if item.before_path is None else item.old
                edits += [ProposedEdit(e, "a text that was not ticked stays as it is") for e in _write(recipe, item.path[:cut], item.path[cut:], old)]
    else:
        recipe = copy.deepcopy(parts.before)
        for n, item in enumerate(parts.texts):
            if n in taken and item.before_path is not None:
                slot = item.path[len(item.path) - _slot_length(item.path):]
                edits += [ProposedEdit(e, label(parts, item)) for e in _write(recipe, item.before_path, slot, item.new)]
    return replace(parts.proposal, edits=tuple(edits))


def label(parts: Parts, item: TextItem) -> str:
    """Where the text stands and what it is, in words."""
    words, last = [], None
    size = _slot_length(item.path)
    for part in item.path[:-size]:
        if isinstance(part, int):
            words.append(f"{'layer' if last == 'layers' else 'step' if last == 'steps' else 'item'} {part + 1}")
        elif part not in ("analysis_groups", "data_schemas", "additional_datasets_schemas", "joins", "plots", "steps", "layers", "wrangling"):
            words.append(str(part))
        last = part
    holder = _get(parts.after, item.path[:-size])
    step = isinstance(holder, dict) and "action" in holder
    key = item.path[-1]
    if size == 2:
        what = {"column_descriptions": f"explanation of column {key}", "labels": f"display name of column {key}"}.get(item.path[-2], f"figure text {key}")
    else:
        what = {"ui_label": "heading" if step else "name", "description": "sentence" if step else "description", "why": "reason", "comment": "note",
                "figure_caption": "figure caption", "figure_remarks": "remarks under the figure", "meaning": "meaning of the marker"}.get(key, str(key))
    text = f"{', '.join(words) or 'the recipe'}, {what}"
    return f"{text}: removed" if item.new is None else text


def _step_list(node: Any, key: Any = None) -> list:
    """The signatures (`utils.old_words.step_signature`) of every step under `node`, in order."""
    if isinstance(node, list):
        if key == "steps":
            return [step_signature(step) for step in node if isinstance(step, dict)]
        return [found for value in node for found in _step_list(value)]
    if not isinstance(node, dict):
        return []
    return [found for name, value in node.items() for found in _step_list(value, name)]


def _shows(plot: Any) -> Any:
    """What a plot shows: the table it reads, what stands where, and the shapes drawn; not its theme, labels or settings."""
    if not isinstance(plot, dict):
        return plot
    shapes = [layer.get("name") for layer in plot.get("layers") or () if isinstance(layer, dict) and is_family(str(layer.get("name")), "geom", "stat")]
    return (plot.get("from"), plot.get("mapping"), shapes)


def _under(recipe: Any, holder: Path) -> Any:
    """What a text at `holder` describes, as far as it is compared: the steps under a heading; a step; what a plot shows; else the steps under the element (a table,
    a join, a named place) and what its plots show."""
    if "plots" in holder[:-1]:
        return _shows(_get(recipe, holder[:holder.index("plots") + 2]))
    node = _get(recipe, holder)
    if isinstance(node, dict) and "action" in node:
        if "ui_label" not in node and "description" not in node:
            return _bare(node)
        group = [node]
        for step in _get(recipe, holder[:-1])[holder[-1] + 1:]:
            if isinstance(step, dict) and ("ui_label" in step or "description" in step):
                break
            group.append(step)
        return _bare(group)
    plots = node.get("plots") if isinstance(node, dict) else None
    return (_step_list(node), [_shows(plot) for plot in plots.values()] if isinstance(plots, dict) else None)


def left_over(parts: Parts, take_changes: bool, taken: Collection[int]) -> List[str]:
    """One plain line for each text that no longer agrees with what will be written (PROVISIONAL reading of D-1970). For the texts of a table, a join, a named place
    or a plot only a change of its steps (as `utils.old_words` compares them) or of what the plot shows counts (PROVISIONAL), so that the lines stay few."""
    if not parts.changes:
        return []
    lines = []
    for n, item in enumerate(parts.texts):
        size = _slot_length(item.path)
        differs = item.before_path is None or _under(parts.before, item.before_path) != _under(parts.after, item.path[:-size])
        name = label(parts, item)
        if not take_changes and n in taken:
            if item.before_path is None:
                lines.append(f"Left out: {name} has no place without the changes to the recipe.")
            elif differs:
                lines.append(f"Check: {name} was written for the changed recipe and may not be true without the changes.")
        elif take_changes and n not in taken and differs and item.old is not None:
            lines.append(f"Not taken: {name}. The old text stays and may still describe the recipe as it was before these changes.")
    return lines
