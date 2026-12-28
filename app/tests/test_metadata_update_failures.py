"""The failure branches of the effect that applies the audit steps again after a metadata update (session_register.md slice S7; .claude/design/spaces/HOME.md section 16).

The effect is run headless: `reactive.Effect` is replaced by a collector (as `test_recipe_gate_handlers.py` does), the engine of Try is a fake that answers per step,
the user's notices are collected. What is checked is what the user is TOLD and what the state keeps (a step set aside is marked, never applied, never silently dropped).
"""
from types import SimpleNamespace

import pytest
from shiny import reactive

from app.handlers import metadata_update_handlers as handlers
from app.modules import metadata_update as mu
from utils.id_completion import METADATA_ID

NEW_SHA = "new-sha"


class FakeTrial:
    """Stands for `PlaceTrial`: `answers[node id]` is an error string, "no_effect", or (rows before, rows after)."""
    answers: dict = {}

    def __init__(self, *a, **k):
        pass

    def try_step(self, recipe_id, applied, nodes, plans):
        answer = self.answers[nodes[0]["id"]]
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, str) and answer != "no_effect":
            return SimpleNamespace(error=answer, effects=[])
        if answer == "no_effect":
            return SimpleNamespace(error=None, effects=[])
        return SimpleNamespace(error=None, effects=[SimpleNamespace(place=nodes[0]["place"], rows_before=answer[0], rows_after=answer[1])])

    def removed_ids(self, place, id_columns):
        return {"column": None, "ids": None, "distinct": None, "why": "a fake trial"}

    def discard(self):
        pass


def _node(node_id, place="T1:T", **extra):
    return {"id": node_id, "place": place, mu.MEASURED_ON: "old-sha", "rows_before": 10, "rows_after": 8, **extra}


class World:
    def __init__(self, monkeypatch, tmp_path, nodes, answers, *, save_warning=None, register_error=None, log_warning=None, stale=False, figures_now=None):
        self.told = []
        self.saved = []
        monkeypatch.setattr("app.shared.notices.ui.notification_show", lambda msg, type="message", duration=5, **kw: self.told.append((type, str(msg))))
        effects = {}
        monkeypatch.setattr(handlers.reactive, "Effect", lambda priority=0: (lambda fn: effects.setdefault(fn.__name__, fn) and fn))
        monkeypatch.setattr(handlers, "PlaceTrial", FakeTrial)
        monkeypatch.setattr(handlers, "PlaceAudit", lambda *a, **k: None)
        FakeTrial.answers = answers
        self.log_calls = []
        monkeypatch.setattr(handlers, "record_steps_reapplied", lambda *a, **k: self.log_calls.append(k) or log_warning)

        def note(session_id, version, steps):
            if register_error:
                raise register_error

        self.noted = []
        self.state = reactive.Value({"session_id": "s1", "audit_pipeline": nodes, "data_files": {METADATA_ID: {"sha256": NEW_SHA}}})
        self.report = reactive.Value(None)
        manager = SimpleNamespace(read_register=lambda sid: {"current_metadata_version": "m2"}, note_steps_reapplied=note, location_4=tmp_path,
                                  deleted=lambda sid: False, folder_away=lambda: None, changed_elsewhere=lambda sid: stale, not_loaded=lambda sid: (0, 0), replaced_by_own_import=lambda sid: False)
        monkeypatch.setattr("app.modules.changed_elsewhere.ui.modal_show", lambda m: None)
        self.retracted = []
        monkeypatch.setattr(handlers, "record_not_done", lambda *a, **k: self.retracted.append(k) or SimpleNamespace(written=True, message=None))

        def save(state):
            self.saved.append(state)
            return save_warning

        handlers.define_metadata_update_server(None, None, None, home_state=self.state, session_manager=manager, orchestrator=None, tables_dir=tmp_path,
                                               trial_root=tmp_path / "trials", recipe_id=lambda: "r", recipe_plans=lambda: None, save_session=save,
                                               notification_log=None, update_report=self.report, place_name=lambda p: f"name of {p}", figures_now=figures_now)
        self.effect = effects["_apply_steps_again_on_new_metadata"]

    def run(self):
        with reactive.isolate():
            self.effect()

    def nodes(self):
        with reactive.isolate():
            return self.state.get()["audit_pipeline"]


def test_a_step_that_cannot_run_is_set_aside_marked_saved_and_told(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a"), _node("b", "T1:M")], {"a": (10, 7), "b": "the column 'x' is not in the table"})
    w.run()
    a, b = w.nodes()
    assert mu.SET_ASIDE not in a and a[mu.REMEASURED]["rows_after"] == 7 and a[mu.MEASURED_ON] == NEW_SHA
    assert b[mu.SET_ASIDE]["reason"] == "the column 'x' is not in the table" and b[mu.SET_ASIDE]["metadata_version"] == "m2"
    assert len(w.saved) == 1, "the session is saved with the marks"
    (kind, text), = w.told
    assert kind == "warning" and "SET ASIDE (not applied)" in text and "the column 'x' is not in the table" in text and "name of T1:M" in text
    with reactive.isolate():
        assert w.report.get()["set_aside"] == 1


def test_a_step_that_the_engine_cannot_measure_at_its_place_is_set_aside_with_a_plain_reason(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": "no_effect"})
    w.run()
    assert w.nodes()[0][mu.SET_ASIDE]["reason"] == "the app could not measure this step at its place."
    assert "could not measure" in w.told[0][1] and w.told[0][0] == "warning"


def test_a_table_that_cannot_be_built_on_the_new_data_sets_the_step_aside_with_the_error_text(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": ValueError("cannot build the table")})
    w.run()
    assert w.nodes()[0][mu.SET_ASIDE]["reason"] == "cannot build the table"


def test_a_step_set_aside_before_that_runs_again_is_said_to_be_back(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a", **{mu.SET_ASIDE: {"reason": "old"}})], {"a": (10, 9)})
    w.run()
    assert mu.SET_ASIDE not in w.nodes()[0]
    kind, text = w.told[0]
    assert kind == "message" and "set aside and runs again" in text


def test_when_the_run_itself_cannot_be_made_the_steps_stay_and_the_user_is_told_once(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": (10, 7)})
    original = w.nodes()

    def boom(*a, **k):
        raise RuntimeError("engine down")

    monkeypatch.setattr(handlers.mu, "reapply", boom)
    w.run()
    w.run()
    assert w.nodes() == original and w.saved == []
    assert len(w.told) == 1, "told once for the same session, metadata and steps"
    kind, text = w.told[0]
    assert kind == "warning" and "could not be applied again" in text and "engine down" in text and "stay as they were" in text


def test_when_the_view_moves_while_the_steps_are_measured_nothing_is_written(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": (10, 7)})
    real = handlers.mu.reapply

    def moving(*a, **k):
        result = real(*a, **k)
        w.state.set({**w.state.get(), "audit_pipeline": [_node("other")]})      # another session's steps arrive during the run
        return result

    monkeypatch.setattr(handlers.mu, "reapply", moving)
    w.run()
    assert [n["id"] for n in w.nodes()] == ["other"] and w.saved == [] and w.told == []


@pytest.mark.parametrize("which", ["save", "log", "register"])
def test_a_failure_to_save_log_or_record_is_told_and_the_steps_are_applied_anyway(monkeypatch, tmp_path, which):
    kw = {"save": {"save_warning": "the session could not be saved"}, "log": {"log_warning": "the audit log could not be written"},
          "register": {"register_error": OSError("disk full")}}[which]
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": (10, 7)}, **kw)
    w.run()
    assert w.nodes()[0][mu.REMEASURED]["rows_after"] == 7, "the steps are applied again whatever fails after"
    texts = [t for _, t in w.told]
    expected = {"save": "the session could not be saved", "log": "the audit log could not be written", "register": "could not be written (the steps applied again"}[which]
    assert any(expected in t for t in texts), texts
    assert len(w.told) == 2, "the failure and the result of the update are both told"


def test_nothing_runs_when_the_steps_were_measured_on_the_metadata_now_read(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a", **{mu.MEASURED_ON: NEW_SHA})], {})
    w.run()
    assert w.told == [] and w.saved == []


def test_steps_changed_somewhere_else_are_not_applied_again_and_nothing_is_written(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": (10, 7)}, stale=True)
    before = w.nodes()
    w.run()
    assert w.nodes() == before and w.saved == [] and w.log_calls == [] and w.retracted == []


def test_a_save_refused_after_the_line_takes_the_line_back_and_keeps_the_steps(monkeypatch, tmp_path):
    w = World(monkeypatch, tmp_path, [_node("a")], {"a": (10, 7)}, save_warning=handlers.SaveRefused("changed somewhere else"))
    before = w.nodes()
    w.run()
    assert w.nodes() == before, "the page does not take what the session refused"
    assert len(w.log_calls) == 1 and [k["not_done"] for k in w.retracted] == [handlers.NOT_REAPPLIED]
