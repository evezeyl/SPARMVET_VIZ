"""A `polars_join` that writes `validate` can only stand in tier 1 (ST05), so the plain validate message needs no tier-2 or tier-3 path.

The checker refuses a join action in any tier but tier1 (`recipe_check.py`, `named_tier()`:
a step of a named place whose action is in `TIER1_ONLY` of `utils.action_names` gets ST05; it holds JOIN, JOIN_ASOF and JOIN_WHERE).
This pins the refusal for the places a tier-2 or tier-3 list exists: a named T2 of a join, a named T2 of a schema, and a named T3 (D-1452; a plot
holds no steps any more, D-1426). The engine side: only the assembler runs joins, and it runs tier 1.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_join_tier1_only.py -q
"""
import copy

import pytest

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid

JOIN = {"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left", "validate": "m:1"}


def codes(raw):
    return [p.code for p in check_recipe(raw, "run", catalogs=CATALOGS).problems]


def test_a_join_with_validate_in_tier2_of_a_join_is_refused():
    raw = copy.deepcopy(valid())
    raw["joins"]["AB"]["tier2"] = {"t2": {"ui_label": "T2", "from": "AB", "steps": [dict(JOIN)]}}
    assert "ST05" in codes(raw)


def test_a_join_with_validate_in_tier2_of_a_schema_is_refused():
    raw = copy.deepcopy(valid())
    raw["data_schemas"]["A"]["tier2"] = {"t2": {"ui_label": "T2", "from": "A", "steps": [dict(JOIN)]}}
    assert "ST05" in codes(raw)


def test_a_join_with_validate_in_a_named_t3_is_refused():
    raw = copy.deepcopy(valid())
    raw["joins"]["AB"]["tier2"] = {"t2": {"ui_label": "T2", "from": "AB", "steps": [{"action": "polars_filter_demo", "columns": ["v"], "na": "keep"}]}}
    raw["joins"]["AB"]["tier3"] = {"t3": {"ui_label": "T3", "from": "t2", "steps": [dict(JOIN)]}}
    assert "ST05" in codes(raw)


def test_the_same_join_in_tier1_is_not_refused_for_its_tier():
    raw = copy.deepcopy(valid())
    raw["joins"]["AB"]["tier1"]["steps"] = [dict(JOIN)]
    assert "ST05" not in codes(raw)
