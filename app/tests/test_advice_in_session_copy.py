"""An advice to correct the recipe can be followed where the user is: a session runs its own copy of the recipe, which the user cannot change, so the advice
also says what to do there (`SESSION_COPY_ADVICE`, one sentence for every advice). Without a copy (a recipe file, BLUEPRINT) the sentence is not added.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_advice_in_session_copy.py -q
"""
from pathlib import Path
from types import SimpleNamespace

import polars as pl
import pytest

from app.modules import audit_places
from app.modules.orchestrator import DataOrchestrator
from app.modules.recipe_copy import CopyOpener
from app.modules.session_manager import split_key_drops
from app.shared import build
from app.shared.build import SESSION_COPY_ADVICE, ReadMemo, SourceFile
from app.tests.test_audit_join_key_drops import REAL, _trial_of_drop
from utils import key_drop
from utils.audit_copy import AuditCopyError
from utils.errors import TransformationError
from utils.key_drop import DropGate, key_drop_unfollowed_sentence
from utils.lineage_records import PLAN_FAILED, DropFacts, Reason
from utils.recipe_factory import minimal_recipe, minimal_schema
from utils.recipe_fault import OWN_COPY_ADVICE, recipe_fault_words


def _recipe():
    return minimal_recipe("w", schemas={"T": minimal_schema({"sample_id": "String"}, label="t")})


def _recipe_with_places():
    recipe = _recipe()
    recipe["data_schemas"]["T"]["tier3"] = {"u": {"ui_label": "U", "from": "T", "steps": []}}
    return recipe


ADVICES = {"session panel": SESSION_COPY_ADVICE, "no session panel": OWN_COPY_ADVICE, "no copy": ""}


@pytest.fixture(params=list(ADVICES), ids=list(ADVICES))
def advice(request):
    return ADVICES[request.param]


def _one_sentence(text, advice):
    """The text carries the sentence asked for, once, and not the other one."""
    assert text.count(SESSION_COPY_ADVICE) == int(advice == SESSION_COPY_ADVICE)
    assert text.count(OWN_COPY_ADVICE) == int(advice == OWN_COPY_ADVICE)


def _locate(copy_advice):
    return lambda table_id, schema: SourceFile(Path("t.tsv"), "t.tsv", copy_advice=copy_advice)


def test_the_sentence_of_a_recipe_fault(advice):
    _one_sentence(recipe_fault_words("T2:u2", [], "boom", copy_advice=advice), advice)


def _unfollowed():
    return Reason(PLAN_FAILED, (("sentence", "column z not found"), ("node", "T2:u2"), ("cause", "recipe")))


def test_the_refusal_of_a_drop_that_the_recipes_fault_makes_impossible_to_judge(advice):
    said = key_drop_unfollowed_sentence([(DropFacts("T1:T", "gene", unfollowed=(_unfollowed(),)), (), ())], copy_advice=advice)
    assert said.fault_place == "T2:u2"
    _one_sentence(said, advice)


@pytest.mark.parametrize("asked", ["problem", "plain_refusal"])
def test_the_drop_gate_hands_its_sentence_to_both_of_its_refusals(monkeypatch, asked):
    gate = DropGate(_recipe(), copy_advice=OWN_COPY_ADVICE)
    monkeypatch.setattr(gate, "facts", lambda place, column: DropFacts(place, column, unfollowed=(_unfollowed(),)))
    monkeypatch.setattr(gate, "ways_out", lambda place, column: [])
    monkeypatch.setattr(gate, "_index", SimpleNamespace(drop_consequences=lambda place, column: []))
    _one_sentence(getattr(gate, asked)("T1:T", ["gene"]), OWN_COPY_ADVICE)


def test_a_restore_judges_the_stored_drops_with_the_session_sentence(monkeypatch):
    """A Restore is an act of the Session panel. MUTATION: `split_key_drops` makes its gate without the sentence."""
    given = []
    monkeypatch.setattr(key_drop.DropGate, "__init__", lambda self, raw, plans=None, **said: given.append(said.get("copy_advice")))
    monkeypatch.setattr(key_drop.DropGate, "problem", lambda self, place, columns: None)
    split_key_drops([{"node_type": "drop_column", "place": "T1:T", "params": {"column": "gene"}, "reason": "r"}], _recipe(), None)
    assert given[0] == SESSION_COPY_ADVICE, given      # the restore's own gate, made first; the audit copy makes its own and adds the sentence itself


def test_the_try_of_a_column_drop_judges_it_with_the_session_sentence(monkeypatch):
    """The audit needs the Session panel. MUTATION: `_try_drop` makes its gate without the sentence."""
    given = []
    real = key_drop.DropGate.__init__

    def init(self, raw, plans=None, **said):
        given.append(said.get("copy_advice"))
        real(self, raw, plans, **said)
    monkeypatch.setattr(key_drop.DropGate, "__init__", init)
    _trial_of_drop(monkeypatch, REAL, ["sample_id"], columns=("sample_id", "year"))
    assert given == [SESSION_COPY_ADVICE]


def test_a_view_says_the_sentence_that_fits_its_setup(tmp_path):
    assert DataOrchestrator(tmp_path, copy_opener=CopyOpener(None)).copy_advice == SESSION_COPY_ADVICE
    assert DataOrchestrator(tmp_path, copy_opener=CopyOpener(None), session_panel=False).copy_advice == OWN_COPY_ADVICE
    assert DataOrchestrator(tmp_path, session_panel=False).copy_advice == ""      # it reads the recipe file itself
    for word in ("session", "audit"):
        assert word not in OWN_COPY_ADVICE.lower()


@pytest.mark.parametrize("tier", [2, 3])
def test_the_advice_of_a_named_place_that_fails_when_it_is_computed(advice, tier):
    explain = build.explain_tier2_failure if tier == 2 else build.explain_tier3_failure
    error = explain(ValueError("boom"), "w", "u", SimpleNamespace(), [], pl.LazyFrame({"a": [1]}), raw=_recipe_with_places(), copy_advice=advice)
    assert "Correct the step" in error.tip
    _one_sentence(error.tip, advice)


def test_the_advice_of_a_step_of_tier_3_that_cannot_be_applied(advice):
    def refuse(lf, steps):
        raise ValueError("boom")
    frames = build.tier3_frames(SimpleNamespace(run=refuse), pl.LazyFrame({"a": [1]}), [{"action": "polars_drop"}], "w", "u", raw=_recipe_with_places(), copy_advice=advice)
    with pytest.raises(TransformationError) as told:
        list(frames)
    assert "Correct or remove step 1" in told.value.tip
    _one_sentence(told.value.tip, advice)


def test_the_advice_of_a_table_that_fails_when_it_is_computed(advice):
    recipe = _recipe()
    error = build.explain_table_failure(ValueError("boom"), "w", recipe, "T", recipe["data_schemas"]["T"], _locate(advice), ReadMemo())
    assert "Correct the step" in error.tip
    _one_sentence(error.tip, advice)


def test_the_advice_of_a_joined_table_that_fails_when_it_is_computed(advice):
    recipe = _recipe()
    parts = SimpleNamespace(ingredient_ids=["T"], steps=[])
    error = build.explain_join_failure(ValueError("boom"), "w", recipe, "J", parts, {"T": pl.LazyFrame({"sample_id": ["a"]})},
                                       {"T": recipe["data_schemas"]["T"]}, _locate(advice), ReadMemo())
    assert "Correct the step" in error.tip
    _one_sentence(error.tip, advice)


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
