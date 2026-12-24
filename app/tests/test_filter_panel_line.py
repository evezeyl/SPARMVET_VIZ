"""The line "Exploration only" of the Filters panel belongs to a setup without Audit mode (`t3_sandbox_enabled` off), whatever the upload switches say.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_panel_line.py -q
MUTATION M1: the line depends on `metadata_ingestion_enabled` again -> the two mixed cases fail.
"""
from types import SimpleNamespace

import pytest
from shiny import reactive, render

import app.handlers.filter_and_audit_handlers as handlers

LIVE, AUDIT, META = "interactivity_enabled", "t3_sandbox_enabled", "metadata_ingestion_enabled"


class _Anything:
    def __getattr__(self, name):
        return lambda *a, **k: None


@pytest.mark.parametrize("flags, shown", [
    ((LIVE,), True),
    ((LIVE, META), True),
    ((LIVE, AUDIT), False),
    ((LIVE, AUDIT, META), False),
])
def test_the_exploration_only_line_follows_audit_mode(monkeypatch, flags, shown):
    functions = {}
    monkeypatch.setattr(render, "ui", lambda fn: functions.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda *a, **k: a[0] if a else (lambda fn: fn))
    monkeypatch.setattr(reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: flag in flags, get_default_data_analysis_recipe=lambda: "r"))
    handlers.define_filter_audit_server(
        _Anything(), lambda fn: fn, _Anything(), applied_filters=reactive.Value([]), _pending_filters=reactive.Value([]), home_state=None, in_audit=lambda: False,
        data_view=reactive.Value("T1"), view_source_table=lambda: None, current_view_key=lambda: None, active_home_subtab=reactive.Value(""), safe_input=lambda i, k, d: d,
        _resolve_active_spec=lambda: None, _resolve_active_lf=lambda: None, _spec_discrete_axes=lambda spec: [], _table_identity=lambda: None)
    assert ("Exploration only" in str(functions["sidebar_filters"]())) is shown
