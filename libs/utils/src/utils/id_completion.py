# engine: python-polars (reads the id column of a table and adds the missing lines with Polars frames)
"""The completion of the ids: before anything else, every table that names the entity gets a line for each entity id it lacks.

D-0572 to D-0599, D-0613 (her decisions, quoted in the ledger). The purpose, in her words (D-0584): "so that the data can always use left joints to
join with the metadata - limiting lineages problems". What it does, and nothing else:

- The set of ids is the union of the entity ids of the metadata table (when the recipe has one) and of every table of `data_schemas` that declares an
  entity id (`is_entity_id`). Each table of that set is taken AS READ from its file (strip, missing-value words and declared type applied, no recipe step).
- Each such table gets a line for each id of the union it lacks: the id, every other value missing, and a yes/no column (its `marker`) that is true on
  the added lines and false on its own. The metadata table is completed in the same way, with its own marker. Only lines are added; nothing is removed or
  changed (D-0597: "changes or removes nothing from the user's data").
- A line with no usable id (missing, empty, or only spaces) is not an id: it stays where it is, is not completed and is not part of the union. The report lists it.
- A table under `additional_datasets_schemas` (a look-up, a database) is never completed.
- The recipe says what an added line means (`completion: {marker, meaning}` on every table that takes part, D-0574, D-0586): `meaning` is a free sentence of the
  recipe maker, specific to the table; the app's own fixed words for an added line are `missing in original table` (the owner, 2026-11-24). The recipe never
  records how many lines were added (D-0574).
- Look-alike ids (D-0951, D-1161, D-1205, D-1287): the ids of all the tables, as read, are given to `utils.value_variants.lookalike_groups`, which finds every kind
  (invisible characters and Unicode forms, capitals, dashes, separators, a missing separator, leading zeros, one id inside another, similar spellings, a name Excel
  turned into a date). The report holds the groups; it never changes an id (D-0996). HOME's screen words and the pointer to TEST_LAB are in `app/modules/id_warning.py`.
- Nothing blocks. The three checks of the ids are warnings (D-0581): the ids of a table that the metadata lacks, the ids of the metadata that a table
  lacks, and, after the completion, the equality of all the sets (a difference there is a bug of the app, D-0590).

The marker is not a zero (D-0573): an added line carries no value, only the marker. What a count, a sum or a stamp of the recipe does with it is the recipe's
choice, which is why the recipe must say what the lines mean. The marker column is kept (D-0586); a step that lists a fixed set of columns after it is the
recipe maker's to extend.

PROVISIONAL (an agent's choices, D-0613: small open points are built with the agents' lean and listed): the name `completion` and its two keys; the marker is
a Boolean column appended as the last column, named by convention `<table>_not_in_original_data` (the owner's pattern, not enforced beyond a free name); the added lines are appended after the table's own lines, in the order of the ids; the
id is compared as text; a table that declares several entity ids is completed on the first one written.

Consumed by: `app/shared/build.py` (`read_table`, `id_report`: the read of a source table, BP-S8a), `app/modules/data_import_check.py`, `libs/utils/src/utils/recipe_check.py` (E04 to E07), `libs/utils/src/utils/table_keys.py`.
If deleted: the ids of the tables are never made equal.

# @deps
# provides: function:not_in_metadata_line, function:not_in_metadata_effect, function:shown_ids, constant:LISTED_IDS, function:report_lines, function:count_without_id, function:lookalike_lines, function:marker_line, function:default_marker, function:added_line_words, function:starting_meaning, function:participants, function:completion_problems, function:resolve_markers, function:read_ids, function:complete_table, function:union_of, function:build_report, function:duplicate_ids, function:duplicate_ids_refusal, class:DuplicateId, class:Participant, class:TableIds, class:IdReport, class:TableReport
# consumes: libs/utils/src/utils/entity_words.py (EntityWords), libs/utils/src/utils/recipe_spec.yaml (completion), libs/utils/src/utils/errors.py, libs/utils/src/utils/value_variants.py (lookalike_groups)
# consumed_by: app/modules/orchestrator.py, libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/id_log.py, libs/utils/src/utils/table_keys.py
# doc: .claude/design/recipe_format_spec.md (7.3, E04 to E07), .claude/design/studies/whole_picture_2026-11/CAUSE_AND_SOLUTIONS_ZEROS.md
# @end_deps
"""
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import polars as pl

from utils import value_variants as vv
from utils.entity_words import EntityWords
from utils.errors import DataAnalysisRecipeError
from utils.step_texts import without_field_texts

COMPLETION = "completion"
MARKER = "marker"
MEANING = "meaning"
DATA = "data"
METADATA = "metadata"
METADATA_ID = "metadata_schema"

# How many lines with no usable id a report lists by number (the count is always whole). PROVISIONAL.
LISTED_NO_ID_LINES = 100


# ---------------------------------------------------------------------------
# What the recipe says
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Participant:
    """A table that takes part in the completion: `kind` is `data` or `metadata`; `id_column` is the first field it declares `is_entity_id`;
    `marker` is the name of the yes/no column the completion adds; `meaning` is the sentence of the recipe maker: what an added line means for this table."""
    table: str
    kind: str
    id_column: str
    marker: str
    meaning: str
    marker_reason: Optional[str] = None      # why `marker` is not the name the recipe writes (D-1347), else None


def declared_id_columns(schema: Any) -> List[str]:
    """The columns a schema declares `is_entity_id: true`, in the order written."""
    fields = schema.get("input_fields") if isinstance(schema, dict) else None
    if not isinstance(fields, dict):
        return []
    return [name for name, field in fields.items() if isinstance(field, dict) and field.get("is_entity_id") is True]


def candidate_tables(raw: dict) -> List[Tuple[str, str, dict]]:
    """(table id, kind, schema) of every table that could take part: the metadata table, then each table of `data_schemas`, when it declares an entity id.
    The tables of `additional_datasets_schemas` are never candidates (D-0613, her definition: look-ups and databases, not results about the entities)."""
    found: List[Tuple[str, str, dict]] = []
    meta = raw.get(METADATA_ID) if isinstance(raw, dict) else None
    if isinstance(meta, dict) and declared_id_columns(meta):
        found.append((METADATA_ID, METADATA, meta))
    data = raw.get("data_schemas") if isinstance(raw, dict) else None
    if isinstance(data, dict):
        for table, schema in data.items():
            if isinstance(schema, dict) and declared_id_columns(schema):
                found.append((str(table), DATA, schema))
    return found


def default_marker(table: str, spec: Optional[dict] = None) -> str:
    """The conventional name of the marker of a table: `<table>_not_in_original_data` (the table's id with a hyphen written as an underscore, then the suffix of the specification). For the metadata
    table the id is `metadata_schema`."""
    return f"{table.replace('-', '_')}_{_completion_spec(spec)['marker_suffix']}"        # a hyphen is not in a column name's pattern: the example the refusal gives must pass itself


def _marker_form_ok(name: Any, spec: dict) -> bool:
    return isinstance(name, str) and re.fullmatch(spec["completion"]["marker_pattern"], name) is not None


def _marker_base(written: Any, table: str, spec: dict) -> str:
    """The text a replacement marker is made from: the written name (or, when it is not text or has nothing usable, the default of the table) with every character that a
    column name of the form cannot hold written as `_`, and an `m_` before it when it does not start with a letter."""
    text = written if isinstance(written, str) and written.strip() else default_marker(table, spec)
    text = re.sub(r"[^\w]", "_", text)
    if not text or not re.match(r"[^\W\d_]", text):
        text = "m_" + text
    return text if _marker_form_ok(text, spec) else default_marker("m", spec)


def resolve_markers(raw: dict, spec: Optional[dict] = None) -> Dict[str, Tuple[str, Optional[str]]]:
    """table -> (the marker the app uses, why it differs from the written one or None). D-1347, PROVISIONAL reading.

    The recipe keeps its `marker` line. The written name is used whenever it can be: it is a column name of the form the specification gives, no field of the table has it,
    and no table before it (in the order `candidate_tables` gives) uses it. Only when it cannot be used the app chooses the name, always the same one for the same recipe:
    the written name (or the table's default name when nothing usable is written) with the characters a column name cannot hold written as `_`, and `_2`, `_3` and so on added
    until the name is free of every marker already taken and of the fields of the table. The reason is one plain sentence, for the check to say."""
    if spec is None:
        from utils.recipe_check import spec as load_spec
        spec = load_spec()
    tables = candidate_tables(raw)
    written: Dict[str, Any] = {}
    for table, _, schema in tables:
        block = schema.get(COMPLETION)
        written[table] = block.get(MARKER) if isinstance(block, dict) else None
    taken: set = set()
    owner: Dict[str, str] = {}
    out: Dict[str, Tuple[str, Optional[str]]] = {}
    for table, _, schema in tables:                                   # first pass: every written name that can be used keeps its place
        name, fields = written[table], set((schema.get("input_fields") or {}))
        if isinstance(written[table], str) and _marker_form_ok(name, spec) and name not in fields and name not in taken:
            out[table] = (name, None)
            taken.add(name)
            owner[name] = table
    for table, _, schema in tables:                                   # second pass: the others get a valid unique name
        if table in out:
            continue
        name, fields = written[table], set((schema.get("input_fields") or {}))
        block = schema.get(COMPLETION)
        if not isinstance(block, dict) or MARKER not in block:
            why = None                                                   # no block or no marker line: E04 or E05 says it, not this
        elif not isinstance(name, str):
            why = f"the marker of {table!r} is not text"
        elif not _marker_form_ok(name, spec):
            why = f"the marker {name!r} of {table!r} is not a column name"
        elif name in fields:
            why = f"the marker {name!r} is already a field of the table {table!r}"
        else:
            why = f"the marker {name!r} of {table!r} is also the marker of {owner[name]!r}"
        base = _marker_base(name, table, spec)
        chosen, n = base, 2
        while chosen in taken or chosen in fields:
            chosen, n = f"{base}_{n}", n + 1
        out[table] = (chosen, why)
        taken.add(chosen)
        owner.setdefault(chosen, table)
    return out


def added_line_words(spec: Optional[dict] = None) -> str:
    """The app's own fixed words for a line the completion added ("missing in original table"), used in the log, the export and the warning."""
    return _completion_spec(spec)["added_line_words"]


def starting_meaning(spec: Optional[dict] = None) -> str:
    """The sentence a generator writes where the recipe maker has not said what an added line means (true, and it claims nothing)."""
    return _completion_spec(spec)["starting_meaning"]


def _completion_spec(spec: Optional[dict]) -> dict:
    if spec is None:
        from utils.recipe_check import spec as load_spec
        spec = load_spec()
    return spec["completion"]


def block_problems(table: str, kind: str, schema: dict, spec: dict, path: str) -> List[Tuple[str, str, str, str]]:
    """(code, path, message, fix) of what is wrong with the `completion` block of one table that declares an entity id.

    E04: no block. E05: the block is not a mapping, has an unknown or a missing key, or a meaning that is not a sentence (missing, empty or only spaces; its content
    is not judged). The marker is not judged here: a marker that cannot be used is E06 of `completion_problems`, an ADVICE (D-1347)."""
    cspec = spec["completion"]
    example = f"completion: {{{MARKER}: {default_marker(table, spec)}, {MEANING}: <a sentence: what a line added for an entity this table lacks means for this table>}}"
    block = schema.get(COMPLETION)
    place = f"{path}.{COMPLETION}"
    if block is None:
        return [("E04", place, f"the table {table!r} declares an entity id and has no {COMPLETION} block, so the recipe does not say what a line added "
                 "for an entity that the table lacks means",
                 f"write {example}")]
    if not isinstance(block, dict):
        return [("E05", place, f"{COMPLETION} of {table!r} is not a mapping", f"write {example}")]
    out: List[Tuple[str, str, str, str]] = []
    known = set(cspec["keys"])
    for key in block:
        if key not in known:
            out.append(("E05", f"{place}.{key}", f"{key} is not a key of {COMPLETION}", f"the keys are {', '.join(cspec['keys'])}"))
    for key in cspec["keys"]:
        if key not in block:
            out.append(("E05", place, f"{COMPLETION} of {table!r} has no {key}", f"write {example}"))
    meaning = block.get(MEANING)
    if MEANING in block and (not isinstance(meaning, str) or not meaning.strip()):
        out.append(("E05", f"{place}.{MEANING}", f"the meaning of {table!r} is empty or is not a sentence: the recipe must say what a line added for an entity this table "
                    "lacks means for this table",
                    f"write one sentence about this table; if you cannot say yet, write: {starting_meaning(spec)}"))
    return out


def completion_problems(raw: dict, spec: dict) -> List[Tuple[str, str, str, str]]:
    """(code, path, message, fix) for the whole recipe: the blocks of the tables that declare an entity id (E04, E05 refuse; E06, an advice, also when two tables share a marker), a block on a table that cannot take
    part (E07). Nothing is read from disk."""
    problems: List[Tuple[str, str, str, str]] = []
    taking_part = {table for table, _, _ in candidate_tables(raw)}
    for table, kind, schema in candidate_tables(raw):
        path = METADATA_ID if kind == METADATA else f"data_schemas.{table}"
        problems += block_problems(table, kind, schema, spec, path)
    # a block where the table takes no part: an additional table (never completed), or a table that declares no entity id
    additional = raw.get("additional_datasets_schemas")
    for table, schema in (additional.items() if isinstance(additional, dict) else []):
        if isinstance(schema, dict) and COMPLETION in schema:
            problems.append(("E07", f"additional_datasets_schemas.{table}.{COMPLETION}",
                             f"{COMPLETION} on {table!r}, which is a look-up or a database: it is never completed", f"remove {COMPLETION}"))
    data = raw.get("data_schemas")
    for table, schema in (data.items() if isinstance(data, dict) else []):
        if isinstance(schema, dict) and COMPLETION in schema and str(table) not in taking_part:
            problems.append(("E07", f"data_schemas.{table}.{COMPLETION}", f"{COMPLETION} on {table!r}, which declares no entity id, so nothing is completed",
                             f"remove {COMPLETION}, or write is_entity_id: true on the column that identifies the entity"))
    # E06 (D-1347): a marker that cannot be used (not a column name, a field of the table, the marker of an earlier table). It is an ADVICE, not a refusal: the app
    # chooses a valid unique name (`resolve_markers`) and the message says which. The recipe check gives it severity "A" (`recipe_check.completion`).
    for table, (chosen, why) in resolve_markers(raw, spec).items():
        if why is None:
            continue
        kind = METADATA if table == METADATA_ID else DATA
        path = METADATA_ID if kind == METADATA else f"data_schemas.{table}"
        problems.append(("E06", f"{path}.{COMPLETION}.{MARKER}", f"{why}, so the app uses the column name {chosen!r} for the added-lines column of {table!r}.",
                         f"Suggestion: to choose the name yourself, write a different marker (letters, digits and underscores, starting with a letter, one name for each table), for example {default_marker(table, spec)}."))
    meta = raw.get(METADATA_ID)
    if isinstance(meta, dict) and COMPLETION in meta and METADATA_ID not in taking_part:
        problems.append(("E07", f"{METADATA_ID}.{COMPLETION}", f"{COMPLETION} on the metadata, which declares no entity id, so nothing is completed",
                         f"remove {COMPLETION}, or write is_entity_id: true on the column that identifies the entity"))
    return problems


def participants(raw: dict, spec: Optional[dict] = None) -> List[Participant]:
    """The tables that take part in the completion of this recipe, the metadata first, then the data tables in the order written.

    Raises `DataAnalysisRecipeError` (plain words, with the table and what to write) when a table declares an entity id and its `completion` block is missing or
    wrong: the recipe check refuses such a recipe (E04, E05), and the engine does not run it either (never a default that hides the missing words)."""
    if spec is None:
        from utils.recipe_check import spec as load_spec
        spec = load_spec()
    problems = [p for p in completion_problems(raw, spec) if p[0] not in ("E06", "E07")]   # E06 is an advice: the app chooses the marker (D-1347)
    if problems:
        code, path, message, fix = problems[0]
        more = f" (and {len(problems) - 1} more problem(s) of the same kind)" if len(problems) > 1 else ""
        raise DataAnalysisRecipeError(f"The completion of the ids cannot run: {message} [{code} at {path}]{more}.", tip=fix[:1].upper() + fix[1:] + ".")
    chosen = resolve_markers(raw, spec)
    out = []
    for table, kind, schema in candidate_tables(raw):
        block = schema[COMPLETION]
        out.append(Participant(table, kind, declared_id_columns(schema)[0], chosen[table][0], block[MEANING], chosen[table][1]))
    return out


def participant_of(raw: dict, table: str, spec: Optional[dict] = None) -> Optional[Participant]:
    """The participant that is `table`, or None when the table does not take part (a look-up, a table that declares no entity id)."""
    for participant in participants(raw, spec):
        if participant.table == table:
            return participant
    return None


def plan_material(raw: dict) -> dict:
    """What the completion reads of the recipe, as plain data: for each table that takes part, what decides the ids it holds (its id column, its declared
    type, its `strip` and `null_values`, its source, its `completion` block). The key of a stored table that reads a participant holds it, so that a change in
    any participant, or a table that starts to declare an entity id, moves the key (table_keys.py). Empty when no table takes part. Never raises: a recipe
    with a wrong block is refused elsewhere, and the material then holds what is written."""
    out = {}
    for table, kind, schema in candidate_tables(raw):
        columns = declared_id_columns(schema)
        fields = without_field_texts(schema.get("input_fields") or {})      # words for the reader are in no key (D-2063)
        out[table] = {"kind": kind, "id_columns": columns, "id_fields": {c: fields[c] for c in columns}, "null_values": schema.get("null_values"),
                      "strip": schema.get("strip"), "source": schema.get("source"), COMPLETION: schema.get(COMPLETION)}
    return out


# ---------------------------------------------------------------------------
# What the data says
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TableIds:
    """The ids of one table as it was read (or as it is after the completion): `ids` are the distinct usable ids as text, sorted; `no_id_lines` are the
    numbers of the data lines (the first line after the header is 1) with no usable id; `rows` is the number of lines of the table."""
    table: str
    kind: str
    id_column: str
    rows: int
    ids: Tuple[str, ...]
    no_id_lines: Tuple[int, ...]


def _usable(columns: Sequence[str]) -> pl.Expr:
    """True where every one of `columns` (read as text) holds a value: not missing, not empty and not only spaces."""
    return pl.all_horizontal([pl.col(c).is_not_null() & (pl.col(c).str.strip_chars() != "") for c in columns])


def count_without_id(lf: pl.LazyFrame, column: str) -> int:
    """The number of lines of a table that hold no usable id in `column`, judged as `read_ids` judges an id."""
    return lf.select(pl.col(column).cast(pl.String).alias("id")).filter(~_usable(["id"])).select(pl.len()).collect().item()


def key_values(lf: pl.LazyFrame, columns: Sequence[str]) -> Set[Tuple[str, ...]]:
    """The distinct usable values of `columns` (all together: a key of several columns) as text, judged as `read_ids` judges an id."""
    frame = lf.select([pl.col(c).cast(pl.String).alias(str(n)) for n, c in enumerate(columns)])
    return set(frame.filter(_usable([str(n) for n in range(len(columns))])).unique().collect().iter_rows())


def read_ids(lf: pl.LazyFrame, participant: Participant) -> TableIds:
    """The ids of a table as it is read. An id is usable when it is not missing and is not an empty text or a text of only spaces; it is compared as text, as written."""
    column = participant.id_column
    frame = lf.select(pl.col(column).cast(pl.String).alias("id")).with_row_index("n", offset=1).collect()
    usable = _usable(["id"])
    ids = sorted(set(frame.filter(usable)["id"].to_list()))
    no_id = tuple(frame.filter(~usable)["n"].to_list())
    return TableIds(participant.table, participant.kind, column, frame.height, tuple(ids), no_id)


def union_of(read: Iterable[TableIds]) -> Tuple[str, ...]:
    """The union of the usable ids of all the tables that take part, sorted: the one set every table is completed to."""
    found: set = set()
    for table in read:
        found.update(table.ids)
    return tuple(sorted(found))


def complete_table(lf: pl.LazyFrame, participant: Participant, union: Sequence[str], own_ids: Iterable[str]) -> pl.LazyFrame:
    """The table with the marker column (false on every own line) and a line for each id of `union` that `own_ids` lacks (true), appended after the own lines in
    the order of the ids. Every other value of an added line is missing. Nothing is removed or changed."""
    schema = lf.collect_schema()
    if participant.marker in schema.names():
        raise DataAnalysisRecipeError(
            f"The completion of '{participant.table}' adds the column '{participant.marker}', and the table already has a column of that name.",
            tip="Write another marker in the completion block of the table.")
    own = set(own_ids)
    added = [i for i in union if i not in own]
    marked = lf.with_columns(pl.lit(False).alias(participant.marker))
    if not added:
        return marked
    columns: Dict[str, pl.Series] = {name: pl.Series(name, [None] * len(added), dtype=dtype) for name, dtype in schema.items()}
    try:
        columns[participant.id_column] = pl.Series(participant.id_column, added, dtype=pl.String).cast(schema[participant.id_column])
    except Exception as exc:  # noqa: BLE001 - a Polars error names no table: say which table and which id column
        raise DataAnalysisRecipeError(
            f"The ids that '{participant.table}' lacks cannot be written in its id column '{participant.id_column}', declared {schema[participant.id_column]}: {str(exc)[:160]}",
            tip="Declare the id column as String (or Categorical), the types an id keeps its written form in.") from exc
    columns[participant.marker] = pl.Series(participant.marker, [True] * len(added), dtype=pl.Boolean)
    return pl.concat([marked, pl.DataFrame(columns).lazy()], how="vertical")


# ---------------------------------------------------------------------------
# The three checks and what they say
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TableReport:
    """What the checks found for one table. `not_in_metadata` (check 1) and `missing_from_table` (check 2) are None when the recipe has no metadata.
    `meaning` is the recipe maker's sentence for the table. `added` are the ids the completion adds to this table. `after_difference` (check 3) are the ids that the table does not hold, or holds beyond the
    union, after the completion: empty when the completion did its work."""
    table: str
    kind: str
    id_column: str
    marker: str
    meaning: str
    rows: int
    distinct_ids: int
    no_id_lines: int
    no_id_line_numbers: Tuple[int, ...]
    not_in_metadata: Optional[Tuple[str, ...]]
    missing_from_table: Optional[Tuple[str, ...]]
    added: Tuple[str, ...]
    after_difference: Tuple[str, ...]
    marker_reason: Optional[str] = None      # why `marker` is not the name the recipe writes (D-1347), else None


@dataclass(frozen=True)
class IdReport:
    """The report of the checks of the ids of one recipe: one `TableReport` per table that takes part, the metadata first. `completed` says whether check 3
    was made (it needs the tables after the completion)."""
    has_metadata: bool
    union_count: int
    tables: Tuple[TableReport, ...]
    completed: bool
    lookalikes: Tuple[vv.Group, ...] = ()           # the groups of ids that look alike, strongest kind first (D-1287); empty when there are none
    lookalikes_skipped: Optional[str] = None        # the sentence that says the similar spellings were not looked for (too many ids), else None

    @property
    def check3_ok(self) -> bool:
        """True when, after the completion, every table holds exactly the union of the ids (her third check, D-0590). False means a bug of the app."""
        return all(not t.after_difference for t in self.tables)

    @property
    def differs(self) -> bool:
        """True when the ids of the tables were not equal before the completion: something was added or one line has no usable id."""
        return any(t.added or t.no_id_lines for t in self.tables)

    def as_dict(self) -> dict:
        """Plain data for the log (YAML) and the export."""
        def table(t: TableReport) -> dict:
            out = {"table": t.table, "kind": t.kind, "id_column": t.id_column, "marker": t.marker, "added_line_words": added_line_words(), "meaning": t.meaning,
                   "rows": t.rows,
                   "distinct_ids": t.distinct_ids, "lines_with_no_usable_id": t.no_id_lines,
                   "ids_added": {"count": len(t.added), "ids": list(t.added)}}
            if t.marker_reason:
                out["marker_not_as_written"] = marker_line(t)
            if t.no_id_lines:
                out["lines_with_no_usable_id_numbers"] = list(t.no_id_line_numbers)
                if t.no_id_lines > len(t.no_id_line_numbers):
                    out["lines_with_no_usable_id_numbers_shown"] = len(t.no_id_line_numbers)
            if t.not_in_metadata is not None:
                out["check_1_ids_not_in_the_metadata"] = {"count": len(t.not_in_metadata), "ids": list(t.not_in_metadata)}
            if t.missing_from_table is not None:
                out["check_2_metadata_ids_not_in_this_table"] = {"count": len(t.missing_from_table), "ids": list(t.missing_from_table)}
            if self.completed:
                out["check_3_difference_after_the_completion"] = {"count": len(t.after_difference), "ids": list(t.after_difference)}
            return out
        out = {"has_metadata": self.has_metadata, "ids_in_the_union": self.union_count,
               "check_3": ("not made" if not self.completed else "passed" if self.check3_ok else "FAILED: a bug of the app"),
               "tables": [table(t) for t in self.tables]}
        if self.lookalikes:          # only when a group exists, so that the log of a recipe without look-alike ids does not change
            out["lookalike_ids"] = [
                {"kind": kind, "section": vv.section_of(kind), "groups": len(groups),
                 "words": vv.kind_sentence(groups, "id", limit=len(groups)),
                 "members": [[{"id": vv.spelled(m.value), "tables": sorted({str(f) for f, _ in m.places if f is not None})} for m in g.members] for g in groups]}
                for kind, groups in lookalikes_by_kind(self)]
        if self.lookalikes_skipped:
            out["lookalike_ids_not_looked_for"] = self.lookalikes_skipped
        return out


def build_report(parts: Sequence[Participant], read: Sequence[TableIds], completed: Optional[Sequence[TableIds]] = None) -> IdReport:
    """The report of the three checks. `read` are the tables as read (before the completion); `completed` are the same tables after it, or None when check 3
    is not asked for. Check 1 and check 2 compare each data table with the metadata, when the recipe has one."""
    by_table = {t.table: t for t in read}
    after = {t.table: t for t in completed} if completed is not None else {}
    union = union_of(read)
    metadata = by_table.get(METADATA_ID)
    meta_ids = set(metadata.ids) if metadata is not None else None
    reports = []
    for p in parts:
        t = by_table[p.table]
        own = set(t.ids)
        not_in_metadata = missing_from_table = None
        if meta_ids is not None and p.kind == DATA:
            not_in_metadata = tuple(i for i in t.ids if i not in meta_ids)
            missing_from_table = tuple(sorted(meta_ids - own))
        difference: Tuple[str, ...] = ()
        if completed is not None:
            now = set(after[p.table].ids)
            difference = tuple(sorted(now.symmetric_difference(union)))
        reports.append(TableReport(
            p.table, p.kind, p.id_column, p.marker, p.meaning, t.rows, len(t.ids), len(t.no_id_lines), t.no_id_lines[:LISTED_NO_ID_LINES],
            not_in_metadata, missing_from_table, tuple(i for i in union if i not in own), difference, p.marker_reason))
    where: Dict[str, List[vv.Place]] = {}
    for t in read:
        for i in t.ids:
            where.setdefault(i, []).append((t.table, None))
    groups, skipped = vv.lookalike_groups(where, [t.table for t in read], vv.HOME_KINDS)
    return IdReport(metadata is not None, len(union), tuple(reports), completed is not None, tuple(groups), skipped)


def lookalikes_by_kind(report: IdReport) -> List[Tuple[str, List[vv.Group]]]:
    """The look-alike groups of a report, one entry for each kind that has a group, strongest kind first (one line per kind, D-1205). Within a kind the groups keep their order."""
    return [(kind, [g for g in report.lookalikes if g.kind == kind]) for kind in vv.ALL_KINDS if any(g.kind == kind for g in report.lookalikes)]


def lookalike_lines(report: IdReport, ending: str) -> List[str]:
    """The look-alike ids of a report in plain words: ONE line per kind of detection, even when one group holds the other (D-1205), strongest section first
    (Sure, Likely, Possible check, Similar spelling, Excel date: D-1287), each line closed by `ending`. The ending is the caller's (HOME's screen points to
    TEST_LAB where it is offered; the log says HOME changes no id). Empty when there are none. PROVISIONAL words."""
    lines = [f"{vv.section_of(kind)}: {vv.kind_sentence(groups, 'id')} {ending}".rstrip() for kind, groups in lookalikes_by_kind(report)]
    if report.lookalikes_skipped:
        lines.append(f"Similar spelling: {report.lookalikes_skipped}")
    return lines


def marker_line(table: TableReport) -> str:
    """The one plain line about a marker the app named otherwise than the recipe (D-1347: said visibly): the reason, which names the written name, and the name used. PROVISIONAL words."""
    reason = table.marker_reason or ""
    return f"{reason[:1].upper()}{reason[1:]}, so the app used the column name {table.marker!r} for the added lines of {table.table}."


# How many ids a line names one by one before "and N more" (the count is always whole). PROVISIONAL.
LISTED_IDS = 12


def shown_ids(ids: Sequence[str], limit: int = LISTED_IDS) -> str:
    """Up to `limit` ids, then how many more."""
    head = ", ".join(ids[:limit])
    return head + (f", and {len(ids) - limit} more" if len(ids) > limit else "")


def not_in_metadata_line(table: str, ids: Sequence[str], words: EntityWords, limit: Optional[int] = LISTED_IDS, *, has_log: bool = True) -> str:
    """THE one line about the ids of a table that are not in the metadata (D-0568, D-0569), for the warning of HOME, the export and the log: the table, the count in
    the recipe's word and the ids, each as written (invisible characters spelled out). `limit` None lists every id (the text of the log).
    `has_log` False where no log of the ids is written (BLUEPRINT): the line does not point to one. PROVISIONAL words."""
    number = len(ids)
    listed = [f"`{vv.spelled(i)}`" for i in ids]
    named = ", ".join(listed) if limit is None else shown_ids(listed, limit)
    more = " (the log of the ids lists them all)" if has_log and limit is not None and number > limit else ""
    return f"{table}: {words.counted(number)} {'is' if number == 1 else 'are'} not in the metadata: {named}{more}."


def not_in_metadata_effect(one: bool, words: EntityWords) -> str:
    """What ids that are not in the metadata do to the figures and tables: said by HOME's warning and by BLUEPRINT's "What HOME would say". `one`: one id in all. PROVISIONAL words."""
    return (f"The {words.noun} that is not in the metadata gets no value from it, so a figure or table that uses a metadata column shows it as missing or leaves it out." if one else
            f"The {words.plural} that are not in the metadata get no value from it, so a figure or table that uses a metadata column shows them as missing or leaves them out.")


def report_lines(report: IdReport, words: EntityWords = EntityWords()) -> List[str]:
    """The report in plain words, one line per finding, nothing when the ids are equal everywhere. PROVISIONAL wording (the owner reads it).

    A finding is a warning: the recipe is never refused for it (D-0581). The meaning of a line added to a table is the one the recipe states."""
    lines: List[str] = []
    for t in report.tables:
        if t.marker_reason:
            lines.append(marker_line(t))
        if t.no_id_lines:
            lines.append(f"In {t.table}: {t.no_id_lines} line(s) have no usable id (line numbers {shown_ids([str(n) for n in t.no_id_line_numbers])}); they stay as they are "
                         "and are not completed.")
        if t.not_in_metadata:
            lines.append(not_in_metadata_line(t.table, t.not_in_metadata, words))
        if t.missing_from_table:
            lines.append(f"In {t.table}: {len(t.missing_from_table)} id(s) of the metadata are not in this table: {shown_ids(t.missing_from_table)}.")
        if t.added:
            lines.append(f"In {t.table}: {len(t.added)} line(s) were added for ids it lacks ({shown_ids(t.added)}), marked \"{added_line_words()}\" in the column "
                         f"{t.marker}. What an added line means for {t.table}, in the words of the recipe maker: {t.meaning.strip()}")
        if t.after_difference:
            lines.append(f"BUG OF THE APP: after the completion {t.table} does not hold the same ids as the other tables ({shown_ids(t.after_difference)}). Report it.")
    lines += lookalike_lines(report, "HOME changes no id.")
    return lines


# ---------------------------------------------------------------------------
# A metadata file with a repeated id is refused (D-0775, D-0828)
# ---------------------------------------------------------------------------

# How many repeated ids the refusal names one by one (the count is always whole). PROVISIONAL.
LISTED_DUPLICATE_IDS = 30


@dataclass(frozen=True)
class DuplicateId:
    """An entity id that appears on more than one line of a table as read: `lines` are the numbers of those lines in the FILE (the header is line 1, so the
    first row of data is line 2); `identical` is true when the rows are the same in every column; `differing` are the columns in which the rows differ."""
    id: str
    lines: Tuple[int, ...]
    identical: bool
    differing: Tuple[str, ...]


def _row_start_lines(path: Path) -> List[int]:
    """The physical file line each data row starts on (the header is line 1): a quoted cell may hold a line break, so the row number is not the line. Blank
    lines are not rows (the reader skips them too)."""
    import csv
    lines: List[int] = []
    # WHY replace is safe: both callers read the file strictly before; only line numbers leave here and a replaced letter inside a cell moves no line start
    with open(path, newline="", encoding="utf-8", errors="replace") as handle:
        reader = csv.reader(handle, delimiter="\t", quotechar='"')
        previous_end = 0
        first = True
        for row in reader:
            start = previous_end + 1
            previous_end = reader.line_num
            if first:
                first = False
                continue
            if row:
                lines.append(start)
    return lines


def duplicate_ids(lf: pl.LazyFrame, id_column: str, path: Optional[Path] = None) -> List[DuplicateId]:
    """The usable ids that appear more than once in the table as read (strip, missing-value words and declared type applied, no recipe step), in the order of their
    first line. An id is judged as `read_ids` judges it: compared as text, as written; a line with no usable id (missing, empty, only spaces) is not an id and is
    never a repeat (it is listed by the checks of the ids). Reads the id column and, for the repeated ids only, the other columns.
    With `path` (the text file `lf` was read from) the lines are the physical file lines, also when a quoted cell holds a line break; without it they are
    the row number plus 1 (the header is line 1), which is the file line only when no cell holds a line break."""
    frame = lf.with_row_index("_row", offset=2).collect()    # offset 2: the header is line 1 of the file
    if path is not None:
        starts = _row_start_lines(Path(path))
        if len(starts) == frame.height:       # a mismatch (a file the reader reads otherwise) keeps the row numbers rather than guessing
            frame = frame.with_columns(pl.Series("_row", starts, dtype=frame.schema["_row"]))
    ids = frame.get_column(id_column).cast(pl.String)
    usable = ids.is_not_null() & (ids.str.strip_chars() != "")
    first_line: Dict[str, int] = {}
    seen: Dict[str, List[int]] = {}
    for line, i, ok in zip(frame["_row"].to_list(), ids.to_list(), usable.to_list()):
        if not ok:
            continue
        seen.setdefault(i, []).append(line)
        first_line.setdefault(i, line)
    others = [c for c in frame.columns if c not in ("_row", id_column)]
    by_line = {row["_row"]: row for row in frame.filter(pl.col("_row").is_in([n for ls in seen.values() if len(ls) > 1 for n in ls])).to_dicts()}
    found = []
    for i, lines in seen.items():
        if len(lines) < 2:
            continue
        differing = tuple(c for c in others if len({repr(by_line[n][c]) for n in lines}) > 1)
        found.append(DuplicateId(i, tuple(lines), not differing, differing))
    return sorted(found, key=lambda d: first_line[d.id])


def _lines_text(lines: Sequence[int]) -> str:
    return ", ".join(str(n) for n in lines)


def duplicate_ids_refusal(id_column: str, found: Sequence[DuplicateId]) -> Tuple[str, str]:
    """(the problem, the way out) for a metadata file with repeated ids, in plain words (PROVISIONAL wording, the owner reads it): each repeated id with its lines,
    and for each whether the rows are identical (delete one) or in which columns they differ. The file is never changed."""
    parts = []
    for d in list(found)[:LISTED_DUPLICATE_IDS]:
        how = "identical rows" if d.identical else f"the rows differ in: {', '.join(d.differing)}"
        parts.append(f"'{d.id}' on lines {_lines_text(d.lines)} ({how})")
    more = len(found) - LISTED_DUPLICATE_IDS
    tail = f"; and {more} more repeated id(s)" if more > 0 else ""
    problem = (f"The metadata file has {len(found)} id(s) that appear more than once in the column '{id_column}' (the header is line 1): "
               + "; ".join(parts) + tail + ".")
    way_out = ("an id must appear once in the metadata: for identical rows delete all but one; for rows that differ merge them or decide which value holds. "
               "Repeats that are real (time points, isolates, runs, several sources) belong in a data table with its own id, not in the metadata. "
               "Your file is not changed: correct it and upload it again")
    return problem, "Suggestion: " + way_out + "."
