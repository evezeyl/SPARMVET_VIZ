# engine: python-polars (reads data files into Polars tables with the declared types)
# @deps
# provides: function:check_text_encoding (TL3: the words of a refusal; the detection is utils.text_encoding), function:ingest (W5: the caller names the file), function:find_dataset_file, function:read_as_declared, function:ingest_file, function:file_kind, function:validate_read, function:check_row_widths
# consumes: libs/ingestion/src/ingestion/file_faults.py (the words of a refusal), libs/ingestion/src/ingestion/declared.py, libs/ingestion/src/ingestion/repeated_lines.py (the lines that are there more than once, D-0747)
#           libs/utils/src/utils/pipeline_error.py (PipelineError — DIAG-RUNTIME-INGESTION-1)
#           libs/utils/src/utils/text_encoding.py (detect: the one detector of the encoding of a text file, TL3)
# consumed_by: app/modules/orchestrator.py (find_dataset_file, validate_read: the one full read of a source file at read time, ADR-034), app/modules/data_import_check.py (ingest_file, file_kind: the Data Import check is this read), libs/transformer/tests/debug_assembler.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-013, .claude/knowledge/architecture_decisions.md#ADR-094
# @end_deps
import polars as pl
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from ingestion import file_faults
from ingestion.repeated_lines import RepeatFinder, of_parquet
from utils import text_encoding
from utils.errors import IngestionError, NotUtf8Error, OldLineEndsError
from utils.pipeline_error import PipelineError


DATASET_FILE_SUFFIXES = (".tsv", ".parquet")


def find_dataset_file(data_dir: Path, dataset_name: str) -> Optional[Path]:
    """The file of a dataset in a data folder: `<dataset id>.tsv` or `<dataset id>.parquet`, the exact name.

    The one rule by which a dataset is found by its id (production lookup and the folder of an imported bundle).
    No fuzzy search (spec 7.3). WHY an error when both exist: reading one of them silently would let the
    other one be the file the user thinks was read.
    """
    found = [Path(data_dir) / f"{dataset_name}{suffix}" for suffix in DATASET_FILE_SUFFIXES]
    found = [path for path in found if path.is_file()]
    if len(found) > 1:
        raise IngestionError(
            f"Dataset '{dataset_name}' has more than one file in {data_dir}: {', '.join(p.name for p in found)}.",
            tip="Keep one file per dataset id: remove or rename the one that is not the data to read.")
    return found[0] if found else None


def import_declared_columns(lf: pl.LazyFrame, dataset_name: str, fields_data: Dict[str, Any]) -> pl.LazyFrame:
    """Strict import: only the declared fields enter, found by their exact `original_name`, renamed to the slug."""
    # Strict import (Eve 2026-11-13, spec O22): only the declared fields enter. A declared field is
    # found by its exact `original_name` (the slug when none is given); one the file lacks fails.
    available_cols = lf.collect_schema().names()
    wanted = {}   # slug -> header expected in the file
    for key, props in fields_data.items():
        wanted[key] = (props or {}).get("original_name") or key
    absent = {slug: header for slug, header in wanted.items() if header not in available_cols}
    if absent:
        pe = PipelineError(
            component="ingestion",
            problem=(f"Column(s) {sorted(absent)} declared in input_fields for '{dataset_name}' not found in the "
                     f"source file (expected file headers: {sorted(absent.values())})."
                     + file_faults.header_hints(list(absent.values()), available_cols, list(wanted.values()))),
            location=f"ingest(dataset_name='{dataset_name}')",
            fix=(
                "The file header must match original_name exactly (spelling and case); the slug is used "
                "when no original_name is given. Correct original_name, or remove the declaration."
            ),
            who="data_provider",
            category="ingestion",
            surface="data_import_panel",
            severity="error",
            evidence={"missing": {s: h for s, h in absent.items()}, "available_columns": available_cols[:30]},
        )
        print(pe.format())
        raise IngestionError(pe.problem, tip=pe.fix, pipeline_error=pe)

    headers = set(wanted.values())
    left_out = [c for c in available_cols if c not in headers]
    # select first, then rename: an undeclared file column that already carries a slug cannot collide
    lf = lf.select([c for c in available_cols if c in headers])
    rename_mapping = {header: slug for slug, header in wanted.items() if header != slug}
    if rename_mapping:
        lf = lf.rename(rename_mapping)
    if left_out:
        pe = PipelineError(
            component="ingestion",
            problem=(f"{len(left_out)} file columns of '{dataset_name}' are not declared in input_fields "
                     f"and were not imported: {left_out}."),
            location=f"ingest(dataset_name='{dataset_name}')",
            fix="Declare a column in input_fields to import it; nothing else is needed if it is not used.",
            who="data_analysis_recipe_author",
            category="ingestion",
            surface="data_import_panel",
            severity="warning",
            evidence={"not_imported": left_out},
        )
        print(pe.format())

    return lf


def read_as_declared(lf: pl.LazyFrame, dataset_name: str, dataset_schema: Dict[str, Any], file_name: str) -> pl.LazyFrame:
    """What the ingestion does once the file is open as text: import only the declared fields (found by their exact
    `original_name`), then apply `strip`, `null_values` and the declared Polars types. The ONE definition of "this file
    can be read for this dataset": `ingest` and `ingest_file` both end here (D-0034, DEC24)."""
    from ingestion.declared import apply_declared
    fields = dataset_schema.get("input_fields") or {}
    try:
        if fields:
            lf = import_declared_columns(lf, dataset_name, fields)
        return apply_declared(lf, dataset_name, dataset_schema, fields)
    except IngestionError:
        raise
    except CONTENT_ERRORS as exc:
        # only the reader's own errors are the file's problem; any other error type is a bug and passes through
        raise _unreadable(file_name, exc, dataset_name) from exc


# How a data file is opened as text. WHY `missing_utf8_is_empty_string`: an empty cell stays an empty text, as a quoted "" does, so that only the recipe says
# whether it means "no value" (`""` in `null_values`, D-1855); without it the reader would decide that on its own.
TEXT_READ = {"separator": "\t", "infer_schema": False, "missing_utf8_is_empty_string": True}


def parquet_lines(path: Path) -> Optional[int]:
    """The number of lines a Parquet file says it holds, from its own footer: no column is read. None when the footer cannot be read; the read of the file says why."""
    try:
        return pl.scan_parquet(path, glob=False).select(pl.len()).collect().item()
    except (pl.exceptions.PolarsError, pl.exceptions.PanicException, OSError):
        return None


def file_kind(path: Path) -> str:
    """How the ingestion reads a file of a dataset, by its suffix: "parquet" for `.parquet`, else "tsv" (tab-separated text).
    The same rule as the orchestrator's read of the file `locate_dataset_file` names."""
    return "parquet" if Path(path).suffix == ".parquet" else "tsv"


# The Polars errors that say "the CONTENT of this file cannot be read with the declared schema" (a row too long, a quote never closed, a byte that is
# not UTF-8, a value that does not fit its type, no header line) or that the file cannot be opened (missing, no right to read: an OSError). Any other
# error is a bug and is never turned into a file problem.
CONTENT_ERRORS = (pl.exceptions.ComputeError, pl.exceptions.SchemaError, pl.exceptions.NoDataError, OSError)


def _unreadable(shown: str, exc: BaseException, table: Optional[str] = None) -> IngestionError:
    """The plain reason a file cannot be read at all (no header line, a row with more fields than the header, a quote never closed, a byte
    that is not UTF-8): the words of the reader without its class name, and what to check. For the Data Import panel (PROVISIONAL wording)."""
    of = f" (table '{table}')" if table else ""
    if type(exc).__name__ == "NoDataError":
        return IngestionError(f"The file '{shown}'{of} is empty: it has no header line and no rows.",
                              tip="Upload a tab-separated file with a header line and the data rows.")
    text = " ".join(str(exc).split("\n\n")[0].split())[:200]
    return IngestionError(f"The file '{shown}'{of} cannot be read in full: {text}.",
                          tip="Check that every row has as many tab-separated fields as the header line, that every quote is closed, "
                              "and that the file is saved as UTF-8 text.")


def check_line_ends(path: Path, dataset_name: str, file_name: str) -> None:
    """Refuse a file whose lines end with a carriage return only (the old Mac form; D-1882): the reader takes it for ONE line, so a full table looks empty (or has the
    wrong columns). Asked by `check_text_encoding`, so every way a file is read says the same. What a file with such ends is: `utils.text_encoding.only_cr_line_ends`.
    A file with LF or CRLF line ends, one without any line end, an empty one and a carriage return inside quotes are not refused. Raises OldLineEndsError (words PROVISIONAL)."""
    try:
        old = text_encoding.only_cr_line_ends(path)
    except OSError:
        return      # a file that cannot be opened is told by the read itself
    if old:
        raise OldLineEndsError(
            f"The lines of the file '{file_name}' (table '{dataset_name}') end in an old way (a carriage return only), so the app would read it as one line.",
            tip="Save the file with usual line ends and upload it again; the app does not convert files. In Excel, save it as \"CSV UTF-8 (Comma delimited)\", "
                "which ends lines the usual way, then save that file as tab-separated (.tsv) as the user guide says (\"Saving a File as UTF-8 on Windows\").")


def check_text_encoding(path: Path, dataset_name: str, file_name: str, full: bool = False, as_text: bool = False) -> None:
    """Refuse a tab-separated file that is not UTF-8 text, or whose lines end with a carriage return only (D-1882, `check_line_ends`), BEFORE the headers are checked (D-1177, D-1190; wording PROVISIONAL). The app reads UTF-8 only and never
    converts a file (D-0593 to D-0596, D-1164). What the file is comes from `utils.text_encoding.detect`, the one detector of HOME and TEST_LAB; the words are ours.
    UTF-16 and UTF-32 are named as such; any other byte that is not UTF-8 is named as most likely Windows-1252 or Latin-1 (Excel's "Text (tab delimited)"), with its
    position, its line and how that line reads in Windows-1252. `full` decodes the whole file in chunks (one pass); otherwise only the first 64 KB are looked at, which is where
    the header is. A Parquet file is not text and is not checked (`as_text` says the caller reads it as text whatever its suffix). Raises NotUtf8Error (an IngestionError)."""
    if not as_text and file_kind(path) != "tsv":
        return
    try:
        finding = text_encoding.detect(path, full=full)
    except OSError:
        return      # a file that cannot be opened is told by the read itself
    if finding.is_utf8:
        check_line_ends(path, dataset_name, file_name)
        return
    way = "Save the file as UTF-8 text (tab-separated) and upload it again; the app does not convert files."
    of = f"The file '{file_name}' (table '{dataset_name}') is not UTF-8 text; it looks like"
    if finding.family == text_encoding.FAMILY_UTF16:
        raise NotUtf8Error(f"{of} UTF-16 (Excel's \"Unicode text\").", way, finding)
    if finding.family == text_encoding.FAMILY_UTF32:
        raise NotUtf8Error(f"{of} UTF-32.", way, finding)
    bad = finding.bad_byte
    raise NotUtf8Error(
        f"{of} Windows-1252 or Latin-1 (a byte that is not UTF-8 is at position {bad.position}, on line {bad.line}; read as Windows-1252, that line is "
        f"\"{finding.line_reading}\"; Excel's \"Text (tab delimited)\" does this with accented letters).", way, finding)


def ingest_file(path: Path, dataset_name: str, dataset_schema: Dict[str, Any], kind: Optional[str] = None,
                file_name: Optional[str] = None, repeats_to: Optional[list] = None) -> pl.LazyFrame:
    """The table the ingestion reads from THIS file for this dataset, whatever the `source` of the schema says; the WHOLE file is read once.

    Used to check a candidate file before it replaces a dataset's file (the Data Import panel). It is the same read as
    `ingest` (same text read, same exact headers, same declared types), followed by one full read of the table as the ingestion
    reads it, so that what the engine will meet when it builds (a row with more fields than the header, a quote never closed, a byte that is
    not UTF-8, a value that does not fit its declared type) is met here, before anything is written. What this function does not decide is the
    name or format of the file (`.tsv` or `.parquet`): that is checked by the caller against the file that is stored. `kind` ("tsv" or
    "parquet", default `file_kind(path)`) is how the file will be read where it is stored; `file_name` is the name shown in a message when
    the path is a temporary one. `repeats_to`: a list that gets the `RepeatedLines` of the file when lines of it are there more than once (D-0747). Raises IngestionError with the ingestion's own reason (a failure of the reading itself in plain words, a rule
    of the recipe with the rule's own text); nothing is written. The table is read and dropped: the returned frame is lazy."""
    path = Path(path)
    shown = file_name or path.name
    kind = kind or file_kind(path)
    if kind != "parquet":
        check_text_encoding(path, dataset_name, shown, full=True, as_text=True)
    try:
        if kind == "parquet":
            lf = pl.scan_parquet(path)
        else:
            lf = pl.scan_csv(path, **TEXT_READ)
        lf.collect_schema()
    except Exception as exc:  # noqa: BLE001
        raise _unreadable(shown, exc) from exc
    try:
        lf = read_as_declared(lf, dataset_name, dataset_schema, shown)
    except IngestionError as err:
        text_path = None if kind == "parquet" else path
        # a rule of the recipe (headers, types) has no cause and is kept as it is; a failure of the reading has the reader's error as cause
        if err.__cause__ is not None:
            plain = _unreadable(shown, err.__cause__)
            plain.__cause__ = err.__cause__      # before the rewording: a failure of the reader is not looked at again for a short row
            _explain_refusal(plain, text_path, dataset_name, dataset_schema, shown)
            raise plain
        _explain_refusal(err, text_path, dataset_name, dataset_schema, shown)
        raise
    validate_read(lf, dataset_name, shown, path=None if kind == "parquet" else path, repeats_to=repeats_to)
    if kind == "parquet" and repeats_to is not None:
        repeats_to.extend(filter(None, [of_parquet(path)]))
    return lf


def _reword(error: IngestionError, message: str, tip: str) -> None:
    """Change the words of a refusal; its type, its cause and what the app reads from it stay."""
    error.message, error.tip, error.args = message, tip, (message,)


def _add_line_ends(error: IngestionError, path: Path) -> None:
    """Name the mixed line ends of a refused file, when it has them."""
    found = file_faults.line_end_fault(path)
    if found and found[0] not in error.message:
        _reword(error, error.message + found[0], f"{error.tip} {found[1]}")


def _explain_refusal(error: IngestionError, path: Optional[Path], dataset_name: str, dataset_schema: Dict[str, Any], file_name: str) -> None:
    """Make the refusal of a tab-separated file (`path`; None for another kind, which is left as it is) say what to correct in the file: another separator or
    lines above the column names, the line of a short row, the lines of the refused values, mixed line ends. It only rewords `error`, or raises the refusal
    of the short row in its place; a file that is refused stays refused."""
    if path is None:
        return
    evidence = error.pipeline_error.evidence if error.pipeline_error is not None else None
    layout = None
    if evidence and "missing" in evidence:
        headers = file_faults.wanted_headers(dataset_schema)
        layout = file_faults.layout_fault(path, headers)
        if layout:
            _reword(error, f"The file '{file_name}' (table '{dataset_name}') is not read: {layout[0]} "
                           f"(expected file headers: {[file_faults.shown(h) for h in sorted(headers)]}).", layout[1])
            error.pipeline_error = None      # WHY: the panel would else advise to respell the headers
    if not layout and error.__cause__ is None:
        # A line with too few fields is read as empty cells (D-1855), so the type refusal would name a cell the person never wrote: the short line is the fault
        try:
            check_row_widths(path, dataset_name, file_name)
        except IngestionError as short:
            _add_line_ends(short, path)
            raise short from None
    refused = getattr(error, "refused_values", None)
    if refused:
        fields = dataset_schema.get("input_fields") or {}
        headers = {slug: (fields[slug] or {}).get("original_name") or slug for slug in refused}
        strips = {slug: (fields[slug] or {}).get("strip", dataset_schema["strip"]) for slug in refused}
        types = {slug: fields[slug]["type"] for slug in refused}
        _reword(error, error.message + file_faults.value_places(path, refused, headers, strips)
                + file_faults.decimal_comma_hint(refused, types), error.tip)
    if not layout:
        _add_line_ends(error, path)


def _data_rows(path: Path):
    """The rows of the table of a file that `check_row_widths` accepts, as (line, fields): no header. In a table of ONE column a blank line between two rows is a
    row of one empty value (as Polars reads it); no other accepted table has a blank line between rows."""
    header_seen = False
    blank: list = []
    for start, row in file_faults.numbered_rows(path):
        if not row:
            if header_seen:
                blank.append(start)
            continue
        if not header_seen:
            header_seen = True
            continue
        yield from ((line, [""]) for line in blank)
        blank = []
        yield start, row


def check_row_widths(path: Path, dataset_name: str, file_name: str, repeats_to: Optional[list] = None) -> None:
    """Refuse a tab-separated file that has a row with FEWER fields than the header (D-0965). Polars pads such a row with missing values, so nothing else
    would tell the user. A row with MORE fields is refused too, with its line number: `validate_read` calls this first when the reader fails, because
    the reader's own words do not name the line. A blank line is not a row: Polars reads one inside the file as a row of missing values, so a blank
    line after the header or between two rows is refused with its line (the first one, when there are several), and so are blank lines at the end of the file;
    the line end alone (one, or Windows `\\r\\n`) closes the last row and is no blank line, and a blank first line is skipped by Polars and changes no row. A table
    with ONE column is the exception that keeps today's behaviour: there an empty line is the only way to write a missing value, so a blank line
    inside it stays a row (OPEN CHOICE, reported). A line of spaces only is a row of one field and is refused as a short row, a line of tabs only is a full
    row of empty values and is valid. A quoted field may hold a tab or a newline (the line number is the line the row starts on, the header is line 1), and a row with empty last fields
    keeps its tabs and so has the full number of fields. A Parquet file has no rows of text and is not checked.
    `repeats_to`: a list that gets the `RepeatedLines` of the file when rows of it are there more than once, the same in every column (D-0747; a warning, never a
    refusal). The rows compared are those this check reads anyway."""
    if file_kind(path) != "tsv":
        return
    finder = RepeatFinder() if repeats_to is not None else None
    width = None
    first_blank = None          # the line of the first blank line of a run of blank lines after the header (D-1486)
    blank_rows = 0              # the blank lines of that run: rows of a one-column table when a row follows them
    for start, row in file_faults.numbered_rows(path):
        if not row:
            if width is not None:       # a blank FIRST line is skipped by Polars and changes no row: not recorded
                blank_rows += 1
                first_blank = first_blank or start
            continue
        if first_blank is not None and width is not None and width > 1:
            raise IngestionError(
                f"The file '{file_name}' (table '{dataset_name}') has a blank line inside the table: line {first_blank} is empty, and a row follows it.",
                tip="Delete the empty line, or write the row it stands for (a row of empty values still needs its tabs). A blank line is not a row, "
                    "and the app does not drop it or fill it in for you.")
        if finder is not None:
            for _ in range(blank_rows):
                finder.add([""])
        first_blank, blank_rows = None, 0
        if width is None:
            width = len(row)
            continue
        if row and len(row) > width:
            raise IngestionError(
                f"The file '{file_name}' (table '{dataset_name}') cannot be read in full: found more fields than the header, on line {start} ({len(row)} "
                f"field(s), the header has {width}).",
                tip="Check that every row has as many tab-separated fields as the header line, that every quote is closed, and that the file is saved "
                    "as UTF-8 text.")
        if row and len(row) < width:
            raise IngestionError(
                f"The file '{file_name}' (table '{dataset_name}') has a row with fewer fields than the header: line {start} has {len(row)} "
                f"field(s), the header has {width}.",
                tip="Check that every row has as many tab-separated fields as the header line (an empty value still needs its tab), "
                    "and that no tab was lost in that row. The app does not fill a short row in for you.")
        if finder is not None:
            finder.add(row)
    # a blank line is not a row; the one that ends the last line is not even a line here, but a SECOND blank line at the end is read as a row of
    # missing values by Polars, so it is refused with its line (D-1486, consistent with D-1434)
    if first_blank is not None and width is not None:
        raise IngestionError(
            f"The file '{file_name}' (table '{dataset_name}') ends with a blank line that is not part of the table: line {first_blank} is empty.",
            tip="Delete the empty line(s) at the end of the file, so that the last line is the last row of the table. The app does not drop it for you.")
    if finder is not None:
        repeats_to.extend(filter(None, [finder.result(lambda: _data_rows(path))]))


def validate_read(lf: pl.LazyFrame, dataset_name: str, file_name: str, path: Optional[Path] = None, repeats_to: Optional[list] = None) -> None:
    """Read the whole table `lf` once, so that a file whose content cannot be read with the declared schema fails HERE, as an IngestionError that names the
    table and the file and carries a tip (ADR-034), and not later as a raw Polars error at whatever `.collect()` meets it first.

    `ingest` returns a lazy frame: a row with more fields than the header, a quote never closed, a byte that is not UTF-8 or a value that does not
    fit its declared type fail only when the rows are read. Only the Polars errors of `CONTENT_ERRORS` are turned into the file problem and the Polars error
    is the `__cause__`; any other error (a bug) passes through unchanged. The table is read and dropped (one count of the missing values per column, which
    evaluates every column, streaming).

    `repeats_to`: with `path`, a list that gets the `RepeatedLines` of a tab-separated file (`check_row_widths`); for a Parquet file see `ingestion.repeated_lines.of_parquet`."""
    if path is not None:
        check_text_encoding(Path(path), dataset_name, file_name, full=True)    # before the collect: the reader's own error would hide the encoding
    try:
        try:
            lf.null_count().collect(engine="streaming")
        except CONTENT_ERRORS as exc:
            if path is not None:
                check_row_widths(Path(path), dataset_name, file_name)    # raises with the line number when the cause is a row of the wrong width
            raise _unreadable(file_name, exc, dataset_name) from exc
        if path is not None:
            check_row_widths(Path(path), dataset_name, file_name, repeats_to=repeats_to)
    except IngestionError as err:
        if path is not None:
            _add_line_ends(err, Path(path))
        raise


def ingest(path: Path, dataset_name: str, dataset_schema: Dict[str, Any]) -> pl.LazyFrame:
    """The table of a dataset read from THIS file (lazy): the file opened as text (a `.parquet` file as Parquet: `file_kind`), only the declared fields
    imported, then `strip`, `null_values` and the declared Polars types (`read_as_declared`, spec 7.3, 7.4). The caller names the file: the recipe holds
    no data path (D-0967) and nothing here looks for a file by the dataset id or by a path written in the schema (D-0968: no hidden fallback).
    A file that is not there raises IngestionError naming the table and the file. The whole file is NOT read here (`validate_read` does that once)."""
    path = Path(path)
    if not path.is_file():
        raise IngestionError(f"The data file of the table '{dataset_name}' is not there: {path}.",
                             tip="Provide the file for this table, or correct the example-data file that names it.")
    if file_kind(path) == "parquet":
        lf = pl.scan_parquet(path)
    else:
        check_text_encoding(path, dataset_name, path.name)
        lf = pl.scan_csv(path, **TEXT_READ)
    try:
        return read_as_declared(lf, dataset_name, dataset_schema, path.name)
    except IngestionError as err:
        _explain_refusal(err, None if file_kind(path) == "parquet" else path, dataset_name, dataset_schema, path.name)
        raise


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Manual execution hook for testing.")
    parser.add_argument("--test", action="store_true", help="Run in test mode")
    args = parser.parse_args()
    if args.test:
        print(f"Executing {__file__} in test mode.")
