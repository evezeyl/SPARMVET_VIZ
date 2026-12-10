"""The suggestion of input fields (`utils.field_suggest`, BP-S11c, design 2.5).

The golden file `data/field_suggest_before_move.json` was recorded with TEST_LAB's own code (`scaffolder._infer_fields`,
`bootstrapper._sanitize_name`) BEFORE the code moved, for every tracked .tsv file of the repository: the move must not change one
suggestion. A file that is not tracked any more is reported, never skipped silently.

# @deps
# consumes: libs/utils/src/utils/field_suggest.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (2.5)
# @end_deps
"""
import json
from pathlib import Path

import polars as pl
import pytest

from utils import field_suggest as fs

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = json.loads((Path(__file__).parent / "data" / "field_suggest_before_move.json").read_text(encoding="utf-8"))


def test_the_golden_file_covers_the_shipped_data_files():
    assert len(GOLDEN) >= 150
    assert sum("unreadable" in v for v in GOLDEN.values()) <= 3


@pytest.mark.parametrize("name", sorted(GOLDEN))
def test_the_suggestion_equals_what_test_lab_made_before_the_move(name):
    expected = GOLDEN[name]
    path = ROOT / name
    assert path.exists(), f"{name} is in the golden file and no longer in the repository: record again, on purpose"
    if "unreadable" in expected:
        with pytest.raises(Exception) as caught:
            fs.suggest_input_fields(path)
        assert type(caught.value).__name__ == expected["unreadable"]
        return
    fields, pk = fs.suggest_input_fields(path)
    assert fields == expected["fields"]
    assert list(fields) == list(expected["fields"])          # the order of the file
    assert pk == expected["pk"]
    df = pl.read_csv(path, separator="\t", n_rows=100)
    assert {c: fs.sanitize_name(c) for c in df.columns} == expected["names"]


def test_every_branch_of_the_type_suggestion():
    assert fs.map_dtype(pl.Series([1, 2])) == "Int64"
    assert fs.map_dtype(pl.Series([1.5, 2.0])) == "Float64"
    assert fs.map_dtype(pl.Series([True, False])) == "Boolean"
    import datetime
    assert fs.map_dtype(pl.Series([datetime.date(2024, 1, 2)])) == "Date"
    assert fs.map_dtype(pl.Series([datetime.datetime(2024, 1, 2, 3)])) == "Datetime"
    assert fs.map_dtype(pl.Series([datetime.time(3, 4)])) == "Time"
    assert fs.map_dtype(pl.Series(["a", "b", "a"])) == "Categorical"
    assert fs.map_dtype(pl.Series([f"v{i}" for i in range(15)])) == "Categorical"      # at the threshold
    assert fs.map_dtype(pl.Series([f"v{i}" for i in range(16)])) == "String"
    assert fs.map_dtype(pl.Series([f"v{i}" for i in range(16)]), cardinality_threshold=20) == "Categorical"


@pytest.mark.parametrize("raw, slug", [("Sample ID", "sample_id"), ("  Year (n) ", "year__n"), ("a-b.c", "a_b_c"), ("Ünï", "ünï"), ("__x__", "x")])
def test_the_slug_of_a_column_name(raw, slug):
    assert fs.sanitize_name(raw) == slug


def test_an_entity_id_column_is_marked_and_a_unique_column_is_a_candidate_key():
    fields, pk = fs.infer_fields(pl.DataFrame({"Sample ID": ["a", "b", "c"], "x": [1, 1, 2]}))
    assert fields["sample_id"]["is_entity_id"] is True and "is_entity_id" not in fields["x"]
    assert fields["sample_id"]["original_name"] == "Sample ID" and pk == ["sample_id"]


def test_the_header_only_file_gives_no_field(tmp_path):
    f = tmp_path / "e.tsv"
    f.write_text("a\tb\n")
    fields, pk = fs.suggest_input_fields(f)
    assert list(fields) == ["a", "b"]


def test_the_not_imported_line_follows_the_ingestions_rule():
    fields = {"a": {"type": "String"}, "b_slug": {"original_name": "B Header"}}
    assert fs.columns_not_imported(["a", "B Header", "b_slug", "c", "d"], fields) == ["b_slug", "c", "d"]
    assert fs.columns_not_imported(["x"], None) == ["x"]
    assert fs.not_imported_sentence([]) == ""
    assert fs.not_imported_sentence(["c"]) == "1 column of the file is not imported: c."
    assert fs.not_imported_sentence(["c", "d", "e"]) == "3 columns of the file are not imported: c, d, e."


LEADING = Path(__file__).parent / "data" / "leading_zeros.tsv"


def test_a_column_that_keeps_leading_zeros_is_suggested_as_text_D1188():
    fields, _ = fs.suggest_input_fields(LEADING)
    assert fields["sample_id"]["type"] in ("String", "Categorical")      # "007", not 7
    assert fields["zip"]["type"] in ("String", "Categorical")
    assert fields["count"]["type"] == "Int64"                           # no leading zero: still a number
    assert fields["level"]["type"] == "Int64"                           # "0" alone is a number
    assert fields["weight"]["type"] == "Float64"                        # "0.5" is a number


@pytest.mark.parametrize("value, keeps", [("007", True), ("0123", True), ("0", False), ("10", False), ("0.5", False), ("", False)])
def test_what_counts_as_a_leading_zero(value, keeps):
    assert fs.keeps_leading_zero(pl.Series([value, "5"], dtype=pl.String)) is keeps
