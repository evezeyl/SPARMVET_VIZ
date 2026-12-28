"""An advice to correct the recipe can be followed where the user is: a session runs its own copy of the recipe, which the user cannot change, so the advice
also says what to do there (`SESSION_COPY_ADVICE`, one sentence for every advice). Without a copy (a recipe file, BLUEPRINT) the sentence is not added.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_advice_in_session_copy.py -q
"""
from pathlib import Path
from types import SimpleNamespace

import polars as pl
import pytest

from app.modules import audit_places
from app.shared import build
from app.shared.build import SESSION_COPY_ADVICE, ReadMemo, SourceFile
from utils.audit_copy import AuditCopyError
from utils.key_drop import key_drop_unfollowed_sentence
from utils.lineage_records import PLAN_FAILED, DropFacts, Reason
from utils.recipe_factory import minimal_recipe, minimal_schema
from utils.recipe_fault import recipe_fault_words


def _recipe():
    return minimal_recipe("w", schemas={"T": minimal_schema({"sample_id": "String"}, label="t")})


def _locate(session_copy):
    return lambda table_id, schema: SourceFile(Path("t.tsv"), "t.tsv", session_copy=session_copy)


@pytest.mark.parametrize("session_copy", [True, False])
def test_the_sentence_of_a_recipe_fault(session_copy):
    text = recipe_fault_words("T2:u2", [], "boom", session_copy=session_copy)
    assert text.count(SESSION_COPY_ADVICE) == int(session_copy)


@pytest.mark.parametrize("session_copy", [True, False])
def test_the_refusal_of_a_drop_that_the_recipes_fault_makes_impossible_to_judge(session_copy):
    reason = Reason(PLAN_FAILED, (("sentence", "column z not found"), ("node", "T2:u2"), ("cause", "recipe")))
    said = key_drop_unfollowed_sentence([(DropFacts("T1:T", "gene", unfollowed=(reason,)), (), ())], session_copy=session_copy)
    assert said.fault_place == "T2:u2" and said.count(SESSION_COPY_ADVICE) == int(session_copy)


@pytest.mark.parametrize("session_copy", [True, False])
def test_the_advice_of_a_table_that_fails_when_it_is_computed(session_copy):
    recipe = _recipe()
    error = build.explain_table_failure(ValueError("boom"), "w", recipe, "T", recipe["data_schemas"]["T"], _locate(session_copy), ReadMemo())
    assert "Correct the step" in error.tip and error.tip.count(SESSION_COPY_ADVICE) == int(session_copy)


@pytest.mark.parametrize("session_copy", [True, False])
def test_the_advice_of_a_joined_table_that_fails_when_it_is_computed(session_copy):
    recipe = _recipe()
    parts = SimpleNamespace(ingredient_ids=["T"], steps=[])
    error = build.explain_join_failure(ValueError("boom"), "w", recipe, "J", parts, {"T": pl.LazyFrame({"sample_id": ["a"]})},
                                       {"T": recipe["data_schemas"]["T"]}, _locate(session_copy), ReadMemo())
    assert "Correct the step" in error.tip and error.tip.count(SESSION_COPY_ADVICE) == int(session_copy)


def test_an_explanation_never_fails_because_the_file_of_a_table_is_not_found():
    def lost(table_id, schema):
        raise FileNotFoundError(table_id)
    recipe = _recipe()
    error = build.explain_table_failure(ValueError("boom"), "w", recipe, "T", recipe["data_schemas"]["T"], lost, ReadMemo())
    assert "Correct the step" in error.tip and SESSION_COPY_ADVICE not in error.tip


@pytest.mark.parametrize("at_fault", [True, False])
def test_an_audit_step_refused_because_the_recipe_is_at_fault(monkeypatch, at_fault):
    """HOME builds the audit copy from the session's copy; a step refused for its own reason says nothing of the recipe."""
    def refused(*args, **kwargs):
        raise AuditCopyError("The recipe is at fault.", recipe_fault_place="T2:u2" if at_fault else None)
    monkeypatch.setattr(audit_places, "add_step", refused)
    monkeypatch.setattr(audit_places, "translate_t3_node", lambda node: [{"action": "polars_filter"}])
    monkeypatch.setattr(audit_places, "start_audit", lambda recipe, *a, **k: SimpleNamespace(recipe=recipe))
    node = {"id": "audit_1", "node_type": "filter_row", "params": {"column": "sample_id", "op": "eq", "value": "a"}, "place": "T1:T", "reason": "r"}
    with pytest.raises(AuditCopyError) as told:
        audit_places.audit_copy_for(_recipe(), [node], None)
    assert str(told.value).count(SESSION_COPY_ADVICE) == int(at_fault)
