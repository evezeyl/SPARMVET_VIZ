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
from app.blueprint.typed_values import RefusedCells, TextDrafts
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


@pytest.mark.parametrize("broken", ["b: [1,\n", "\tb: 2\n"])
def test_a_text_that_does_not_read_is_refused_with_its_line_and_nothing_is_written(text_model, broken):
    a = text_model
    name, shown = _main(a)
    typed = shown + broken
    result = a.replace_file(name, typed, shown)
    assert isinstance(result, Refused) and result.text != words.TEXT_CHANGED
    lines = typed.count("\n")
    assert result.text.startswith((f"Line {lines}, ", f"Line {lines + 1}, ")), result.text
    assert "<unicode string>" not in result.text and "Nothing was changed." in result.text
    assert _main(a)[1] == shown


def test_a_refused_entry_of_a_cell_stays_until_the_saved_value_changes_or_the_place_is_left():
    cells = RefusedCells()
    assert cells.shown(("t", "c", "scale"), "2") == "2"
    cells.keep(("t", "c", "scale"), "2", "abc")
    assert cells.shown(("t", "c", "scale"), "2") == "abc"
    assert cells.shown(("t", "d", "scale"), "2") == "2" and cells.shown(("t", "c", "format"), "2") == "2", "two boxes stay apart"
    assert cells.shown(("t", "c", "scale"), "3") == "3", "written elsewhere: the saved value is shown"
    assert cells.shown(("t", "c", "scale"), "2") == "2", "and the old entry does not come back"
    cells.keep(("t", "c", "scale"), "2", "abc")
    cells.clear()
    assert cells.shown(("t", "c", "scale"), "2") == "2"


def _with_key(window, key):
    """Another window adds `key` to the main file."""
    name, shown = _main(window)
    assert isinstance(window.replace_file(name, f"{shown}\n{key}: 1\n", shown), Done)


def test_after_a_redraw_undo_takes_back_only_what_the_page_shows(text_model):
    a = text_model
    a.redrawn()
    a.raw()                                    # the page has read the recipe
    _with_key(_other(a), "from_window_b")
    seen = a.redrawn()                         # any redraw of the page, for example after "Cancel"
    assert "from_window_b" in a.raw(), "what Undo acts on is what the page shows"
    assert isinstance(a.undo(seen), Done) and "from_window_b" not in a.raw()


def test_after_a_redraw_redo_brings_back_only_what_the_page_shows(text_model):
    a = text_model
    _with_key(a, "from_window_a")
    a.redrawn()
    a.raw()
    b = _other(a)
    assert isinstance(b.undo(), Done)
    seen = a.redrawn()
    assert "from_window_a" not in a.raw(), "the page shows the other window's Undo"
    assert isinstance(a.redo(seen), Done)
    a.redrawn()
    assert "from_window_a" in a.raw()


def test_typed_recipe_text_is_kept_until_applied_or_taken_back():
    drafts = TextDrafts()
    assert drafts.shown("main", "a: 1\n") == ("a: 1\n", "a: 1\n")
    drafts.typed("main", "a: 1\n", "a: 1\nmine\n")
    assert drafts.shown("main", "a: 1\n") == ("a: 1\nmine\n", "a: 1\n")
    assert drafts.shown("main", "a: 2\n") == ("a: 1\nmine\n", "a: 1\n"), "kept, and still compared with the file it was typed over"
    assert drafts.shown("other", "b: 1\n") == ("b: 1\n", "b: 1\n"), "two files stay apart"
    drafts.forget("main")
    assert drafts.shown("main", "a: 2\n") == ("a: 2\n", "a: 2\n") and not drafts.holds("main")


@pytest.mark.parametrize("base,value", [("a: 1\n", "a: 1\n"), ("a: 1\r\n", "a: 1\n"), ("\na: 1\n", "a: 1\n")])
def test_a_box_that_reads_as_the_file_holds_nothing(base, value):
    drafts = TextDrafts()
    drafts.typed("main", base, "something else")
    drafts.typed("main", base, value)
    assert not drafts.holds("main")
