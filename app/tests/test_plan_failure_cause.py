"""Who is at fault when the plan of a place failed, decided at ONE place (`plan_composer._failure`; FROM-EXPORT-FIX R3): the recipe (a kind `failure_kind` knows), the app's own reading limit
(`declared_plans`), anything else (a machine fault, a bug): never blamed on the recipe.

MUTATION C1: `_failure` gives CAUSE_RECIPE to every exception: the machine and bug cases fail.
"""
import errno

import polars as pl
import pytest

from app.modules.plan_composer import _failure
from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph
from utils.plan_book import CAUSE_LIMIT, CAUSE_OTHER, CAUSE_RECIPE, PlanFailure


def test_a_failure_of_the_engine_on_the_recipe_or_its_data_is_the_recipes():
    assert _failure(pl.exceptions.ColumnNotFoundError("nope"), "T1:T", 1).cause == CAUSE_RECIPE


@pytest.mark.parametrize("error", [OSError(errno.ENOSPC, "No space left on device"), MemoryError("out of memory"), RuntimeError("a bug of the app"), KeyError("x")],
                         ids=["disk_full", "memory", "bug", "key_error"])
def test_a_machine_fault_or_a_bug_is_never_blamed_on_the_recipe(error):
    failure = _failure(error, "T1:T", 1)
    assert isinstance(failure, PlanFailure) and failure.cause == CAUSE_OTHER


def test_the_sentence_of_the_plan_quotes_no_count_of_values():
    """The plan computes no whole column: a count in the engine's sentence (an eager step computes the table) may be that of one piece."""
    error = pl.exceptions.InvalidOperationError('conversion from `str` to `i64` failed in column \'x\' for 3 out of 3 values: ["a", "b", "c"]')
    message = _failure(error, "T1:T", 1).sentence
    assert "failed in column 'x'" in message and "out of" not in message and '"a"' not in message


def test_the_apps_own_reading_limit_is_its_own_cause():
    raw = {"id": "r", "data_schemas": {"T": {"source": {"type": "local_tsv"}, "input_fields": {"a": {"original_name": "a", "type": "String", "ui_label": "A"}},
                                             "tier1": {"steps": [{"action": "polars_fill_null", "value": 0}]}}}, "joins": {}}
    book = declared_plan_book(build_graph(raw))
    failures = [book.get("T1:T", k) for k in (0, 1)]
    assert any(isinstance(f, PlanFailure) and f.cause == CAUSE_LIMIT for f in failures), failures
