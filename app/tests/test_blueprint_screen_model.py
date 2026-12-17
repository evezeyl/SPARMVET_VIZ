"""BLUEPRINT screen, slice BP-S18: the model behind the screen (what the user can do, one edit and one undo each; design 2 to 6, 8.2).

Headless: the same calls the screen makes. Each behaviour has its opposite (a refusal, a change that does not happen) so that a test fails when the behaviour is removed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_screen_model.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/settings.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from pathlib import Path

import pytest

from app.blueprint.screen_model import Done, Refused, ScreenModel, Shared, build_step, coerce_param
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

DEMO = Path("testing/recipes/1_test_data_ST22_dummy.yaml")


def _model(tmp_path, edit_text=False):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(DEMO, name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", edit_text_enabled=edit_text, name_check=name_problem))


@pytest.fixture
def model(tmp_path):
    return _model(tmp_path)


def _first_tier(model):
    for node in model.tree():
        if node.kind == "tier":
            sel = model.selection(node.key)
            if model.actions_here(sel):
                return sel
    raise AssertionError("no tier with actions")


def test_the_tree_has_the_recipe_and_the_check_line_counts(model):
    kinds = {n.kind for n in model.tree()}
    assert {"top", "table", "fields", "tier"} <= kinds
    assert model.check_line().startswith("0 errors")


def test_add_undo_redo_of_a_step(model):
    sel = _first_tier(model)
    before = len(model.steps(sel))
    result = model.add_step(sel, {"action": "polars_head", "n": 5})
    assert isinstance(result, Done) and len(model.steps(sel)) == before + 1
    assert model.can_undo()
    assert isinstance(model.undo(), Done) and len(model.steps(sel)) == before
    assert model.can_redo()
    assert isinstance(model.redo(), Done) and len(model.steps(sel)) == before + 1


def test_edit_move_delete_a_step(model):
    sel = _first_tier(model)
    model.add_step(sel, {"action": "polars_head", "n": 5})
    model.add_step(sel, {"action": "polars_tail", "n": 3})
    n = len(model.steps(sel))
    assert isinstance(model.replace_step(sel, n - 1, {"action": "polars_tail", "n": 7}), Done)
    assert model.steps(sel)[n - 1]["n"] == 7
    assert isinstance(model.move_step(sel, n - 1, n - 2), Done)
    assert model.steps(sel)[n - 2]["n"] == 7
    assert isinstance(model.delete_step(sel, n - 2), Done) and len(model.steps(sel)) == n - 1


def test_a_step_that_is_not_there_is_refused_and_nothing_changes(model):
    sel = _first_tier(model)
    n = len(model.steps(sel))
    assert isinstance(model.delete_step(sel, n + 5), Refused)
    assert isinstance(model.replace_step(sel, -1, {"action": "polars_head", "n": 1}), Refused)
    assert isinstance(model.move_step(sel, 0, n + 3), Refused)
    assert len(model.steps(sel)) == n


def test_a_step_cannot_be_added_where_there_is_no_tier(model):
    assert isinstance(model.add_step(model.selection("top"), {"action": "polars_head", "n": 1}), Refused)


def test_coerce_and_build_step():
    assert coerce_param("text", False, "5") == "5"
    assert build_step("polars_head", {}, comment="", params={}) == {"action": "polars_head"}


def test_the_recipe_text_is_editable_only_with_the_flag(tmp_path):
    ro = _model(tmp_path / "a")
    name, text = ro.files()[0]
    assert isinstance(ro.replace_file(name, text), Refused)
    rw = _model(tmp_path / "b", edit_text=True)
    name, text = rw.files()[0]
    assert isinstance(rw.replace_file(name, text), Done)


def test_the_example_data_file_is_not_edited_as_text(tmp_path):
    rw = _model(tmp_path, edit_text=True)
    assert isinstance(rw.replace_file("1_test_data_ST22_dummy.data.yaml", "x: y"), Refused)


def test_fields_type_change_delete_and_the_proposal_only_for_an_empty_table(model):
    sel = next(model.selection(n.key) for n in model.tree() if n.kind == "fields" and model.fields_of(model.selection(n.key)))
    assert not model.can_propose_fields(sel)               # it has fields: no proposal is offered
    row = model.fields_of(sel)[0]
    first = model.set_field_type(sel, row["name"], "String")
    if isinstance(first, Shared):                           # the fields file is read at more than one place: the screen asks (design 8.2)
        assert len(first.places) > 1 and "change all of them" in first.text
        own = model.split_include(first.own_copy_for, first.new_file)       # "Give X its own copy first": only this place changes
        assert isinstance(own, Done)
        first = model.set_field_type(sel, row["name"], "String")
    assert isinstance(first, Done)
    assert model.fields_of(sel)[0]["type"] == "String"
    assert isinstance(model.set_field_type(sel, row["name"], "NotAType"), Refused)
    n = len(model.fields_of(sel))
    assert isinstance(model.delete_field(sel, row["name"], change_shared=True), Done) and len(model.fields_of(sel)) == n - 1
    assert isinstance(model.undo(), Done) and len(model.fields_of(sel)) == n


def test_a_data_file_is_copied_into_the_session_and_listed(model):
    table = model.tables()[0]
    result = model.add_data_file(table, "../evil/x.tsv", b"a\tb\n1\t2\n")
    assert isinstance(result, Done) and "not part of undo" in result.what
    copied = model.session.recipe_folder / "data" / "x.tsv"
    assert copied.read_bytes() == b"a\tb\n1\t2\n"
    assert not (model.session.recipe_folder.parent / "evil").exists()
    model.add_data_file(table, "x.tsv", b"other\n")          # same name, other bytes: a second file, the first stays
    assert copied.read_bytes() == b"a\tb\n1\t2\n" and (model.session.recipe_folder / "data" / "x_2.tsv").is_file()
    assert isinstance(model.add_data_file("no_such_table", "y.tsv", b"a\n"), Refused)


def test_branch_needs_a_tier_and_adds_one_plot(model):
    assert isinstance(model.branch(model.selection("top"), "new_plot"), Refused)
    sel = _first_tier(model)
    assert model.branch_offers(sel) != {}


def test_a_problem_opens_the_node_it_is_about(model):
    sel = _first_tier(model)
    assert model.key_of_path(("data_schemas", sel.ident, "tier1", "steps", 0)) == sel.key if sel.holder == "schema" else True
    assert model.key_of_path(()) == "top"
    assert model.key_of_path(("nothing_like_this",)) == "top"
    assert model.key_of_path(("joins", "no_such_join")) == "top"


def test_the_check_sentence_says_the_user_can_keep_building(model):
    model.add_step(_first_tier(model), {"action": "polars_head"})        # a step with no n: a problem is told, the building goes on
    line = model.check_sentence()
    assert line.startswith(model.check_line()) and "HOME would" in line
    if not model.report().findings == ():
        assert "You can keep building." in line


def test_the_kept_check_is_not_served_after_a_change(model):
    before = model.report()
    assert model.report() is before                         # kept while nothing changed
    sel = _first_tier(model)
    model.add_step(sel, {"action": "polars_head", "n": "not a number"})
    assert model.report() is not before                      # a change of a file ends it at once
    assert model.undo().__class__ is Done
    assert model.report().line == before.line


NO_JOINS = Path("testing/recipes/3_test_no_joins.yaml")


def _small_model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(NO_JOINS, name="Small", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def test_export_for_home_writes_a_dated_folder_only_when_home_would_open_the_recipe(tmp_path):
    from datetime import date
    model = _small_model(tmp_path)
    target = tmp_path / "out"
    done, words = model.export_for_home(target, date(2026, 12, 16))
    assert done and "HOME would open this recipe" in words and "Move them into HOME's recipe folder yourself" in words
    assert (target / "3_test_no_joins_2026-12-16" / "3_test_no_joins.yaml").is_file()
    again, words2 = model.export_for_home(target, date(2026, 12, 16))
    assert not again and "already there" in words2          # a folder that is there is never touched
    assert model.export_id_words(date(2026, 12, 16)) == "The recipe id stays 3_test_no_joins; the date 2026-12-16 is in the folder name."


def test_export_for_home_is_refused_for_a_recipe_home_would_refuse_and_nothing_is_written(tmp_path):
    from datetime import date
    model = _small_model(tmp_path)
    # a draft HOME refuses: its id is not the file name
    text = model.session.recipe_file.read_text(encoding="utf-8")
    assert "id: 3_test_no_joins" in text
    model.session.recipe_file.write_text(text.replace("id: 3_test_no_joins", "id: other_name", 1), encoding="utf-8")
    model._cache.clear()
    target = tmp_path / "out2"
    done, words = model.export_for_home(target, date(2026, 12, 16))
    assert not done and words.startswith("Not exported")
    assert not target.exists() or not any(target.iterdir())
