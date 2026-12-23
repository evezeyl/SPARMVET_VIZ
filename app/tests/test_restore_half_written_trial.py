"""A Restore while a trial is written at some places and pending at others asks first (D-1706, Eve 2026-12-23, FOR_EVE/QUESTIONS.md item 315).

What the design expects:
- the question is the one Discard and a new Try already ask ("N places have no step. Leave them out?"), built by the same code (`_ask_leave`), not a second copy;
- "Leave them out" ends the trial and THEN restores; "Keep going" (the cancel) restores nothing and leaves the trial as it was;
- the question appears only in the half-written state: no trial, a trial with nothing written, and a trial written everywhere are not asked, and the Restore goes on as before;
- a Restore of the session panel (a card or the list) goes through the gate; with no gate registered the Restore runs at once.

Mutation index (each seen failing): MUTATION Q1 `_ask_before_restore` always answers False (no question); MUTATION Q2 the session handler restores although the gate asked.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_half_written_trial.py -q

# @deps
# consumes: app/modules/restore_gate.py, app/handlers/trial_handlers.py, app/handlers/session_handlers.py, app/tests/test_trial_add_dependencies.py (the harness), app/tests/test_session_clicks_once.py (the harness)
# doc: .claude/knowledge/decision_ledger.md (D-1706, D-0782)
# @end_deps
"""
import asyncio
import json

from shiny import reactive

from app.modules.restore_gate import RestoreGate
from app.tests.test_session_clicks_once import KEY_A, KEY_B, SAFE, Live, _flush as _aflush
from app.tests.test_trial_add_dependencies import _click, _nodes, _setup, _flush, _peek


def test_the_gate_asks_nothing_until_a_question_is_registered_and_passes_the_answer():
    gate = RestoreGate()
    assert gate.ask(lambda: None) is False
    seen = []
    gate.register(lambda then: seen.append(then) or True)
    then = lambda: None   # noqa: E731
    assert gate.ask(then) is True and seen == [then]
    gate.register(lambda then: False)
    assert gate.ask(then) is False


def _gated(monkeypatch, **kw):
    gate = RestoreGate()
    w = _setup(monkeypatch, restore_gate=gate, **kw)
    return w, gate


def _written_one(w):
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)


def test_half_written_asks_the_same_question_and_keep_going_cancels_the_restore(monkeypatch):
    w, gate = _gated(monkeypatch)
    _written_one(w)
    w.modals.clear()
    done = []
    with reactive.isolate():
        asked = gate.ask(lambda: done.append("restored"))
    _flush()
    assert asked is True and len(w.modals) == 1 and "2 places have no step. Leave them out?" in str(w.modals[0]), "the same question as Discard"
    w.live.set("leave_pending_no", 1)
    _flush()
    assert done == [] and _peek(w.trial_state) is not None, "Keep going: nothing is restored, the trial is as it was"


def test_leave_them_out_ends_the_trial_and_then_restores_once(monkeypatch):
    w, gate = _gated(monkeypatch)
    _written_one(w)
    done = []
    with reactive.isolate():
        gate.ask(lambda: done.append(_peek(w.trial_state)))
    w.live.set("leave_pending_yes", 1)
    _flush()
    assert done == [None], "the restore ran once, after the trial had ended"
    assert len(_nodes(w)) == 1, "the place that was written stays written until the Restore replaces the steps"


def test_other_states_ask_nothing_and_the_restore_goes_on(monkeypatch):
    w, gate = _gated(monkeypatch)
    with reactive.isolate():
        assert gate.ask(lambda: None) is False, "a trial with nothing written"
    _flush()
    assert w.modals == []
    with reactive.isolate():
        w.trial_state.set(None)
    _flush()
    with reactive.isolate():
        assert gate.ask(lambda: None) is False, "no trial"
    assert w.modals == []


def test_written_everywhere_asks_nothing(monkeypatch):
    w, gate = _gated(monkeypatch)
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)
    _click(w, 1, 0)
    _click(w, 2, 0)
    assert _peek(w.trial_state) is None, "the decision is complete"
    w.modals.clear()
    with reactive.isolate():
        assert gate.ask(lambda: None) is False
    assert w.modals == []


class _StubGate:
    def __init__(self, answer):
        self.answer, self.thens = answer, []

    def ask(self, then):
        self.thens.append(then)
        return self.answer


def _restore_click(live, key):
    live.input.set(f"session_restore_{SAFE(key)}", 1)


def test_a_card_restore_waits_for_the_answer_and_runs_once_when_it_is_given(tmp_path, monkeypatch):
    """MUTATION Q2 (the handler restores although the gate asked) fails here."""
    async def scenario():
        gate = _StubGate(True)
        live = Live(tmp_path, monkeypatch, restore_gate=gate)
        await _aflush()
        _restore_click(live, KEY_A)
        live.input.set(f"session_restore_{SAFE(KEY_B)}", 0)
        await _aflush(6)
        assert len(gate.thens) == 1 and live.texts("Session restored") == [] and live.state().get("audit_pipeline", []) == [], "asked: nothing restored yet"
        gate.thens[0]()
        await _aflush(6)
        assert len(live.texts("Session restored")) == 1
        assert [n["reason"] for n in live.state()["audit_pipeline"]] == ["saved"]
    asyncio.run(scenario())


def test_a_card_restore_goes_on_at_once_when_the_gate_has_nothing_to_ask(tmp_path, monkeypatch):
    async def scenario():
        gate = _StubGate(False)
        live = Live(tmp_path, monkeypatch, restore_gate=gate)
        await _aflush()
        _restore_click(live, KEY_A)
        live.input.set(f"session_restore_{SAFE(KEY_B)}", 0)
        await _aflush(6)
        assert len(gate.thens) == 1 and len(live.texts("Session restored")) == 1
    asyncio.run(scenario())


def test_a_card_restore_that_is_refused_asks_nothing_about_the_trial(tmp_path, monkeypatch):
    """D-1706: "Leave them out" ends the trial, so a Restore that the checks refuse must not ask it."""
    async def scenario():
        gate = _StubGate(True)
        live = Live(tmp_path, monkeypatch, restore_gate=gate)
        await _aflush()
        [save] = [p for p in live.manager.folder_of(KEY_A).rglob("*.json") if p.name.startswith(("audit_", "t3_"))]
        content = json.loads(save.read_text(encoding="utf-8"))
        content["audit_steps_sha256"] = "f" * 64
        save.write_text(json.dumps(content), encoding="utf-8")
        _restore_click(live, KEY_A)
        live.input.set(f"session_restore_{SAFE(KEY_B)}", 0)
        await _aflush(6)
        assert len(live.texts("do not match their recorded checksum")) == 1, live.notes
        assert gate.thens == [] and live.texts("Session restored") == []
    asyncio.run(scenario())
