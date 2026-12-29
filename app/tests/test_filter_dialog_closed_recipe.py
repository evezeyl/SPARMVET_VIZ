"""The filter form while the recipe cannot be opened (several sessions hold the data and none is chosen yet): one plain log line, no traceback; a fault of the code still has its traceback."""
import logging
from unittest import mock

import pytest
from shiny import reactive

import app.handlers.filter_and_audit_handlers as h
from app.modules.recipe_copy import SeveralSessions


def _signal_once(monkeypatch, error):
    """Run the real `define_filter_audit_server` with stand-ins and then its effect `_signal_dialog_table`, on a table that raises `error` when it is asked for."""
    effects = {}

    def effect(fn=None, **_):
        return (lambda f: effects.setdefault(f.__name__, f)) if fn is None else effects.setdefault(fn.__name__, fn)

    def lf(spec, tier=None):
        raise error

    monkeypatch.setattr(h.render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(h.reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(h.reactive, "Effect", effect)
    monkeypatch.setattr(h.reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(h, "bootloader", mock.MagicMock())
    h.define_filter_audit_server(
        mock.MagicMock(), lambda *a, **k: (lambda fn: fn) if not (a and callable(a[0])) else a[0], mock.MagicMock(),
        applied_filters=reactive.Value([]), _pending_filters=reactive.Value([]), home_state=reactive.Value({}),
        in_audit=lambda: False, data_view=reactive.Value("T1"), view_source_table=lambda: None, current_view_key=lambda: None,
        active_home_subtab=reactive.Value("subtab_p"), safe_input=lambda inp, key, default=None: default,
        _resolve_active_spec=lambda p: {"plot": p}, _resolve_active_lf=lf,
        _spec_discrete_axes=lambda spec: (set(), set()), _table_identity=lambda spec, tier: ("t",), chosen_recipe=lambda: None)
    with reactive.isolate():
        effects["_signal_dialog_table"]()


def test_several_sessions_and_none_chosen_is_one_plain_line(monkeypatch, caplog):
    with caplog.at_level(logging.INFO, logger=h.__name__):
        _signal_once(monkeypatch, SeveralSessions("Several sessions of the template are stored"))
    records = [r for r in caplog.records if r.name == h.__name__]
    assert records and all(r.exc_info is None and r.levelno == logging.INFO for r in records), [r.getMessage() for r in records]
    assert all("cannot be opened (SeveralSessions" in r.getMessage() for r in records)


def test_a_fault_of_the_code_still_has_its_traceback(monkeypatch, caplog):
    with caplog.at_level(logging.INFO, logger=h.__name__):
        _signal_once(monkeypatch, TypeError("a fault"))
    assert any(r.exc_info and "could not be built" in r.getMessage() for r in caplog.records if r.name == h.__name__)
