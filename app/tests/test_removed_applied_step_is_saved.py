"""Removing an applied audit step saves the session, so that a Restore no longer brings the step back (task REMOVED-APPLIED-STEP-NOT-SAVED; D-0302, D-0314, D-0680).

Before: the bin of a card only changed the state; the session file (written by Apply) still held the step, and a Restore of the latest session file put it back.
What the design expects: removing an APPLIED step writes the session as an Add writes it (`audit_session_save.save_audit_session`: a new `t3_<time>.json` with the steps that remain) and moves the count
of saves of the session (the session panel counts them: AUDIT-REMOVAL-SESSION-COUNT-1; nothing else of the state is touched, so a condition being built in the Filters panel stays); the removal needs
no reason (D-0314); with ghost save off nothing is written and the count does not move; a failed write is told in one plain line and the removal stands. A step added with "Add to audit pipeline" is removed
the same way, and what stays of the file is exactly the steps that remain, marks included. FLOW-3: there is no pending (staged) step any more, so the test of removing one is gone.

Mutation index (seen failing): MUTATION R1 `_handle_delete` does not save; MUTATION R2 the removal does not move the count of saves.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removed_applied_step_is_saved.py -q

# @deps
# consumes: app/handlers/audit_stack.py (_handle_delete), app/modules/session_manager.py (SessionManager, latest T3 ghost), app/tests/test_session_clicks_once.py (LiveInput)
# doc: .claude/knowledge/decision_ledger.md (D-0302, D-0314, D-0680)
# @end_deps
"""
import asyncio
import warnings
from types import SimpleNamespace

import pytest
from shiny import reactive, render, ui

import app.handlers.audit_stack as audit_stack
from app.modules.audit_add import stamp_added
from app.modules.session_manager import SessionManager, make_audit_step
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_clicks_once import LiveInput

RECIPE_HASH, DATA_HASH = "a" * 64, "b" * 64
KEY = "s_20261128T100215_aaaaaa"


def _node(node_id, place="T1:ResFinder"):
    return make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": 90, "na": "remove"}, reason=f"reason {node_id}", place=place, node_id=node_id)


async def _flush(times=4):
    for _ in range(times):
        await reactive.flush()


class Screen:
    def __init__(self, tmp_path, monkeypatch, ghost_save=True, writable=True, **server):
        self.notes = []
        monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
        monkeypatch.setattr(ui, "notification_show", lambda message, **kw: self.notes.append((kw.get("type"), str(message))))
        self.manager = SessionManager(tmp_path / "user")
        write_register(self.manager, KEY, data_files(tmp_path / "data"), recipe_sha=RECIPE_HASH)
        if not writable:
            self.manager.writable = False
        self.input = LiveInput()
        self.steps = [_node("a"), _node("b", "T2:ResFinder")]
        self.state = reactive.Value({"data_analysis_recipe_sha256": RECIPE_HASH, "data_batch_hash": DATA_HASH, "data_analysis_recipe_id": "tiny", "session_id": KEY,
                                     "audit_pipeline": list(self.steps), "audit_saves_count": 0})
        for node in self.steps + [_node("m1", "T1:ResFinder"), _node("m1", "T2:ResFinder")]:
            self.input.set(f"t3_delete_{node['id']}_{node['place'].replace(':', '_')}", 0)      # the bin of a card is per (decision, place): D-0780, D-0782 point 6
        bootloader = SimpleNamespace(get_automation_setting=lambda *a: ghost_save, get_location=lambda key: tmp_path / "user")
        audit_stack.define_server(self.input, lambda fn: fn, SimpleNamespace(),
                                  active_cfg=lambda: SimpleNamespace(raw_config={}),
                                  active_collection_id=lambda: "x", home_mode=reactive.Value("audit"), home_state=self.state, session_manager=self.manager,
                                  notification_log=reactive.Value([]), bootloader=bootloader, **server)

    def files(self):
        return sorted((self.manager.session_dir(KEY)).glob("audits/*/audit_*.json"))

    def latest_steps(self):
        import json
        files = self.files()
        return [n["id"] for n in json.loads(files[-1].read_text())["audit_pipeline"]] if files else None

    def committed(self):
        with reactive.isolate():
            return [n["id"] for n in self.state.get()["audit_pipeline"]]


def test_removing_an_applied_step_writes_the_session_without_it_and_a_restore_does_not_bring_it_back(tmp_path, monkeypatch):
    async def scenario():
        s = Screen(tmp_path, monkeypatch)
        await _flush()
        assert s.files() == [], "nothing was saved yet"
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        assert s.committed() == ["b"], "the removal is in the state"
        assert s.latest_steps() == ["b"], "the session file holds the steps that remain: a Restore of it does not bring 'a' back"
        s.input.set("t3_delete_b_T2_ResFinder", 1)
        await _flush()
        assert s.committed() == [] and s.latest_steps() == [], "removing the last step saves an empty list, not the old one"
    asyncio.run(scenario())


def test_a_removal_that_saves_moves_the_count_of_saves_and_touches_nothing_else_of_the_state(tmp_path, monkeypatch):
    """AUDIT-REMOVAL-SESSION-COUNT-1: the session panel counts the saves of the session from `audit_saves_count`; a removal that writes a save moves it (and so the panel is current), and the rest of the state
    (the shown place, the keys) is as it was. MUTATION R2: the removal does not move the count."""
    async def scenario():
        s = Screen(tmp_path, monkeypatch)
        with reactive.isolate():
            s.state.set({**s.state.get(), "audit_shown_place": "T1:ResFinder"})
        await _flush()
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        with reactive.isolate():
            state = s.state.get()
        assert state["audit_saves_count"] == 1 and state["audit_shown_place"] == "T1:ResFinder" and state["data_batch_hash"] == DATA_HASH
        s.input.set("t3_delete_b_T2_ResFinder", 1)
        await _flush()
        with reactive.isolate():
            assert s.state.get()["audit_saves_count"] == 2
    asyncio.run(scenario())


def test_a_decision_written_at_two_places_is_removed_one_place_at_a_time_and_the_rest_keeps_its_marks(tmp_path, monkeypatch):
    """D-0780, D-0782 point 6, D-0790: the bin of a card removes the step at THAT place; the other place of the decision keeps it (with its mark) until it is removed there."""
    async def scenario():
        s = Screen(tmp_path, monkeypatch)
        added = stamp_added([_node("m1", "T1:ResFinder")], "2026-12-01T09:00:00", "AB", ["T1:ResFinder", "T2:ResFinder"], None) + stamp_added([_node("m1", "T2:ResFinder")], "2026-12-01T09:01:00", "AB",
                                                                                                                                                 ["T1:ResFinder", "T2:ResFinder"], None)
        with reactive.isolate():
            s.state.set({**s.state.get(), "audit_pipeline": s.steps + added})
        await _flush()
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        import json
        saved = json.loads(s.files()[-1].read_text())["audit_pipeline"]
        assert [(n["id"], n["place"]) for n in saved] == [("b", "T2:ResFinder"), ("m1", "T1:ResFinder"), ("m1", "T2:ResFinder")] and [n.get("user_verified") for n in saved] == [None, True, True]
        s.input.set("t3_delete_m1_T1_ResFinder", 1)
        await _flush()
        assert [(n["id"], n["place"]) for n in json.loads(s.files()[-1].read_text())["audit_pipeline"]] == [("b", "T2:ResFinder"), ("m1", "T2:ResFinder")], \
            "ONE place was removed: the other place of the decision keeps the step (MUTATION: the removal takes every copy of the id)"
        assert any("this step until you remove it there" in m for _t, m in s.notes), "the notice says which place keeps the step"
        s.input.set("t3_delete_m1_T2_ResFinder", 1)
        await _flush()
        assert s.latest_steps() == ["b"]
    asyncio.run(scenario())


def test_a_removal_is_marked_in_the_audit_log_with_no_reason(tmp_path, monkeypatch):
    """D-0817, D-0684: a removed applied step is marked in the audit log: a short record (which step at which place, by whom), no reason asked, the step still written elsewhere named."""
    async def scenario():
        from app.modules import audit_log as L
        from app.modules.app_root import app_folder
        s = Screen(tmp_path, monkeypatch)
        await _flush()
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        log = L.AuditLog(L.log_path(app_folder(tmp_path / "user", "audit_logs"), KEY))
        records = log.read()
        removed = [r for r in records if r["event"] == L.EVENT_REMOVED]
        assert [r["event"] for r in records] == [L.EVENT_OPENED, L.EVENT_REMOVED] and len(removed) == 1
        assert removed[0]["step_id"] == "a" and removed[0]["place"] == "T1:ResFinder" and "reason" not in removed[0] and removed[0]["who"] == "not recorded"
    asyncio.run(scenario())


def test_with_ghost_save_off_nothing_is_written_and_the_removal_stands(tmp_path, monkeypatch):
    async def scenario():
        s = Screen(tmp_path, monkeypatch, ghost_save=False)
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        assert s.committed() == ["b"] and s.files() == []
        with reactive.isolate():
            assert s.state.get()["audit_saves_count"] == 0, "nothing was saved, so the count of saves did not move"
    asyncio.run(scenario())


def test_a_session_that_cannot_be_written_is_told_in_one_plain_line_and_the_removal_stands(tmp_path, monkeypatch):
    async def scenario():
        s = Screen(tmp_path, monkeypatch, writable=False)
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await _flush()
        assert s.committed() == ["b"]
        warnings = [m for t, m in s.notes if t == "warning"]
        assert len(warnings) == 1 and "not saved" in warnings[0]
    asyncio.run(scenario())


def test_a_value_from_the_page_that_is_not_a_fold_is_ignored_without_a_fault(tmp_path, monkeypatch):
    async def scenario():
        s = Screen(tmp_path, monkeypatch)
        await _flush()
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            for told in ("x", 1, {"open": True}):
                s.input.set("audit_incomplete_open", told)
                await _flush()
                s.input.set("audit_fold", told)
                await _flush()
        assert not [str(w.message) for w in seen if "audit_stack" in str(w.message) or "has no attribute" in str(w.message)]
        assert s.committed() == ["a", "b"]
    asyncio.run(scenario())
