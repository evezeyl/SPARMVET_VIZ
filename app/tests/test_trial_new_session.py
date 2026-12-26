"""A step being tried when the view moves to another session (item 679: "Start a new session"): the step and its typed text are held, the trial ends with words that are true, and the step is tried again once the view is on the new session.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_new_session.py -q

# @deps
# consumes: app/handlers/trial_handlers.py, app/modules/audit_try.py, app/tests/test_trial_add_dependencies.py (the harness)
# @end_deps
"""
from shiny import reactive

from app.modules.audit_try import NEW_SESSION_STARTED, NOT_TRIED_AGAIN, TRIED_IN_NEW_SESSION
from app.modules.restore_gate import RestoreGate
from app.tests.test_trial_add_dependencies import _nodes, _out, _setup
from app.tests.test_trial_panel_dependencies import _flush, _peek

OLD_STEP = {"id": "dec0", "place": "T1:ResFinder", "type": "filter_row", "params": {}, "reason": "earlier"}


def _click_new(w, recipe="r"):
    w.live.set("session_list_choice", {"action": "new", "recipe": recipe, "at": 1})
    _flush()


def _view_moves(w, session_id):
    """What HOME's sync writes when the view is on another session: no step of the session left, no restored save; then the outcome of the new session."""
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": session_id, "audit_pipeline": [], "t3_ghost_file": None})
        w.outcome.set(("r", session_id))
    _flush()


def _on_session(monkeypatch, steps):
    outcome, recipe, gate = reactive.Value(None), reactive.Value("r"), RestoreGate()
    w = _setup(monkeypatch, steps=steps, extra_inputs=("session_list_choice",), new_session_outcome=outcome, recipe_id=lambda: recipe.get(), restore_gate=gate)
    w.outcome, w.recipe, w.gate = outcome, recipe, gate
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": "s1"})
    _flush()
    w.live.set("trial_reason_0", "poor sequencing")
    w.live.set("trial_note_0_0", "checked the run report")
    _flush()
    return w


def test_the_step_and_what_was_typed_are_tried_again_in_the_new_session(monkeypatch):
    w = _on_session(monkeypatch, [OLD_STEP])
    _click_new(w)
    assert _peek(w.trial_state) is None
    assert any(NEW_SESSION_STARTED in n for n in w.notes)
    _view_moves(w, "s2")
    record = _peek(w.trial_state)
    assert record is not None, w.notes
    assert any(TRIED_IN_NEW_SESSION in n for n in w.notes)
    assert not any("restored" in n or "applied or removed" in n for n in w.notes), w.notes
    assert "poor sequencing" in _out(w, "trial_entry_ui")
    assert "checked the run report" in _out(w, "trial_places_ui")
    assert _nodes(w) == [] and w.fake.calls == [], "nothing is added by itself"


def test_a_view_that_has_not_moved_yet_tries_nothing(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w)
    tries = len(w.fake.tries)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "active_plot_subtab": "other"})
    _flush()
    assert _peek(w.trial_state) is None and len(w.fake.tries) == tries


def test_a_click_of_another_recipes_list_leaves_the_trial(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w, recipe="another")
    assert _peek(w.trial_state) is not None and not any(NEW_SESSION_STARTED in n for n in w.notes)


def test_load_the_newest_state_keeps_the_note_typed_for_a_place(monkeypatch):
    w = _on_session(monkeypatch, [])
    w.live.set("session_load_newest", 1)
    _flush()
    assert "checked the run report" in _out(w, "trial_places_ui")


def test_a_step_that_cannot_be_tried_again_is_told_with_what_was_typed(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w)

    def gone(*args, **kwargs):
        raise ValueError("no such table")
    w.fake.try_step = gone
    _view_moves(w, "s2")
    said = [n for n in w.notes if NOT_TRIED_AGAIN in n]
    assert said and 'reason "poor sequencing"' in said[0] and '"checked the run report"' in said[0], w.notes


def _dropped_and_told(w):
    said = [n for n in w.notes if NOT_TRIED_AGAIN in n]
    assert len(said) == 1 and 'reason "poor sequencing"' in said[0] and '"checked the run report"' in said[0], w.notes
    _view_moves(w, "s9")                              # whatever session comes later does not get the step
    assert _peek(w.trial_state) is None and w.fake.calls == []


def test_a_new_session_that_is_not_made_drops_the_held_step(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w)
    with reactive.isolate():
        w.outcome.set(("r", ""))                      # the sync could not make it: the view stays on the session it was on
    _flush()
    _dropped_and_told(w)


def test_another_recipe_drops_the_held_step(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w)
    with reactive.isolate():
        w.recipe.set("another")
    _flush()
    _dropped_and_told(w)


def test_a_restore_drops_the_held_step(monkeypatch):
    w = _on_session(monkeypatch, [])
    _click_new(w)
    with reactive.isolate():
        assert w.gate.ask(lambda: None) is False      # nothing to ask: the Restore goes on
    _flush()
    _dropped_and_told(w)
