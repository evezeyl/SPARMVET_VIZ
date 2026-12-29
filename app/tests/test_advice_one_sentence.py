"""Every reader of an advice shows "what happens. Suggestion: ..." with exactly one period (D-0099, D-0183, fix round 2026-11-16).

An advice has two fields, the problem and its tip (the remedy). The readers that show them: the command line (`Problem.text()` of the
checker), the audit of the shipped recipes (`DataAnalysisRecipeProblem.text()` of `checker_advices`) and BLUEPRINT (`Finding.text()`).
Before, each built the sentence itself: the problem and the tip were joined with a space, so a text that the
checker wrote without a final period read "...the result is empty Suggestion: remove the step", and J13 (which wrote its own
period) read ".. Suggestion:". The one function is `utils.fix_text.with_fix`; no reader builds the sentence.

This file tests the string each reader shows, for every advice code the app shows (`SHOWN_ADVICES`: J12, J13, ST13, ST14, ST15, ST17, E06, S12),
on real recipes with the real catalogs: one period, then a space, then "Suggestion:"; never ".." and never no period. The
command line is tested for every code of the checker in `libs/utils/tests/test_with_fix_one_period.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_advice_one_sentence.py -q
"""
import re
from pathlib import Path

import pytest

from app.blueprint.check_service import CheckService
from app.shared.gate import SHOWN_ADVICES, checker_advices
from app.shared.catalogues import checker_catalogs
from app.tests.tiny_recipe import tiny_recipe, write_tiny
from utils.recipe_loader import check_recipe_file

ROOT = Path(__file__).resolve().parents[2]
JOIN_ANTI = {"AA": {"ui_label": "AA", "description": "A with itself.", "from": ["A"],
                    "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "A", "on": ["a"], "how": "anti", "maintain_order": "left_right"}]}}}


def tiny(steps=None, fields=None, joins=None, float_key=False, recipe_id="t"):
    recipe = tiny_recipe(recipe_id)
    if steps is not None:
        recipe["data_schemas"]["A"]["tier1"] = {"steps": steps}
    recipe["data_schemas"]["A"]["input_fields"].update(fields or {})
    if float_key:
        recipe["data_schemas"]["A"]["input_fields"]["a"]["type"] = "Float64"
    if joins:
        recipe["joins"] = joins
    return recipe


# the recipe that gives each advice code the app shows (real catalogs)
RECIPES = {
    "J12": tiny(joins=JOIN_ANTI),
    "J13": tiny(joins=JOIN_ANTI, float_key=True),
    "ST13": tiny(steps=[{"action": "polars_sort", "by": ["a"], "maintain_order": False}, {"action": "polars_head", "n": 2}]),
    "ST14": tiny(steps=[{"action": "polars_top_k", "k": 2, "by": ["a"]}]),
    "ST15": tiny(steps=[{"action": "polars_sum"}], fields={"n": {"type": "Int32"}}),
    "ST17": tiny(steps=[{"action": "polars_with_columns", "named_exprs": {"p": "2 ** -pl.col('n')"}}], fields={"n": {"type": "Int64"}}),
}
RECIPES["S12"] = tiny(joins=JOIN_ANTI)
RECIPES["S12"]["data_schemas"]["A"]["tier2"] = {"a_t2": {"from": "A", "steps": [{"action": "polars_head", "n": 2}]}}
RECIPES["E06"] = tiny()
RECIPES["E06"]["data_schemas"]["A"]["input_fields"]["a"]["is_entity_id"] = True
RECIPES["E06"]["entity"] = {"noun": "sample", "plural": "samples", "population": "A"}
# D-1347: a marker that cannot be used is an advice, the app chooses the name
RECIPES["E06"]["data_schemas"]["A"]["completion"] = {"marker": "Not In", "meaning": "No line for this entity in this table."}


def one_sentence(text):
    """One period (or ! or ?) between what happens and the first suggestion, never two, never none."""
    assert re.search(r"[.!?] Suggestion: ", text), text
    assert not re.search(r"[^.!?\s] Suggestion:", text), f"no period before Suggestion: {text}"
    assert not re.search(r"(?<!\.)\.\.(?!\.)", text), f"doubled period: {text}"


def written(tmp_path, code):
    return write_tiny(tmp_path, RECIPES[code], name=f"{code.lower()}.yaml")


def test_the_recipes_give_the_shown_codes(tmp_path):
    for code in RECIPES:
        assert code in {a.problem[1:].split("]")[0] for a in checker_advices(written(tmp_path, code))}, code
    assert set(RECIPES) == set(SHOWN_ADVICES)


@pytest.mark.parametrize("code", sorted(RECIPES))
def test_the_command_line_text_has_one_period_before_suggestion(tmp_path, code):
    result = check_recipe_file(written(tmp_path, code), "run", catalogs=checker_catalogs())
    texts = [p.text() for p in result.advices if p.code == code]
    assert texts
    for text in texts:
        one_sentence(text)


def _blueprint(path, code):
    return [f.text() for f in CheckService(name_check=None).build_check(path).findings if f.code == code]


@pytest.mark.parametrize("code", sorted(RECIPES))
def test_blueprints_finding_has_one_period_before_suggestion(tmp_path, code):
    texts = _blueprint(written(tmp_path, code), code)
    assert texts
    for text in texts:
        one_sentence(text)


@pytest.mark.parametrize("code", sorted(RECIPES))
def test_the_audit_text_has_one_period_before_suggestion(tmp_path, code):
    texts = [a.text() for a in checker_advices(written(tmp_path, code)) if a.problem.startswith(f"[{code}]")]
    assert texts
    for text in texts:
        one_sentence(text)


def test_the_anti_case_word_for_word_on_the_readers(tmp_path):
    """The anti-join of a table with itself, as each reader shows it."""
    path = written(tmp_path, "J12")
    what = ("[J12] The join of 'A' with itself on the same key ['a'] with how 'anti' keeps only the rows whose key is missing, "
            "because a missing key never matches. If no row has a missing key, the result is empty. ")
    fix = ("Suggestion: remove the step if you did not mean this. Suggestion: to find the rows of 'A' that have no partner in another table, "
           "write that other table as right_ingredient.")
    assert [a.text() for a in checker_advices(path) if a.problem.startswith("[J12]")] == [what + fix]
    result = check_recipe_file(path, "run", catalogs=checker_catalogs())
    assert [p.text() for p in result.advices if p.code == "J12"] == ["joins.AA.tier1.steps[1] : " + what + fix]
    (mine,) = _blueprint(path, "J12")
    assert mine.split(" File ")[0].endswith(fix) and what[len("[J12] "):] in mine, mine      # after it: where it is written (D-0342)


def test_no_reader_builds_the_sentence_itself():
    """The readers call `with_fix` (or a method that does); none joins a problem and a tip with an f-string."""
    validator = (ROOT / "app" / "modules" / "data_analysis_recipe_validator.py").read_text() + (ROOT / "app" / "shared" / "gate.py").read_text()      # the readers of the advice moved to the gate (BP-S9)
    assert "fix_label" not in validator and validator.count("with_fix(") >= 5
