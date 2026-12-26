"""The columns `utils.recipe_uses` tells before each step, compared with the table the real actions build: formula steps with chained methods, then
reshaping steps.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_recipe_uses_built.py -q
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401  (registers the actions)
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.recipe_uses import RecipeUses, formula_refs
from utils.step_words import step_words

TYPES = {"id": "String", "g": "String", "a": "Int64", "b": "Int64", "f": "Float64"}
DATA = {"id": ["s1", "s2"], "g": ["x", "y"], "a": [1, 2], "b": [3, None], "f": [1.0, float("nan")]}


def W(**named):
    return {"action": "polars_with_columns", "named_exprs": named}


def U(on=None, index=None, **more):
    step = {"action": "polars_unpivot", **more}
    if on is not None:
        step["on"] = on
    if index is not None:
        step["index"] = index
    return step


CHAINED = W(a="pl.col('a').fill_nan(None)", b="pl.col('b').min().over('id')", f="pl.col('f').fill_null(0)",
            g="pl.when(pl.col('g').str.contains('x')).then(pl.lit('y')).otherwise(pl.col('g'))", n="pl.any_horizontal(pl.col('a') > 1, pl.col('b') > 1).any()")

CASES = {
    "chained methods then unpivot": [CHAINED, U(["a"], ["id"])],
    "unpivot twice then a new column of an old name": [CHAINED, U(["a"], ["id"]), U(["value"], ["id"], variable_name="v2", value_name="w2"), W(b="pl.lit(1)")],
    "unpivot without index": [U(["a"]), W(id="pl.lit(1)")],
    "unpivot of everything but the index": [U(index=["id", "g"]), W(a="pl.lit(1)")],
    "unpivot with a pattern as index": [U(["a"], ["^id$"]), W(a="pl.lit(1)")],
    "pivot then unpivot": [{"action": "polars_pivot", "on": ["g"], "index": ["id"], "values": ["a"]}, W(b="pl.lit(1)")],
}


def _recipe(steps):
    fields = {n: {"original_name": n, "type": t} for n, t in TYPES.items()}
    return {"data_schemas": {"A": {"input_fields": fields, "tier1": {"steps": [*steps, {"action": "polars_reverse"}]}}}}


def _build(steps):
    """The table before each step, and after the last one."""
    tables = [pl.DataFrame(DATA)]
    for step in steps:
        tables.append(AVAILABLE_WRANGLING_ACTIONS[step["action"]](tables[-1].lazy(), dict(step)).collect())
    return tables


@pytest.mark.parametrize("steps", CASES.values(), ids=CASES)
def test_the_columns_told_before_each_step_are_those_of_the_built_table(steps):
    uses = RecipeUses(_recipe(steps), ())
    assert not uses.problem, uses.problem
    for known, table in zip(uses.step_facts("T1:A"), _build(steps), strict=True):
        if known.complete:
            assert sorted(known.names) == sorted(table.columns)
        else:
            assert set(known.names) <= set(table.columns), (known.names, table.columns)
        floats = {n for n, kind in table.schema.items() if kind.is_float()}
        assert not (known.no_nan & floats)


@pytest.mark.parametrize("steps", CASES.values(), ids=CASES)
def test_a_line_never_names_as_removed_or_changed_a_column_that_is_not_there(steps):
    uses = RecipeUses(_recipe(steps), ())
    for step, known, table in zip(steps, uses.step_facts("T1:A"), _build(steps)):
        line = step_words(step, known)
        if "removes the columns " in line:
            named = line.split("removes the columns ")[1].split(", ")
            assert set(named) <= set(table.columns), line
        if step["action"] == "polars_with_columns":
            for part in line.split("; "):
                word, _, names = part.partition(" ")
                if word.lower() == "changes":
                    assert set(names.split(", ")) <= set(table.columns), line
                if word.lower() == "makes":
                    assert not set(names.split(", ")) & set(table.columns), line


@pytest.mark.parametrize("formula, names", [("pl.col('a').fill_nan(None)", {"a"}), ("pl.col('a').min().over('id')", {"a", "id"}), ("pl.col.a.min()", {"a"}), ("pl.col.a", {"a"}),
                                            ("pl.col('a').str.to_lowercase().any()", {"a"}), ("pl.col.a.str.contains('q') | pl.col('b').is_null()", {"a", "b"})])
def test_a_method_chained_on_a_column_is_not_a_column(formula, names):
    assert formula_refs(formula)[0] == names


def test_the_mark_of_columns_without_nan_follows_casts_and_joins():
    fields = {n: {"original_name": n, "type": t} for n, t in (("id", "String"), ("a", "Int64"), ("f", "Float64"))}
    other = {n: {"original_name": n, "type": t} for n, t in (("id", "String"), ("n", "Int64"), ("x", "Float64"))}
    join = {"action": "polars_join", "right_ingredient": "B", "on": ["id"], "how": "left", "maintain_order": "left"}
    steps = [join, {"action": "polars_cast", "columns": ["a"], "dtype": "Float64"}, {"action": "polars_cast", "columns": ["f"], "dtype": "Int64", "strict": False},
             W(n="pl.col('n') / 0"), {"action": "polars_reverse"}]
    recipe = {"data_schemas": {"A": {"input_fields": fields}, "B": {"input_fields": other}}, "joins": {"J": {"from": ["A", "B"], "tier1": {"steps": steps}}}}
    told = [known.no_nan for known in RecipeUses(recipe, ()).step_facts("T1:J")]
    assert told[1] == {"id", "a", "n"}
    assert told[2] == {"id", "n"} and told[3] == {"id", "n", "f"} and told[4] == {"id", "f"}
