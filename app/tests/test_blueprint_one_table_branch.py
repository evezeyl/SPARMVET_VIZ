"""BLUEPRINT: the one-table case is a named T2, not a join (D-1450, D-1454; it replaces the one-ingredient join of BP-ONE-TABLE-BRANCH).

A join reads two or more source tables (`from: [A, B]`, base first, J04). From the end of the tier 1 of a table the screen offers a join that needs another table, and a
named T2 for the one-table case. A branch from a joined table makes no join (J04). Headless: the same calls the screen makes (`ScreenModel.branch`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_one_table_branch.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/shared/gate.py, libs/utils/src/utils/recipe_branch.py, app/tests/blueprint_recipe_fixture.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from blueprint_arch.draft_session import DraftStore


def _model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _errors(model):
    return [f for f in model.report().findings if f.severity == "error"]


def test_a_join_with_no_other_table_is_refused_and_the_one_table_case_is_a_named_t2(tmp_path):
    m = _model(tmp_path)
    sel = m.selection("tier:schema:T:tier1")
    before = m.raw()
    result = m.branch(sel, "new_join", new_id="solo", others=[], label="Solo", description="one table")
    assert isinstance(result, Refused) and "at least two tables" in result.text
    assert m.raw() == before and not m.can_undo()                                  # nothing written, nothing to undo
    made = m.branch(sel, "new_t2", new_id="solo", label="Solo", steps=[{"action": "polars_head", "n": 1}])
    assert isinstance(made, Done), getattr(made, "text", made)
    assert m.raw()["data_schemas"]["T"]["tier2"]["solo"]["from"] == "T"            # the named T2 reads its table
    assert _errors(m) == []


def test_a_join_of_two_tables_is_written_with_from_base_first(tmp_path):
    m = _model(tmp_path)
    sel = m.selection("tier:schema:T:tier1")
    assert m.branch_offers(sel)["new_join"] is None
    done = m.branch(sel, "new_join", new_id="t_meta", others=["metadata_schema"], label="T meta", description="T with its metadata")
    assert isinstance(done, Done), getattr(done, "text", done)
    assert m.raw()["joins"]["t_meta"]["from"] == ["T", "metadata_schema"]
    assert [f.code for f in _errors(m)] == ["J17"]          # the only thing left: the join step that brings the metadata in, which the user writes next (J17)
    assert isinstance(m.undo(), Done) and "t_meta" not in m.raw()["joins"]


def test_the_branch_from_a_joined_table_makes_no_join(tmp_path):
    m = _model(tmp_path)
    joined = m.selection("tier:join:C:tier1")
    result = m.branch(joined, "new_join", new_id="again", others=["T"], label="A", description="a")
    assert isinstance(result, Refused) and "not another join" in result.text
    assert "again" not in (m.raw().get("joins") or {})
