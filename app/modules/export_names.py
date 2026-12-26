"""The names an export makes from ids and labels (D-1279, D-1283, D-1286; task NORDIC-NAMES-END-TO-END).

An export writes folders, files and figure references whose names come from the recipe's ids and from the label the user types. Letters are allowed in all of them (the Nordic ones too), so:

- `bundle_label`: the label of the bundle as a name: letters kept, any other character `_`, NFC, at most 40 characters (it was `[^A-Za-z0-9_-]` to `_`, which made "Ase" with a ring and "Oese" the same name).
- `folder_names`: ONE folder name for each table key, decided once for the whole export, with a guard: two keys whose folder names are the same name (they differ only by capitals, by the Unicode form,
  or by a character that is not kept) get two folders (`name`, `name_2`, ...), and the README and the report name the folder of each table. The first key keeps the plain name.
- `plot_file`: the name of a plot's file in the bundle: the plot id in NFC (a name that arrived in the other Unicode form is written in the one form).
- `figure_id` and `render_name`: the INTERNAL names of a figure in the report source and of its copy for the render (an ASCII token, one to one, the user never reads them): a plot id with a letter
  gives its own figure id, so two plots never share a cross-reference (it was `[^A-Za-z0-9]` to `-`, which gave "a-se" for both).

Pure: no Shiny. Consumed by: app/handlers/export_handlers.py, app/tests/test_export_names.py. If deleted: the export goes back to ASCII-only names and a folder shared by two tables.
"""
from __future__ import annotations

# @deps
# provides: function:plot_member_names, function:place_member_names, constant:PLACE_FILE_SUFFIXES, function:place_file_name, function:plot_picture_member, function:plot_picture_error_member, function:plot_notes_member, function:bundle_label, function:folder_names, function:plot_file, function:figure_id, function:render_name, constant:LABEL_LIMIT
# consumes: libs/utils/src/utils/portable_names.py (file_stem, unique_name, nfc, ascii_token)
# consumed_by: app/handlers/export_handlers.py, app/modules/name_budget.py, app/tests/test_export_names.py
# doc: .claude/knowledge/decision_ledger.md (D-1279, D-1283, D-1286)
# @end_deps

from typing import Dict, Iterable

from utils import portable_names, recipe_tiers

LABEL_LIMIT = 40       # characters of the bundle label kept in a name (as before)


def bundle_label(raw: str) -> str:
    """The label the user typed, as a name: NFC, letters kept, every other character `_`, the first 40 characters; an empty label is `user`."""
    return portable_names.file_stem(str(raw).strip() or "user", LABEL_LIMIT)


def folder_names(keys: Iterable[str]) -> Dict[str, str]:
    """{table key: folder name} for every key, in the order of the keys: the plain name for the first key that has it, `name_2`, `name_3` ... for the others (a name is the same name when it differs only
    by capitals or by the Unicode form: a file system that ignores either would put two tables in one folder)."""
    taken: set[str] = set()
    names: Dict[str, str] = {}
    for key in keys:
        if key not in names:
            names[key] = portable_names.unique_name(portable_names.file_stem(key), taken)
    return names


def plot_file(plot_id: str) -> str:
    """The name of the file of a plot in the bundle (without its extension): the plot id in NFC."""
    return portable_names.nfc(str(plot_id))


PLOT_PICTURE_FORMATS = ("png", "svg", "pdf")    # the formats of the panel (`export_plot_format`); the longest extension counts
ERROR_FILE_SUFFIX = "_ERROR.txt"
NOTES_FILE_SUFFIX = "_notes.txt"


def plot_picture_member(plot_id: str, extension: str) -> str:
    """The file name of the picture of a plot, in the `plots/` folder of its table: `<plot>.<extension>`."""
    return f"{plot_file(plot_id)}.{extension}"


def plot_notes_member(plot_id: str) -> str:
    """The file beside the picture of a plot with its caption, remarks and audit steps: `<plot>_notes.txt` (D-1948, D-1964)."""
    return f"{plot_file(plot_id)}{NOTES_FILE_SUFFIX}"


def plot_picture_error_member(plot_id: str) -> str:
    """The file name that replaces the picture of a plot when it could not be drawn: `<plot>_ERROR.txt`."""
    return f"{plot_file(plot_id)}{ERROR_FILE_SUFFIX}"


# The forms of a place file (D-1516, answer 265): `<place>.tsv`, `<place>_audited.tsv`, `<place>_ERROR.txt`, `<place>_audited_ERROR.txt`, with no `_data`.
PLACE_FILE_SUFFIXES = (".tsv", "_audited.tsv", "_ERROR.txt", "_audited_ERROR.txt")
PLACE_KINDS = recipe_tiers.PLACE_KINDS      # T1, T2, T3 and PS (the node "steps for this plot": file `PS_<id>.tsv`, D-1612); the one list


def place_file_name(kind: str, table: str, place_id: str | None = None, *, audited: bool = False, error: bool = False) -> str:
    """The file name of a place in the folder of its table (D-1516): `T1.tsv` for the table, `T2_<id>.tsv` or `T3_<id>.tsv` for a named place, then `_audited` for the table with the
    audit steps and `_ERROR.txt` in place of `.tsv` when it could not be written. `table` is unused in the name (the folder carries it) and is kept so that a caller names the place in full."""
    if kind not in PLACE_KINDS:
        raise ValueError(f"unknown place kind: {kind!r}")
    if kind == "T1":
        stem = "T1"
    else:
        if not place_id:
            raise ValueError(f"a {kind} place file needs the id of the place")
        stem = f"{kind}_{portable_names.nfc(str(place_id))}"
    return stem + ("_audited" if audited else "") + (ERROR_FILE_SUFFIX if error else ".tsv")


def place_member_names(kind: str, place_id: str) -> list[str]:
    """Every file name (one path component, below the folder of a table) that an export writes from the id of a named place: `T2_<id>` or `T3_<id>` in the four forms of `PLACE_FILE_SUFFIXES`."""
    return [f"{kind}_{portable_names.nfc(str(place_id))}{suffix}" for suffix in PLACE_FILE_SUFFIXES]


def plot_member_names(plot_id: str) -> list[str]:
    """Every file name (one path component, below the folder of a table) that an export writes from a plot id, for every picture format: the longest is what the length rule must count."""
    names = [plot_picture_error_member(plot_id), plot_notes_member(plot_id)]
    names.extend(plot_picture_member(plot_id, extension) for extension in PLOT_PICTURE_FORMATS)
    return names


def render_name(plot_id: str) -> str:
    """The name of the copy of a plot's picture that the report render reads (internal, never shown): the plot id as an ASCII token."""
    return portable_names.ascii_token(str(plot_id))


def figure_id(plot_id: str) -> str:
    """The cross-reference id of a figure in the report source: `fig-` and the ASCII token of the plot id with its underscores written as hyphens (as before: `fig-multi-resistance`). The token has no
    hyphen of its own, so the change is one to one."""
    return "fig-" + portable_names.ascii_token(str(plot_id)).replace("_", "-")
