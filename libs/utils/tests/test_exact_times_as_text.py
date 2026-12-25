"""TIME-NANOSECONDS-DRAW-1: what a table on the screen shows has every digit: a time, a duration or a date and time finer than a microsecond is shown as text
(Python, and with it the grid, keeps none below a microsecond).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_exact_times_as_text.py -q
"""
import narwhals.stable.v1 as nw
import orjson
import polars as pl
import pytest
from shiny.render._data_frame_utils._tbl_data import serialize_frame

from utils.polars_types import exact_times_as_text


def shown(series: pl.Series) -> list:
    """The cells as the grid of the app sends them to the page."""
    frame = exact_times_as_text(pl.DataFrame([series]))
    sent = serialize_frame(nw.from_native(frame, eager_only=True))["data"]      # shiny holds the rows as the JSON it sends (orjson.Fragment)
    return [row[0] for row in orjson.loads(orjson.dumps(sent))]


def test_a_duration_keeps_its_nanoseconds():
    assert shown(pl.Series("d", [1_000_000_007, 7, None], dtype=pl.Duration("ns"))) == ["1s 7ns", "7ns", None]


@pytest.mark.parametrize("zone, end", [(None, ""), ("Europe/Oslo", "+01:00")])
def test_a_date_and_time_keeps_its_nanoseconds(zone, end):
    series = pl.Series("x", [1_700_000_000_123_456_789, None], dtype=pl.Datetime("ns", zone))
    hour = "22" if zone is None else "23"
    assert shown(series) == [f"2023-11-14T{hour}:13:20.123456789{end}", None]


def test_a_list_of_times_keeps_its_nanoseconds():
    times = pl.Series("t", ["10:00:00.000000007", "11:00:00"]).str.to_time("%H:%M:%S%.f").implode()
    assert shown(times) == [["10:00:00.000000007", "11:00:00"]]


def test_values_without_such_digits_stay_as_they_are():
    for series in (pl.Series("d", [1_000_007_000], dtype=pl.Duration("ns")), pl.Series("x", [1_700_000_000_123_456_000], dtype=pl.Datetime("ns")),
                   pl.Series("d", [7], dtype=pl.Duration("us")), pl.Series("t", ["10:00:00"]).str.to_time("%H:%M:%S"), pl.Series("s", ["a"])):
        frame = pl.DataFrame([series])
        assert exact_times_as_text(frame).equals(frame), series.dtype
