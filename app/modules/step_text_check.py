"""Before an export, a changed heading or sentence of the recipe is said to the user (item 649, D-2063). No Shiny.

A changed heading or sentence builds no table again (it is in no key) and is shown as soon as the recipe is loaded. The export is another matter: the texts travel in it, so the
user looks at them first. This module keeps, for each recipe and session, the texts that were last CHECKED: written when the recipe is first opened on that session, and again
when an export is made after the user was told of a change. When the texts of the recipe differ from them, the export builds the tables again, stops, says the old and the new
text, and is made at the next press. Words and the place of the record are PROVISIONAL.

# @deps
# provides: function:record_path, function:texts_of, function:read_record, function:write_record, function:changed_lines, function:stop_text, function:rebuild_tables
# consumes: libs/utils/src/utils/step_texts.py (recipe_texts), libs/utils/src/utils/portable_names.py (ascii_token), app/modules/export_places.py (PlaceReader, places_with_files)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_step_text_export.py
# doc: .claude/design/spaces/HOME.md section 24
# @end_deps
"""
from __future__ import annotations

import difflib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, List, Optional

from app.modules.export_places import PlaceReader, places_with_files
from utils.portable_names import ascii_token
from utils.step_texts import recipe_texts

FOLDER = "step_texts"


def record_path(tables_folder: Path, recipe_id: str, session_id: str) -> Path:
    """The record of one recipe on one session (a session holds its own copy of the recipe, so its texts are its own)."""
    return Path(tables_folder) / FOLDER / f"{ascii_token(recipe_id)}@{ascii_token(session_id or 'no-session')}.json"


def texts_of(raw: Any) -> dict:
    """The texts of a recipe as the record holds them: {place: [[heading, sentence], ...]}."""
    return {place: [list(pair) for pair in pairs] for place, pairs in recipe_texts(raw).items()}


def read_record(path: Path) -> Optional[dict]:
    """The texts last checked; None when nothing was ever recorded. A record that cannot be read counts as nothing checked ({}): every text is then said."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {}
    texts = data.get("steps") if isinstance(data, dict) else None
    return texts if isinstance(texts, dict) else {}


def write_record(path: Path, texts: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix(".tmp")
    scratch.write_text(json.dumps({"steps": texts}, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(scratch, path)


def _said(pair: list) -> str:
    return f"'{pair[0]}'" + (f" (sentence: '{pair[1]}')" if pair[1] else "")


def changed_lines(old: dict, new: dict, place_name: Callable[[str], str]) -> List[str]:
    """One line for each heading or sentence that changed, came or went, with the old and the new words."""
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


def stop_text(lines: List[str]) -> str:
    return "\n".join(["The export has not been made.",
                      "Headings or sentences of the recipe changed since they were last checked here:", "",
                      *(f"- {line}" for line in lines), "",
                      "The tables were built again. Read the texts in the right panel (Audit mode), then press Export again to make the export."])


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
