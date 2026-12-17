"""BLUEPRINT: a join with no other table is a one-table branch of that table (BP-ONE-TABLE-BRANCH; D-1418: branching is possible at every tier).

Headless: the same call the screen makes (`ScreenModel.branch`, action `new_join`, `others=[]`). The branch is checked by the recipe check and by HOME's gate.
The refusal of a branch from a joined table stays (D-0344); it is a question for Eve, the test only pins that it is told.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_one_table_branch.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/shared/gate.py, libs/utils/src/utils/recipe_branch.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from pathlib import Path

from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.shared.gate import validate_data_analysis_recipe
from blueprint_arch.draft_session import DraftStore

NO_JOINS = Path("testing/recipes/3_test_no_joins.yaml")
DEMO = Path("testing/recipes/1_test_data_ST22_dummy.yaml")


def _model(tmp_path, recipe=NO_JOINS):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(recipe, name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _tier1_of(model, holder):
    for node in model.tree():
        if node.kind == "tier":
            sel = model.selection(node.key)
            if sel.holder == holder and sel.tier == "tier1":
                return sel
    raise AssertionError(f"no tier 1 of a {holder} in the tree")


def _gate_problems(model):
    return validate_data_analysis_recipe(model.session.recipe_file, "run", home_gate=True, name_check=name_problem)


def test_a_join_with_no_other_table_is_offered_and_makes_a_one_ingredient_branch(tmp_path):
    m = _model(tmp_path)
    sel = _tier1_of(m, "schema")
    assert m.branch_offers(sel)["new_join"] is None
    assert _gate_problems(m) == []
    result = m.branch(sel, "new_join", new_id="solo", others=[], label="Solo")
    assert isinstance(result, Done), getattr(result, "text", result)
    entry = m.raw()["joins"]["solo"]
    assert [i["dataset_id"] for i in entry["ingredients"]] == [sel.ident]          # the one table, no other
    assert "tier1" in entry
    assert [f for f in m.report().findings if f.severity == "error"] == []        # the recipe check: no error (only the advice J03, a description)
    assert _gate_problems(m) == []                                               # HOME's gate has no problem with the branch
    assert isinstance(m.undo(), Done) and "solo" not in (m.raw().get("joins") or {})


def test_the_branch_from_a_joined_table_is_still_refused(tmp_path):
    m = _model(tmp_path, DEMO)
    joined = _tier1_of(m, "join")
    result = m.branch(joined, "new_join", new_id="again")
    assert isinstance(result, Refused) and "not another join" in result.text
    assert "again" not in (m.raw().get("joins") or {})
