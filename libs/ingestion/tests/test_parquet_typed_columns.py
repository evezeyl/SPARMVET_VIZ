"""A Parquet column that already has its type is read, without changing a value; what cannot be kept unchanged is refused by name."""
import datetime as dt
from decimal import Decimal

import polars as pl
import pytest

from ingestion.ingestor import ingest_file
from utils.errors import IngestionError


def read(tmp_path, series, field, words=(), strip=True):
    path = tmp_path / "data.parquet"
    pl.DataFrame({"x": series}).write_parquet(path)
    schema = {"input_fields": {"x": field}, "null_values": list(words), "strip": strip, "source": {"type": "local_parquet"}}
    return ingest_file(path, "t", schema).collect()["x"]


SAME_TYPE = [
    (pl.Int64, "Int64", [1, None], {}), (pl.Int8, "Int8", [-1, None], {}), (pl.UInt32, "UInt32", [7, None], {}),
    (pl.Float64, "Float64", [2.5, float("inf"), None], {}), (pl.Float32, "Float32", [1.5, None], {}),
    (pl.Boolean, "Boolean", [True, False, None], {}),
    (pl.Date, "Date", [dt.date(2020, 1, 2), None], {"format": "%Y-%m-%d"}),
    (pl.Time, "Time", [dt.time(3, 4), None], {"format": "%H:%M"}),
    (pl.Datetime("us"), "Datetime", [dt.datetime(2020, 1, 2, 3, 4), None], {"format": "%Y-%m-%d %H:%M"}),
    (pl.String, "String", ["a", None], {}), (pl.Categorical, "Categorical", ["a", None], {}),
]


@pytest.mark.parametrize("dtype, name, values, extra", SAME_TYPE, ids=[case[1] for case in SAME_TYPE])
def test_a_column_of_the_declared_type_is_read_as_it_is(tmp_path, dtype, name, values, extra):
    out = read(tmp_path, pl.Series(values, dtype=dtype), {"type": name, **extra}, words=["", "NA"])
    assert out.to_list() == values
    assert out.dtype.base_type() == pl.Series(values, dtype=dtype).dtype.base_type()


def test_a_decimal_column_is_read_as_it_is(tmp_path):
    values = [Decimal("1.25"), None]
    out = read(tmp_path, pl.Series(values, dtype=pl.Decimal(10, 2)), {"type": "Decimal", "scale": 2})
    assert out.to_list() == values


@pytest.mark.parametrize("dtype, name, values", [(pl.Float64, "Int64", [2.0, None]), (pl.Int64, "Float64", [3, None]), (pl.Int64, "Int8", [100])])
def test_a_number_that_the_declared_number_type_keeps_is_converted(tmp_path, dtype, name, values):
    out = read(tmp_path, pl.Series(values, dtype=dtype), {"type": name})
    assert out.to_list() == values and out.dtype == getattr(pl, name)


@pytest.mark.parametrize("series, field, shown", [
    (pl.Series([2.0, 2.7]), {"type": "Int64"}, "2.7"),
    (pl.Series([float("nan")]), {"type": "Int64"}, "NaN"),
    (pl.Series([1000]), {"type": "Int8"}, "1000"),
    (pl.Series([2 ** 53 + 1]), {"type": "Float64"}, str(2 ** 53 + 1)),
    (pl.Series([1e300]), {"type": "Float32"}, "1e+300"),
    (pl.Series([1.239]), {"type": "Decimal", "scale": 2}, "1.239"),
    (pl.Series([Decimal("1.25")], dtype=pl.Decimal(10, 2)), {"type": "Decimal", "scale": 1}, "1.25"),
], ids=["fraction", "nan", "too_large_int", "int_to_float", "float32", "float_to_decimal", "decimal_scale"])
def test_a_number_that_the_declared_type_would_change_is_refused_and_named(tmp_path, series, field, shown):
    with pytest.raises(IngestionError, match="cannot keep unchanged") as error:
        read(tmp_path, series, field)
    assert shown in str(error.value)


@pytest.mark.parametrize("series, field", [
    (pl.Series([1]), {"type": "Boolean"}),
    (pl.Series([1]), {"type": "Date", "format": "%Y-%m-%d"}),
    (pl.Series([dt.datetime(2020, 1, 2, 3)]), {"type": "Date", "format": "%Y-%m-%d"}),
    (pl.Series([dt.datetime(2020, 1, 2, 3)]), {"type": "Datetime", "format": "%Y-%m-%d", "time_zone": "Europe/Oslo"}),
    (pl.Series([True]), {"type": "Int64"}),
], ids=["int_boolean", "int_date", "datetime_date", "time_zone", "boolean_int"])
def test_another_kind_of_type_is_refused_by_name(tmp_path, series, field):
    with pytest.raises(IngestionError, match="The app does not convert it"):
        read(tmp_path, series, field)


@pytest.mark.parametrize("series, field, word", [
    (pl.Series([5, -999]), {"type": "Int64"}, "-999"),
    (pl.Series([5.0, -999.0]), {"type": "Float64"}, "-999"),
    (pl.Series([1.0, float("nan")]), {"type": "Float64"}, "NaN"),
    (pl.Series([dt.date(1900, 1, 1)]), {"type": "Date", "format": "%Y-%m-%d"}, "1900-01-01"),
    (pl.Series([True, False]), {"type": "Boolean"}, "false"),
], ids=["int", "float", "nan", "date", "boolean"])
def test_a_value_that_the_recipe_lists_as_missing_is_not_passed_over(tmp_path, series, field, word):
    with pytest.raises(IngestionError, match="lists as missing"):
        read(tmp_path, series, field, words=[word, ""])


def test_a_listed_value_that_the_column_does_not_hold_changes_nothing(tmp_path):
    assert read(tmp_path, pl.Series([5, None]), {"type": "Int64"}, words=["-999", "NA", ""]).to_list() == [5, None]


def test_a_text_number_that_is_too_large_is_still_refused(tmp_path):
    with pytest.raises(IngestionError, match="too large"):
        read(tmp_path, pl.Series(["1e400"]), {"type": "Float64"})


def test_text_columns_are_stripped_and_listed_words_become_no_value(tmp_path):
    out = read(tmp_path, pl.Series([" 4 ", "NA", None]), {"type": "Int64"}, words=["NA"])
    assert out.to_list() == [4, None, None]


def test_categories_are_stripped_like_other_texts(tmp_path):
    out = read(tmp_path, pl.Series([" a ", "NA"], dtype=pl.Categorical), {"type": "Categorical"}, words=["NA"])
    assert out.to_list() == ["a", None]


def test_a_column_with_no_value_at_all_takes_the_declared_type(tmp_path):
    out = read(tmp_path, pl.Series([None, None], dtype=pl.Null), {"type": "Int64"})
    assert out.to_list() == [None, None] and out.dtype == pl.Int64
