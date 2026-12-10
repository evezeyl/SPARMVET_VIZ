# engine: python-polars (suggests the input fields of a table from a sample of its data file)
"""The suggestion of the `input_fields` of a table from its data file: one field per column, a type, the original name.

This is the one place of the suggestion. It was in TEST_LAB (`bootstrapper._map_dtype`, `_sanitize_name`, `scaffolder._infer_fields`) and moved
here so that BLUEPRINT and TEST_LAB use the same code without importing each other (D-1153, D-1163; BP-S11c). Nothing here decides for the
recipe maker: it is a proposal, shown before it is applied, and every field can be corrected or deleted (D-1153).

The suggestion is made from the first rows of the file (`SAMPLE_ROWS`). A text column with few distinct values is suggested as `Categorical`, else
`String`; a column of whole numbers as `Int64`, and so on. The type of a column that keeps leading zeros is NOT yet suggested as text (D-1188 is
decided but not built here: the file is read with Polars' own inference, so "007" reads as 7).

# @deps
# provides: function:sanitize_name, function:map_dtype, function:infer_fields, function:suggest_input_fields, function:columns_not_imported, function:not_imported_sentence, constant:ENTITY_ID_NAMES, constant:SAMPLE_ROWS, constant:CARDINALITY_THRESHOLD
# consumes: polars (the engine)
# consumed_by: libs/test_lab/src/test_lab/bootstrapper.py, libs/test_lab/src/test_lab/scaffolder.py, libs/utils/src/utils/recipe_edit.py, libs/utils/tests/test_field_suggest.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (2.5), .claude/knowledge/decision_ledger.md (D-1153, D-1163)
# @end_deps
"""
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

import polars as pl

# The names of a column that is marked `is_entity_id` (PROVISIONAL, as before: by name, the author corrects it).
ENTITY_ID_NAMES = ("id", "sample_id", "isolate_id")
# A text column with at most this many distinct values is suggested as Categorical.
CARDINALITY_THRESHOLD = 15
# The number of rows of the file the suggestion looks at.
SAMPLE_ROWS = 100


def sanitize_name(name: str) -> str:
    """The key an input field gets for a file column: lower case, every character that is not a letter, digit or underscore becomes `_`."""
    return re.sub(r'[^\w]', '_', name.lower()).strip('_')


def map_dtype(series: pl.Series, cardinality_threshold: int = CARDINALITY_THRESHOLD) -> str:
    """The Polars dtype name to write for a column (recipe format 1: types are Polars names).

    A text column with few distinct values is suggested as `Categorical`, else `String`; the author can change it.
    """
    dtype = series.dtype
    if dtype.is_integer():
        return "Int64"
    if dtype.is_float():
        return "Float64"
    if isinstance(dtype, pl.Boolean):
        return "Boolean"
    if isinstance(dtype, pl.Date):
        return "Date"
    if isinstance(dtype, pl.Datetime):
        return "Datetime"
    if isinstance(dtype, pl.Time):
        return "Time"
    return "Categorical" if series.n_unique() <= cardinality_threshold else "String"


def infer_fields(df: pl.DataFrame, cardinality_threshold: int = CARDINALITY_THRESHOLD) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """`(input_fields, candidate keys)` for a table: one field per column in the order of the file (type, label, exact file header, and
    `is_entity_id` for a column named like one), and the keys of the columns whose values are all different."""
    fields: Dict[str, Dict[str, Any]] = {}
    pk_candidates: List[str] = []
    for col in df.columns:
        safe_col = sanitize_name(col)
        fields[safe_col] = {
            "type": map_dtype(df[col], cardinality_threshold),
            "ui_label": col.replace('_', ' ').title(),
            "original_name": col,
        }
        if safe_col in ENTITY_ID_NAMES:
            fields[safe_col]["is_entity_id"] = True
        # Annotate high-uniqueness columns as PK candidates
        if df[col].n_unique() == len(df):
            pk_candidates.append(safe_col)
    return fields, pk_candidates


def suggest_input_fields(data_file: Union[str, Path], cardinality_threshold: int = CARDINALITY_THRESHOLD) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """The suggestion for a tab-separated data file: `infer_fields` on its first `SAMPLE_ROWS` rows. Nothing is written."""
    df = pl.read_csv(data_file, separator='\t', n_rows=SAMPLE_ROWS)
    return infer_fields(df, cardinality_threshold)


def columns_not_imported(file_columns: Iterable[str], input_fields: Optional[Mapping[str, Any]]) -> List[str]:
    """The columns of the file that no input field names, in the order of the file: the ingestion does not import them (it reads a
    declared field by the exact `original_name`, the key when there is none) and says so in a warning. The same rule, one line."""
    wanted = {((props or {}).get("original_name") or key) for key, props in (input_fields or {}).items()}
    return [c for c in file_columns if c not in wanted]


def not_imported_sentence(columns: Iterable[str]) -> str:
    """The line the preview shows for the columns that are not imported ('' when every column is)."""
    left = list(columns)
    if not left:
        return ""
    noun = "column of the file is" if len(left) == 1 else "columns of the file are"
    return f"{len(left)} {noun} not imported: {', '.join(left)}."
