"""The choices a user made in a tool of TEST_LAB, in plain words, for the right panel (item 345; PROVISIONAL words in `words.py`). Pure: no Shiny.

The earlier tools (Dummy data, Anonymise, Recipe ids, the recipe scaffolding) keep their own controls in the page (`app/handlers/test_lab_handlers.py`, one root input per control). The right panel
needs to say what the user chose in the open tool, so this module is given a reader `read(name)` (the value of a control by its id, `None` when it has no value) and returns the sentences. It
decides nothing and changes nothing; a control that holds only its starting value and that no file makes meaningful is not a choice yet. "Prepare and check files" keeps its own list of
settled items (`PrepareModel.decisions`).

# @deps
# provides: function:choices_of, constant:TOOLS_WITH_CHOICES
# consumes: app/testlab/words.py, libs/test_lab/src/test_lab/dummy.py
# consumed_by: app/testlab/screen.py, app/tests/test_testlab_choices.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16), item 345
# @end_deps
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

from test_lab import dummy

from app.testlab import words

Reader = Callable[[str], Any]
GROUP_SLOTS = 3          # the same number of linked-column groups per file as the Dummy data controls draw


def _files(read: Reader, name: str) -> list:
    value = read(name)
    return list(value) if value else []


def _text(read: Reader, name: str) -> str:
    value = read(name)
    return str(value).strip() if value not in (None, "") else ""


def _headers(info: dict) -> Optional[tuple]:
    """The header of an uploaded file as the Dummy data tool reads it (None when it cannot be read: then the choices of that file are not listed by name)."""
    try:
        sep = "," if str(info["name"]).lower().endswith(".csv") else "\t"
        return dummy.read_table(Path(info["datapath"]), name=info["name"], separator=sep).headers
    except (dummy.DummyRefused, OSError, KeyError):
        return None


def _dummy(read: Reader) -> list:
    files = _files(read, "tl_dummy_files")
    if not files:
        return []
    out = [words.choice_files("Files", [f["name"] for f in files])]
    for i, info in enumerate(files):
        heads = _headers(info)
        if heads is None:
            continue
        name = info["name"]

        def header(value, heads=heads) -> str:
            return heads[int(value)] if str(value).isdigit() and int(value) < len(heads) else str(value)
        id_value = read(f"tl_dummy_id_{i}")
        out.append(words.choice_dummy_id(name, header(id_value) if id_value not in (None, "") else ""))
        invented = [header(v) for v in (read(f"tl_dummy_inv_{i}") or ())]
        if invented:
            out.append(words.choice_dummy_invented(name, invented))
        lines = _text(read, f"tl_dummy_lines_{i}")
        if lines:
            out.append(words.choice_dummy_lines(name, lines))
        for k in range(GROUP_SLOTS):
            group = [header(v) for v in (read(f"tl_dummy_g_{i}_{k}") or ())]
            if group:
                out.append(words.choice_dummy_linked(name, group))
    seed = _text(read, "tl_dummy_seed")
    if seed:
        out.append(words.choice_dummy_seed(seed))
    prefix = _text(read, "tl_dummy_prefix")
    if prefix:
        out.append(words.choice_dummy_prefix(prefix))
    earlier = _files(read, "tl_dummy_ids_from")
    if earlier:
        out.append(words.choice_dummy_ids_from(earlier[0]["name"]))
    out.append(words.choice_dummy_map(bool(read("tl_dummy_keep_map"))))
    return out


def _older_generator(read: Reader) -> list:
    source = _files(read, "tl_synth_file")
    columns = _text(read, "tl_synth_columns")
    if not source and not columns:
        return []
    out = []
    if source:
        out.append(words.choice_files("Reference file of the older generator", [source[0]["name"]]))
    else:
        out.append(words.choice_value("Column names of the older generator", columns))
    mode = {"demo": "demo (clean data)", "stress_test": "stress test (with errors)"}.get(str(read("tl_synth_mode")), str(read("tl_synth_mode") or ""))
    out.append(words.choice_older_generator(str(read("tl_synth_n_rows") or ""), mode))
    return out


def _anonymise(read: Reader) -> list:
    files = _files(read, "tl_anon_file")
    if not files:
        return []
    out = [words.choice_files("File to anonymise", [files[0]["name"]])]
    column = _text(read, "tl_anon_id_column")
    if column:
        out.append(words.choice_value("Id column to replace", column))
    personal = [str(c) for c in (read("tl_anon_personal_cols") or ())]
    out.append(words.choice_value("Personal columns taken out into the mapping file", ", ".join(personal)) if personal else "No personal column is taken out.")
    pattern = {"sequential": "numbered (ANON_0001)", "hash": "a code from the original id", "custom": "your own format"}.get(str(read("tl_anon_pattern")), "")
    if pattern:
        out.append(words.choice_value("The new ids are", pattern))
    prefix = _text(read, "tl_anon_prefix")
    if str(read("tl_anon_pattern")) != "custom" and prefix:
        out.append(words.choice_value("A new id starts with", prefix))
    custom = _text(read, "tl_anon_custom_fmt")
    if str(read("tl_anon_pattern")) == "custom" and custom:
        out.append(words.choice_value("Format of the new ids", custom))
    return out


def _recon(read: Reader) -> list:
    one, two = _files(read, "tl_recon_file1"), _files(read, "tl_recon_file2")
    out = []
    if one:
        out.append(words.choice_files("Reference file", [one[0]["name"]]))
    if two:
        out.append(words.choice_files("Target file", [two[0]["name"]]))
    if one and two:
        for label, name in (("Reference id column", "tl_recon_ref_col"), ("Target id column", "tl_recon_target_col")):
            if _text(read, name):
                out.append(words.choice_value(label, _text(read, name)))
        if _text(read, "tl_recon_threshold"):
            out.append(words.choice_value("Certainty from which a match is kept", _text(read, "tl_recon_threshold")))
    return out


def _scaffold(read: Reader) -> list:
    out = []
    files = _files(read, "tl_scaffold_files")
    recipe = _text(read, "tl_scaffold_data_analysis_recipe_id")
    if recipe:
        out.append(words.choice_value("Recipe id", recipe))
    if files:
        out.append(words.choice_files("Data files", [f["name"] for f in files]))
    meta = _files(read, "tl_scaffold_meta_file")
    if meta:
        out.append(words.choice_files("Metadata file", [meta[0]["name"]]))
    if files and _text(read, "tl_scaffold_join_key"):
        out.append(words.choice_value("Join key column", _text(read, "tl_scaffold_join_key")))
    if files and read("tl_scaffold_use_recon") is not None:
        out.append(words.choice_yes_no("The id cleaning steps of the reconciliation are used.", "The id cleaning steps of the reconciliation are not used.",
                                       bool(read("tl_scaffold_use_recon"))))
    return out


_BY_TOOL = {"dummy": lambda r: _dummy(r) + _older_generator(r), "anonymise": _anonymise, "recon": _recon, "scaffold": _scaffold}
TOOLS_WITH_CHOICES = tuple(_BY_TOOL)


def choices_of(tool: str, read: Reader) -> tuple:
    """The choices the user made in `tool`, one plain sentence each; empty when none was made. `read(name)` gives the value of a control by its id, or None."""
    make = _BY_TOOL.get(tool)
    return tuple(make(read)) if make else ()
