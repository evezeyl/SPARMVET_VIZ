"""The information line of a table whose own tier 2 a join does not read (D-1367, D-1380; advice S12, PROVISIONAL words).

A join reads the tier 1 of its ingredients. A table with tier-2 steps that a join reads therefore has a result the join does not see:
HOME's recipe choice and BLUEPRINT's Validate show one line for it (`checker_advices`); BLUEPRINT's tier 2 form shows the same words.
It is information: the recipe still opens (no problem), nothing is refused. D-1379: every leaf is a result, also such a tier 2.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_tier2_unseen_by_joins.py -q
"""
import copy

from app.shared.gate import checker_advices, validate_data_analysis_recipe
from app.tests.test_advice_one_sentence import JOIN_ANTI, tiny
from app.tests.tiny_recipe import write_tiny
from utils import recipe_tiers

HEAD = {"A_t2": {"ui_label": "A head", "from": "A", "steps": [{"action": "polars_head", "n": 2}]}}      # a named T2 of the table A (the from: form)
LINE = "This step changes table A's own result. Joins that use table A read its T1, so they will not see it."


def lines(tmp_path, recipe):
    return [a.problem for a in checker_advices(write_tiny(tmp_path, recipe))]


def test_the_line_shows_for_a_table_with_tier2_that_a_join_reads(tmp_path):
    recipe = tiny(joins=JOIN_ANTI)
    recipe["data_schemas"]["A"]["tier2"] = copy.deepcopy(HEAD)
    found = [t for t in lines(tmp_path, recipe) if t.startswith("[S12]")]
    assert len(found) == 1 and LINE in found[0]
    assert found[0].replace("[S12] ", "") == recipe_tiers.tier2_unseen_words("A")


def test_it_is_information_the_recipe_still_opens(tmp_path):
    recipe = tiny(joins=JOIN_ANTI)
    recipe["data_schemas"]["A"]["tier2"] = copy.deepcopy(HEAD)
    problems = validate_data_analysis_recipe(write_tiny(tmp_path, recipe), name_check=None)
    assert not [p for p in problems if "S12" in str(p) or "own result" in str(p)]


def test_absent_without_a_tier2(tmp_path):
    assert not [t for t in lines(tmp_path, tiny(joins=JOIN_ANTI)) if t.startswith("[S12]")]


def test_absent_for_a_tier2_that_no_join_reads(tmp_path):
    recipe = tiny()
    recipe["data_schemas"]["A"]["tier2"] = copy.deepcopy(HEAD)
    assert not [t for t in lines(tmp_path, recipe) if t.startswith("[S12]")]


def test_two_joins_reading_the_table_give_one_line(tmp_path):
    recipe = tiny(joins={**JOIN_ANTI, "AB": copy.deepcopy(JOIN_ANTI["AA"])})
    recipe["data_schemas"]["A"]["tier2"] = copy.deepcopy(HEAD)
    assert recipe_tiers.joins_reading(recipe, "A") == ["AA", "AB"]
    assert len([t for t in lines(tmp_path, recipe) if t.startswith("[S12]")]) == 1


def test_a_tier2_of_the_join_itself_gives_no_line(tmp_path):
    recipe = tiny(joins=JOIN_ANTI)
    recipe["joins"]["AA"]["tier2"] = copy.deepcopy(HEAD)
    assert not [t for t in lines(tmp_path, recipe) if t.startswith("[S12]")]


def test_blueprints_form_and_homes_check_say_the_same_words(tmp_path):
    from app.blueprint.screen_model import ScreenModel, Selection
    recipe = tiny(joins=JOIN_ANTI)
    recipe["data_schemas"]["A"]["tier2"] = copy.deepcopy(HEAD)
    stub = type("Stub", (), {"raw": lambda self: recipe})()
    tier2 = Selection("k", "tier", "Tier 2", None, (), ident="A_t2", holder="named_t2", tier="tier2")      # a named T2 of the table A (the from: form)
    assert LINE in ScreenModel.tier_words(stub, tier2)
    lonely = {"data_schemas": {"A": {"tier2": copy.deepcopy(HEAD)}}, "joins": {}}
    stub2 = type("Stub", (), {"raw": lambda self: lonely})()
    assert LINE not in ScreenModel.tier_words(stub2, tier2)
