"""Edges of `utils.field_suggest`: exact limits of the type rule, the wording, and the small helpers."""
import polars as pl
import pytest

from utils import field_suggest as fs


def text(*values) -> pl.Series:
    return pl.Series("c", list(values), dtype=pl.String)


def test_fifteen_digits_are_a_number_sixteen_are_text():
    assert fs.suggest_type(text("1" * 15)).type == "Int64"
    got = fs.suggest_type(text("1" * 16))
    assert got.type == "String"
    assert "'" + "1" * 16 + "'" in got.reason and "15 digits" in got.reason


def test_a_long_run_after_the_decimal_point_is_a_decimal():
    assert fs.suggest_type(text("0." + "1" * 20)).type == "Float64"


def test_zero_and_signed_zero_decimals_are_numbers_not_leading_zero():
    assert fs.suggest_type(text("0", "0.5", "-0.25")).type == "Float64"
    assert fs.suggest_type(text("0")).type == "Int64"


def test_leading_zero_reason_is_exact_and_names_the_first_such_value():
    got = fs.suggest_type(text("5", "007", "001"))
    assert got == fs.TypeSuggestion("String", "'007' keeps its leading zero only as text; as a number it would be written back differently")


def test_plus_sign_reason_is_exact():
    got = fs.suggest_type(text("+47", "3"))
    assert got == fs.TypeSuggestion("String", "'+47' starts with a plus sign that a number would drop; as a number it would be written back differently")


def test_a_plus_sign_before_a_leading_zero_is_named_as_leading_zero():
    assert "leading zero" in fs.suggest_type(text("+05")).reason


def test_a_plus_sign_decimal_is_text():
    assert fs.suggest_type(text("+1.5")).type == "String"


def test_empty_column_and_all_missing_column_are_text_with_the_same_reason():
    reason = "the column has no value to read, so nothing says what it holds"
    for got in (fs.suggest_type(text()), fs.suggest_type(text(None, "", None)), fs.suggest_type(text("NA", "NA"), ["NA"])):
        assert got.type == "String" and got.reason == reason


def test_a_missing_word_does_not_vote_but_a_different_word_does():
    assert fs.suggest_type(text("1", "NA", "2"), ["NA"]).type == "Int64"
    assert fs.suggest_type(text("1", "NA", "2"), ["n/a"]).type == "String"


def test_missing_word_is_compared_after_strip_only_when_strip_is_on():
    assert fs.suggest_type(text("1", " NA "), ["NA"], strip=True).type == "Int64"
    assert fs.suggest_type(text("1", " NA "), ["NA"], strip=False).type == "String"


def test_a_value_of_only_spaces_is_empty_when_strip_is_on():
    assert fs.suggest_type(text("1", "   "), strip=True).type == "Int64"
    assert fs.suggest_type(text("1", "   "), strip=False).type == "String"


def test_a_not_text_series_is_refused_with_its_type_named():
    with pytest.raises(TypeError, match="not from Int64"):
        fs.suggest_type(pl.Series("c", [1, 2]))


def test_booleans_are_lower_case_only_and_mixed_with_a_number_is_text():
    assert fs.suggest_type(text("true")).type == "Boolean"
    assert fs.suggest_type(text("TRUE")).type == "String"
    assert fs.suggest_type(text("true", "1")).type == "String"


def test_numbers_and_a_word_say_how_many_and_name_the_first_word():
    got = fs.suggest_type(text("1", "NaN", "2", "n/a"))
    assert got == fs.TypeSuggestion("String", "2 of 4 values are not plain numbers (for example 'NaN'), so the column is text")


def test_infinite_and_overflowing_values_are_text():
    assert fs.suggest_type(text("1e999")).type == "String"
    assert fs.suggest_type(text("9223372036854775808")).type == "String"


def test_a_date_must_be_real_and_iso():
    assert fs.suggest_type(text("2024-02-29")).type == "Date"
    assert fs.suggest_type(text("2023-02-29")).type == "String"
    assert fs.suggest_type(text("2024-01-31", "2024-1-31")).type == "String"


@pytest.mark.parametrize("raw, slug", [("", ""), ("_", ""), ("__a__", "a"), (" Sample ID ", "sample_id"), ("A-B.C", "a_b_c"), ("\u00c5se", "\u00e5se")])
def test_sanitize_name_edges(raw, slug):
    assert fs.sanitize_name(raw) == slug


def test_suggest_columns_counts_values_missing_and_all_different():
    df = pl.DataFrame({"Col A": ["1", "2", "NA", "NA"], "b": ["x", "x", "y", "z"]})
    a, b = fs.suggest_columns(df, null_values=["NA"])
    assert (a.header, a.key, a.type, a.values, a.missing, a.all_different) == ("Col A", "col_a", "Int64", 2, 2, False)
    assert (b.type, b.values, b.missing, b.all_different) == ("String", 4, 0, False)
    only = fs.suggest_columns(pl.DataFrame({"k": ["a", "b"]}))[0]
    assert only.all_different is True


def test_suggest_columns_refusal_names_both_headers_and_the_key():
    with pytest.raises(ValueError, match=r"the columns 'A b' and 'a_b' would both be the input field 'a_b'"):
        fs.suggest_columns(pl.DataFrame({"A b": ["1"], "a_b": ["2"]}))


def test_suggest_columns_of_no_columns_is_empty():
    assert fs.suggest_columns(pl.DataFrame()) == []
    assert fs.infer_fields(pl.DataFrame()) == ({}, [])


def test_the_field_of_a_column_has_title_label_and_exact_header():
    col = fs.ColumnSuggestion("my_col name", "my_col_name", "Int64", "", 1, 0, True)
    assert col.field() == {"type": "Int64", "original_name": "my_col name"}


def test_infer_fields_keeps_file_order_and_lists_only_all_different_keys():
    df = pl.DataFrame({"Z": ["1", "2"], "A": ["x", "x"]})
    fields, keys = fs.infer_fields(df)
    assert list(fields) == ["z", "a"]
    assert keys == ["z"]


def test_a_header_only_tsv_file_is_read_as_text_without_rows(tmp_path):
    path = tmp_path / "t.tsv"
    path.write_text("a\tb\n", encoding="utf-8")
    fields, keys = fs.suggest_input_fields(path)
    assert list(fields) == ["a", "b"] and all(f["type"] == "String" for f in fields.values())
    assert keys == ["a", "b"]


def test_columns_not_imported_uses_original_name_then_key_and_keeps_file_order():
    fields = {"x": {"original_name": "Col X"}, "y": {}, "z": None}
    assert fs.columns_not_imported(["b", "Col X", "y", "z", "x", "a"], fields) == ["b", "x", "a"]
    assert fs.columns_not_imported(["a"], None) == ["a"]
    assert fs.columns_not_imported([], fields) == []
    assert fs.columns_not_imported(["a"], {}) == ["a"]


def test_not_imported_sentence_singular_plural_and_empty():
    assert fs.not_imported_sentence([]) == ""
    assert fs.not_imported_sentence(["a"]) == "1 column of the file is not imported: a."
    assert fs.not_imported_sentence(["a", "b"]) == "2 columns of the file are not imported: a, b."


def test_the_count_in_the_numbers_and_word_sentence_leaves_out_missing_values():
    """Docstring of the module, rule 5 and 'missing values do not vote': the count is of the voting values only."""
    got = fs.suggest_type(text("1", "NaN", None, "", "NA"), ["NA"])
    assert got == fs.TypeSuggestion("String", "1 of 2 values are not plain numbers (for example 'NaN'), so the column is text")


def test_a_column_of_words_only_is_text_with_no_reason():
    """Docstring rule 5: the reason that names a value is given only when the column holds plain numbers AND something else."""
    assert fs.suggest_type(text("a", "b")) == fs.TypeSuggestion("String")
    assert fs.suggest_type(text("NaN")) == fs.TypeSuggestion("String")


def test_a_column_with_empty_cells_is_not_offered_as_a_key():
    """Two rows with nothing in them are not two different values: the column cannot tell those rows apart."""
    df = pl.DataFrame({"id": ["a", "b", None, None], "word": ["a", "b", "NA", "NA"], "other": ["1", "2", "3", "4"]})
    assert [c.all_different for c in fs.suggest_columns(df, null_values=["NA"])] == [False, False, True]
    assert fs.infer_fields(df, null_values=["NA"])[1] == ["other"]


@pytest.mark.parametrize("cells,null_values,strip", [
    (["a", "b", None], (), False),          # one empty cell
    (["a", "b", ""], (), False),
    (["a", "b", "NA"], ("NA",), False),     # one missing-value word of the table
    (["a", "b", "  "], (), True),           # only spaces, in a table that strips
    (["a", "b", "  "], (), False),          # only spaces, in a table that does not strip
])
def test_one_row_without_a_value_is_enough_to_not_offer_the_column(cells, null_values, strip):
    df = pl.DataFrame({"id": cells})
    (column,) = fs.suggest_columns(df, null_values=null_values, strip=strip)
    assert (column.missing, column.all_different, column.different_where_present) == (1, False, True)
    assert fs.infer_fields(df, null_values=null_values, strip=strip)[1] == []


def test_values_that_the_strip_makes_equal_are_not_different():
    df = pl.DataFrame({"id": ["a", " a"]})
    assert fs.suggest_columns(df, strip=True)[0].all_different is False
    assert fs.suggest_columns(df)[0].all_different is True


def test_a_column_that_repeats_a_value_or_holds_none_is_not_called_different_where_present():
    df = pl.DataFrame({"twice": ["a", "a", None], "nothing": [None, None, None], "full": ["1", "2", "3"]}, schema={"twice": pl.String, "nothing": pl.String, "full": pl.String})
    assert [(c.all_different, c.different_where_present) for c in fs.suggest_columns(df)] == [(False, False), (False, False), (True, False)]
