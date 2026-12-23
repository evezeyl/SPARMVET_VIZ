"""BLUEPRINT: rename and delete a named T2 or named T3, with every `from:` that reads it changed in the same edit (PLACE-RENAME-DELETE-BLUEPRINT).

Headless, the calls the screen makes (`ScreenModel.rename_place`, `delete_question`, `delete_place`, `key_after_rename`, `key_after_delete`, `undo`). The core rules are
`libs/utils/tests/test_recipe_place_rename.py`; here: one edit and one undo, the question before a delete of a place that is read, where the selection goes, the check line.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_place_rename_delete.py -q

# @deps
# consumes: app/blueprint/screen_model.py, libs/utils/src/utils/recipe_branch.py, app/tests/blueprint_recipe_fixture.py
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
    return [f.code for f in model.report().findings if f.severity == "error"]


def _plot_from(m):
    return m.raw()["analysis_groups"]["g"]["plots"]["p"]["from"]


def _texts(m):
    return {p.relative_to(m.session.recipe_folder).as_posix(): p.read_bytes() for p in sorted(m.session.recipe_folder.rglob("*")) if p.is_file() and p.suffix in (".yaml", ".yml")}


def test_a_rename_changes_the_place_and_its_reader_in_one_edit_and_one_undo_brings_all_back(tmp_path):
    m = _model(tmp_path)
    before_errors, before_texts = _errors(m), _texts(m)
    sel = m.selection("tier:named_t3:c_final:tier3")
    assert m.is_named_place(sel)
    result = m.rename_place(sel, "c_done")
    assert isinstance(result, Done) and "c_final" in result.what and "c_done" in result.what and "plot p" in result.what
    assert _plot_from(m) == "c_done" and "c_final" not in m.raw()["joins"]["C"]["tier3"]
    after = m.selection(m.key_after_rename(sel, "c_done"))
    assert after is not None and after.kind == "tier" and after.ident == "c_done" and m.selection("tier:named_t3:c_final:tier3") is None
    assert _errors(m) == before_errors                                           # the check line is as right as before
    assert any("recipe guide" in n for n in result.notes)
    assert isinstance(m.undo(), Done)
    assert _texts(m) == before_texts and _plot_from(m) == "c_final"               # byte for byte, one undo
    assert not m.can_undo()


def test_a_rename_of_a_named_t2_changes_the_from_of_its_named_t3(tmp_path):
    m = _model(tmp_path)
    assert isinstance(m.rename_place(m.selection("tier:named_t2:c_clean:tier2"), "c_tidy"), Done)
    assert m.raw()["joins"]["C"]["tier3"]["c_final"]["from"] == "c_tidy"
    assert _errors(m) == _errors(_model(tmp_path / "again"))


def test_a_name_that_is_not_allowed_or_used_is_refused_and_nothing_is_written(tmp_path):
    m = _model(tmp_path)
    sel = m.selection("tier:named_t3:c_final:tier3")
    before = _texts(m)
    for bad, word in (("", "Give"), ("t_clean", "already used"), ("T", "already used"), ("a b", "cannot be used"), ("c_final", "already")):
        result = m.rename_place(sel, bad)
        assert isinstance(result, Refused) and word in result.text, (bad, result)
    assert _texts(m) == before and not m.can_undo()


def test_only_a_named_place_can_be_renamed_or_deleted(tmp_path):
    m = _model(tmp_path)
    for key in ("tier:schema:T:tier1", "plot:p", "table:T"):
        sel = m.selection(key)
        assert not m.is_named_place(sel)
        assert isinstance(m.rename_place(sel, "x_new"), Refused) and isinstance(m.delete_place(sel), Refused)
        assert m.delete_question(sel) is None


def test_a_place_nothing_reads_is_deleted_after_a_plain_question_in_one_undoable_edit(tmp_path):
    m = _model(tmp_path)
    sel = m.selection("tier:named_t2:t_clean:tier2")
    question = m.delete_question(sel)
    assert question.readers == () and not question.can_rewire and "Nothing reads it" in question.text
    key = m.key_after_delete(sel)
    before = _texts(m)
    assert isinstance(m.delete_place(sel), Done)
    assert "tier2" not in m.raw()["data_schemas"]["T"] and key == "tier:schema:T:tier1" and m.selection(key).kind == "tier"
    assert isinstance(m.undo(), Done) and _texts(m) == before


def test_a_place_that_is_read_is_never_deleted_without_the_answer(tmp_path):
    m = _model(tmp_path)
    sel = m.selection("tier:named_t3:c_final:tier3")
    question = m.delete_question(sel)
    assert question.readers == ("plot p",) and question.can_rewire and "c_clean" in question.rewire_label
    assert "lose" in question.text and "step" in question.text and "Undo is possible" in question.text and not question.breaks
    before = _texts(m)
    result = m.delete_place(sel)
    assert isinstance(result, Refused) and "plot p" in result.text
    assert _texts(m) == before and not m.can_undo()
    key = m.key_after_delete(sel)
    assert key == "tier:named_t2:c_clean:tier2"
    assert isinstance(m.delete_place(sel, rewire=True), Done)
    assert _plot_from(m) == "c_clean" and "tier3" not in m.raw()["joins"]["C"] and m.selection(key).ident == "c_clean"
    assert _errors(m) == _errors(_model(tmp_path / "again"))
    assert isinstance(m.undo(), Done) and _texts(m) == before


def test_a_named_t2_that_a_named_t3_reads_is_deleted_after_a_warning_and_undo_restores_it(tmp_path):
    """Eve item 297: no refusal. The question names the T3 that reads it, what it would read, the steps lost, that the recipe then fails its check and HOME will not open it; cancel changes nothing."""
    m = _model(tmp_path)
    sel = m.selection("tier:named_t2:c_clean:tier2")
    question = m.delete_question(sel)
    assert question.can_rewire and question.readers and any("c_final" in r for r in question.readers)
    assert "would read" in question.text and "lose" in question.text and "Undo is possible" in question.text
    assert question.breaks and "fail its check" in question.text and "HOME does not open" in question.text
    before = _texts(m)
    assert isinstance(m.delete_place(sel), Refused) and _texts(m) == before and not m.can_undo()        # still needs the confirmation
    assert isinstance(m.delete_place(sel, rewire=True), Done)
    assert "c_clean" not in str(m.raw()["joins"]["C"].get("tier2", {}))
    assert _errors(m) and _errors(m) != _errors(_model(tmp_path / "again"))                              # the check line now reports what the delete made
    assert isinstance(m.undo(), Done) and _texts(m) == before
    assert _errors(m) == _errors(_model(tmp_path / "again2"))


def test_a_rename_names_the_places_that_read_the_place(tmp_path):
    m = _model(tmp_path)
    assert m.rename_readers(m.selection("tier:named_t3:c_final:tier3")) == ("plot p",)
    assert m.rename_readers(m.selection("tier:named_t2:t_clean:tier2")) == ()
