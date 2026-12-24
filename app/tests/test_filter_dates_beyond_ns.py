"""A typed filter on a date and time column gives the right rows for every date that can be typed, also one a nanosecond column cannot hold.

A nanosecond column ends at the year 2262: a value read into it was wrapped round to another year and the filter kept the wrong rows without a word.
One rule (`utils.filter_values.filter_condition`) is used by HOME's filter, by an audit step and by the recipe action `modif_filter`: one test through each.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_dates_beyond_ns.py -q

# @deps
# consumes: libs/utils/src/utils/filter_values.py, app/modules/t3_audit_engine.py, libs/utils/src/utils/t3_translator.py, libs/transformer/src/transformer/actions/modified.py
# @end_deps
"""
import datetime as dt

import polars as pl
import pytest

import transformer.actions  # noqa: F401
from app.modules.t3_audit_engine import _apply_filter_rows
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.filter_values import FilterValueError, filter_condition
from utils.t3_translator import translate_t3_node

YEARS = [1700, 2024, 2200]
ASKED = [
    ("lt", "9999-12-31 00:00", YEARS),
    ("gt", "1500-06-01 12:00", YEARS),
    ("ge", "9999-12-31 00:00", []),
    ("le", "1500-06-01 12:00", []),
    ("eq", "9999-12-31 00:00", []),
    ("ne", "9999-12-31 00:00", YEARS),
    ("between", ["1500-01-01 00:00", "9999-01-01 00:00"], YEARS),
    ("between", ["2000-01-01 00:00", "9999-01-01 00:00"], [2024, 2200]),
    ("in", ["9999-12-31 00:00", "2024-01-01 00:00"], [2024]),
    ("not_in", ["9999-12-31 00:00", "2024-01-01 00:00"], [1700, 2200]),
]


def table(unit, zone):
    column = pl.Series("d", [dt.datetime(year, 1, 1) for year in YEARS] + [None], dtype=pl.Datetime("us")).cast(pl.Datetime(unit))
    return (column.dt.replace_time_zone(zone) if zone else column).to_frame()


def through_the_home_filter(df, op, value):
    return _apply_filter_rows(df.lazy(), [{"column": "d", "op": op, "value": value, "na": "remove"}])


def through_an_audit_step(df, op, value):
    node = {"node_type": "filter_row", "params": {"column": "d", "op": op, "value": value, "na": "remove", "dtype": str(df.schema["d"])}}
    [step] = translate_t3_node(node)
    return AVAILABLE_WRANGLING_ACTIONS["modif_filter"](df.lazy(), step)


def through_the_recipe_action(df, op, value):
    return AVAILABLE_WRANGLING_ACTIONS["modif_filter"](df.lazy(), {"action": "modif_filter", "column": "d", "op": op, "value": value, "na": "remove"})


ROUTES = [through_the_home_filter, through_an_audit_step, through_the_recipe_action]


@pytest.mark.parametrize("zone", [None, "Europe/Oslo"])
@pytest.mark.parametrize("unit", ["ns", "us"])
@pytest.mark.parametrize("route", ROUTES, ids=lambda f: f.__name__)
@pytest.mark.parametrize("op, value, years", ASKED, ids=[f"{op}-{i}" for i, (op, _v, _y) in enumerate(ASKED)])
def test_every_date_that_can_be_typed_gives_the_right_rows(route, unit, zone, op, value, years):
    assert [x.year for x in route(table(unit, zone), op, value).collect()["d"].to_list()] == years


@pytest.mark.parametrize("text, held", [
    ("1969-12-31 23:59:59.999999999", -1),
    ("1970-01-01 00:00:00.000000001", 1),
    ("1600-01-01 00:00:00.000000001", -11676096000000000000 + 1),
])
def test_the_nanoseconds_are_kept_before_and_after_1970(text, held):
    df = pl.DataFrame({"d": pl.Series([-1, 1], dtype=pl.Int64).cast(pl.Datetime("ns"))})
    kept = df.filter(filter_condition("d", "gt", text, df.schema["d"]))["d"].cast(pl.Int64).to_list()
    assert kept == [n for n in (-1, 1) if n > held]


def test_a_value_finer_than_the_column_is_still_refused_in_any_year():
    with pytest.raises(FilterValueError, match="finer than the unit"):
        filter_condition("d", "eq", "9999-01-01 00:00:00.000000001", pl.Datetime("us"))
