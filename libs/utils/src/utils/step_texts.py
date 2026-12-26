"""The texts a recipe writes for the reader on a step or a source column: the heading and sentence of a group of steps (item 579: `ui_label`, `description`), the explanations of the columns a step makes
(`column_descriptions`) and the explanation of a column of a file (`description` of an input field; D-2016, D-2017).

A group runs from a step with `ui_label` to the next one, inside one step list. The texts are words for the reader: they enter no result and no key of a stored table
(D-2050, D-2063).

# @deps
# provides: function:without_recipe_step_texts, function:without_field_texts, function:column_texts, constant:STEP_WORD_KEYS, constant:COLUMN_TEXTS, constant:TEXT_KEYS, class:Group, function:step_groups, function:without_step_texts, function:recipe_texts
# consumes: libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/recipe_tiers.py (is_audit_step)
# consumed_by: libs/utils/src/utils/ui_schema.py, libs/utils/src/utils/table_keys.py, libs/utils/src/utils/recipe_guide.py, app/modules/audit_tiers.py, app/modules/step_text_check.py
# @end_deps
"""
from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Tuple

HEADING = "ui_label"
SENTENCE = "description"
TEXT_KEYS = (HEADING, SENTENCE)
COLUMN_TEXTS = "column_descriptions"      # a step: {column it makes or changes: explanation}
FIELD_TEXT = "description"                # an input field: the explanation of the column of the file
STEP_WORD_KEYS = TEXT_KEYS + (COLUMN_TEXTS,)      # every key of a step that is words for the reader


class Group(NamedTuple):
    """The steps `start` to `end - 1` (0-based) of one list. `heading` is "" for a step before the first heading, which stands alone."""
    heading: str
    sentence: str
    start: int
    end: int


def _text(step: Any, key: str) -> str:
    value = step.get(key) if isinstance(step, dict) else None
    return " ".join(value.split()) if isinstance(value, str) else ""


def step_groups(steps: list) -> List[Group]:
    """The groups of one step list, in order; together they hold every step once."""
    groups: List[Group] = []
    for index, step in enumerate(steps):
        heading = _text(step, HEADING)
        if heading:
            groups.append(Group(heading, _text(step, SENTENCE), index, index + 1))
        elif groups and groups[-1].heading:
            groups[-1] = groups[-1]._replace(end=index + 1)
        else:
            groups.append(Group("", "", index, index + 1))
    return groups


def without_step_texts(steps: Any) -> Any:
    """The step list without the words for the reader (what a key of a stored table reads); anything that is no list as it is."""
    if not isinstance(steps, list):
        return steps
    return [{k: v for k, v in step.items() if k not in STEP_WORD_KEYS} if isinstance(step, dict) else step for step in steps]


def without_field_texts(fields: Any) -> Any:
    """The `input_fields` of a table without the explanations of its columns; anything that is no mapping as it is."""
    if not isinstance(fields, dict):
        return fields
    return {name: {k: v for k, v in field.items() if k != FIELD_TEXT} if isinstance(field, dict) else field for name, field in fields.items()}


def without_recipe_step_texts(raw: Any) -> Any:
    """A whole flat recipe without the headings, sentences and explanations of columns in it: two recipes equal in this form differ in words for the reader only, and no table and no figure differs."""
    if isinstance(raw, dict):
        return {k: without_step_texts(v) if k == "steps" and isinstance(v, list) else without_field_texts(v) if k == "input_fields" else without_recipe_step_texts(v)
                for k, v in raw.items()}
    if isinstance(raw, list):
        return [without_recipe_step_texts(item) for item in raw]
    return raw


def recipe_texts(raw: Any) -> Dict[str, List[Tuple[str, str]]]:
    """{place (node id of the recipe graph): [(heading, sentence), ...]} for every place of the recipe that holds a heading."""
    from utils.recipe_graph import build_graph
    from utils.recipe_tiers import is_audit_step

    graph = build_graph(raw)
    found: Dict[str, List[Tuple[str, str]]] = {}
    for nid in graph.nodes():
        groups = step_groups([s for s in graph.node(nid).steps if not (isinstance(s, dict) and is_audit_step(s))])
        texts = [(g.heading, g.sentence) for g in groups if g.heading]
        if texts:
            found[nid] = texts
    return found


def column_texts(raw: Any) -> Dict[str, List[Tuple[str, str]]]:
    """{place: [(column, explanation), ...]} of the explanations the recipe writes: those of the columns of a file at `T1:<table>`, then those of the steps of each place, in order."""
    from utils.recipe_graph import build_graph
    from utils.recipe_tiers import is_audit_step, schema_bodies

    found: Dict[str, List[Tuple[str, str]]] = {}
    for table, body in schema_bodies(raw).items():
        fields = body.get("input_fields") if isinstance(body, dict) else None
        for name, field in (fields.items() if isinstance(fields, dict) else ()):
            if _text(field, FIELD_TEXT):
                found.setdefault(f"T1:{table}", []).append((str(name), _text(field, FIELD_TEXT)))
    graph = build_graph(raw)
    for nid in graph.nodes():
        for step in graph.node(nid).steps:
            texts = step.get(COLUMN_TEXTS) if isinstance(step, dict) and not is_audit_step(step) else None
            for name in (texts if isinstance(texts, dict) else ()):
                if _text(texts, name):
                    found.setdefault(nid, []).append((str(name), _text(texts, name)))
    return found
