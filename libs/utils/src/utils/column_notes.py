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
from utils.recipe_uses import Event, RecipeUses
from utils.step_texts import FIELD_TEXT
from utils.step_words import step_words

FROM_DATA = "The name comes from the data. The recipe does not list it."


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
    origin = uses.origin(node_id, column)
    lines: List[str] = []
    text, older = "", None
    for event in origin.events:      # the newest explanation; a change after it is told, never hidden
        written = event.text if event.kind == "text" else _field_text(event)
        if written:
            text, older = written, None
        elif text and event.kind in ("changed", "made"):
            older = older or event
    if text:
        lines.append(text)
    if older:
        lines.append(f"This explanation was written before the column was changed at {namer(older.node)}, step {older.number}.")
    for source in (e for e in origin.events if e.kind == "source"):
        table = source.node.partition(":")[2]
        label = str((recipe_tiers.schema_bodies(raw).get(table) or {}).get("ui_label") or table)
        lines.append(f"From the file of {label}.")
        header = str((source.field or {}).get("original_name") or source.name)
        if header != column:
            lines.append(f'In the file: "{header}"')
    for made in (e for e in origin.events if e.kind == "made"):
        steps = uses.graph.node(made.node).steps
        words = step_words(steps[made.number - 1], uses.step_facts(made.node)[made.number - 1])
        lines.append(f"Made in {namer(made.node)}, step {made.number}: {words}")
    if origin.from_data:
        lines.append(FROM_DATA)
    return lines


def _field_text(event: Event) -> str:
    value = (event.field or {}).get(FIELD_TEXT) if event.kind == "source" else None
    return " ".join(value.split()) if isinstance(value, str) else ""
