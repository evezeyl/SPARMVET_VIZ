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
    (pl.Series([1]), {"type": "String"}),
    (pl.Series([1.5]), {"type": "String"}),
    (pl.Series([dt.date(2020, 1, 2)]), {"type": "String"}),
    (pl.Series([True]), {"type": "String"}),
    (pl.Series([[1]]), {"type": "String"}),
    (pl.Series([b"a"]), {"type": "String"}),
], ids=["int_boolean", "int_date", "datetime_date", "time_zone", "boolean_int", "int_text", "float_text", "date_text", "boolean_text", "list_text", "binary_text"])
def test_another_kind_of_type_is_refused_by_name(tmp_path, series, field):
    for strip in (True, False):
        with pytest.raises(IngestionError, match="The app does not convert it") as error:
            read(tmp_path, series, field, strip=strip)
        assert "'x'" in str(error.value) and f"declared as {field['type']}" in str(error.value) and str(series.dtype) in str(error.value)


def test_a_column_of_numbers_declared_text_never_gives_an_id_two_lines(tmp_path):
    """Ids kept as numbers joined with the text ids '001' made a second line for the same id: the file is refused instead."""
    path = tmp_path / "data.parquet"
    pl.DataFrame({"sample_id": [1, 2]}).write_parquet(path)
    schema = {"input_fields": {"sample_id": {"type": "String", "is_entity_id": True}}, "null_values": [""], "strip": False, "source": {"type": "local_parquet"}}
    with pytest.raises(IngestionError, match="'sample_id' is declared as String, and the file holds it as Int64"):
        ingest_file(path, "t", schema)


DAY = dt.date(1900, 1, 1)
NOON = dt.datetime(1900, 1, 1, 0, 0)
REAL = dt.datetime(2020, 1, 2, 3, 4)


def _numbers(dtype, listed=-99, kept=5):
    return pl.Series([listed, kept, None], dtype=dtype)


def _times(unit):
    return pl.Series([NOON, REAL, None], dtype=pl.Datetime(unit))


# (the column of the Parquet file, the declared field, the word of `null_values`, the same values as a tsv writes them)
WORDS = {
    **{str(d): (_numbers(d), {"type": str(d)}, "-99", ["-99", "5", ""]) for d in (pl.Int8, pl.Int16, pl.Int32, pl.Int64)},
    **{str(d): (_numbers(d, 99), {"type": str(d)}, "99", ["99", "5", ""]) for d in (pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64)},
    "Int64 above 2**53": (pl.Series([2 ** 53 + 1, 2 ** 53, None]), {"type": "Int64"}, str(2 ** 53 + 1), [str(2 ** 53 + 1), str(2 ** 53), ""]),
    **{f"{s} declared {d}": (_numbers(s, -99.9, 5.5), {"type": d}, "-99.9", ["-99.9", "5.5", ""])
       for s, d in ((pl.Float32, "Float32"), (pl.Float32, "Float64"), (pl.Float64, "Float64"), (pl.Float64, "Float32"))},
    "Float32 declared Decimal": (_numbers(pl.Float32, -99.5, 5.5), {"type": "Decimal", "scale": 1}, "-99.5", ["-99.5", "5.5", ""]),
    "Float64 declared Int64": (_numbers(pl.Float64, -99.0, 5.0), {"type": "Int64"}, "-99", ["-99", "5", ""]),
    "Decimal": (pl.Series([Decimal("-99.90"), Decimal("5.50"), None], dtype=pl.Decimal(10, 2)), {"type": "Decimal", "scale": 2}, "-99.90", ["-99.90", "5.50", ""]),
    "NaN": (pl.Series([float("nan"), 5.0, None]), {"type": "Float64"}, "NaN", ["NaN", "5", ""]),
    "Date": (pl.Series([DAY, dt.date(2020, 1, 2), None]), {"type": "Date", "format": "%Y-%m-%d"}, "1900-01-01", ["1900-01-01", "2020-01-02", ""]),
    "Date in the recipe's format": (pl.Series([DAY, dt.date(2020, 1, 2), None]), {"type": "Date", "format": "%d/%m/%Y"}, "01/01/1900", ["01/01/1900", "02/01/2020", ""]),
    "Time": (pl.Series([dt.time(0, 0), dt.time(3, 4), None]), {"type": "Time", "format": "%H:%M"}, "00:00", ["00:00", "03:04", ""]),
    **{f"Datetime {unit}, {'no unit' if declared is None else declared} declared": (
        _times(unit), {"type": "Datetime", "format": "%Y-%m-%d %H:%M", **({"time_unit": declared} if declared else {})}, "1900-01-01 00:00",
        ["1900-01-01 00:00", "2020-01-02 03:04", ""]) for unit in ("ns", "us", "ms") for declared in (None, "ns", "us", "ms")},
    "Datetime with a time zone": (pl.Series([NOON, REAL, None], dtype=pl.Datetime("us")).dt.replace_time_zone("Europe/Oslo"),
                                  {"type": "Datetime", "format": "%Y-%m-%d %H:%M", "time_zone": "Europe/Oslo"}, "1900-01-01 00:00",
                                  ["1900-01-01 00:00", "2020-01-02 03:04", ""]),
    "Boolean": (pl.Series([False, True, None]), {"type": "Boolean"}, "false", ["false", "true", ""]),
}


@pytest.mark.parametrize("series, field, word, written", WORDS.values(), ids=WORDS.keys())
def test_a_listed_word_is_no_value_in_a_parquet_file_as_in_a_tsv(tmp_path, series, field, word, written):
    words = [word, "", "NA", "-999999999999999999999"]      # the last two are no value of most types: that is no error
    typed = read(tmp_path, series, field, words=words)
    tsv = tmp_path / "data.tsv"
    tsv.write_text("x\tn\n" + "".join(f"{value}\t1\n" for value in written))
    schema = {"input_fields": {"x": field}, "null_values": words, "strip": True, "source": {"type": "local_tsv"}}
    text = ingest_file(tsv, "t", schema).collect()["x"]
    assert typed.to_list()[0] is None and typed.null_count() == 2
    assert typed.dtype == text.dtype and typed.to_list() == text.to_list()


@pytest.mark.parametrize("series, field, word", [
    (pl.Series([0.0, 5.0]), {"type": "Float64"}, "1e-400"),
    (pl.Series([0.0, 5.0], dtype=pl.Float32), {"type": "Float32"}, "1e-60"),
    (pl.Series([float("inf"), 5.0], dtype=pl.Float32), {"type": "Float32"}, "1e60"),
    (pl.Series([Decimal("-100.00")], dtype=pl.Decimal(10, 2)), {"type": "Decimal", "scale": 2}, "-99.999"),
    (pl.Series([1, 2], dtype=pl.Int8), {"type": "Int8"}, "999"),
    (pl.Series([1, 2]), {"type": "Int64"}, "NA"),
    (pl.Series([REAL], dtype=pl.Datetime("ms")), {"type": "Datetime", "format": "%Y-%m-%d %H:%M:%S%.f", "time_unit": "us"}, "2020-01-02 03:04:00.000001"),
    (pl.Series([REAL], dtype=pl.Datetime("ns")), {"type": "Datetime", "format": "%Y-%m-%d %H:%M"}, "not a date"),
    (pl.Series([dt.datetime(2021, 10, 31, 0, 30)]).dt.replace_time_zone("UTC").dt.convert_time_zone("Europe/Oslo"),
     {"type": "Datetime", "format": "%Y-%m-%d %H:%M", "time_zone": "Europe/Oslo"}, "2021-10-31 02:30"),
], ids=["float64_underflow", "float32_underflow", "float32_overflow", "decimal_rounding", "int8_overflow", "na_number", "finer_than_the_column",
        "no_date", "clock_hour_that_comes_twice"])
def test_a_word_that_writes_no_value_of_the_column_changes_nothing_and_is_no_error(tmp_path, series, field, word):
    assert read(tmp_path, series, field, words=[word]).to_list() == series.to_list()


def test_a_listed_value_is_taken_out_before_the_type_is_checked(tmp_path):
    """-99.5 means "no value": it is not a number that Int64 would change."""
    assert read(tmp_path, pl.Series([-99.5, 2.0]), {"type": "Int64"}, words=["-99.5"]).to_list() == [None, 2]


def test_a_very_small_number_declared_float32_is_rounded_as_in_a_text_file(tmp_path):
    """Not every value stays: a smaller Float type rounds (whether a number that becomes 0 is refused is not decided)."""
    out = read(tmp_path, pl.Series([1.123456789012, 1e-60]), {"type": "Float32"})
    assert out.to_list() == read(tmp_path, pl.Series(["1.123456789012", "1e-60"]), {"type": "Float32"}).to_list() and out[1] == 0.0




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


def _fine(unit, *values):
    return pl.Series(list(values), dtype=pl.Int64).cast(pl.Datetime(unit))


DATETIME = {"type": "Datetime", "format": "%Y-%m-%d %H:%M:%S%.f"}
MIDNIGHT_1900 = -2_208_988_800


@pytest.mark.parametrize("series, field, word", [
    (_fine("us", MIDNIGHT_1900 * 10**6), {**DATETIME, "time_unit": "ms"}, "1900-01-01 00:00:00.000500"),
    (_fine("ns", MIDNIGHT_1900 * 10**9), {**DATETIME, "time_unit": "ms"}, "1900-01-01 00:00:00.000500"),
    (_fine("ns", MIDNIGHT_1900 * 10**9), DATETIME, "1900-01-01 00:00:00.0000005"),
    (_fine("us", 253_402_214_400 * 10**6), {**DATETIME, "time_unit": "ms"}, "9999-12-31 00:00:00.000500"),
    (_fine("ns", MIDNIGHT_1900 * 10**9), {**DATETIME, "time_unit": "ns"}, "1900-01-01 00:00:00.0000000005"),
    (pl.Series([0], dtype=pl.Int64).cast(pl.Time), {"type": "Time", "format": "%H:%M:%S%.f"}, "00:00:00.0000000005"),
    (pl.Series([-25567], dtype=pl.Int32).cast(pl.Date), {"type": "Date", "format": "%Y-%m-%d %H:%M"}, "1900-01-01 12:00"),
], ids=["ms word on us", "ms word on ns", "us word on ns", "far year", "below ns", "time below ns", "time of day in a date"])
def test_a_word_finer_than_its_reading_leaves_the_value_as_in_a_tsv(tmp_path, series, field, word):
    typed = read(tmp_path, series, field, words=[word])
    assert typed.cast(pl.Int64).to_list() == series.cast(typed.dtype).cast(pl.Int64).to_list()
    assert typed.null_count() == 0


@pytest.mark.parametrize("unit, word", [("ms", "9999-12-31 00:00:00.5000000"), ("us", "0001-01-01 00:00:00.500000000")])
def test_a_word_that_the_unit_holds_still_names_its_value_in_a_far_year(tmp_path, unit, word):
    seconds = 253_402_214_400 if unit == "ms" else -62_135_596_800
    series = _fine(unit, seconds * {"ms": 10**3, "us": 10**6}[unit] + {"ms": 500, "us": 500_000}[unit])
    assert read(tmp_path, series, {**DATETIME, "time_unit": unit}, words=[word]).null_count() == 1


def test_a_date_word_with_midnight_names_the_day(tmp_path):
    series = pl.Series([-25567], dtype=pl.Int32).cast(pl.Date)
    assert read(tmp_path, series, {"type": "Date", "format": "%Y-%m-%d %H:%M"}, words=["1900-01-01 00:00"]).null_count() == 1


@pytest.mark.parametrize("is_id", [True, False])
def test_the_suggestion_for_a_number_column_declared_text_can_be_followed(tmp_path, is_id):
    with pytest.raises(Exception) as told:
        read(tmp_path, pl.Series([1, 2]), {"type": "String", **({"is_entity_id": True} if is_id else {})})
    text = f"{told.value} {getattr(told.value, 'tip', '')}"
    assert ("save the id column" in text) is is_id
    assert ("declare the type that column" in text) is not is_id
