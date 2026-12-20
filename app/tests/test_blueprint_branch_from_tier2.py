"""BLUEPRINT: a branch (New join) from the end of a named T2 is refused, and nothing is written (BP-BRANCH-T2-SCREEN-TEST).

Headless, the calls the screen makes (`ScreenModel.branch_offers`, which draws the note instead of the form, and `ScreenModel.branch`).
The core rule is `libs/utils/tests/test_recipe_branch.py`; a join reads the tier 1 of its tables (D-0344, D-1454).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_branch_from_tier2.py -q

# @deps
# consumes: app/blueprint/screen_model.py, libs/utils/src/utils/recipe_branch.py, app/tests/blueprint_recipe_fixture.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from app.blueprint.screen_model import Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from blueprint_arch.draft_session import DraftStore

REASON = "A join reads the tier 1 of its tables, not their named places: branch from the tier 1 end of a table."


def _model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def test_branch_from_a_named_t2_with_a_step_is_refused_and_nothing_is_written(tmp_path):
    m = _model(tmp_path)
    t2 = m.selection("tier:named_t2:t_clean:tier2")
    assert m.raw()["data_schemas"]["T"]["tier2"]["t_clean"]["steps"]          # the named T2 has a step: it does not map to its tier 1
    before_text = m.session.recipe_file.read_text(encoding="utf-8")
    before_raw = m.raw()
    can_undo_before = m.can_undo()

    # the screen draws the "New join" row from these offers: a note with the reason, not a button, so the form is not reachable
    assert m.branch_offers(t2)["new_join"] == REASON

    result = m.branch(t2, "new_join", new_id="from_t2", others=["metadata_schema"], label="X", description="x")
    assert isinstance(result, Refused) and result.text == REASON

    assert m.session.recipe_file.read_text(encoding="utf-8") == before_text      # nothing was written
    assert m.raw() == before_raw and "from_t2" not in (m.raw().get("joins") or {})
    assert m.can_undo() == can_undo_before                                       # the refusal left nothing to undo
    if not can_undo_before:
        assert isinstance(m.undo(), Refused)
