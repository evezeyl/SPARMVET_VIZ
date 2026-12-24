"""FD07 (item 409): every Date, Datetime and Time column states its `format`; nothing is guessed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_date_format.py -q
"""
import pytest

import utils.recipe_check as recipe_check
from utils.polars_types import format_problem
from utils.recipe_check import check_recipe

from test_recipe_check import CATALOGS, mutated, valid


def run(raw):
    return check_recipe(raw, "run", file_stem="r", catalogs=CATALOGS)


def set_v(**field):
    def change(raw):
        raw["data_schemas"]["A"]["input_fields"]["v"] = dict(field)
    return change


def fd07(raw):
    return [p for p in run(raw).problems if p.code == "FD07"]


@pytest.mark.parametrize("type_", ["Date", "Datetime", "Time"])
def test_a_date_type_without_a_format_is_refused_and_the_message_says_table_column_and_two_examples(type_):
    result = run(mutated(set_v(type=type_)))
    found = [p for p in result.problems if p.code == "FD07"]
    assert len(found) == 1 and found[0].severity == "E" and not result.ok
    text = found[0].text("my_recipe")
    assert "data_schemas.A.input_fields.v.format" in text and "'v'" in text and "'A'" in text and type_ in text
    assert "no format is written" in text and text.count("format: '%") == 2


@pytest.mark.parametrize("form", ["", "  ", 5, None, ["%Y-%m-%d"]])
def test_an_empty_or_not_text_format_is_refused(form):
    assert len(fd07(mutated(set_v(type="Date", format=form)))) == 1


@pytest.mark.parametrize("type_, form", [
    ("Date", "%Y"), ("Date", "%Y-%m"), ("Date", "%m-%d"), ("Date", "%d/%m"), ("Date", "abc"), ("Date", "%Q"), ("Date", "%"),
    ("Date", "%H:%M"), ("Datetime", "%H:%M"), ("Datetime", "%Y-%m-%d %H"), ("Time", "%H"), ("Time", "%M:%S"), ("Time", "%Y-%m-%d"),
])
def test_a_format_that_can_never_give_the_value_is_refused(type_, form):
    found = fd07(mutated(set_v(type=type_, format=form)))
    assert len(found) == 1 and repr(form) in found[0].text("r")


@pytest.mark.parametrize("type_, form", [
    ("Date", "%Y-%m-%d"), ("Date", "%d/%m/%Y"), ("Date", "%m/%d/%Y"), ("Date", "%d/%m/%y"), ("Date", "%e %b %Y"), ("Date", "%Y%m%d"),
    ("Date", "%F"), ("Date", "%Y-%j"), ("Date", "%Y-%m-%d %H:%M"),
    ("Datetime", "%Y-%m-%d"), ("Datetime", "%Y-%m-%d %H:%M:%S"), ("Datetime", "%d/%m/%Y %H:%M"), ("Datetime", "%Y-%m-%dT%H:%M:%S%z"),
    ("Datetime", "%Y-%m-%dT%H:%M:%S%#z"), ("Datetime", "%+"), ("Datetime", "%s"),
    ("Time", "%H:%M:%S"), ("Time", "%H:%M"), ("Time", "%I:%M %p"), ("Time", "%T"),
])
def test_a_usable_format_passes(type_, form):
    assert format_problem(type_, form) is None
    assert fd07(mutated(set_v(type=type_, format=form))) == []


def test_other_types_need_no_format():
    assert fd07(valid()) == [] and fd07(mutated(set_v(type="String"))) == []


def test_two_date_columns_are_judged_one_by_one():
    def change(raw):
        raw["data_schemas"]["A"]["input_fields"]["v"] = {"type": "Date"}
        raw["data_schemas"]["A"]["input_fields"]["w"] = {"type": "Date", "format": "%Y-%m-%d"}
    assert [p.path for p in fd07(mutated(change))] == ["data_schemas.A.input_fields.v.format"]


def test_the_check_can_fail(monkeypatch):
    monkeypatch.setattr(recipe_check._Check, "date_format", lambda self, definition, type_name, path: None)
    assert fd07(mutated(set_v(type="Date"))) == []


@pytest.mark.parametrize("type_name, form, words", [
    ("Datetime", "%d/%m/%Y %I:%M", "12-hour clock (%I) without %p"),
    ("Time", "%I:%M", "12-hour clock (%I) without %p"),
    ("Datetime", "%Y-%m-%d %H", "an hour without the minutes (%M)"),
    ("Time", "%H", "an hour without the minutes (%M)"),
])
def test_the_message_names_the_clock_part_that_is_wrong(type_name, form, words):
    problem = format_problem(type_name, form)
    assert words in problem and "cannot give the year" not in problem


@pytest.mark.parametrize("form", ["%d/%m/%Y %I:%M %p", "%Y-%m-%d %T", "%Y-%m-%d", "%Y-%m-%d %R"])
def test_a_format_with_a_whole_clock_or_no_clock_is_accepted_for_a_datetime(form):
    assert format_problem("Datetime", form) is None
