"""What is said of a column when the user points at its name (D-2016, D-2017, D-2019): the explanation the recipe writes, where the column comes from or is made, and the header of the file
when it differs. One source for every user space; the words are PROVISIONAL. Pure: recipe in, lines out; it reads no file and no table.

# @deps
# provides: function:column_notes
# consumes: libs/utils/src/utils/recipe_uses.py (RecipeUses.origin), libs/utils/src/utils/place_names.py (place_name), libs/utils/src/utils/step_words.py (step_words), libs/utils/src/utils/step_texts.py, libs/utils/src/utils/recipe_tiers.py
# consumed_by: libs/utils/tests/test_column_notes.py
# doc: .claude/design/recipe_format_spec.md
# @end_deps
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List

from utils import recipe_tiers
from utils.place_names import place_namer
from utils.recipe_uses import Event, Origin, RecipeUses
from utils.step_texts import FIELD_TEXT
from utils.step_words import step_words

FROM_DATA = "The name comes from the data. The recipe does not list it."
BEFORE_THE_JOIN = "Before the join"


def column_notes(raw: Any) -> Dict[str, Dict[str, List[str]]]:
    """{place (node id of the recipe graph): {column: lines}} for every column of which something can be said; a plot has no place here. {} when the recipe cannot be read as connected places."""
    uses = RecipeUses(raw, ())
    if uses.graph is None:
        return {}
    namer = place_namer(raw, uses.graph)
    found: Dict[str, Dict[str, List[str]]] = {}
    for node_id in uses.graph.nodes():
        if uses.graph.node(node_id).kind == "P":
            continue
        for column in uses.columns_at(node_id):
            lines = _lines(raw, uses, namer, node_id, column)
            if lines:
                found.setdefault(node_id, {})[column] = lines
    return found


def _lines(raw: Any, uses: RecipeUses, namer: Callable[[str], str], node_id: str, column: str) -> List[str]:
    return _said(raw, uses, namer, column, uses.origin(node_id, column))


def _label(raw: Any, table: str) -> str:
    return str((recipe_tiers.schema_bodies(raw).get(table) or recipe_tiers.collection_body(raw, table) or {}).get("ui_label") or table)


def _step_said(uses: RecipeUses, namer: Callable[[str], str], event: Event) -> str:
    words = step_words(uses.graph.node(event.node).steps[event.number - 1], uses.step_facts(event.node)[event.number - 1])
    return f"step {event.number} of {namer(event.node)}: {words}"


def _said(raw: Any, uses: RecipeUses, namer: Callable[[str], str], column: str, origin: Origin) -> List[str]:
    events, sides, from_data = origin.events, origin.sides, origin.from_data
    replaced = [i for i, event in enumerate(events) if event.kind == "replaced"]
    if replaced:                     # another meaning under the old name: nothing said before that step holds
        events, sides, from_data = events[replaced[-1] + 1:], (), False
    text, older, changes = "", None, []
    for event in events:      # the newest explanation; a change after it is told, never hidden
        written = event.text if event.kind == "text" else _field_text(event)
        if written:
            text, older, changes = written, None, []
        elif event.kind == "changed":
            if text:
                older = older or event
            else:
                changes.append(event)
    lines: List[str] = []
    if text:
        lines.append(text)
    if older:
        lines.append(f"This explanation was written before the column was changed by step {older.number} of {namer(older.node)}.")
    if sides and not text:      # the column holds the values of two: each is told under the name of its table
        for table, side in sides:
            tables = _file_tables(side) or ([table] if table else [])
            name = " and ".join(_label(raw, t) for t in tables) or BEFORE_THE_JOIN
            lines.extend(f"{name}: {line}" for line in _said(raw, uses, namer, column, side))
    for source in (e for e in events if e.kind == "source"):
        lines.append(f"From the file of {_label(raw, source.node.partition(':')[2])}.")
        header = str((source.field or {}).get("original_name") or source.name)
        if header != column:
            lines.append(f'In the file: "{header}"')
    lines.extend(f"Made in {_step_said(uses, namer, made)}" for made in events if made.kind == "made")
    lines.extend(f"Changed by {_step_said(uses, namer, changed)}" for changed in changes)
    if from_data:
        lines.append(FROM_DATA)
    return lines


def _file_tables(origin: Origin) -> List[str]:
    """The tables whose files the column holds values of, in order."""
    found = [e.node.partition(":")[2] for e in origin.events if e.kind == "source"]
    for _, side in origin.sides:
        found.extend(_file_tables(side))
    return list(dict.fromkeys(found))


def _field_text(event: Event) -> str:
    value = (event.field or {}).get(FIELD_TEXT) if event.kind == "source" else None
    return " ".join(value.split()) if isinstance(value, str) else ""
