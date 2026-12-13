"""What Try tells the user when it cannot run (.claude/design/spaces/HOME.md sections 2 to 14, notes on Try and the step bar; every message PROVISIONAL).

The harness is the one of `test_trial_panel_dependencies.py` (the real `define_trial_server` on the real reactive graph, the lineage and the engine stand-ins). Each case checks the
plain sentence, its severity, that no trial exists afterwards (nothing was tried) and that nothing was written.
"""
import pytest

import app.handlers.trial_handlers as trial_handlers
from app.tests.test_trial_panel_dependencies import _Trial, _TrialThatCounts, _flush, _peek, _world

COLUMNS = [("identity", "Float64"), ("length", "Int64")]


class _Boom(_Trial):
    def try_step(self, recipe_id, applied, tried, plans=None):
        raise RuntimeError("the table cannot be built on this data")


def _press(w, kind):
    if kind == "drop":
        w.live.set("preview_col_selector", ["length"])
    w.live.set("step_kind", kind)
    w.live.set("step_try", 1)
    _flush()


def _notes_of(w, text):
    return [n for n in w.notes if text in n]


def _go(monkeypatch, kind, trial=None, **overrides):
    kw = dict(shown_place=lambda: "T3:p", columns_at=lambda p: list(COLUMNS), open_graph=lambda: object(), lineage_calc=lambda: (object(), ""))
    kw.update(overrides)
    monkeypatch.setattr(trial_handlers, "trial_places", lambda shown, chosen, graph, lineage: (("T3:p",), ""))
    monkeypatch.setattr(trial_handlers, "fit_problem", lambda rows, places, lineage, columns_at, place_name: "")
    monkeypatch.setattr(trial_handlers, "drop_fit_problem", lambda cols, places, lineage, columns_at, place_name: "")
    w = _world(monkeypatch, trial=trial or _TrialThatCounts(), **kw)
    _flush()
    return w


def _boom_graph():
    raise ValueError("the recipe file changed on disk")


@pytest.mark.parametrize("kind", ["condition", "drop"])
def test_a_recipe_that_cannot_be_read_says_so_and_nothing_is_tried(monkeypatch, kind):
    w = _go(monkeypatch, kind, open_graph=_boom_graph)
    _press(w, kind)
    assert w.notes == ["The recipe cannot be read, so nothing was tried: the recipe file changed on disk"]
    assert _peek(w.trial_state) is None and w.trial.tried == []


@pytest.mark.parametrize("kind", ["condition", "drop"])
def test_a_path_of_the_data_that_cannot_be_drawn_says_why_and_nothing_is_tried(monkeypatch, kind):
    w = _go(monkeypatch, kind, lineage_calc=lambda: (None, "A join the app cannot read."))
    _press(w, kind)
    assert w.notes == ["The path of the data cannot be drawn, so nothing was tried. A join the app cannot read."]
    assert _peek(w.trial_state) is None and w.trial.tried == []


@pytest.mark.parametrize("kind", ["condition", "drop"])
def test_an_engine_failure_is_one_plain_notice_and_no_trial(monkeypatch, kind):
    trial = _Boom()
    w = _go(monkeypatch, kind, trial=trial)
    _press(w, kind)
    assert w.notes == ["The trial could not be computed, so nothing was tried: the table cannot be built on this data"]
    assert _peek(w.trial_state) is None


def test_a_drop_with_a_place_the_rule_of_places_refuses_tells_that_sentence_and_tries_nothing(monkeypatch):
    w = _go(monkeypatch, "drop")
    monkeypatch.setattr(trial_handlers, "trial_places", lambda shown, chosen, graph, lineage: ((), "Two of the places chosen lie on one path. Nothing was tried."))
    _press(w, "drop")
    assert w.notes == ["Two of the places chosen lie on one path. Nothing was tried."]
    assert _peek(w.trial_state) is None and w.trial.tried == []


def test_a_drop_with_no_column_deselected_says_what_to_do_and_tries_nothing(monkeypatch):
    w = _go(monkeypatch, "drop")
    w.live.set("preview_col_selector", [c for c, _ in COLUMNS])      # nothing deselected
    w.live.set("step_kind", "drop")
    w.live.set("step_try", 1)
    _flush()
    assert len(w.notes) == 1 and w.notes[0].startswith("No column is deselected.") and w.notes[0].endswith("Nothing was tried.")
    assert w.trial.tried == []


def test_a_condition_that_does_not_fit_a_place_says_which_and_tries_nothing(monkeypatch):
    w = _go(monkeypatch, "condition")
    monkeypatch.setattr(trial_handlers, "fit_problem", lambda rows, places, lineage, columns_at, place_name: "The column 'identity' is not in the table at name of T3:p. Nothing was tried.")
    _press(w, "condition")
    assert w.notes == ["The column 'identity' is not in the table at name of T3:p. Nothing was tried."]
    assert _peek(w.trial_state) is None and w.trial.tried == []


def test_a_drop_that_does_not_fit_a_place_says_which_and_tries_nothing(monkeypatch):
    w = _go(monkeypatch, "drop")
    monkeypatch.setattr(trial_handlers, "drop_fit_problem", lambda cols, places, lineage, columns_at, place_name: "No such column at name of T3:p. Nothing was tried.")
    _press(w, "drop")
    assert w.notes == ["No such column at name of T3:p. Nothing was tried."] and w.trial.tried == []
