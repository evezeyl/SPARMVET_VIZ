"""Before an export, a changed heading or sentence of the recipe is said to the user (item 649, D-2063). No Shiny.

A changed heading or sentence builds no table again (it is in no key) and is shown as soon as the recipe is loaded. The export is another matter: the texts travel in it, so the
user looks at them first. This module keeps, for each recipe, the texts that were CHECKED: those of the first export when nothing was recorded, and those of an export made after
the user was told. When the texts a page would export are none of these, the export builds the tables again, stops, says the old and the new text, and is made at the next press.
The record is in `logs/step_texts/` of the app folder (not in `tables`, which the user may delete). One user folder has one record: what one person checked counts for everybody who
uses that folder. Words and the place of the record are PROVISIONAL.

# @deps
# provides: function:record_path, function:texts_of, function:texts_hash, function:read_record, function:add_state, function:can_keep, function:unknown_text, function:changed_lines, function:stop_text, function:rebuild_tables
# consumes: libs/utils/src/utils/step_texts.py (recipe_texts), libs/utils/src/utils/portable_names.py (ascii_token), app/modules/export_places.py (PlaceReader, places_with_files)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_step_text_export.py
# doc: .claude/design/spaces/HOME.md section 24
# @end_deps
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, List, Optional

from app.modules.export_places import PlaceReader, places_with_files
from utils.portable_names import ascii_token
from utils.step_texts import column_texts, recipe_texts

FOLDER = "step_texts"
KEPT = 20      # checked states kept for a recipe
NAME_LIMIT = 100      # characters of the recipe in the name of its record: short enough for every file system and for the path budget of Windows


def record_path(logs_folder: Path, recipe_id: str) -> Path:
    """The record of one recipe: one for every session and every page, because a changed text reaches the app with a new session."""
    name = ascii_token(recipe_id)
    if len(name) > NAME_LIMIT:      # a long id (each accented letter takes four characters here) is cut and told apart by its digest; no token holds a "-", so a cut name is never another's
        name = f"{name[:NAME_LIMIT]}-{hashlib.sha256(recipe_id.lower().encode('utf-8')).hexdigest()[:16]}"
    return Path(logs_folder) / FOLDER / f"{name}.json"


def texts_of(raw: Any) -> dict:
    """The texts of a recipe as the record holds them: {"steps": {place: [[heading, sentence], ...]}, "columns": {place: [[column, explanation], ...]}}."""
    return {kind: {place: [list(pair) for pair in pairs] for place, pairs in read(raw).items()} for kind, read in (("steps", recipe_texts), ("columns", column_texts))}


def texts_hash(texts: dict) -> str:
    return hashlib.sha256(json.dumps(texts, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def read_record(path: Path) -> Optional[list]:
    """The checked states of the texts, each {"hash", "steps", "columns"}, the last checked at the end; None when nothing was ever recorded; [] when there is a record that cannot be read."""
    try:
        states = json.loads(path.read_text(encoding="utf-8"))["states"]
        if states and all(isinstance(state["hash"], str) and isinstance(state["steps"], dict) and isinstance(state["columns"], dict) for state in states):
            return states
    except (FileNotFoundError, NotADirectoryError):
        return None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return []


def add_state(path: Path, texts: dict) -> None:
    """Keep these texts as checked, as the last one. Several states are kept, so that a session on an older copy does not ask again for words that were already checked.
    Written whole and put in place at once; of two that write at the same moment one state can be lost, and it is then asked about again."""
    path.parent.mkdir(parents=True, exist_ok=True)
    this = {"hash": texts_hash(texts), **texts}
    states = [*(state for state in read_record(path) or [] if state["hash"] != this["hash"]), this][-KEPT:]
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as scratch:
        json.dump({"states": states}, scratch, ensure_ascii=False, indent=1)
    os.replace(scratch.name, path)


def can_keep(path: Path) -> bool:
    """Whether a record can be written at all."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp"):
            return True
    except OSError:
        return False


def _said(pair: list) -> str:
    return f"'{pair[0]}'" + (f" (sentence: '{pair[1]}')" if pair[1] else "")


def changed_lines(old: dict, new: dict, place_name: Callable[[str], str]) -> List[str]:
    """One line for each heading, sentence or explanation of a column that changed, came or went, with the old and the new words. `old`, `new`: as `texts_of`."""
    return _column_lines(old["columns"], new["columns"], place_name) + _step_lines(old["steps"], new["steps"], place_name)


def _column_lines(old: dict, new: dict, place_name: Callable[[str], str]) -> List[str]:
    lines: List[str] = []
    for place in [*new, *(p for p in old if p not in new)]:
        before, after = [tuple(p) for p in old.get(place, [])], [tuple(p) for p in new.get(place, [])]
        for column in dict.fromkeys(name for name, _ in [*after, *before]):
            was, now = [t for n, t in before if n == column], [t for n, t in after if n == column]
            if was == now:
                continue
            said = f"{place_name(place)}: the explanation of the column {column}"
            if not was:
                lines.append(f"{said} is new: '{' / '.join(now)}'.")
            elif not now:
                lines.append(f"{said} is gone: '{' / '.join(was)}'.")
            else:
                lines.append(f"{said} was '{' / '.join(was)}' and is now '{' / '.join(now)}'.")
    return lines


def _step_lines(old: dict, new: dict, place_name: Callable[[str], str]) -> List[str]:
    lines: List[str] = []
    for place in [*new, *(p for p in old if p not in new)]:
        before, after = [list(p) for p in old.get(place, [])], [list(p) for p in new.get(place, [])]
        if before == after:
            continue
        where = place_name(place)
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=[p[0] for p in before], b=[p[0] for p in after], autojunk=False).get_opcodes():
            if tag == "equal":
                for was, now in zip(before[i1:i2], after[j1:j2]):
                    if was[1] != now[1]:
                        lines.append(f"{where}: the sentence under '{now[0]}' was '{was[1]}' and is now '{now[1]}'.")
                continue
            paired = min(i2 - i1, j2 - j1) if tag == "replace" else 0
            for was, now in zip(before[i1:i1 + paired], after[j1:j1 + paired]):
                lines.append(f"{where}: the heading {_said(was)} is now {_said(now)}.")
            lines.extend(f"{where}: the heading {_said(was)} is gone." for was in before[i1 + paired:i2])
            lines.extend(f"{where}: a new heading {_said(now)}." for now in after[j1 + paired:j2])
    return lines


_AGAIN = "The tables were built again. Read the texts in the right panel (Audit mode), then press Export again to make the export."
NOT_KEPT = "The words you check cannot be kept in the app folder, so they are asked about again after a reload."


def stop_text(lines: List[str]) -> str:
    return "\n".join(["The export has not been made.",
                      "Headings, sentences or explanations of columns of the recipe changed since they were last checked here:", "",
                      *(f"- {line}" for line in lines), "", _AGAIN])


def unknown_text(texts: dict, why: str, place_name: Callable[[str], str]) -> str:
    """The stop when there is nothing to compare with: `why`, then the texts as they are."""
    lines = [f"- {place_name(place)}: {_said(pair)}." for place, pairs in texts["steps"].items() for pair in pairs]
    lines += [f"- {place_name(place)}: the column {name}: '{text}'." for place, pairs in texts["columns"].items() for name, text in pairs]
    return "\n".join(["The export has not been made.", why, "These are the headings, sentences and explanations of columns of the recipe:", "", *lines, "", _AGAIN])


def rebuild_tables(orchestrator, recipe_id: str, tables_folder: Path, keys, graph, told: Optional[Callable] = None) -> None:
    """Build every stored table of the recipe again from the recipe and the data, in a folder of its own, then put each in the place of the stored one (never a moment with none)."""
    tables_folder = Path(tables_folder)
    tables_folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tables_folder, prefix=".again_") as scratch:
        reader = PlaceReader(orchestrator, recipe_id, Path(scratch), keys, told)
        for place in places_with_files(graph):
            reader.place(graph, place.node)
        for built in Path(scratch).glob("*.parquet"):
            os.replace(built, tables_folder / built.name)
