"""The names of a recipe against the path budget of Windows (D-1117, which refines D-1115).

The app stores a table of a recipe as `<recipe id>@<table id>.parquet` (a named T2: `...__T2_<id>.parquet`, a named T3: `...__T3_<id>.parquet`, D-1473) in the folders
`tables`, `audit_tables` and `audit_trial/<token>` of its own folder below the user data folder. Windows stops a full path at 259 characters, and `utils.path_length.USER_DATA_RELATIVE_BUDGET`
is the longest path, counted below the user data folder, that the app may write. A recipe whose ids would make one of these paths longer fails at the first write with "No such file or
directory", so the recipe is refused BEFORE that, in plain words, with the name that is too long and by how many characters (this check is in HOME's gate: `app/shared/gate.py` calls it through `name_check`, which HOME's callers hand in).

The recipe is measured as it is: no room is kept for a name with a suffix, because no file is written under `<id>_audit` any more (D-1292); the room was removed by D-1348.
On EVERY system (D-1120): the same recipe behaves the same everywhere, and the recipe maker on Linux or Mac finds out at once, not when a Windows colleague opens it. The user data folder
itself is judged at the start by `release/launch.py`.

The length of each stored file name is ALSO judged in bytes (`utils.portable_names.name_length_problem`: 255 UTF-8 bytes on Linux, 255 UTF-16 units on Windows and macOS, D-1286); the path budget above counts characters (UTF-16 units: an NFC Latin letter is one), as Windows does.

The files the EXPORT writes from a plot id are judged the same way (`export_problem`, called by `name_problem`): `T3_data_<plot>.tsv`, `T3_data_<plot>_ERROR.txt`, `plots/<plot>.png|svg|pdf` and
`plots/<plot>_ERROR.txt` (the longest is the plot id plus 18 characters), each in bytes as one path component, so that a recipe that passes the check gives a bundle that extracts on Linux. A table id needs no extra
check: the stored name `<recipe id>@<table id>.parquet` is longer than its folder name in the bundle, and the session part holds only stored names. The whole path of a member is not counted: the path budget
below is about the stored files of the app, and the bundle is extracted wherever the user chooses.

A named place with no steps stores nothing, but the build still asks for the name of its file and removes it if found (`orchestrator`), so that name is judged in bytes for EVERY named T2 and T3
(`place_stored_names`); only the path budget keeps counting what is stored. A plot stores nothing (D-1426). The files the export writes from the id of a named place (`T2_<id>.tsv`,
`T3_<id>.tsv`, and the forms question 265 leaves open, counted at the longest of today's two suffixes) are judged in bytes like the plot files (`export_problem`).

Pure: no Shiny. Consumed by: app/src/bootloader.py, app/modules/session_import.py and assets/scripts/recipe_pictures.py (they hand it to the gate of app/shared/gate.py as `name_check`), app/tests/test_name_budget.py.
If deleted: a recipe with very long ids is listed and fails at the first write, with the path guard of `libs/transformer/src/transformer/anchor.py` as the only message.
"""
from __future__ import annotations

# @deps
# provides: function:name_problem, function:longest_paths, function:place_stored_names
# consumed_by: app/src/bootloader.py, app/modules/session_import.py, assets/scripts/recipe_pictures.py, app/tests/test_name_budget.py, app/tests/test_gate_equality.py
# consumes: app/modules/export_names.py (plot_member_names: the files an export writes from a plot id), libs/utils/src/utils/portable_names.py (name_length_problem: the byte and UTF-16 length of one stored name, D-1286), app/shared/build.py (tier1_path_for, tier2_path_for, tier3_path_for)
# doc: .claude/knowledge/decision_ledger.md (D-1115, D-1117, D-1120, D-1126)
# @end_deps

from pathlib import Path
from typing import Optional

from app.modules.app_root import app_folder
from app.modules.export_names import PLACE_FILE_SUFFIXES, place_member_names, plot_member_names
from app.shared.build import tier1_path_for, tier2_path_for, tier3_path_for
from utils import path_length, portable_names
from utils.recipe_tiers import named_place_index, place_steps, plot_entries, schema_bodies

_USER = Path("/U")                      # a user data folder of no length: the paths are measured after it (as `app/tests/test_runtime_paths.py` does)
_EXPORT_ADDS = len("T3_data_") + len("_ERROR.txt")    # what the export adds around a plot id in its longest file name
_TRIAL_TOKEN = "0" * 12                 # `audit_trial/<12 hex>/` (audit_trial.new_token)


def _after_user(path: Path) -> str:
    return str(path)[len(str(_USER)) + 1:]


def longest_paths(raw: dict, recipe_id: str) -> list[tuple[str, str]]:
    """(the stored name, its path below the user data folder) of every table and every named place with steps that the app stores for the recipe, from the real naming functions, longest first.

    A named T2 or T3 is measured per (table, place): its name is `<recipe>@<table>__T2_<id>` or `__T3_<id>` (D-1473). A plot stores nothing (D-1426)."""
    collections = list(schema_bodies(raw)) + list((raw.get("joins") or {}))
    index = named_place_index(raw)
    found: list[tuple[str, str]] = []
    for key in ("tables", "audit_tables", "audit_trial"):
        folder = app_folder(_USER, key)
        if key == "audit_trial":
            folder = folder / _TRIAL_TOKEN
        for collection in collections:
            t1 = tier1_path_for(folder, recipe_id, collection)
            found.append((t1.name, _after_user(t1)))
            for place_id, (tier, table, _place) in index.items():
                if table == collection and tier == "tier2" and place_steps(raw, place_id):
                    t2 = tier2_path_for(t1, place_id)
                    found.append((t2.name, _after_user(t2)))
        if key != "tables":
            continue                    # the data of a named T3 of an audit copy and of a trial is stored nowhere
        for place_id, (tier, table, _place) in index.items():
            if tier == "tier3" and place_steps(raw, place_id):
                t3 = tier3_path_for(folder, recipe_id, table, place_id)
                found.append((t3.name, _after_user(t3)))
    return sorted(found, key=lambda item: -len(item[1]))


def place_stored_names(raw: dict, recipe_id: str) -> list[str]:
    """The stored name of EVERY named T2 and named T3, with or without steps: the build asks for the name of a place with no steps too (it removes a file the place may have
    stored before, `orchestrator.materialize_tier2`, `materialize_tier3`, `_materialize_tier1`), so a name over the limit of the system fails there even when nothing is stored.
    Judged in bytes only: the path budget counts what is stored."""
    folder = app_folder(_USER, "tables")
    names = []
    for place_id, (tier, table, _place) in named_place_index(raw).items():
        names.append((tier2_path_for(tier1_path_for(folder, recipe_id, table), place_id) if tier == "tier2" else tier3_path_for(folder, recipe_id, table, place_id)).name)
    return names


def export_problem(raw: dict) -> Optional[tuple[str, str]]:
    """None, or (the problem, the tip) when a file name the export writes from a plot id or from the id of a named place is over 255 bytes (UTF-8) or 255 UTF-16 units, so that the
    bundle could not be extracted on Linux."""
    for place_id, (tier, _table, _place) in named_place_index(raw).items():
        for member in place_member_names("T2" if tier == "tier2" else "T3", place_id):
            too_long = portable_names.name_length_problem(member)
            if too_long:
                room = portable_names.MAX_NAME_BYTES - max(len(suffix) for suffix in PLACE_FILE_SUFFIXES) - len("T2_")
                return (f"The id '{place_id}' is too long for the export: the export would write the file '{member}', and {too_long}.",
                        f"Shorten the id '{place_id}' to at most {room} bytes (the export adds up to {len('T2_') + max(len(suffix) for suffix in PLACE_FILE_SUFFIXES)} characters to it, and a file name may be at most {portable_names.MAX_NAME_BYTES} bytes).")
    for plot_id in plot_entries(raw):
        if not isinstance(plot_id, str):
            continue
        for member in plot_member_names(plot_id):
            too_long = portable_names.name_length_problem(member)
            if too_long:
                room = portable_names.MAX_NAME_BYTES - _EXPORT_ADDS
                return (f"The plot id '{plot_id}' is too long for the export: the export would write the file '{member}', and {too_long}.",
                        f"Shorten the plot id '{plot_id}' to at most {room} bytes (the export adds up to {_EXPORT_ADDS} characters to it, and a file name may be at most {portable_names.MAX_NAME_BYTES} bytes; a plain letter is one byte, a letter with an accent two). "
                        "The rule and the reason are in the user guide, \"Good Practice for Writing Recipes\", section \"Keep recipe, table and plot ids short\" (online: https://evezeyl.github.io/SPARMVET_VIZ/).")
    return None


def name_problem(raw: dict, recipe_id: str, budget: int = path_length.USER_DATA_RELATIVE_BUDGET) -> Optional[tuple[str, str]]:
    """None, or (the problem, the tip) in plain words when a name of the recipe makes a path longer than `budget`: it names the stored name that is too long, its length and by how much.

    A recipe the stored-name rule already refuses (an id with `@`, an empty id) is not judged here: it is refused where the name is made."""
    measured_id = recipe_id         # D-1348: no room for an `_audit` name (no file carries it since D-1292)
    try:
        longest = longest_paths(raw, measured_id)
    except (ValueError, KeyError, TypeError):
        return None
    in_export = export_problem(raw)
    if in_export:
        return in_export
    if not longest:
        return None
    # D-1286: the length of one file name is also judged in BYTES (a Linux file name stops at 255 UTF-8 bytes; a letter takes 2 or 3 bytes), apart from the character budget of the whole path
    # below, which counts characters (UTF-16 units, as Windows does); the check is made on the name in NFC, the form the app writes
    for stored in [stored for stored, _ in longest] + place_stored_names(raw, measured_id):
        too_long = portable_names.name_length_problem(stored)
        if too_long:
            return (f"A name of this recipe is too long as a file name: the app would store '{stored}', and {too_long}.",
                    "Shorten the recipe id (the file name), the table id or the plot id that make up this name. The rule and the reason are in the user guide, "
                    "\"Good Practice for Writing Recipes\", section \"Keep recipe, table and plot ids short\" (online: https://evezeyl.github.io/SPARMVET_VIZ/).")
    if len(longest[0][1]) <= budget:
        return None
    name, path = longest[0]
    over = len(path) - budget
    return (f"A name of this recipe is too long for Windows: the app would store '{name}' at {len(path)} characters below the data folder, {over} more than the {budget} it may use "
            f"(Windows stops a path at {path_length.WINDOWS_MAX_PATH} characters).",
            f"Shorten the recipe id (the file name), the table id or the plot id that make up '{name}' by at least {over} characters in all, or run the recipe where long paths are allowed. "
            "The rule and the reason are in the user guide, \"Good Practice for Writing Recipes\", section \"Keep recipe, table and plot ids short\" (online: https://evezeyl.github.io/SPARMVET_VIZ/).")
