"""The open session is deleted while earlier sessions of the template are stored, and what HOME says at "Continue" on the example data (COPIED-NOTICE).

What the design expects:
- the choice "Start a new session" (D-1059, PROVISIONAL) is over once the session it made is deleted: HOME lists the sessions of the template again (D-1058); the deletion of another
  session changes nothing;
- "The example data was copied into this session" is said only when HOME's sync opens or makes a session for these files: not when several stored sessions hold them (D-1339), nor when
  the one that holds them cannot be opened. The files that could not be imported are still named.

MUTATIONS: `forget_runs_of` leaves the choice -> the first test fails; the handler always says the copy sentence -> the "no session" tests fail;
`forget_runs_of` keeps the wish for a new session -> the "lacks tables" test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_deleted_session_list_and_words.py -q
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from shiny import reactive

from app.handlers import example_data_handlers as handlers
from app.modules import example_data_use as edu
from app.modules import recipe_copy as rc
from app.modules import session_choice as sc
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_new_session_same_data import two  # noqa: F401 - a fixture
from app.tests.test_template_notice import DEMO, ROOT
from utils.table_keys import clear_data_analysis_recipe_cache

SENTENCE = "copied into this session"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _on_the_new_session(two):  # noqa: F811
    """The view of the fixture after the user's "Start a new session" made B: the choice stays while the template stays chosen."""
    two.view.choose_new_session(DEMO)
    two.view.new_session_complete(DEMO)
    two.view.use_session(DEMO, two.b)


def _delete(two, sid):  # noqa: F811
    """What the Session panel does at "Delete" (`session_handlers`)."""
    folder = two.manager.folder_of(sid)
    two.manager.delete_session(sid)
    two.view.forget_runs_of([sid])
    two.view.forget_copies_in([folder])


def test_after_the_open_new_session_is_deleted_the_earlier_sessions_are_listed(two):  # noqa: F811
    _on_the_new_session(two)
    _delete(two, two.b)
    assert not two.view.session_files(DEMO)
    rows, _ = sc.pending(two.manager, two.view, DEMO)
    assert [r.session_id for r in rows] == [two.a]
    assert not two.view.new_session_chosen(DEMO) and not two.view.wants_new_session(DEMO)


def test_the_deletion_of_another_session_leaves_the_choice_of_a_new_one(two):  # noqa: F811
    _on_the_new_session(two)
    _delete(two, two.a)
    assert two.view.new_session_chosen(DEMO) and two.view.session_of(DEMO) == two.b


def test_deleting_a_new_session_that_lacks_tables_ends_the_wish_for_a_new_one(two):  # noqa: F811
    two.view.choose_new_session(DEMO)
    two.view.use_session(DEMO, two.b)      # not every table has its file yet: the new session is not complete
    assert two.view.wants_new_session(DEMO)
    _delete(two, two.b)
    assert not two.view.wants_new_session(DEMO) and not two.view.new_session_chosen(DEMO)


# -- the sentence at "Continue" ---------------------------------------------------------------------------------------------------

def _fresh_view(two):  # noqa: F811
    """A new page on the template: no file yet, so HOME asks the example-data question."""
    view = DataOrchestrator(two.recipes, copy_opener=rc.CopyOpener(two.manager), intake_dir=two.manager.new_intake_dir(), example_base=ROOT)
    assert view.example_offer(DEMO)
    return view


def _continue(monkeypatch, two, view, takes: bool = True) -> list:  # noqa: F811
    """The handler's answer to "Continue"; returns the lines it says."""
    functions, said = {}, []
    monkeypatch.setattr(reactive, "Effect", lambda *a, **k: (lambda fn: functions.setdefault(fn.__name__, fn)) if not a else functions.setdefault(a[0].__name__, a[0]))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(handlers, "make_notifier", lambda *a: lambda text, **kwargs: said.append(text))
    trigger = SimpleNamespace(get=lambda: 0, set=lambda value: None)
    handlers.define_server(SimpleNamespace(), lambda fn: fn, None, bootloader=None, orchestrator=view, chosen_recipe=lambda: DEMO, session_manager=two.manager,
                           safe_input=lambda i, key, default: {"recipe": DEMO, "answer": "continue", "at": 1} if key == handlers.ANSWER_ID else default,
                           data_refresh_trigger=trigger, recipe_run_version=trigger)
    functions["_answer"]()
    assert bool(view.session_files(DEMO)) == takes
    return said


def test_no_copy_into_a_session_is_said_when_several_sessions_hold_the_data(two, monkeypatch):  # noqa: F811
    assert not any(SENTENCE in line for line in _continue(monkeypatch, two, _fresh_view(two)))


def test_it_is_said_when_one_session_holds_the_data_and_when_none_does(two, monkeypatch):  # noqa: F811
    two.manager.delete_session(two.b)
    assert any(SENTENCE in line for line in _continue(monkeypatch, two, _fresh_view(two)))
    two.manager.delete_session(two.a)
    assert any(SENTENCE in line for line in _continue(monkeypatch, two, _fresh_view(two)))


def test_it_is_said_when_the_user_asked_for_a_new_session(two, monkeypatch):  # noqa: F811
    view = _fresh_view(two)
    view.choose_new_session(DEMO)
    assert any(SENTENCE in line for line in _continue(monkeypatch, two, view))


def test_it_is_not_said_when_the_one_session_of_the_data_cannot_be_opened(two, monkeypatch):  # noqa: F811
    two.manager.delete_session(two.b)
    monkeypatch.setattr(two.manager, "version_refusal_of", lambda register: "made with another version")
    assert not any(SENTENCE in line for line in _continue(monkeypatch, two, _fresh_view(two)))


def test_no_copy_into_a_session_is_said_when_nothing_could_be_imported(two, monkeypatch):  # noqa: F811
    two.manager.delete_session(two.a)
    two.manager.delete_session(two.b)
    monkeypatch.setattr(edu, "take_example_data", lambda orchestrator, recipe_id: edu.ExampleTaken(problems=(), not_imported={"T": "it is not there"}))
    said = _continue(monkeypatch, two, _fresh_view(two), takes=False)
    assert said and "Nothing was imported for: T (it is not there)" in said[0]
    assert not any(SENTENCE in line for line in said)


def test_the_tables_with_no_file_are_named_also_when_no_session_is_opened():
    clean = edu.ExampleTaken(problems=())
    assert edu.taken_words(clean, session_opens=False) == ""
    part = edu.ExampleTaken(problems=())
    part.not_imported["T"] = "it is not there"
    words = edu.taken_words(part, session_opens=False)
    assert "Nothing was imported for: T (it is not there)" in words and SENTENCE not in words
