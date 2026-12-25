"""ST20: the recipe check refuses `strict: false` of a change of type (FOR_EVE item 558).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_loose_cast.py -q
"""
import pytest

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid

CAST_CATALOGS = {**CATALOGS, "actions": {**CATALOGS["actions"], "polars_cast": {"params": {"columns": {"widget": "column_selector", "multi": True, "required": True},
                 "dtype": {"widget": "string", "required": True}, "strict": {"widget": "bool", "required": False}}}}}


def found(**extra):
    raw = valid()
    raw["data_schemas"]["A"].setdefault("tier1", {"steps": []})["steps"].append({"action": "polars_cast", "columns": ["id"], "dtype": "String", **extra})
    return [p for p in check_recipe(raw, catalogs=CAST_CATALOGS).problems if p.code == "ST20"]


@pytest.mark.parametrize("strict", [False, None])
def test_a_cast_that_goes_on_past_a_bad_value_is_an_error_that_says_what_to_write(strict):
    (problem,) = found(strict=strict)
    assert problem.severity == "E"
    assert "empty" in problem.message and "null_values" in problem.fix and "before" in problem.fix


@pytest.mark.parametrize("extra", [{}, {"strict": True}])
def test_a_strict_cast_has_no_problem(extra):
    assert found(**extra) == []
