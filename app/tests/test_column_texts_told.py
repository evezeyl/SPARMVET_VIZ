"""A changed explanation of a column is told like a changed heading (item 649, D-2063): the export stop says the old and the new words, the notice of the changed template says that texts differ.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_column_texts_told.py -q
"""
from copy import deepcopy

from app.modules import step_text_check as check
from app.modules import template_notice as tn

_OLD = {"data_schemas": {"a": {"input_fields": {"sample_id": {"type": "String"}, "x": {"type": "Int64", "description": "Old words."}},
                               "tier1": {"steps": [{"action": "polars_with_columns", "named_exprs": {"y": "pl.col('x')"}, "column_descriptions": {"y": "Was."}}]}}}}


def _new() -> dict:
    raw = deepcopy(_OLD)
    raw["data_schemas"]["a"]["input_fields"]["x"]["description"] = "New words."
    step = raw["data_schemas"]["a"]["tier1"]["steps"][0]
    step["column_descriptions"] = {"x": "Added."}
    return raw


def test_the_export_stop_says_each_changed_new_and_gone_explanation():
    lines = check.changed_lines(check.texts_of(_OLD), check.texts_of(_new()), str)
    assert "T1:a: the explanation of the column x was 'Old words.' and is now 'New words. / Added.'." in lines, lines
    assert "T1:a: the explanation of the column y is gone: 'Was.'." in lines, lines
    assert check.changed_lines(check.texts_of(_OLD), check.texts_of(_OLD), str) == []


def test_a_checked_state_holds_the_explanations_and_they_are_listed_when_nothing_can_be_compared(tmp_path):
    record = check.record_path(tmp_path, "r")
    check.add_state(record, check.texts_of(_OLD))
    state = check.read_record(record)[-1]
    assert state["columns"] == {"T1:a": [["x", "Old words."], ["y", "Was."]]}
    assert state["hash"] == check.texts_hash(check.texts_of(_OLD)) != check.texts_hash(check.texts_of(_new()))
    assert "the column y: 'Was.'" in check.unknown_text(check.texts_of(_OLD), "Why.", str)


def test_the_notice_counts_an_explanation_as_words_only():
    assert tn.words_only(_OLD, _new())
    assert tn._texts_differ(_OLD, _new(), same_without_texts=True)
