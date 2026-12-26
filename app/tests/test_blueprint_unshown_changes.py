"""A control of BLUEPRINT that writes never takes back or writes over a change it did not show (another window on the same draft): the recipe text, Undo, Redo, the upload
of a data file, the delete of a named place and "I checked it". Two `ScreenModel` of one draft stand for two windows.

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/used_lists.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from pathlib import Path

import pytest

from app.blueprint import used_lists, words
from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.tests.test_blueprint_used_lists import _raise_limit, model  # noqa: F401 - `model` is a fixture
from blueprint_arch.draft_session import DraftSession


def _other(model):
    """A second window on the same draft."""
    return ScreenModel(DraftSession(model.session.folder, data_folders=model.session.data_folders), model.settings)


@pytest.fixture()
def text_model(model):  # noqa: F811
    settings = BlueprintSettings(folder=model.settings.folder, edit_text_enabled=True)
    return ScreenModel(model.session, settings)


def _main(model):
    name = f"{model.session.recipe_id}.yaml"
    return name, dict(model.files())[name]


def test_apply_this_text_does_not_replace_a_file_that_changed_since_it_was_shown(text_model):
    a = text_model
    name, shown = _main(a)
    b = _other(a)
    assert isinstance(b.replace_file(name, shown + "# from window B\n", shown), Done)
    result = a.replace_file(name, shown + "# from window A\n", shown)
    assert isinstance(result, Refused) and result.text == words.TEXT_CHANGED
    assert _main(a)[1] == shown + "# from window B\n"
    now = _main(a)[1]
    assert isinstance(a.replace_file(name, now + "# from window A\n", now), Done), "after the file was shown again it is applied"


def test_undo_and_redo_do_not_take_back_a_change_the_button_did_not_show(text_model):
    a = text_model
    name, shown = _main(a)
    a.replace_file(name, shown + "# one\n", shown)
    seen = a.history()
    b = _other(a)
    now = _main(b)[1]
    b.replace_file(name, now + "# from window B\n", now)
    result = a.undo(seen)
    assert isinstance(result, Refused) and result.text == CHANGED_MEANWHILE and _main(a)[1].endswith("# from window B\n")
    assert isinstance(a.undo(a.history()), Done)
    seen = a.history()
    assert isinstance(b.redo(), Done) and isinstance(b.undo(), Done)
    text = _main(a)[1]
    result = a.redo(seen)
    assert isinstance(result, Refused) and result.text == CHANGED_MEANWHILE and _main(a)[1] == text
    assert isinstance(a.redo(a.history()), Done)


def test_a_data_file_listed_by_another_window_is_not_replaced(model):  # noqa: F811
    a = model
    table = next(iter(a.raw()["data_schemas"]))
    seen = a.listed_data(table)
    b = _other(a)
    assert isinstance(b.add_data_file(table, "theirs.tsv", b"a\tb\n1\t2\n", b.listed_data(table)), Done)
    theirs = a.listed_data(table)
    assert theirs.endswith("theirs.tsv") and theirs != seen
    result = a.add_data_file(table, "mine.tsv", b"a\tb\n3\t4\n", seen)
    assert isinstance(result, Refused) and result.text == CHANGED_MEANWHILE and a.listed_data(table) == theirs
    assert not (a.session.recipe_folder / "data" / "mine.tsv").exists()
    assert isinstance(a.add_data_file(table, "mine.tsv", b"a\tb\n3\t4\n", theirs), Done)


def _named_place(model):
    for key in (n.key for n in model.tree()):
        sel = model.selection(key)
        if sel is not None and model.is_named_place(sel) and model.delete_question(sel) is not None and model.steps(sel):
            return sel
    raise AssertionError("the demo recipe has no named place")


def test_a_named_place_changed_by_another_window_is_not_deleted(model):  # noqa: F811
    a = model
    sel = _named_place(a)
    seen = a.delete_drawn(sel)
    b = _other(a)
    assert isinstance(b.delete_step(b.selection(sel.key), 0), Done)
    result = a.delete_place(sel, rewire=True, drawn=seen)
    assert isinstance(result, Refused) and result.text == CHANGED_MEANWHILE
    a.session.reread()
    assert a.selection(sel.key) is not None, "the place is still there"
    assert isinstance(a.delete_place(a.selection(sel.key), rewire=True, drawn=a.delete_drawn(a.selection(sel.key))), Done)


def test_i_checked_it_does_not_mark_a_recipe_the_window_did_not_show(model):  # noqa: F811
    a = model
    _raise_limit(a)
    seen = used_lists.checked_drawn(a)
    b = _other(a)
    b.session.undo()
    _raise_limit(b)
    b.session.undo()
    assert not used_lists.guide_checked(a, seen)
    assert not (a.session.folder / used_lists.STATE_FILE).exists()
    assert used_lists.guide_checked(a, used_lists.checked_drawn(a))
