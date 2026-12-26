"""The count and the values that a failed step quotes are those of the whole column, the same at every number of threads.

Polars computes a table in pieces and reports the first piece that fails only. The functions of `utils.build_failure` are tested here on their own; the sentences of
the app (HOME's build of a table, a join, a tier 2 and 3, under several thread numbers) are tested in `app/tests/test_true_error_counts.py`.
"""
import polars as pl
import pytest

from utils.build_failure import NO_NUMBER, whole_column_failure, without_counts


def in_pieces() -> pl.LazyFrame:
    """Six rows in two pieces (as a filter leaves them); five do not fit in a whole number."""
    pieces = [pl.DataFrame({"x": ["1", "a", "b"]}), pl.DataFrame({"x": ["c", "d", "e"]})]
    return pl.concat(pieces, rechunk=False).lazy()


def cast(lf: pl.LazyFrame, step) -> pl.LazyFrame:
    return lf.with_columns([pl.col(column).cast(pl.Int64) for column in step["columns"]])


def test_the_count_and_the_values_are_those_of_the_whole_column():
    found = whole_column_failure(in_pieces(), {"columns": ["x"]}, cast)
    assert "for 5 out of 6 values" in str(found)
    assert '"a"' in str(found) and '"e"' in str(found)      # the engine abbreviates a long list: first and last of the column


def test_a_count_over_fewer_values_than_the_table_has_rows_is_not_quoted():
    """As a step that aggregates by group does: the engine counted a part of the column."""
    def part(lf, step):
        return lf.select(pl.col("x").head(3).cast(pl.Int64))

    found = whole_column_failure(in_pieces(), {}, part)
    assert isinstance(found, pl.exceptions.InvalidOperationError)
    assert NO_NUMBER in str(found) and "out of" not in str(found) and '"a"' not in str(found)


@pytest.mark.parametrize("action", ["polars_group_by", "polars_group_by_dynamic", "polars_rolling"])
def test_a_step_that_aggregates_gives_no_number_even_when_the_engine_counted_every_row(action):
    """On a large table the engine counts one part of the groups, so the same step must not give a number on a small one."""
    found = whole_column_failure(in_pieces(), {"action": action, "columns": ["x"]}, cast)
    assert NO_NUMBER in str(found) and "out of" not in str(found)


def test_the_column_named_is_the_first_written_at_every_run():
    lf = pl.LazyFrame({"a": ["1", "p"], "b": ["q", "r"]})
    named = {str(whole_column_failure(lf, {"columns": ["b", "a"]}, cast)).split("failed in column ")[1].split()[0] for _ in range(20)}
    assert named == {"'b'"}


def test_formulas_are_run_one_at_a_time_in_the_order_written():
    lf = pl.LazyFrame({"a": ["1", "p"], "b": ["q", "r"]})

    def formulas(lf, step):
        return lf.with_columns([eval(text).alias(name) for name, text in step["named_exprs"].items()])    # noqa: S307 - the two formulas of this test

    step = {"named_exprs": {"second": "pl.col('b').cast(pl.Int64)", "first": "pl.col('a').cast(pl.Int64)"}}
    assert "for 2 out of 2 values" in str(whole_column_failure(lf, step, formulas))


def test_a_step_that_does_not_fail_on_the_whole_table_gives_none():
    assert whole_column_failure(pl.LazyFrame({"x": ["1", "2"]}), {"columns": ["x"]}, cast) is None


def test_a_table_before_that_cannot_be_computed_gives_none():
    assert whole_column_failure(pl.LazyFrame({"x": ["a"]}).select(pl.col("nope")), {"columns": ["x"]}, cast) is None


def test_without_counts_keeps_the_first_words_and_the_kind_of_the_error():
    error = pl.exceptions.InvalidOperationError('conversion from `str` to `i64` failed in column \'x\' for 3 out of 3 values: ["a", "b", "c"]\n\nYou might want')
    said = without_counts(error)
    assert type(said) is type(error)
    assert str(said) == "conversion from `str` to `i64` failed in column 'x'" + NO_NUMBER


@pytest.mark.parametrize("error", [pl.exceptions.ColumnNotFoundError("nope"), ValueError("for 3 out of 3 values")], ids=["no count", "not the engine's"])
def test_an_error_with_no_engine_count_is_left_as_it_is(error):
    assert without_counts(error) is error
