"""The check of one file as the data of one or more tables, shared by HOME's Data Import and TEST_LAB (D-1137, D-1162; slice TL6; design round 4, 2.2 and 7).

What the user needs: "this file can be the data of this table" has ONE definition, HOME's. It was written in HOME's Data Import and is moved here without a change of
a word or of the order of its steps, so that TEST_LAB can say "HOME reads this file for this table: yes" with HOME's own code and cannot disagree with HOME. A file is
accepted for a table when BOTH hold: (1) its name has the format the table is read from (`.tsv` for a tab-separated table, `.parquet` for a Parquet one; the format is
the `source.type` of the schema, D-1000; a rule by name, so a tab-separated file named `.txt` or `.csv` is refused though its content could be read), and (2) the
ingestion reads ALL of it for that table (`ingestion.ingestor.ingest_file`: the encoding, the exact `original_name` headers, the declared types, `strip`, `null_values`,
every row, the width of every row). The metadata file may not repeat an entity id (D-0775, D-0828). When the file is the file of several tables, every one of them must
read it.

What stays HOME's, because it depends on a session: the identical-metadata refusal (D-1020), the metadata-update rule of the ids (S7, D-0985), the refusal of two files
for tables that read one file, the count of files of an Apply, the copy of an accepted file. HOME hands these in as the two hooks of `check_file` (`before_read`,
`after_read`), which run at the place of the order where they always ran; TEST_LAB hands in none. Nothing here knows a flag, a session or a folder of the app: whether
TEST_LAB is offered comes in as an argument and only adds TEST_LAB to the way out of a file that is not UTF-8 (TL3, D-1190).

Rule (`app/tests/test_import_boundary.py`, rule 2): nothing here imports `app.modules`, `app.handlers` or `app.src`. Pure logic, no Shiny, no write: the file is only read.

Consumed by: `app/modules/data_import_check.py` (HOME's Data Import: `_check_one` calls `check_file`; `reason`, `say` and `SEPARATOR` also word its own refusals).
If deleted: Data Import cannot say whether a file can be the data of a table.

# @deps
# provides: function:size_refusal, constant:SEPARATOR, constant:HEADERS_WAY_OUT, constant:TEST_LAB_WAY_OUT, constant:TEST_LAB_WAY_OUT_LINES, constant:TEST_LAB_CONVERT_POINTER, constant:UTF8_GUIDE_POINTER, function:say, function:table_kind, function:name_refusal, function:reason, class:FileCheck, function:check_file
# consumes: libs/ingestion/src/ingestion/file_faults.py (separator_of, wanted_headers), libs/ingestion/src/ingestion/ingestor.py (ingest_file, parquet_lines), app/shared/failure_kind.py (fault_owner: a fault of the machine or of the app is not a wrong file, D-1687), libs/utils/src/utils/errors.py (NotUtf8Error, SPARMVET_Error), libs/utils/src/utils/size_limits.py (file_refusal), libs/utils/src/utils/id_completion.py (METADATA_ID, declared_id_columns, duplicate_ids, duplicate_ids_refusal)
# consumed_by: app/modules/data_import_check.py, app/blueprint/scaffold.py, app/blueprint/new_recipe_flow.py, app/blueprint/screen_model.py, app/tests/test_file_check.py, app/tests/test_data_import_check.py, app/tests/test_data_import_not_utf8_hint.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-1162, D-1000, D-0775, D-0828, D-1190), .claude/design/studies/testlab_2026-12/round4/design.md (2.2, 7), .claude/design/spaces/HOME.md section 16
# @end_deps
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

from ingestion.file_faults import separator_of, wanted_headers
from ingestion.ingestor import ingest_file, parquet_lines
from app.shared.build import tip_of
from app.shared.failure_kind import APP, FILE, fault_owner
from utils.errors import NotUtf8Error, OldLineEndsError, SPARMVET_Error
from utils.size_limits import file_refusal, lines_refusal
from utils.id_completion import METADATA_ID, declared_id_columns, duplicate_ids, duplicate_ids_refusal

# The reason and the way out are joined by " — "; the Data Import panel shows them on two lines (`import_error_block`).
SEPARATOR = " — "

# PROVISIONAL wording: the refusal of a file whose headers are not the ones the recipe reads. The reason is the ingestion's own first sentence;
# the way out is written for the person who uploads (the ingestion's own text is written for the author of the recipe).
HEADERS_WAY_OUT = ("Correct the column headers of the file so that they are spelled exactly as the expected file headers above "
                   "(upper and lower case count), then upload it again.")

# PROVISIONAL wording (TL3, D-1190; Eve reads it in TL-W): where the deployment offers TEST_LAB, the way out of a file that is not UTF-8 says that TEST_LAB converts it.
TEST_LAB_WAY_OUT = "Test Lab converts it to UTF-8: use it, then upload the copy. Or save the file as UTF-8 text (tab-separated) and upload it again."
# PROVISIONAL wording (D-1882): named only because a test shows that "Prepare and check files" converts such a file (test_old_line_ends.py).
TEST_LAB_WAY_OUT_LINES = "Test Lab, \"Prepare and check files\", writes a copy with usual line ends: use it, then upload the copy."

# PROVISIONAL wording (Eve, 2026-12-13, D-1297): the way out of a file that is not UTF-8 points to the user guide, as the name messages do (app/modules/name_budget.py).
UTF8_GUIDE_POINTER = (" The steps for Excel, Notepad and LibreOffice are in the user guide, \"Saving a File as UTF-8 on Windows\" "
                      "(online: https://evezeyl.github.io/SPARMVET_VIZ/).")

# PROVISIONAL wording (Eve, 2026-12-23, item 348): where TEST_LAB is offered, a screen that refuses a file by its name (BLUEPRINT) says which Test Lab tool converts it. One sentence, shared.
TEST_LAB_CONVERT_POINTER = (" Test Lab, \"Prepare and check files\", converts a file to a UTF-8 tab-separated copy: use it, then upload the copy.")

_COMMA = {".csv": "a .csv file"}
_EXCEL = {".xlsx": "an Excel file", ".xls": "an Excel file"}
_KINDS = {"local_tsv": "tsv", "local_parquet": "parquet"}


def say(message: str, way_out: str) -> str:
    """The reason and the way out in the one form the panel shows on two lines."""
    return f"{message}{SEPARATOR}{way_out}"


def table_kind(schema: Any) -> str:
    """The format a table is read from: "tsv" or "parquet", the `source.type` of its schema (D-1000: the format stays in the recipe when the path leaves it, D-0967);
    "" when the schema names no such type."""
    source = schema.get("source") if isinstance(schema, dict) else None
    return _KINDS.get(source.get("type"), "") if isinstance(source, dict) else ""


def _format_refusal(name: str, kind: str, reader: str = "This dataset", converter: str = "Data Import does not convert files",
                    cannot: str = "this dataset can be read from", separator: Optional[str] = None) -> Optional[str]:
    """The refusal of a file whose format is not the format the table is read from (`table_kind`), or None when it is.
    Converting a file for the user is not decided, so none is done: the user converts it and uploads it again."""
    suffix = Path(name).suffix.lower()
    if suffix == ".tsv" and kind == "tsv":
        return None
    if suffix == ".parquet" and kind == "parquet":
        return None
    if kind == "parquet":
        return say(f"{reader} is read from a Parquet file; '{name}' is not, and {converter}.",
                   "Upload a Parquet file for this dataset.")
    kinds = {**_COMMA, **_EXCEL}
    if suffix in kinds:
        # the name alone says nothing of the separator; semicolons are named when the first line shows them
        held = f"a .csv file whose fields are separated by {separator}" if separator == "semicolons" and suffix == ".csv" else kinds[suffix]
        return say(f"'{name}' is {held}. {reader} is read from a tab-separated file (.tsv), and {converter}.",
                   "Convert it to a tab-separated file (.tsv) first, then upload it again.")
    if suffix == ".parquet":
        return say(f"'{name}' is a Parquet file. {reader} is read from a tab-separated file (.tsv), and {converter}.",
                   "Convert it to a tab-separated file (.tsv) first, then upload it again.")
    return say(f"'{name}' is not a file type {cannot}. It is read from a tab-separated file (.tsv).",
               "Upload a tab-separated file (.tsv).")


def same_name_in_one_pick(name: str) -> str:
    """The line when two files of one name are given at once: neither is taken (TEST_LAB and BLUEPRINT's "New recipe")."""
    return f"Two files called {name} were chosen at once, so neither was taken: the app cannot know which one you mean. Rename one of them, or add only one."


def name_refusal(name: str, kind: str = "tsv", test_lab_offered: bool = False) -> Optional[str]:
    """The one rule of the file NAME, public for the screens that take a data file without a table schema (BLUEPRINT, D-1000): None when `name` has the format `kind`
    ("tsv" by default), else the refusal of `check_file`, in the words of a screen that has no dataset and no Data Import panel (PROVISIONAL words). The content is never
    looked at. `test_lab_offered` adds the one sentence that says where Test Lab converts the file (`TEST_LAB_CONVERT_POINTER`)."""
    refusal = _format_refusal(name, kind, reader="A table", converter="the file is not converted here", cannot="a table can be read from")
    return refusal + TEST_LAB_CONVERT_POINTER if refusal and test_lab_offered else refusal


def size_refusal(path: Path | str, shown_name: str) -> Optional[str]:
    """The refusal of a data file that is too large to be read (`utils.size_limits`), or None. Asked at every way a file comes in, BEFORE it is read; the content is never
    looked at. A `.parquet` file is judged by the number of lines in its footer too (`utils.size_limits.lines_refusal`). A file whose size or footer cannot be asked
    is left to the read, which says why."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return None
    refused = file_refusal(shown_name, size)
    if refused is None and Path(shown_name).suffix.lower() == ".parquet" and (lines := parquet_lines(Path(path))) is not None:
        refused = lines_refusal(shown_name, lines)
    return say(*refused) if refused else None


def reason(exc: BaseException, test_lab_offered: bool = False, copy_advice: str = "") -> str:
    """The plain reason of the ingestion (its message and its way out), in the form the panel shows on two lines.
    For headers the file lacks the message is the ingestion's own, the way out is the one for the person who uploads (`HEADERS_WAY_OUT`).
    A file that is not UTF-8 (`NotUtf8Error`, by its type, never by its words) gets the way out `TEST_LAB_WAY_OUT` where TEST_LAB is offered, the ingestion's own where it is not."""
    owner = fault_owner(exc)
    if owner != FILE:
        # D-1687 (PROVISIONAL words): a fault of the machine or of the app is not a fault of the file, and the file is not called wrong
        who = "the app" if owner == APP else "a file or the machine"
        return (f"The file could not be checked because {who} failed, not because of the file itself: {type(exc).__name__}: {exc}" + SEPARATOR
                + "Suggestion: check that the file is still there and readable and that the computer has memory and disk space, then upload it again. "
                  "If it comes back, tell the contact of this app and keep this line.")
    if isinstance(exc, NotUtf8Error):
        way_out = TEST_LAB_WAY_OUT if test_lab_offered else exc.tip
        return str(exc) + SEPARATOR + way_out + UTF8_GUIDE_POINTER
    if isinstance(exc, OldLineEndsError) and test_lab_offered:
        return str(exc) + SEPARATOR + TEST_LAB_WAY_OUT_LINES
    evidence = getattr(getattr(exc, "pipeline_error", None), "evidence", None)
    if isinstance(evidence, dict) and "missing" in evidence:
        return str(exc) + SEPARATOR + HEADERS_WAY_OUT
    tip = tip_of(exc, copy_advice) if isinstance(exc, SPARMVET_Error) else ""
    return str(exc) + (SEPARATOR + tip if tip else "")


def _split(text: str) -> tuple[str, str]:
    message, _, way_out = text.partition(SEPARATOR)
    return message, way_out


def _repeated_metadata_ids(ds_id: str, schema: dict, read: Any, path: Optional[Path] = None) -> Optional[str]:
    """The refusal of a metadata file in which an entity id appears more than once, or None (D-0775, D-0828): the ids as the ingestion reads them, each repeated id
    with its lines, and whether its rows are identical or in which columns they differ. Only the metadata table is judged; the file is not changed."""
    columns = declared_id_columns(schema)
    if ds_id != METADATA_ID or not columns:
        return None
    found = duplicate_ids(read, columns[0], path)
    if not found:
        return None
    problem, way_out = duplicate_ids_refusal(columns[0], found)
    way_out = way_out.removeprefix("Suggestion: ")
    return say(problem, way_out[:1].upper() + way_out[1:])


@dataclass(frozen=True)
class FileCheck:
    """The check of one file: `kind`, the format the first table is read from ("tsv" or "parquet"; "" when its schema does not say), and `error` ("" when the file can
    be the data of every table asked)."""
    kind: str
    error: str = ""
    warnings: tuple = ()      # lines of an accepted file that are there more than once (D-0747), as sentences

    @property
    def ok(self) -> bool:
        return not self.error


def check_file(path: Path, shown_name: str, tables: Mapping[str, dict], *, test_lab_offered: bool = False,
               before_read: Optional[Callable[[str], Optional[str]]] = None,
               after_read: Optional[Callable[[Any], Optional[str]]] = None, copy_advice: str = "") -> FileCheck:
    """Whether the file at `path` (shown to the user as `shown_name`) can be the data of every table of `tables` (`{table id: its schema}`; the FIRST is the table
    the file is for, the others are the tables that read the same file). Nothing is written; the first reason found is returned, in this order:

    1. the first table's schema says no format (`source.type`);
    2. the file name does not have that format (`.tsv` or `.parquet`), and then: the file is too large to be read (`size_refusal`);
    3. `before_read(kind)`, a rule of the caller that comes before the read (HOME: two files of one Apply for tables that read one file); a text is a refusal;
    4. the ingestion's read of the whole file for the first table (the encoding, the exact headers, the declared types, every row and its width);
    5. a repeated entity id when the first table is the metadata;
    6. `after_read(the table as read)`, a rule of the caller that needs the table read (HOME: the metadata update keeps the ids of the session); a text is a refusal;
    7. the same read, and the same metadata rule, for every other table of `tables`, named in the refusal.

    An accepted file may carry `warnings`: lines that are there more than once, the same in every column of the file (D-0747). A refused file carries the refusal alone.

    The order is HOME's: a file that fails twice shows the same words as before the move. `test_lab_offered` only adds TEST_LAB to the way out: of a file that is not UTF-8, and of a csv or Excel file given for a tab-separated table."""
    if not tables:
        raise ValueError("check_file needs at least one table")
    ordered = list(tables.items())
    ds_id, schema = ordered[0]
    kind = table_kind(schema)
    if not kind:
        return FileCheck("", say(f"The data analysis recipe does not say the format of the dataset '{ds_id}' (its source.type).",
                                 "Write source: {type: local_tsv} (or local_parquet) for this dataset in the data analysis recipe."))
    # a file that is too large to be read is not looked into for its separator either
    look = Path(shown_name).suffix.lower() == ".csv" and size_refusal(path, shown_name) is None
    separator = separator_of(path, wanted_headers(schema)) if look else None
    wrong_format = _format_refusal(shown_name, kind, separator=separator)
    if wrong_format:
        converts = test_lab_offered and kind == "tsv" and Path(shown_name).suffix.lower() in {**_COMMA, **_EXCEL}
        return FileCheck(kind, wrong_format + TEST_LAB_CONVERT_POINTER if converts else wrong_format)
    too_large = size_refusal(path, shown_name)
    if too_large:
        return FileCheck(kind, too_large)
    early = before_read(kind) if before_read else None
    if early:
        return FileCheck(kind, early)
    repeats: list = []      # D-0747: lines that are there more than once; the tables that share the file read the same bytes, so they are asked for the first table only
    try:
        read = ingest_file(path, ds_id, schema, kind=kind, file_name=shown_name, repeats_to=repeats)
    except Exception as exc:  # noqa: BLE001 - the ingestion's own reason, whatever its type, goes to the user
        return FileCheck(kind, reason(exc, test_lab_offered, copy_advice))
    repeated = _repeated_metadata_ids(ds_id, schema, read, path)
    if repeated:
        return FileCheck(kind, repeated)
    late = after_read(read) if after_read else None
    if late:
        return FileCheck(kind, late)
    for other, other_schema in ordered[1:]:
        try:
            other_read = ingest_file(path, other, other_schema, kind=kind, file_name=shown_name)
        except Exception as exc:  # noqa: BLE001
            message, way_out = _split(reason(exc, copy_advice=copy_advice))
            return FileCheck(kind, say(f"This file is also the data file of the table '{other}', and '{other}' cannot read it: {message}", way_out))
        repeated = _repeated_metadata_ids(other, other_schema, other_read, path)
        if repeated:
            return FileCheck(kind, repeated)
    return FileCheck(kind, warnings=tuple(found.words(ds_id) for found in repeats))
