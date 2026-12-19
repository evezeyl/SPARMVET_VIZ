"""A control that reports its value does not bring back the OLD value of another control (AUDIT-PANEL-STALL-1).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_mode_control_stale_input.py -q

# @deps
# consumes: app/handlers/home_theater.py (effects `_track_mode_input`, `_track_data_view_input`, `_track_source_table_input`, `_track_compare_input`, `_open_audit_mode_after_restore`, `_drive_right_panel`), app/tests/home_harness.py
# doc: .claude/rules/ui_implementation_contract.md#14
# @end_deps

What a person saw: she continues a saved session with audit steps, HOME opens Audit mode, and the right panel stays empty for ever. After a Restore the server sets the mode to Audit and
draws the controls again; the page answers with one message per group of controls, and "Table to view" came before the mode. One effect copied all the controls at once, so that first message
also copied the old mode (Exploration): the panel was closed and opened again before the browser had drawn it once, the side panel then never ends its opening, its content stays hidden and
Shiny draws no hidden output.

The effects run here as REAL reactive effects, with inputs that are reactive values, so that what is tested is which input runs which effect.
"""
import asyncio

import pytest
from shiny import reactive, ui

from app.tests.home_harness import Home, ViewWorld

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
_REAL_EFFECT = reactive.effect      # the harness replaces `reactive.Effect` while it registers HOME
STEP = {"id": "a1", "node_type": "filter_row", "place": "T3:p_join", "reason": "seeded", "params": {"column": "score", "op": "ge", "value": 3, "na": "remove"}}


class _Inputs:
    """The inputs of the page: one reactive value each, None until the page reports it (as an input that is not on the page)."""

    def __init__(self, **first):
        self._values = {}
        for key, value in first.items():
            self._of(key).set(value)

    def _of(self, key):
        return self._values.setdefault(key, reactive.Value(None))

    def get(self, key, default=None):
        value = self._of(key).get()
        return default if value is None else value

    def report(self, **sent):
        """One message of the page, then the flush that follows it."""
        with reactive.isolate():
            for key, value in sent.items():
                self._of(key).set(value)
        asyncio.run(reactive.flush())


class _Page:
    def __init__(self, home, panel):
        self.home, self.inputs, self.panel = home, home.inputs, panel

    def restore(self):
        """What a Restore of a session with one audit step writes into HOME's state."""
        with reactive.isolate():
            self.home.home_state.set({"t3_ghost_file": "save_1.json", "audit_pipeline": [STEP]})
        asyncio.run(reactive.flush())

    def now(self, value):
        with reactive.isolate():
            return value.get()


@pytest.fixture
def view(tmp_path, monkeypatch):
    with reactive.isolate():
        home = Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT)
        home.inputs = _Inputs(home_mode="exploration")
    home.bootloader.get_sidebar_config.return_value.visible = True
    panel = []
    monkeypatch.setattr(ui, "update_sidebar", lambda id, show=None, **kw: panel.append("open" if show else "close"))
    monkeypatch.setattr(ui, "update_radio_buttons", lambda *a, **kw: None)
    copies = [name for name in home.effects if name.startswith("_track_") and name.endswith(("_input", "_inputs"))]
    assert copies, "HOME has no effect that copies its controls: this test looks at nothing"
    running = [_REAL_EFFECT(home.effects[name], session=None) for name in [*copies, "_open_audit_mode_after_restore", "_drive_right_panel"]]
    asyncio.run(reactive.flush())
    assert panel == ["close"]
    yield _Page(home, panel)
    for effect in running:
        effect.destroy()


@pytest.mark.parametrize("first", [{"data_view": "T1"}, {"source_table": "M"}, {"audit_compare": True}])
def test_after_a_restore_another_control_that_answers_first_does_not_put_the_old_mode_back(view, first):
    view.restore()
    assert view.now(view.home.mode) == "audit" and view.panel == ["close", "open"]
    view.inputs.report(**first)                      # the page's mode is still the old one on the server: its own message comes next
    assert view.now(view.home.mode) == "audit", "the old value of the mode control was copied because another control reported"
    view.inputs.report(home_mode="audit")
    assert view.now(view.home.mode) == "audit"
    assert view.panel == ["close", "open"], "the right panel was closed and opened again within one Restore"


def test_each_control_is_still_copied_when_the_user_moves_it(view):
    view.inputs.report(data_view="T1")
    view.inputs.report(source_table="M")
    assert view.now(view.home.view) == "T1" and view.now(view.home.source) == "M"
    view.inputs.report(home_mode="audit")
    view.inputs.report(home_mode="exploration")
    assert view.now(view.home.mode) == "exploration" and view.panel == ["close", "open", "close"]
    assert view.now(view.home.view) == "T1", "a change of the mode leaves the other choices alone"


def test_a_value_set_by_the_server_stays_when_the_mode_control_reports(view):
    view.inputs.report(data_view="T1")
    with reactive.isolate():
        view.home.view.set("T3")                     # the server moves the choice; the page's radio still says T1
    view.inputs.report(home_mode="audit")
    assert view.now(view.home.view) == "T3"


def test_a_word_that_is_no_mode_and_no_table_changes_nothing(view):
    view.inputs.report(home_mode="nonsense", data_view="T9", source_table="")
    assert view.now(view.home.mode) == "exploration" and view.now(view.home.view) == "T3" and view.now(view.home.source) is None
