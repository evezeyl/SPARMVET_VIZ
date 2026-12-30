"""The notice under the Filters buttons in Exploration names no function the setup lacks (D-1263): two texts, chosen by whether the setup has Audit mode (`t3_sandbox_enabled`),
whatever the upload switches say. In Audit mode the panel keeps its own line. No second notice stands above the form.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_panel_line.py -q
MUTATION M1: the second sentence follows `metadata_ingestion_enabled` -> the two mixed cases fail. M2: the notice is shown in Audit mode too -> the Audit case fails.
"""
from types import SimpleNamespace

import pytest
from shiny import reactive, render

import app.handlers.filter_and_audit_handlers as handlers

LIVE, AUDIT, META = "interactivity_enabled", "t3_sandbox_enabled", "metadata_ingestion_enabled"


class _Anything:
    def __getattr__(self, name):
        return lambda *a, **k: None


PLAIN = ("Filters here change the table you are looking at. They are not saved and never exported. The plot is the Result and does not change.")
WITH_AUDIT = PLAIN + " To change a plot, use Audit mode."


def _panel(monkeypatch, flags, audit_open):
    functions = {}
    monkeypatch.setattr(render, "ui", lambda fn: functions.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda *a, **k: a[0] if a else (lambda fn: fn))
    monkeypatch.setattr(reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: flag in flags, get_default_data_analysis_recipe=lambda: "r"))
    handlers.define_filter_audit_server(
        _Anything(), lambda fn: fn, _Anything(), applied_filters=reactive.Value([]), _pending_filters=reactive.Value([]), home_state=None, in_audit=lambda: audit_open,
        data_view=reactive.Value("T1"), view_source_table=lambda: None, current_view_key=lambda: None, active_home_subtab=reactive.Value(""), chosen_recipe=lambda: "r", safe_input=lambda i, k, d: d,
        _resolve_active_spec=lambda: None, _resolve_active_lf=lambda: None, _spec_discrete_axes=lambda spec: [], _table_identity=lambda: None)
    with reactive.isolate():
        return str(functions["filter_controls_ui"]()), str(functions["sidebar_filters"]())


@pytest.mark.parametrize("flags, text", [
    ((LIVE,), PLAIN),
    ((LIVE, META), PLAIN),
    ((LIVE, AUDIT), WITH_AUDIT),
    ((LIVE, AUDIT, META), WITH_AUDIT),
])
def test_the_notice_under_the_buttons_names_no_function_the_setup_lacks(monkeypatch, flags, text):
    controls, shell = _panel(monkeypatch, flags, audit_open=False)
    assert text in controls
    assert ("Audit mode" in controls) is (AUDIT in flags)
    assert "Exploration only" not in shell and "not saved" not in shell       # one notice, under the buttons


def test_the_exploration_notice_is_not_shown_in_audit_mode(monkeypatch):
    controls, _ = _panel(monkeypatch, (LIVE, AUDIT), audit_open=True)
    assert PLAIN not in controls and "Audit: build the condition here" in controls
