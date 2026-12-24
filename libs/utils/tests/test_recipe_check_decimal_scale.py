"""Item 417: a Decimal column states its scale (digits after the point); check FD08.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_decimal_scale.py -q
"""
import pytest

from utils.polars_types import decimal_problem
from utils.recipe_check import check_recipe


def codes(field):
    recipe = {"id": "r", "data_schemas": {"A": {"input_fields": {"x": field}, "tier1": {"steps": []}}}}
    return [p for p in check_recipe(recipe).problems if p.code == "FD08"]


@pytest.mark.parametrize("extra", [{}, {"precision": 10}, {"scale": None}, {"scale": -1}, {"scale": "2"}, {"scale": 1.5}, {"scale": True},
                                   {"scale": 2, "precision": 0}, {"scale": 2, "precision": 39}, {"scale": 5, "precision": 4}, {"scale": 39}])
def test_a_decimal_field_without_a_usable_scale_is_refused_with_the_column_and_the_table(extra):
    found = codes({"type": "Decimal", **extra})
    assert len(found) == 1
    assert "The column 'x' of the table 'A' is declared Decimal" in found[0].message and "does not choose" in found[0].message


@pytest.mark.parametrize("extra", [{"scale": 0}, {"scale": 2}, {"scale": 2, "precision": 10}, {"scale": 38}])
def test_a_written_scale_is_accepted(extra):
    assert codes({"type": "Decimal", **extra}) == []


def test_another_type_needs_no_scale():
    assert codes({"type": "Float64"}) == []


def test_the_check_can_fail(monkeypatch):
    monkeypatch.setattr("utils.recipe_check.decimal_problem", lambda field: None)
    assert codes({"type": "Decimal"}) == []
    assert decimal_problem({"type": "Decimal"}) is not None
