"""A time that the time zone of the column skips or shows twice is refused with the column, the value and the way out, not with the engine's text."""
import polars as pl
import pytest

from ingestion.declared import apply_declared
from utils.errors import IngestionError


def _read(value, fmt="%Y-%m-%d %H:%M"):
    fields = {"when": {"type": "Datetime", "format": fmt, "time_zone": "Europe/Oslo"}}
    return apply_declared(pl.LazyFrame({"when": [value]}), "d", {"null_values": [], "strip": True}, fields).collect()


@pytest.mark.parametrize("value,words", [("2026-03-29 02:30", "does not exist"), ("2026-10-25 02:30", "exists twice")])
def test_a_time_the_zone_cannot_hold_is_named_with_the_way_out(value, words):
    with pytest.raises(IngestionError) as stop:
        _read(value)
    text = f"{stop.value} {getattr(stop.value, 'tip', '')}"
    assert "'when'" in text and value in text and words in text and "%:z" in text


def test_an_ordinary_time_and_a_time_with_its_offset_are_read():
    assert _read("2026-03-29 03:30").height == 1
    assert _read("2026-10-25 02:30 +01:00", "%Y-%m-%d %H:%M %:z").height == 1
