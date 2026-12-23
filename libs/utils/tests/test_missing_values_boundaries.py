"""Boundaries of missing_values: the exact words at 1, 2 and 0 rows, what counts as an empty text, a damaged declaration."""
import polars as pl

from utils.missing_values import (MissingCounts, column_missing_words, count_empty_text, count_missing, keep_missing,
                                  missing_sentences)

NAN = float("nan")


def test_two_rows_with_no_value_use_the_plural_words():
    s = missing_sentences("x", "eq", "remove", MissingCounts(2, 0))
    assert s.missing == "2 rows have no value in x: they are removed"


def test_one_row_with_no_value_uses_the_singular_words():
    s = missing_sentences("x", "eq", "keep", MissingCounts(1, 0))
    assert s.missing == "1 row has no value in x: it is kept"


def test_no_row_with_no_value_gives_no_sentence_and_no_warning():
    s = missing_sentences("x", "ne", "keep", MissingCounts(0, 0))
    assert (s.missing, s.nan, s.warning) == (None, None, None)


def test_a_failed_calculation_is_said_in_the_singular_and_the_plural():
    assert missing_sentences("x", "eq", "keep", MissingCounts(0, 1)).nan == "1 row has a failed calculation"
    assert missing_sentences("x", "eq", "keep", MissingCounts(0, 2)).nan == "2 rows have a failed calculation"


def test_a_column_of_only_missing_values_is_counted_all_null():
    df = pl.DataFrame({"x": [None, None, None]}, schema={"x": pl.Float64})
    assert count_missing(df, "x") == MissingCounts(null_rows=3, nan_rows=0)


def test_an_empty_table_has_no_missing_rows():
    df = pl.DataFrame({"x": []}, schema={"x": pl.Float64})
    assert count_missing(df, "x") == MissingCounts(0, 0)


def test_keep_missing_with_remove_leaves_the_condition_and_with_keep_adds_the_null_rows():
    df = pl.DataFrame({"x": [1, None, 5]})
    cond = pl.col("x") > 3
    assert df.filter(keep_missing(cond, "x", "remove"))["x"].to_list() == [5]
    assert df.filter(keep_missing(cond, "x", "keep"))["x"].to_list() == [None, 5]


def test_the_empty_text_in_a_category_column_is_counted():
    df = pl.DataFrame({"c": ["a", "", None, ""]}, schema={"c": pl.Categorical})
    assert count_empty_text(df, "c") == 2


def test_a_text_of_only_spaces_is_not_an_empty_text():
    df = pl.DataFrame({"t": [" ", "  ", "", None]})
    assert count_empty_text(df, "t") == 1


def test_a_column_that_is_not_in_the_table_has_no_empty_text():
    assert count_empty_text(pl.DataFrame({"t": [""]}), "other") == 0


def _recipe(null_values):
    return {"data_schemas": {"a": {"input_fields": {"c": {}}, "null_values": null_values}}}


def test_missing_words_are_read_from_the_schema():
    assert column_missing_words(_recipe(["NA", "-"]), "c") == ["NA", "-"]


def test_a_missing_word_that_is_not_text_gives_no_answer():
    assert column_missing_words(_recipe(["NA", 0]), "c") is None


def test_an_empty_list_of_missing_words_is_an_answer_not_unknown():
    assert column_missing_words(_recipe([]), "c") == []


def test_a_recipe_that_is_not_a_mapping_gives_no_answer():
    assert column_missing_words(None, "c") is None
    assert column_missing_words({}, "c") is None
