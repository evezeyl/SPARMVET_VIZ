"""Several stored sessions hold the data: HOME waits for the user's choice (D-1058, D-1339). While it waits nothing is copied or opened, the page says "Choose a session", and each named end
ends the wait. MUTATIONS each test was seen to fail with: the state not kept; one end not clearing it; the heading of an unusable copy; the click on a row that is gone not asked about.
"""
from __future__ import annotations

import pytest
from shiny import reactive

import app.modules.recipe_copy as rc
from app.handlers import session_handlers
from app.handlers.recipe_gate_handlers import unusable_heading, view_data_status
from app.modules import session_choice as sc
from app.modules import session_register as sr
from app.modules.session_manager import identical_words
from app.tests.test_new_session_same_data import two  # noqa: F401 - a fixture
from app.tests.test_session_flat_copy import DEMO, _edit_template, _view
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def waiting(two, monkeypatch):  # noqa: F811
    """A view that reads the data two sessions hold and was asked for its recipe once; `asked` counts every making of a copy from then on."""
    view = _view(two.recipes, two.manager)
    view.set_recipe_run(DEMO, None)
    asked: list = []
    real = rc.import_template
    monkeypatch.setattr(rc, "import_template", lambda *a, **k: (asked.append(1), real(*a, **k))[1])
    with pytest.raises(rc.SeveralSessions):
        view.recipe_file(DEMO)
    assert asked == [1] and view.awaiting_choice(DEMO)
    two.view, two.asked = view, asked
    return two


def test_while_it_waits_nothing_is_copied_or_opened(waiting):
    for ask in (waiting.view.recipe_file, waiting.view.recipe_run, waiting.view.run_path, waiting.view.recipe_file):
        with pytest.raises(rc.SeveralSessions, match="Several sessions of the template"):
            ask(DEMO)
    assert waiting.asked == [1] and waiting.view.held_run(DEMO) is None


def _continue(w):
    w.view.use_session(DEMO, w.a)


def _new_session(w):
    w.view.choose_new_session(DEMO)


def _delete(w):
    w.manager.delete_session(w.b)
    assert w.view.forget_runs_of([w.b]) == [DEMO], "the caller is told to draw again"


def _a_run_is_set(w):      # the Restore of a session, an imported zip
    w.view.set_recipe_run(DEMO, None)


def _other_data(w):
    w.view.set_session_files(DEMO, None)


def _import(w):
    w.view.end_choice_wait()


def _another_recipe(w):
    w.view.forget_chosen(keep="another")


def _changed_template(w):
    _edit_template(w.recipes / f"{DEMO}.yaml")


@pytest.mark.parametrize("end", [_continue, _new_session, _delete, _a_run_is_set, _other_data, _import, _another_recipe, _changed_template])
def test_each_named_end_ends_the_wait(waiting, end):
    end(waiting)
    assert waiting.view.awaiting_choice(DEMO) is None


def test_back_on_the_recipe_the_app_asks_again(waiting):
    waiting.view.forget_chosen(keep="another")
    waiting.view.forget_chosen(keep=DEMO)
    with pytest.raises(rc.SeveralSessions):
        waiting.view.recipe_file(DEMO)
    assert waiting.asked == [1, 1] and waiting.view.awaiting_choice(DEMO)


def test_the_same_data_again_does_not_end_the_wait(waiting):
    waiting.view.set_session_files(DEMO, waiting.view.session_files(DEMO))
    assert waiting.view.awaiting_choice(DEMO)


class _Booted:
    available_data_analysis_recipes = {DEMO: "x.yaml"}

    def is_enabled(self, flag):
        return True

    def copy_gate(self, path):
        return []


def test_the_page_says_choose_a_session_and_not_that_something_cannot_be_used(waiting):
    status = view_data_status(_Booted(), waiting.view, DEMO)
    assert not status.usable and status.other == (sc.CHOOSE_TEXT,)
    assert unusable_heading(status.other) == "Choose a session"
    assert sc.CHOOSE_TEXT == ("Several stored sessions hold this data. Continue one in the list, or start a new one. The app does not choose between them.")
    assert waiting.asked == [1]


def _rows(*entries):
    """(id, label, steps) -> entries as `list_all_sessions` gives them."""
    return [{"session_id": sid, "label": label, "data_analysis_recipe_id": DEMO, "main_data_hash": "h", "steps_hash": steps} for sid, label, steps in entries]


def test_the_sentence_names_identical_sessions_group_by_group():
    words = "Identical (same recipe, data and audit steps): "
    assert identical_words(_rows(("s1", "One", "x"), ("s2", "Two", "y"))) == ""
    assert identical_words(_rows(("s1", "One", "x"), ("s2", "Two", "x"), ("s3", "Three", "y"))) == words + "One and Two."
    assert identical_words(_rows(("s1", "One", "x"), ("s2", "Two", "y"), ("s3", "Three", "x"), ("s4", "", "y"))) == words + "One and Three; Two and s4."
    assert identical_words(_rows(("s1", "Same", "x"), ("s2", "Same", "x"))) == words + "Same (id s1) and Same (id s2)."


def test_the_page_names_the_identical_sessions_and_only_when_there_are(waiting):
    assert view_data_status(_Booted(), waiting.view, DEMO).other == (sc.CHOOSE_TEXT,)      # one holds a step, the other none
    saved = waiting.manager.list_t3_ghosts(waiting.a)[0]
    waiting.manager.write_t3_ghost(waiting.b, saved["audit_pipeline"], {}, recipe_sha256=waiting.manager.read_register(waiting.b)["recipe_copy"]["sha256"])
    waiting.view.end_choice_wait()
    status = view_data_status(_Booted(), waiting.view, DEMO)
    labels = [waiting.manager.get_session_label(s) for s in (waiting.a, waiting.b)]
    assert status.other[0] == sc.CHOOSE_TEXT and status.other[1].startswith("Identical (same recipe, data and audit steps): ")
    assert all(label in status.other[1] for label in labels) and len(status.other) == 2
    assert view_data_status(_Booted(), waiting.view, DEMO).other == status.other, "the same while it waits"
    assert unusable_heading(status.other) == "Choose a session"


def test_a_new_name_of_a_session_asks_again(waiting, tmp_path, monkeypatch):
    from app.tests.test_session_errors_visible import LABEL, Screen
    redraw = reactive.Value(0)
    screen = Screen(tmp_path / "screen", monkeypatch, {LABEL: "a new name"}, open_recipe=DEMO, extra={"orchestrator": waiting.view, "data_refresh_trigger": redraw})
    screen.run("_handle_session_actions")
    assert waiting.view.awaiting_choice(DEMO) is None
    with reactive.isolate():
        assert redraw.get() == 1


def test_a_click_on_a_row_that_is_gone_is_told_and_the_list_is_drawn_again(waiting, tmp_path, monkeypatch):
    from app.tests.test_session_errors_visible import Screen
    click = {"action": "continue", "session": waiting.b, "recipe": DEMO, "at": 1}      # not a session of this screen's folder: deleted, by "another window"
    redraw = reactive.Value(0)
    screen = Screen(tmp_path / "screen", monkeypatch, open_recipe=DEMO, extra={"orchestrator": waiting.view, "data_refresh_trigger": redraw}, answers={"session_list_choice": click})
    screen.run("_continue_from_list")
    assert screen.texts("warning") == [sc.GONE_WORDS]
    assert waiting.view.awaiting_choice(DEMO) is None
    with reactive.isolate():
        assert redraw.get() == 1


def _file_list(view, monkeypatch) -> str:
    """What the Data Import panel lists as the files of the view (`data_import_files_ui`), as text."""
    from types import SimpleNamespace

    from shiny import render, ui

    from app.handlers import data_import_handlers as handlers
    functions: dict = {}
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(render, "ui", lambda fn: functions.setdefault(fn.__name__, fn))
    monkeypatch.setattr(ui, "notification_show", lambda *a, **k: None)
    monkeypatch.setattr(handlers, "bootloader", SimpleNamespace(get_default_data_analysis_recipe=lambda: DEMO, is_enabled=lambda flag: True))
    from app.tests.test_data_import_session import FakeInput
    handlers.define_data_import_server(FakeInput({"data_import_multi_upload": None, "data_import_apply": None, "data_import_new_session_yes": None}), lambda fn: fn, SimpleNamespace(), orchestrator=view, active_cfg=lambda: None,
                                       chosen_recipe=lambda: DEMO, safe_input=lambda i, k, d: DEMO if k == "data_analysis_recipe_id" else d)
    with reactive.isolate():
        return str(functions["data_import_files_ui"]())


def test_while_it_waits_the_data_import_panel_lists_the_loaded_files_by_name(waiting, monkeypatch):
    kept = waiting.view.session_files(DEMO)
    assert kept
    said = _file_list(waiting.view, monkeypatch)
    assert "No source files" not in said and "choose a session" not in said
    for table, f in kept.items():
        assert f"{table}: " in said and f.original_name in said


def test_while_it_waits_with_no_name_known_the_panel_says_to_choose_a_session(waiting, monkeypatch):
    monkeypatch.setattr(waiting.view, "session_files", lambda rid: {})
    said = _file_list(waiting.view, monkeypatch)
    assert "The data are loaded; choose a session to see the files." in said and "No source files" not in said


def test_one_way_to_say_who_changed_a_session():
    assert sr.by_words("AB") == " by AB"
    for nobody in (sr.WHO_NOT_RECORDED, "", None):
        assert sr.by_words(nobody) == " (who: not recorded)"


def test_the_list_is_shown_while_it_waits_also_after_a_new_session_was_asked_for_earlier(waiting):
    waiting.view.choose_new_session(DEMO)
    assert sc.pending(waiting.manager, waiting.view, DEMO) == ([], 0), "the new session being made: no list"
    waiting.view.new_session_complete(DEMO)      # made; later the view reads data that two sessions hold
    with pytest.raises(rc.SeveralSessions):
        waiting.view.recipe_file(DEMO)
    rows, _ = sc.pending(waiting.manager, waiting.view, DEMO)
    assert {row.session_id for row in rows} == {waiting.a, waiting.b}


class _NoSessionPanel(_Booted):
    def is_enabled(self, flag):
        return flag != "session_management_enabled"


def test_with_no_list_of_sessions_the_page_names_nothing_that_is_not_there(waiting):
    status = view_data_status(_NoSessionPanel(), waiting.view, DEMO)
    assert not status.usable and status.other[0] == sc.NO_LIST_TEXT == (
        "Several stored sessions hold this data. The app does not choose between them, and this app has no list of sessions to choose from. Ask the person who runs this app.")
    assert "Continue" not in status.other[0] and "start a new" not in status.other[0]
    assert unusable_heading(status.other) == "Several sessions hold this data"
