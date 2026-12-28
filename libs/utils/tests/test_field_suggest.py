"""The suggestion of input fields (`utils.field_suggest`; BP-S11c, BP-S11d, BP-S12d; design 2.5 and `spaces/TEST_LAB.md` section 13).

What each group of tests holds:
- the rule of the type (`suggest_type`), one case per branch, on text: `001`, `+47` and an 18-digit id are text; `0`, `0.5`, `-0.25` and `2023` are numbers; one value that a
  number would change makes the whole column text; missing values do not vote; the table's `strip` and missing words are used;
- every row counts: a text or a leading zero after row 100 is read (the 100-row sample is gone);
- no column is an id by its name (D-1181);
- the suggestion on every tracked .tsv file of the repository equals what TEST_LAB made before the move (`data/field_suggest_before_move.json`, recorded with TEST_LAB's own code)
  EXCEPT the changes of the rule, each of them classified here with an independent reading of the text: Categorical is gone, no id by name, every row is read, a
  column that a number would change is text, an ISO date column is `Date`. A difference that no class explains fails.

# @deps
# consumes: libs/utils/src/utils/field_suggest.py
# doc: .claude/design/spaces/TEST_LAB.md (section 13), .claude/design/studies/blueprint_2026-12/round2/design.md (2.5), .claude/knowledge/decision_ledger.md (D-1181, D-1188)
# @end_deps
"""
import json
import re
from pathlib import Path

import polars as pl
import pytest

from utils import field_suggest as fs

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = json.loads((Path(__file__).parent / "data" / "field_suggest_before_move.json").read_text(encoding="utf-8"))


def text(*values, name="c") -> pl.Series:
    return pl.Series(name, list(values), dtype=pl.String)


# -- the rule of the type, branch by branch

@pytest.mark.parametrize("value, why", [
    ("001", "leading zero"), ("007", "leading zero"), ("-01", "leading zero"), ("+05", "leading zero"),
    ("+47", "plus sign"), ("123456789012345678", "15 digits"), ("-123456789012345678", "15 digits"),
])
def test_a_value_that_a_number_would_change_makes_the_column_text(value, why):
    got = fs.suggest_type(text("1", value, "2"))
    assert got.type == "String" and value in got.reason and why in got.reason      # the reason names the value and says why a number would change it


@pytest.mark.parametrize("values, expected", [
    (["0", "1", "10"], "Int64"), (["2023", "2024"], "Int64"), (["-5", "5"], "Int64"),
    (["0.5", "-0.25"], "Float64"), (["0.5", "2"], "Float64"), (["1e5", "2.5E-3"], "Float64"),
    (["true", "false"], "Boolean"), (["2024-01-31", "2023-02-28"], "Date"),
])
def test_what_is_a_number_a_boolean_or_a_date(values, expected):
    got = fs.suggest_type(text(*values))
    assert got.type == expected and got.reason == ""


@pytest.mark.parametrize("values", [["2024-02-30"], ["2024-1-3"], ["True", "False"], ["1,5"], ["1.", ".5"], ["0x1F"], ["1e999"], ["a", "b"]])
def test_what_stays_text(values):
    assert fs.suggest_type(text(*values)).type == "String"


def test_the_digits_after_a_decimal_point_are_not_an_id():
    # a measured decimal with many digits is a number (130 shipped columns are like this); the 15-digit limit is on the whole-number part
    assert fs.suggest_type(text("2.8984932269648347", "0.011540463184764958")).type == "Float64"
    assert fs.suggest_type(text("123456789012345.5")).type == "Float64"          # 15 digits before the point
    assert fs.suggest_type(text("1234567890123456.5")).type == "String"         # 16


def test_a_word_among_numbers_is_named():
    got = fs.suggest_type(text("1.5", "NaN", "2.5"))
    assert got.type == "String" and "'NaN'" in got.reason and "1 of 3" in got.reason


def test_missing_values_do_not_vote():
    assert fs.suggest_type(text("1", None, "", "2")).type == "Int64"                          # an empty field is nothing
    assert fs.suggest_type(text("1", "NA", "2")).type == "String"                             # NA is a word, not a number, unless the table says it means missing
    assert fs.suggest_type(text("1", "NA", "2"), null_values=["NA"]).type == "Int64"
    assert fs.suggest_type(text("007", "NA"), null_values=["NA"]).type == "String"           # the others still vote


def test_the_strip_of_the_table_is_used():
    assert fs.suggest_type(text(" 1", "2 ")).type == "String"                                # read as it is, " 1" is not a number
    assert fs.suggest_type(text(" 1", "2 "), strip=True).type == "Int64"
    assert fs.suggest_type(text("  ", "2"), strip=True).type == "Int64"                      # empty after the strip


def test_a_column_with_no_value_is_text_and_says_so():
    got = fs.suggest_type(text(None, "", None))
    assert got.type == "String" and "no value" in got.reason
    assert fs.suggest_type(text("NA"), null_values=["NA"]).type == "String"


def test_only_text_is_read():
    with pytest.raises(TypeError):
        fs.suggest_type(pl.Series([1, 2]))


# -- every row counts

def table(tmp_path, rows, header="id\tn\n") -> Path:
    f = tmp_path / "t.tsv"
    f.write_text(header + "".join(rows), encoding="utf-8")
    return f


def test_a_text_after_row_100_is_read(tmp_path):
    f = table(tmp_path, [f"s{i}\t{i}\n" for i in range(130)] + ["s130\tabc\n"])
    fields, _ = fs.suggest_input_fields(f)
    assert fields["n"]["type"] == "String"                 # the 100-row sample said Int64 (and the old reading failed on the text)


def test_a_leading_zero_after_row_100_is_read(tmp_path):
    f = table(tmp_path, [f"s{i}\t{i + 1}\n" for i in range(120)] + ["s120\t007\n"])
    assert fs.suggest_input_fields(f)[0]["n"]["type"] == "String"


def test_numeric_looking_ids_stay_text(tmp_path):
    f = table(tmp_path, [f"{i:03d}\t{i}\n" for i in range(1, 151)])          # 001 to 150
    fields, pk = fs.suggest_input_fields(f)
    assert fields["id"]["type"] == "String" and fields["n"]["type"] == "Int64" and pk == ["id", "n"]


def test_the_header_only_file_gives_no_value_and_text(tmp_path):
    fields, pk = fs.suggest_input_fields(table(tmp_path, [], header="a\tb\n"))
    assert list(fields) == ["a", "b"] and {f["type"] for f in fields.values()} == {"String"}


# -- no id by a name

def test_no_column_is_an_id_by_its_name(tmp_path):
    f = table(tmp_path, ["a\t1\tx\n", "b\t2\ty\n"], header="Sample ID\tid\tisolate_id\n")
    fields, pk = fs.suggest_input_fields(f)
    assert list(fields) == ["sample_id", "id", "isolate_id"]
    assert all("is_entity_id" not in field for field in fields.values())
    assert fields["sample_id"] == {"type": "String", "original_name": "Sample ID"}
    assert pk == ["sample_id", "id", "isolate_id"]                                      # unique columns are candidates, nothing more


def test_two_headers_with_one_key_are_refused_not_merged(tmp_path):
    f = table(tmp_path, ["1\t2\n"], header="Sample ID\tsample_id\n")
    with pytest.raises(ValueError, match="both be the input field 'sample_id'"):
        fs.suggest_input_fields(f)


def test_the_tables_own_words_reach_the_suggestion(tmp_path):
    f = table(tmp_path, ["a\t1\n", "b\tNA\n"])
    assert fs.suggest_input_fields(f)[0]["n"]["type"] == "String"
    assert fs.suggest_input_fields(f, null_values=["NA"])[0]["n"]["type"] == "Int64"


# -- the suggestion on the shipped data files, against what TEST_LAB made before the move

def test_the_golden_file_covers_the_shipped_data_files():
    assert len(GOLDEN) >= 150
    assert sum("unreadable" in v for v in GOLDEN.values()) <= 3


NUMBER = re.compile(r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$")
ISO = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def a_number_would_change(value: str) -> bool:
    """An independent reading of rule 1 (written here from the rule, not from the code under test)."""
    return bool(re.match(r"^[+-]?0[0-9]", value)) or value.startswith("+") or bool(re.match(r"^[+-]?[0-9]{16,}", value))


def why_it_is_text(values) -> bool:
    """True when a column of these text values cannot be a number, boolean or date by the rule: a value that a number would change, or one that is no plain number."""
    return any(a_number_would_change(v) or not NUMBER.match(v) for v in values)


@pytest.mark.parametrize("name", sorted(GOLDEN))
def test_the_suggestion_equals_what_test_lab_made_before_the_move_except_the_rule(name):
    expected = GOLDEN[name]
    path = ROOT / name
    assert path.exists(), f"{name} is in the golden file and no longer in the repository: record again, on purpose"
    if "unreadable" in expected:
        if expected["unreadable"] == "ComputeError":        # the 100-row sample read a text after row 100 as a number and failed: every row is read now
            assert fs.suggest_input_fields(path)[0]
        else:
            with pytest.raises(Exception) as caught:
                fs.suggest_input_fields(path)
            assert type(caught.value).__name__ == expected["unreadable"]
        return
    df = fs.read_text_table(path)
    fields, pk = fs.suggest_input_fields(path, null_values=[""])      # before the move an empty cell was nothing: the list that says so (D-1855)
    assert list(fields) == list(expected["fields"])          # the same fields in the order of the file
    for key, now in fields.items():
        before = dict(expected["fields"][key])
        before.pop("is_entity_id", None)                      # no id by name (D-1181)
        before.pop("ui_label", None)                          # a field has no display name (item 646)
        assert {k: v for k, v in now.items() if k not in ("type", "format")} == {k: v for k, v in before.items() if k != "type"}
        assert now.get("format") == ("%Y-%m-%d" if now["type"] == "Date" else None), (name, key)      # item 409: a proposed date states its format
        if now["type"] == before["type"]:
            continue
        values = [v for v in df[now["original_name"]].drop_nulls().to_list() if v != ""]
        if before["type"] == "Categorical":
            assert now["type"] in ("String", "Date"), (name, key, now["type"])      # Categorical is not suggested any more
        if now["type"] == "Date":
            assert before["type"] in ("Categorical", "String") and all(ISO.match(v) for v in values), (name, key)
        elif now["type"] == "String":
            assert before["type"] in ("Categorical", "Float64", "Int64"), (name, key, before["type"])
            if before["type"] != "Categorical":
                assert why_it_is_text(values), f"{name} {key}: a number column became text and no value explains it"
        else:
            pytest.fail(f"{name} {key}: {before['type']} became {now['type']} and no rule explains it")
    # the candidate keys: the old suggestion looked at 100 rows, so every row can only remove a candidate
    # ... and a column with a row that holds nothing is no candidate any more (the old suggestion counted the empty cell as one more value)
    complete = [k for k in expected["pk"] if not ((df[fields[k]["original_name"]].fill_null("") == "").any())]
    assert set(pk) <= set(complete)
    if df.height <= 100:
        assert pk == complete


def test_the_rule_changed_what_it_says_to_change():
    """The comparison above is not empty: the shipped files hold a column of each kind of change (so the test would see a missing class)."""
    seen = {"Categorical->String": 0, "Float64->String": 0, "String->Date": 0, "unreadable->read": 0}
    for name, expected in GOLDEN.items():
        if "unreadable" in expected:
            seen["unreadable->read"] += expected["unreadable"] == "ComputeError"
            continue
        fields, _ = fs.suggest_input_fields(ROOT / name)
        for key, now in fields.items():
            before = expected["fields"][key]["type"]
            if (before, now["type"]) == ("Categorical", "String"):
                seen["Categorical->String"] += 1
            if (before, now["type"]) == ("Float64", "String"):
                seen["Float64->String"] += 1
            if before in ("String", "Categorical") and now["type"] == "Date":
                seen["String->Date"] += 1
    assert all(seen.values()), seen


@pytest.mark.parametrize("raw, slug", [("Sample ID", "sample_id"), ("  Year (n) ", "year__n"), ("a-b.c", "a_b_c"), ("Ünï", "ünï"), ("__x__", "x")])
def test_the_slug_of_a_column_name(raw, slug):
    assert fs.sanitize_name(raw) == slug


def test_the_not_imported_line_follows_the_ingestions_rule():
    fields = {"a": {"type": "String"}, "b_slug": {"original_name": "B Header"}}
    assert fs.columns_not_imported(["a", "B Header", "b_slug", "c", "d"], fields) == ["b_slug", "c", "d"]
    assert fs.columns_not_imported(["x"], None) == ["x"]
    assert fs.not_imported_sentence([]) == ""
    assert fs.not_imported_sentence(["c"]) == "1 column of the file is not imported: c."
    assert fs.not_imported_sentence(["c", "d", "e"]) == "3 columns of the file are not imported: c, d, e."


@pytest.mark.parametrize("values", [["2024-03-04", "2024-05-06"], ["2024-01-02"], ["2024-01-01", "2024-02-03"]])
def test_dates_that_fit_day_and_month_swapped_stay_text_and_the_reason_says_so(values):
    got = fs.suggest_type(pl.Series(values, dtype=pl.String))
    assert got.type == "String" and got.format == ""
    assert "%Y-%m-%d" in got.reason and "%Y-%d-%m" in got.reason


@pytest.mark.parametrize("values", [["2024-03-04", "2024-05-13"], ["2024-01-01", "2024-02-02"]])
def test_dates_that_have_one_meaning_are_proposed_with_their_format(values):
    """One value above 12 proves the order for all; when every value has the same two numbers both orders give the same days."""
    got = fs.suggest_type(pl.Series(values, dtype=pl.String))
    assert (got.type, got.format) == ("Date", "%Y-%m-%d")


def test_the_proposed_field_of_a_date_holds_the_format_and_other_fields_none():
    fields, _ = fs.infer_fields(pl.DataFrame({"d": ["2024-01-31"], "n": ["1"]}))
    assert fields["d"]["format"] == "%Y-%m-%d" and "format" not in fields["n"]


@pytest.mark.parametrize("values,proposed", [(["1", None, "2"], "Int64"), (["1.5", "", "2.0"], "Float64"), (["true", None], "Boolean"), (["2026-01-31", ""], "Date")])
def test_a_column_with_empty_cells_is_proposed_as_text_unless_the_list_names_the_empty_text(values, proposed):
    df = pl.DataFrame({"c": values}, schema={"c": pl.String})
    (with_it,) = fs.suggest_columns(df, null_values=["NA", ""])
    assert with_it.type == proposed
    (without,) = fs.suggest_columns(df, null_values=["NA"])
    assert without.type == "String" and "1 cell is empty" in without.reason and proposed in without.reason and without.format == ""


def test_a_cell_of_spaces_is_an_empty_cell_only_when_the_table_strips():
    df = pl.DataFrame({"c": ["1", "   "]})
    (stripped,) = fs.suggest_columns(df, strip=True)
    assert stripped.type == "String" and "1 cell is empty" in stripped.reason
    (kept,) = fs.suggest_columns(df, strip=False)
    assert kept.type == "String" and "empty" not in kept.reason
