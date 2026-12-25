"""A part of the app that is switched off is not registered on the server, not only hidden (ADR-071; docs: security): Gallery, the audit stack,
BLUEPRINT, TEST_LAB.

The real `server()` runs with a bootloader whose flags the test sets; every registration is a recorder, and nothing that reads or writes the user's
folders is started.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_switched_off_spaces_not_registered.py -q
"""
import importlib
from unittest.mock import MagicMock

import pytest

import app.src.server as server_module
from app.modules.session_manager import SessionImportLimits
from utils import size_limits

# flag -> the registrations it switches: (module, the name `server()` calls)
REGISTRATIONS = {
    "gallery_enabled": [("app.handlers.gallery_handlers", "define_server")],
    "t3_sandbox_enabled": [("app.handlers.audit_stack", "define_server")],
    "blueprint_enabled": [("app.blueprint.screen", "blueprint_server")],
    "test_lab_enabled": [("app.handlers.test_lab_handlers", "define_server"), ("app.testlab.screen", "testlab_server")],
}
ALWAYS = [("app.handlers.recipe_run_handlers", "define_server"), ("app.handlers.session_list_handlers", "define_server"),
          ("app.handlers.template_notice_handlers", "define_server"), ("app.handlers.example_data_handlers", "define_server"),
          ("app.handlers.pipeline_data_handlers", "define_server"), ("app.handlers.home_theater", "define_server")]
ALL_ON = tuple(REGISTRATIONS)


def _registered(monkeypatch, on):
    called = []
    for module_name, name in [r for rs in REGISTRATIONS.values() for r in rs] + ALWAYS:
        monkeypatch.setattr(importlib.import_module(module_name), name, lambda *a, _r=(module_name, name), **k: called.append(_r))
    bootloader = MagicMock()
    bootloader.is_enabled.side_effect = lambda flag: flag in on
    bootloader.deployment_config = {}
    bootloader.get_session_import_limits.return_value = SessionImportLimits.default()      # server() compares its number with BLUEPRINT's limit
    bootloader.get_size_limits.return_value = size_limits.SizeLimits(max_step_rows=7)
    for name, value in [("bootloader", bootloader), ("_define_recipe_gate_server", MagicMock()), ("AppFeaturesValidator", MagicMock()), ("SidebarValidator", MagicMock()),
                        ("exit_if_errors", MagicMock()), ("DataOrchestrator", MagicMock()), ("SessionManager", MagicMock(**{"return_value.start_warning.return_value": None})),
                        ("CopyOpener", MagicMock()), ("PlotEngines", MagicMock()), ("TestLabStudio", MagicMock())]:
        monkeypatch.setattr(server_module, name, value)
    monkeypatch.setattr(importlib.import_module("app.blueprint.settings"), "BlueprintSettings", MagicMock())
    monkeypatch.setattr(importlib.import_module("app.blueprint.helper_tab"), "HelperPanel", MagicMock())
    monkeypatch.setattr(importlib.import_module("app.testlab.settings"), "TestLabSettings", MagicMock())
    monkeypatch.setattr(importlib.import_module("app.modules.testlab_work"), "settings_values", lambda *a: {})
    server_module.server(MagicMock(), MagicMock(), MagicMock())
    assert set(ALWAYS) <= set(called)                     # the server ran to its end
    assert size_limits.current() == size_limits.SizeLimits(max_step_rows=7)      # the deployment's numbers are handed to the libraries
    return set(called) - set(ALWAYS)


@pytest.mark.parametrize("off", [None, *REGISTRATIONS])
def test_a_switched_off_part_is_not_registered(monkeypatch, off):
    on = tuple(f for f in ALL_ON if f != off)
    assert _registered(monkeypatch, on) == {r for flag in on for r in REGISTRATIONS[flag]}


def test_with_everything_off_none_is_registered(monkeypatch):
    assert _registered(monkeypatch, ()) == set()
