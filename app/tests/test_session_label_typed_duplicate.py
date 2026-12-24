"""A label the user types that another session has gets " (2)", and the user is told (D-1764).

The handler is run without a browser with a real `SessionManager` on a scratch folder (the `Screen` of
`test_session_errors_visible.py`).

"Another session" is any session of the sessions folder, of any recipe, as for the labels the app makes itself (D-1709).
"""
from shiny import ui

from app.tests.register_seed import write_register
from app.tests.test_session_errors_visible import KEY, LABEL, Screen

OTHER = "s_20261128T100216_bbbbbb"
THIRD = "s_20261128T100217_cccccc"
OTHER_LABEL, THIRD_LABEL = f"session_label_input_{OTHER}", f"session_label_input_{THIRD}"


def _screen(tmp_path, monkeypatch, typed):
    screen = Screen(tmp_path, monkeypatch, typed)
    screen.boxes = []
    monkeypatch.setattr(ui, "update_text", lambda input_id, **kw: screen.boxes.append((input_id, kw.get("value"))))
    write_register(screen.manager, OTHER, screen.files)
    write_register(screen.manager, THIRD, screen.files)
    for key in (KEY, OTHER, THIRD):
        screen.manager.set_session_label(key, "")
    return screen


def test_a_typed_label_that_another_session_has_is_numbered_and_told(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: "My run"})
    screen.manager.set_session_label(OTHER, "My run")
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "My run (2)"
    assert screen.manager.get_session_label(OTHER) == "My run", "the other session is not renamed"
    assert screen.texts() == ["Name saved as 'My run (2)': another session has this name."], screen.notes
    assert screen.boxes == [(LABEL, "My run (2)")], "the box shows the name that was saved"


def test_the_third_session_with_a_name_gets_3(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: "My run"})
    screen.manager.set_session_label(OTHER, "My run")
    screen.manager.set_session_label(THIRD, "My run (2)")
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "My run (3)"


def test_the_same_box_is_not_saved_or_told_twice_and_the_shown_name_stays(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: "My run"})
    screen.manager.set_session_label(OTHER, "My run")
    screen.run("_handle_session_actions")
    screen.run("_handle_session_actions")      # a re-run before the page has the new value of the box
    assert len(screen.notes) == 1, screen.notes
    screen.input.values[LABEL] = "My run (2)"      # the page now shows the saved name
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "My run (2)" and len(screen.notes) == 1, screen.notes
    screen.input.values[LABEL] = "My run"      # typed again: told again, the box corrected again
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "My run (2)"
    assert len(screen.notes) == 2 and screen.boxes[-1] == (LABEL, "My run (2)"), (screen.notes, screen.boxes)


def test_two_equal_labels_that_are_already_stored_are_not_renamed_by_themselves(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: "My run", OTHER_LABEL: "My run"})
    from app.modules import session_register as sr
    for key in (KEY, OTHER):
        sr.update_register(screen.manager.root / key, lambda reg: reg.__setitem__("label", "My run"))
    screen.run("_handle_session_actions")
    assert [screen.manager.get_session_label(k) for k in (KEY, OTHER)] == ["My run", "My run"]
    assert screen.notes == [] and screen.boxes == []


def test_an_empty_label_stays_empty_and_is_not_numbered(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: ""})
    screen.manager.set_session_label(KEY, "old")
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "" and screen.texts() == ["Name removed."], screen.notes


def test_a_name_of_its_own_is_saved_as_typed(tmp_path, monkeypatch):
    screen = _screen(tmp_path, monkeypatch, {LABEL: "run one"})
    screen.run("_handle_session_actions")
    assert screen.manager.get_session_label(KEY) == "run one" and screen.texts() == ["Name saved."] and screen.boxes == []
