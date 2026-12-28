"""CAST-DTYPE-CHECK (ST28): the recipe check refuses the type of a `polars_cast` step that the action refuses, in the
words the field check (FD02) uses for the same old word, so that the maker sees the fault when writing and not when the
table is built.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_cast_type.py -q
"""
import polars as pl
import pytest

from test_recipe_check import valid
from test_recipe_check_loose_cast import CAST_CATALOGS as CATALOGS
from transformer.data_wrangler import DataWrangler
from utils.errors import TransformationError
from transformer.actions.base import ACTION_SCHEMAS
from utils.polars_types import text_dtype_names
from utils.recipe_check import check_recipe


def problems(dtype):
    raw = valid()
    raw["data_schemas"]["A"].setdefault("tier1", {"steps": []})["steps"].append({"action": "polars_cast", "columns": ["id"], "dtype": dtype})
    return [p for p in check_recipe(raw, "run", catalogs=CATALOGS).problems if p.code == "ST28"]


def refused_by_the_action(dtype) -> bool:
    step = {"action": "polars_cast", "columns": ["a"], "dtype": dtype}
    try:
        DataWrangler().run(pl.LazyFrame({"a": pl.Series([], dtype=pl.String)}), [step]).collect_schema()
    except TransformationError as error:
        return "is not a Polars dtype" in str(error)
    except Exception:  # a real type that this column cannot be turned into: not a question of the name
        return False
    return False


@pytest.mark.parametrize("name", ["int", "string", "bogus", "utf8", "numeric", "categorical", "date", "int64", "", "DataType", "pl.Int64", 3, True])
def test_a_word_that_is_no_type_is_refused_by_the_check_and_by_the_action(name):
    assert [p.path.rsplit(".", 1)[-1] for p in problems(name)] == ["dtype"]
    assert refused_by_the_action(name)


@pytest.mark.parametrize("name", sorted(set(text_dtype_names()) - {"Decimal", "Enum"}) + ["Utf8", "Duration"])
def test_a_polars_type_name_is_accepted_by_both(name):
    assert problems(name) == []
    assert not refused_by_the_action(name)


@pytest.mark.parametrize("name, words", [("int", "write Int64"), ("string", "write String"), ("Int", "write Int64"), ("date", "write Date")])
def test_an_old_word_names_its_replacement(name, words):
    problem, = problems(name)
    assert words in problem.fix


def test_a_wrong_word_lists_the_types():
    problem, = problems("bogus")
    assert "'bogus'" in problem.message and all(name in problem.fix for name in ("Int64", "String", "Categorical"))


def test_categorical_gets_the_suggestions_of_the_field_check_and_says_where_categories_go():
    raw = valid()
    raw["data_schemas"]["A"]["input_fields"]["v"]["type"] = "categorical"
    field_fix = next(p.fix for p in check_recipe(raw, "run", catalogs=CATALOGS).problems if p.code == "FD02")
    problem, = problems("categorical")
    assert problem.fix.startswith(field_fix)
    assert "polars_cast has no place for `categories:`" in problem.fix


def test_no_type_at_all_is_left_to_the_required_parameter_rule():
    assert problems(None) == []


def test_the_action_says_the_same_replacement_as_the_check():
    with pytest.raises(TransformationError) as error:
        DataWrangler().run(pl.LazyFrame({"a": [1]}), [{"action": "polars_cast", "columns": ["a"], "dtype": "int"}])
    assert "write Int64" in error.value.tip


@pytest.mark.parametrize("name", ["Enum", "Array", "Struct", "Object", "Null"])
def test_a_type_the_action_cannot_give_is_refused_by_the_check_and_by_the_action(name):
    problem, = problems(name)
    assert f"polars_cast cannot give {name!r}" in problem.message
    with pytest.raises(TransformationError) as error:
        DataWrangler().run(pl.LazyFrame({"a": ["low"]}), [{"action": "polars_cast", "columns": ["a"], "dtype": name}]).collect()
    assert f"polars_cast cannot give {name!r}" in str(error.value)


def test_the_refusal_of_enum_gives_a_way_that_works():
    problem, = problems("Enum")
    assert "`categories:`" in problem.fix and "input_fields" in problem.fix
    formula = "pl.col('a').cast(pl.Enum(['low', 'high']))"
    assert formula in problem.fix
    out = DataWrangler().run(pl.LazyFrame({"a": ["high", "low"]}), [{"action": "polars_with_columns", "named_exprs": {"a": formula}}]).collect()
    assert out.schema["a"] == pl.Enum(["low", "high"])


def test_the_types_blueprint_offers_are_the_types_the_action_takes():
    offered = ACTION_SCHEMAS["polars_cast"]["params"]["dtype"]["options"]
    assert offered and not {"Enum", "Decimal", "Array", "Struct", "Object", "Null"} & set(offered)
    for name in offered:
        assert problems(name) == []
        columns = [pl.Series(["1"]), pl.Series([1]), pl.Series([True])]
        results = []
        for column in columns:
            try:
                DataWrangler().run(pl.LazyFrame({"a": column}), [{"action": "polars_cast", "columns": ["a"], "dtype": name}]).collect()
                results.append(True)
            except Exception:  # this column cannot be turned into this type
                results.append(False)
        assert any(results) or name in ("Date", "Datetime", "Time", "Duration"), name
