"""Item 417: the reader rounds no Decimal value and needs the scale, also when it is called without the recipe check.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_declared_numbers.py -q
"""
from decimal import Decimal

import pytest

from test_declared_types_and_missing_values import EMPTY_IS_MISSING, ingest
from utils.errors import IngestionError

ID = {"id": {"type": "String"}}


def read(tmp_path, field, *values):
    text = "id\tv\n" + "".join(f"s{i}\t{v}\n" for i, v in enumerate(values))
    return ingest(tmp_path, text, {**ID, "v": field}, **EMPTY_IS_MISSING)


def test_a_decimal_column_without_scale_is_refused(tmp_path):
    with pytest.raises(IngestionError) as info:
        read(tmp_path, {"type": "Decimal", "precision": 10}, "1.234")
    assert "'v'" in str(info.value) and "no number of decimals (scale) is written" in str(info.value)
    assert "scale: 2" in info.value.tip


@pytest.mark.parametrize("value, scale", [("1.234", 2), ("1.239", 2), ("-1.9", 0), ("0.5", 0), ("1.5E-3", 2), ("12345e-5", 3)])
def test_a_value_with_more_digits_than_the_scale_is_refused_by_name(tmp_path, value, scale):
    with pytest.raises(IngestionError) as info:
        read(tmp_path, {"type": "Decimal", "scale": scale}, "1", value)
    message = str(info.value)
    assert "Data schema" in message and "'v'" in message and f"'{value}'" in message and "no value is rounded" in message
    assert "'1'" not in message


@pytest.mark.parametrize("value, scale, expected", [("1.230", 2, "1.23"), ("1e3", 2, "1000"), ("150e-2", 1, "1.5"), ("-0.000", 0, "0"),
                                                    ("0.1000000000000000001", 19, "0.1000000000000000001")])
def test_a_value_that_loses_nothing_is_read(tmp_path, value, scale, expected):
    df = read(tmp_path, {"type": "Decimal", "scale": scale}, value, "")
    assert df["v"].to_list() == [Decimal(expected), None]


def test_a_value_that_does_not_fit_the_precision_is_refused_by_name(tmp_path):
    with pytest.raises(IngestionError) as info:
        read(tmp_path, {"type": "Decimal", "precision": 4, "scale": 1}, "1234.5")
    assert "'v'" in str(info.value) and "'1234.5'" in str(info.value) and "precision" in info.value.tip


@pytest.mark.parametrize("type_name, value", [("Float64", "1e400"), ("Float64", "-1e400"), ("Float32", "1e39"), ("Float16", "1e5")])
def test_a_number_too_large_for_its_float_type_is_refused_by_name(tmp_path, type_name, value):
    with pytest.raises(IngestionError) as info:
        read(tmp_path, {"type": type_name}, "1", value)
    message = str(info.value)
    assert "'v'" in message and f"'{value}'" in message and "too large" in message and "'1'" not in message


@pytest.mark.parametrize("value", ["inf", "-inf", "Infinity", "INF"])
def test_an_infinity_written_on_purpose_is_read_as_before(tmp_path, value):
    assert read(tmp_path, {"type": "Float64"}, value)["v"].is_infinite().all()


def test_the_largest_number_that_fits_is_read(tmp_path):
    assert read(tmp_path, {"type": "Float32"}, "3e38")["v"].is_finite().all()


NS = {"type": "Datetime", "format": "%d/%m/%Y", "time_unit": "ns"}


@pytest.mark.parametrize("value", ["03/04/1500", "03/04/2500", "31/12/9999"])
def test_a_date_outside_the_nanosecond_range_is_refused_by_name(tmp_path, value):
    with pytest.raises(IngestionError) as info:
        read(tmp_path, NS, "03/04/2024", value)
    message = str(info.value)
    assert "'v'" in message and f"'{value}'" in message and "1677 to 2262" in message and "'03/04/2024'" not in message


def test_the_same_dates_are_read_in_microseconds_and_the_range_in_nanoseconds(tmp_path):
    df = read(tmp_path, {**NS, "time_unit": "us"}, "03/04/1500", "03/04/2500")
    assert df["v"].dt.year().to_list() == [1500, 2500]
    assert read(tmp_path, NS, "03/04/1700", "03/04/2262")["v"].dt.year().to_list() == [1700, 2262]
