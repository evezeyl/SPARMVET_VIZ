"""Item 409: the reader guesses no date form, also when it is called without the recipe check.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_declared_date_format.py -q
"""
import datetime

import pytest

from test_declared_types_and_missing_values import EXPLICIT, ingest
from utils.errors import IngestionError

ID = {"id": {"type": "String"}}


@pytest.mark.parametrize("type_name, value", [("Date", "2024-04-03"), ("Datetime", "2024-04-03 10:00:00"), ("Time", "10:00:00")])
def test_a_column_without_a_format_is_refused_even_when_the_value_is_iso(tmp_path, type_name, value):
    with pytest.raises(IngestionError) as info:
        ingest(tmp_path, f"id\td\ns1\t{value}\n", {**ID, "d": {"type": type_name}}, **EXPLICIT)
    assert "'d'" in str(info.value) and "no format is written" in str(info.value)
    assert info.value.tip.count("format: '%") == 2


def test_a_format_that_cannot_give_a_date_is_refused_and_nothing_is_made_up(tmp_path):
    with pytest.raises(IngestionError, match="cannot give the year"):
        ingest(tmp_path, "id\td\ns1\t2024\n", {**ID, "d": {"type": "Date", "format": "%Y"}}, **EXPLICIT)


@pytest.mark.parametrize("form, expected", [("%d/%m/%Y", datetime.date(2024, 4, 3)), ("%m/%d/%Y", datetime.date(2024, 3, 4))])
def test_the_written_format_decides_which_number_is_the_day(tmp_path, form, expected):
    df = ingest(tmp_path, "id\td\ns1\t03/04/2024\n", {**ID, "d": {"type": "Date", "format": form}}, **EXPLICIT)
    assert df["d"].to_list() == [expected]


def test_a_file_with_day_and_month_swapped_is_refused_when_a_value_shows_it(tmp_path):
    with pytest.raises(IngestionError) as info:
        ingest(tmp_path, "id\td\ns1\t03/04/2024\ns2\t04/13/2024\n", {**ID, "d": {"type": "Date", "format": "%d/%m/%Y"}}, **EXPLICIT)
    assert "The column 'd'" in str(info.value) and "'04/13/2024'" in str(info.value) and "'03/04/2024'" not in str(info.value)
