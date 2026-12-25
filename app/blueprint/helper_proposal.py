"""The proposals of BLUEPRINT's Claude helper: their form, their strict reading, and how they become edits of the draft (slice BP-S16; design of BLUEPRINT
round 2, sections 7 and 7.2; D-1143, D-1150, ADR-076).

What it is for. The helper never writes a recipe. Its answer is a Proposal: an explanation, a list of edits (each with one line saying why and what it does
to the data), at most one question, and at most one request for data. The edits are the edit values of `utils.recipe_edit` (`SetValue`, `AddKey`,
`RemoveKey`, `InsertItem`, `RemoveItem`, `MoveItem`), the same ones the forms of BLUEPRINT make, so a proposal goes through the one edit path: it is
computed as ONE change on the draft (`DraftSession.change` with a `Compound`; each edit read back equal to the intended recipe, D-1139), shown, and written
only when the person clicks Apply (`apply_reviewed`, journal origin `claude`, one undo). Nothing here is applied silently.

The reading is strict: an answer that is not this form (a wrong type, an unknown operation, a missing field, a value that is not JSON) is refused with one
plain sentence and gives no edit (`ProposalRefused`).

Consumed by: `app/blueprint/helper_adapters.py` (it reads the answers of both backends with `parse_proposal`); the Claude panel (slice S20).
If deleted: the helper has no way to turn an answer into edits.

The helper never changes the contact of the recipe (`_keep_contact`).

STANDING RULE (D-1388): the helper changes only the recipe being worked on. `review` never changes a file that other places read: it gives this recipe's place its own copy of
the file first and puts the edit in the copy (`Reviewed.own_copies`).

PROVISIONAL (the builder's; the owner has not seen them): the JSON form below (names of the fields, a value written as JSON text in `value_json`, list
positions from 0), every sentence, the journal sentence "Claude's proposal: <first line of the explanation>".

# @deps
# provides: constant:PROPOSAL_SCHEMA, class:Proposal, class:ProposedEdit, class:DataRequest, class:ProposalRefused, class:Reviewed, class:NotApplicable, function:parse_proposal, function:review, function:apply_reviewed
# consumes: libs/utils/src/utils/recipe_edit.py (SetValue, AddKey, RemoveKey, InsertItem, RemoveItem, MoveItem, Compound, SplitInclude, Change, EditRefused, SharedFragment), libs/blueprint_arch/src/blueprint_arch/draft_session.py (DraftSession.change, DraftSession.commit)
# consumed_by: app/blueprint/helper_request.py, app/blueprint/helper_adapters.py, app/blueprint/helper_tab.py, app/tests/test_blueprint_helper.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 7, 7.2), .claude/knowledge/decision_ledger.md (D-1143, D-1150, D-1139)
# @end_deps
"""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Optional, Tuple, Union

from app.blueprint.helper_contact import NOT_SENT
from utils.recipe_edit import (AddKey, Change, Compound, EditRefused, InsertItem, MoveItem, RemoveItem, RemoveKey, SetValue, SharedFragment, SplitInclude)

OPERATIONS = ("set_value", "add_key", "remove_key", "insert_item", "remove_item", "move_item")

# The fields each operation needs (besides `op`, `path` and `why`).
_NEEDS = {
    "set_value": ("value_json",),
    "add_key": ("key", "value_json"),
    "remove_key": (),
    "insert_item": ("index", "value_json"),
    "remove_item": ("index",),
    "move_item": ("source", "target"),
}
_OPTIONAL_FIELDS = ("key", "value_json", "index", "source", "target")

_EDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "op": {"type": "string", "enum": list(OPERATIONS)},
        "path": {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "integer"}]},
                 "description": "Where the edit acts: the keys and list positions in the recipe as it reads with its included files resolved; list positions count from 0."},
        "key": {"type": "string", "description": "add_key only: the new key."},
        "value_json": {"type": "string", "description": "set_value, add_key, insert_item: the value written as JSON text."},
        "index": {"type": "integer", "description": "insert_item, remove_item: the list position, from 0."},
        "source": {"type": "integer", "description": "move_item: the position of the item to move, from 0."},
        "target": {"type": "integer", "description": "move_item: its new position, from 0."},
        "why": {"type": "string", "description": "One line: why, and what the edit does to the data."},
    },
    "required": ["op", "path", "why"],
    "additionalProperties": False,
}

_DATA_REQUEST_SCHEMA = {
    "type": "object",
    "properties": {
        "table": {"type": "string", "description": "The id of the table whose first rows you need."},
        "rows": {"type": "integer", "description": "How many rows, from the first one."},
        "columns": {"type": "array", "items": {"type": "string"}, "description": "Only these columns; omit for all."},
        "reason": {"type": "string", "description": "One line: why the data is needed."},
    },
    "required": ["table", "rows", "reason"],
    "additionalProperties": False,
}

PROPOSAL_SCHEMA = {
    "type": "object",
    "properties": {
        "explanation": {"type": "string", "description": "A short explanation for the person."},
        "edits": {"type": "array", "items": _EDIT_SCHEMA, "description": "The edits of the draft; empty when you only ask or explain."},
        "question": {"type": "string", "description": "One question for the person when the request is unclear; omit otherwise."},
        "data_request": {**_DATA_REQUEST_SCHEMA, "description": "Ask for data values only when you need them to test the recipe; the person is asked first."},
    },
    "required": ["explanation", "edits"],
    "additionalProperties": False,
}


class ProposalRefused(ValueError):
    """An answer that is not a Proposal; the message is one plain sentence."""


@dataclass(frozen=True)
class DataRequest:
    """What the helper asks to see: the first `rows` rows of table `table` (only `columns` when given), and why."""
    table: str
    rows: int
    columns: Optional[Tuple[str, ...]]
    reason: str


@dataclass(frozen=True)
class ProposedEdit:
    """One edit of the draft and its line for the person."""
    edit: Union[SetValue, AddKey, RemoveKey, InsertItem, RemoveItem, MoveItem]
    why: str


@dataclass(frozen=True)
class Proposal:
    explanation: str
    edits: Tuple[ProposedEdit, ...]
    question: str = ""
    data_request: Optional[DataRequest] = None


def _absent(value: Any) -> bool:
    return value is None or value == ""


def _text(value: Any, what: str) -> str:
    if not isinstance(value, str):
        raise ProposalRefused(f"{what} is not text")
    return value


def _whole(value: Any, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProposalRefused(f"{what} is not a whole number")
    return value


def _path(value: Any, n: int) -> Tuple[Any, ...]:
    if not isinstance(value, list):
        raise ProposalRefused(f"the path of edit {n} is not a list")
    for part in value:
        if isinstance(part, bool) or not isinstance(part, (str, int)):
            raise ProposalRefused(f"the path of edit {n} holds {part!r}, which is neither a key nor a list position")
    return tuple(value)


def _value(text: Any, n: int) -> Any:
    raw = _text(text, f"the value of edit {n}")
    try:
        return json.loads(raw)
    except ValueError as error:
        raise ProposalRefused(f"the value of edit {n} is not JSON ({error.msg})")


def _edit(item: Any, n: int) -> ProposedEdit:
    if not isinstance(item, dict):
        raise ProposalRefused(f"edit {n} is not an object")
    unknown = sorted(set(item) - {"op", "path", "why", *_OPTIONAL_FIELDS})
    if unknown:
        raise ProposalRefused(f"edit {n} has fields the app does not know: {', '.join(unknown)}")
    op = item.get("op")
    if op not in OPERATIONS:
        raise ProposalRefused(f"edit {n} has the operation {op!r}, which is not one of {', '.join(OPERATIONS)}")
    why = _text(item.get("why"), f"the line of edit {n}").strip()
    if not why:
        raise ProposalRefused(f"edit {n} does not say why")
    path = _path(item.get("path"), n)
    needs = _NEEDS[op]
    for field in needs:
        if _absent(item.get(field)):
            raise ProposalRefused(f"edit {n} ({op}) has no {field}")
    for field in _OPTIONAL_FIELDS:
        if field not in needs and not _absent(item.get(field)):
            raise ProposalRefused(f"edit {n} ({op}) has a {field}, which {op} does not take")
    if op == "set_value":
        edit = SetValue(path, _value(item["value_json"], n))
    elif op == "add_key":
        edit = AddKey(path, _text(item["key"], f"the key of edit {n}"), _value(item["value_json"], n))
    elif op == "remove_key":
        edit = RemoveKey(path)
    elif op == "insert_item":
        edit = InsertItem(path, _whole(item["index"], f"the position of edit {n}"), _value(item["value_json"], n))
    elif op == "remove_item":
        edit = RemoveItem(path, _whole(item["index"], f"the position of edit {n}"))
    else:
        edit = MoveItem(path, _whole(item["source"], f"the position of edit {n}"), _whole(item["target"], f"the new position of edit {n}"))
    if op == "remove_key" and not path:
        raise ProposalRefused(f"edit {n} would remove the whole recipe")
    return ProposedEdit(edit, why)


def _data_request(item: Any) -> Optional[DataRequest]:
    if item is None:
        return None
    if not isinstance(item, dict):
        raise ProposalRefused("the request for data is not an object")
    unknown = sorted(set(item) - {"table", "rows", "columns", "reason"})
    if unknown:
        raise ProposalRefused(f"the request for data has fields the app does not know: {', '.join(unknown)}")
    table = _text(item.get("table"), "the table of the request for data").strip()
    if not table:
        raise ProposalRefused("the request for data names no table")
    rows = _whole(item.get("rows"), "the number of rows of the request for data")
    if rows < 1:
        raise ProposalRefused("the request for data asks for no row")
    reason = _text(item.get("reason"), "the reason of the request for data").strip()
    if not reason:
        raise ProposalRefused("the request for data does not say why")
    columns = item.get("columns")
    if columns is not None:
        if not isinstance(columns, list) or not all(isinstance(c, str) and c for c in columns):
            raise ProposalRefused("the columns of the request for data are not a list of names")
        columns = tuple(columns) or None
    return DataRequest(table, rows, columns, reason)


def parse_proposal(data: Any) -> Proposal:
    """Read one answer (the JSON object of a backend) as a Proposal, strictly; `ProposalRefused` with one plain sentence otherwise."""
    if not isinstance(data, dict):
        raise ProposalRefused("the answer is not a JSON object")
    unknown = sorted(set(data) - {"explanation", "edits", "question", "data_request"})
    if unknown:
        raise ProposalRefused(f"the answer has fields the app does not know: {', '.join(unknown)}")
    explanation = _text(data.get("explanation"), "the explanation").strip()
    edits = data.get("edits")
    if not isinstance(edits, list):
        raise ProposalRefused("the edits are not a list")
    question = data.get("question")
    question = "" if question is None else _text(question, "the question").strip()
    proposal = Proposal(explanation, tuple(_edit(item, n) for n, item in enumerate(edits, start=1)), question,
                        _data_request(data.get("data_request")))
    if not (proposal.explanation or proposal.edits or proposal.question or proposal.data_request):
        raise ProposalRefused("the answer is empty")
    return proposal


# -- from a proposal to a change of the draft: the one edit path ------------------------------------------------------------------------------------------

CONTACT_KEPT = "The contact was kept as it is."
BLOCK_KEPT = "The contact was kept as it is, so the removal or replacement of the info block was left out."


@dataclass(frozen=True)
class Reviewed:
    """The change the proposal makes, computed and checked, NOT written: to be shown (the files before and after) and written only on Apply.
    `own_copies` lists `(shared file, the copy this recipe gets)` for each file other places read: the helper changes only the recipe being worked on (D-1388),
    so a change to a shared file goes into this recipe's own copy and the other places keep reading the old file."""
    proposal: Proposal
    change: Change
    own_copies: Tuple[Tuple[str, str], ...] = ()
    contact_kept: str = ""                   # the sentence for the person when an edit of the contact was left out


@dataclass(frozen=True)
class NotApplicable:
    """The proposal cannot be applied to the draft as it is; nothing was written. `shared` is True only when a fragment other places read could not be given an own copy."""
    proposal: Proposal
    reason: str
    shared: bool = False
    contact_kept: str = ""


def _with_contact(info: Any, current: dict) -> Any:
    """A new `info` value of a proposal with the contact the recipe has now (`current` is `{"contact": value}`, or empty when it has none)."""
    if not isinstance(info, dict):
        return info
    kept = {key: value for key, value in info.items() if key != "contact"}
    return {**kept, **current}


def _keep_contact(proposal: Proposal, recipe: Any) -> Tuple[Proposal, str]:
    """A proposal never changes the contact of the recipe (question 561: it is not sent, so the helper cannot know it; the person fills it in by hand).
    Edits of the contact are left out; a new `info` or a new recipe gets the contact the recipe has. Returns the proposal and the sentence for the person (empty when nothing was left out)."""
    info = recipe.get("info") if isinstance(recipe, dict) else None
    current = {"contact": info["contact"]} if isinstance(info, dict) and "contact" in info else {}
    top = {"contact": recipe["contact"]} if isinstance(recipe, dict) and "contact" in recipe else {}
    edits, kept = [], ""
    for item in proposal.edits:
        edit = item.edit
        path = tuple(edit.path)
        added = path + (edit.key,) if isinstance(edit, AddKey) else path
        if added[:2] == ("info", "contact") or added[:1] == ("contact",):
            kept = kept or CONTACT_KEPT
            continue
        if current and added == ("info",) and (isinstance(edit, RemoveKey) or (isinstance(edit, SetValue) and not isinstance(edit.value, dict))):
            kept = BLOCK_KEPT
            continue
        if isinstance(edit, (SetValue, AddKey)) and added in ((), ("info",)):
            value = edit.value
            if added == ("info",):
                value = _with_contact(value, current)
            elif isinstance(value, dict):
                if "info" in value or current:
                    value = {**value, "info": _with_contact(value.get("info", {}), current)}
                value = _with_contact(value, top)
            if value != edit.value:
                kept = kept or CONTACT_KEPT
                item = ProposedEdit(replace(edit, value=value), item.why)
        edits.append(item)
    return replace(proposal, edits=tuple(edits)), kept


def _holds_marker(value: Any) -> bool:
    if isinstance(value, str):
        return NOT_SENT.lower() in value.lower()
    if isinstance(value, dict):
        return any(_holds_marker(part) for pair in value.items() for part in pair)
    return isinstance(value, (list, tuple)) and any(_holds_marker(part) for part in value)


def _what(proposal: Proposal) -> str:
    first = proposal.explanation.splitlines()[0].strip() if proposal.explanation.strip() else f"{len(proposal.edits)} edit(s)"
    return f"Claude's proposal: {first}"


def _own_place(proposal: Proposal, places: Tuple[Tuple[Any, ...], ...]) -> Optional[Tuple[Any, ...]]:
    """The place (an `!include` path) that gets the own copy: the longest place that a path of the proposal runs through; else the first place."""
    best: Optional[Tuple[Any, ...]] = None
    for item in proposal.edits:
        path = tuple(getattr(item.edit, "path", ()))
        for place in places:
            if path[:len(place)] == tuple(place) and (best is None or len(place) > len(best)):
                best = tuple(place)
    return best if best is not None else (tuple(places[0]) if places else None)


def _free_copy_name(folder: Path, taken: Tuple[str, ...], place: Tuple[Any, ...]) -> str:
    stem = "_".join(str(p) for p in place if isinstance(p, str)) or "copy"
    name, n = f"wrangling/{stem}.yaml", 1
    while (folder / name).exists() or name in taken:
        n += 1
        name = f"wrangling/{stem}_{n}.yaml"
    return name


def review(session: Any, proposal: Proposal) -> Union[Reviewed, NotApplicable]:
    """Compute the change of all the edits of `proposal` on the draft of `session` (a `DraftSession`) as ONE change, through the same edit path as a form;
    nothing is written. A proposal with no edit, or an edit that cannot be placed so that the recipe reads as intended, is not applicable, with the reason.

    STANDING RULE (D-1388): the helper changes only the recipe being worked on. An edit that falls in a file other places read does not change those places:
    this recipe's place gets its own copy of the file first (`SplitInclude`, one change, one undo), and the edit lands in the copy."""
    if not proposal.edits:
        return NotApplicable(proposal, "the proposal holds no edit")
    proposal, kept = _keep_contact(proposal, session.recipe()[0])
    if not proposal.edits:
        return NotApplicable(proposal, "its only changes were to the contact", contact_kept=kept)
    # the contact's own place is out of the edits by now: the marker anywhere else would be written into the recipe as text
    if any(_holds_marker((getattr(item.edit, "value", None), getattr(item.edit, "key", None))) for item in proposal.edits):
        return NotApplicable(proposal, f'it would write "{NOT_SENT}", the words that stand for the contact of your recipe, into another place', contact_kept=kept)
    what = _what(proposal)
    whys = tuple(item.why for item in proposal.edits)
    splits: list = []
    copies: list = []
    folder = Path(session.recipe_folder)
    for _ in range(len(proposal.edits) + 8):                 # each round gives one more place its own copy; a recipe has a finite number of places
        compound = Compound(tuple(splits) + tuple(item.edit for item in proposal.edits), what, whys)
        try:
            return Reviewed(proposal, session.change(compound, change_shared=False), tuple(copies), kept)
        except SharedFragment as error:
            place = _own_place(proposal, error.places)
            if place is None:
                return NotApplicable(proposal, str(error), shared=True)
            new_file = _free_copy_name(folder, tuple(split.new_file for split in splits), place)
            splits.append(SplitInclude(place, new_file))
            copies.append((error.file.name, new_file))
        except EditRefused as error:
            return NotApplicable(proposal, str(error))
    return NotApplicable(proposal, "the file the edits fall in could not be given its own copy", shared=True)


def apply_reviewed(session: Any, reviewed: Reviewed) -> dict:
    """Write a reviewed proposal on the person's click: one change in the journal, origin `claude`, one undo. Refused (`EditRefused`, nothing written) when
    a file of the draft changed since the review."""
    return session.commit(reviewed.change, origin="claude")
