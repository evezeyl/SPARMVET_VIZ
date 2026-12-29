"""The choices a user made in a tool of TEST_LAB, in plain words, for the right panel (item 345; PROVISIONAL words in `words.py`). Pure: no Shiny.

The tools Dummy data and Anonymise keep their own controls in the page (`app/handlers/test_lab_handlers.py`, one root input per control). The right panel
needs to say what the user chose in the open tool, so this module is given a reader `read(name)` (the value of a control by its id, `None` when it has no value) and returns the sentences. It
decides nothing and changes nothing; a control that holds only its starting value and that no file makes meaningful is not a choice yet. "Prepare and check files" keeps its own list of
settled items (`PrepareModel.decisions`).

# @deps
# provides: function:choices_of, function:upload_token, constant:TOOLS_WITH_CHOICES
# consumes: app/testlab/words.py, libs/test_lab/src/test_lab/dummy.py
# consumed_by: app/testlab/screen.py, app/testlab/outdated.py, app/handlers/test_lab_handlers.py, app/tests/test_testlab_choices.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16), item 345
# @end_deps
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable, Optional

from app.shared.file_check import size_refusal
from test_lab import dummy

from app.testlab import words

Reader = Callable[[str], Any]
GROUP_SLOTS = 3          # the same number of linked-column groups per file as the Dummy data controls draw


def upload_token(files) -> str:
    """The mark of one upload of a file box, made from the server copies (every upload gets new ones). The controls that are about a file carry it in their name, so that a value
    chosen for the file uploaded before cannot be read as a choice for the file on the screen."""
    paths = "\n".join(str(f["datapath"]) for f in files or ())
    return hashlib.sha256(paths.encode("utf-8")).hexdigest()[:10] if paths else ""


def _files(read: Reader, name: str) -> list:
    value = read(name)
    return list(value) if value else []


def _text(read: Reader, name: str) -> str:
    value = read(name)
    return str(value).strip() if value not in (None, "") else ""


def _headers(info: dict) -> Optional[tuple]:
    """The header of an uploaded file as the Dummy data tool reads it (None when it cannot be read: then the choices of that file are not listed by name)."""
    try:
        if size_refusal(info["datapath"], info["name"]) is not None:
            return None      # too large: nothing is read, and the tool itself says so
        sep = "," if str(info["name"]).lower().endswith(".csv") else "\t"
        return dummy.read_table(Path(info["datapath"]), name=info["name"], separator=sep).headers
    except (dummy.DummyRefused, OSError, KeyError):
        return None


ANON_PREFIX = "ANON"                  # what the Anonymise boxes start with, and what is used when a box is emptied (told to the user)
ANON_FORMAT = "SUBJ_{:05d}"


def used_value(typed, default: str) -> tuple:
    """(the value the tool uses, True when the box was empty and the usual value stands in). The one rule of the handlers and of the list of choices."""
    text = "" if typed is None else str(typed)
    return (text, False) if text else (default, True)


def _dummy(read: Reader) -> list:
    files = _files(read, "tl_dummy_files")
    if not files:
        return []
    out = [words.choice_files("Files", [f["name"] for f in files])]
    u = upload_token(files)
    for i, info in enumerate(files):
        heads = _headers(info)
        if heads is None:
            continue
        name = info["name"]

        def header(value, heads=heads) -> str:
            return heads[int(value)] if str(value).isdigit() and int(value) < len(heads) else str(value)
        id_value = read(f"tl_dummy_id_{u}_{i}")
        out.append(words.choice_dummy_id(name, header(id_value) if id_value not in (None, "") else ""))
        invented = [header(v) for v in (read(f"tl_dummy_inv_{u}_{i}") or ())]
        if invented:
            out.append(words.choice_dummy_invented(name, invented))
        lines = _text(read, f"tl_dummy_lines_{u}_{i}")
        if lines:
            out.append(words.choice_dummy_lines(name, lines))
        for k in range(GROUP_SLOTS):
            group = [header(v) for v in (read(f"tl_dummy_g_{u}_{i}_{k}") or ())]
            if group:
                out.append(words.choice_dummy_linked(name, group))
    seed = _text(read, "tl_dummy_seed")
    if seed:
        out.append(words.choice_dummy_seed(seed))
    typed = read("tl_dummy_prefix")
    if typed is not None:
        prefix, empty = used_value(typed, dummy.DEFAULT_PREFIX)
        out.append(words.used_default("A fake id starts with", prefix) if empty else words.choice_dummy_prefix(prefix))
    earlier = _files(read, "tl_dummy_ids_from")
    if earlier:
        out.append(words.choice_dummy_ids_from(earlier[0]["name"]))
    out.append(words.choice_dummy_map(bool(read("tl_dummy_keep_map"))))
    return out


def _anonymise(read: Reader) -> list:
    files = _files(read, "tl_anon_file")
    if not files:
        return []
    out = [words.choice_files("File to anonymise", [files[0]["name"]])]
    u = upload_token(files)
    column = _text(read, f"tl_anon_id_column_{u}")
    if column:
        out.append(words.choice_value("Id column to replace", column))
    personal = [str(c) for c in (read(f"tl_anon_personal_cols_{u}") or ())]
    out.append(words.choice_value("Personal columns taken out into the mapping file", ", ".join(personal)) if personal else "No personal column is taken out.")
    pattern = {"sequential": "numbered (ANON_0001)", "hash": "a code from the original id", "custom": "your own format"}.get(str(read("tl_anon_pattern")), "")
    if pattern:
        out.append(words.choice_value("The new ids are", pattern))
    name, label, default = (("tl_anon_custom_fmt", "Format of the new ids", ANON_FORMAT) if str(read("tl_anon_pattern")) == "custom"
                            else ("tl_anon_prefix", "A new id starts with", ANON_PREFIX))
    typed = read(name)
    if typed is not None:
        value, empty = used_value(typed, default)
        out.append(words.used_default(label, value) if empty else words.choice_value(label, value))
    return out


_BY_TOOL = {"dummy": _dummy, "anonymise": _anonymise}
TOOLS_WITH_CHOICES = tuple(_BY_TOOL)


def choices_of(tool: str, read: Reader) -> tuple:
    """The choices the user made in `tool`, one plain sentence each; empty when none was made. `read(name)` gives the value of a control by its id, or None."""
    make = _BY_TOOL.get(tool)
    return tuple(make(read)) if make else ()
