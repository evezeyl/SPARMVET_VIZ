"""The handlers of the Session panel and of the export exist only where their flag is on (ADR-071, positive inclusion): also the one-line outputs of the two panels that
`home_theater` and `id_warning_handlers` hold.

A control that is not created can still be sent by a changed page, so a module that is switched off must register no effect, output or download. The two `define_*_server`
functions (of the two modules, of the warning of the ids and of the lines beside the export buttons) are run with the flags of every shipped app features file, and every registration is written down by name. `test_every_app_features_starts.py` starts the app itself
with each file.

# @deps
# consumes: app/handlers/session_handlers.py (define_session_server), app/handlers/export_handlers.py (define_export_server), app/handlers/id_warning_handlers.py (define_server), app/handlers/home_theater.py (register_comments_lines), app/src/bootloader.py (Bootloader), config/app_features/*.yaml
# @end_deps
"""
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from shiny import reactive, render

from app.handlers import export_handlers, home_theater, id_warning_handlers, session_handlers
from app.src.bootloader import Bootloader

REPO = Path(__file__).resolve().parents[2]

# name of the app features file: (session_management_enabled, export_enabled), as the files are written
FILES = {
    "developer": (True, True),
    "qa": (True, True),
    "standalone": (True, True),
    "pipeline-exploration-advanced": (True, True),
    "pipeline-exploration-simple": (False, True),
    "pipeline-static": (False, True),
    "demo-vetinst": (False, False),
    "web-demo": (False, False),
}

# HOME's own, in every setup: the notice of a changed template and "Load the newest state" of the changed-elsewhere dialog
ALWAYS = {"_ask_new_session_on_template", "_start_new_session_on_template", "_load_newest", "_continue_own_copy_restore"}
PANEL = {"_sync_panel_inputs", "_sync_cards_shown", "session_management_ui", "session_export_active", "_handle_session_import", "_continue_from_list",
         "_handle_session_actions", "_handle_delete_one_confirmed", "_show_delete_all_confirm", "_handle_delete_all_confirmed"}
BUNDLE_IMPORT = {"_handle_bundle_import"}
IMPORT_ANSWERS = {"_handle_import_replace", "_handle_import_keep", "_handle_import_cancel"}
EXPORT = {"system_tools_ui", "_say_the_session_is_changing", "_follow_the_session_key", "_tell_the_page_its_session", "_confirm_export_inputs",
          "_remember_what_the_page_shows", "export_bundle_download"}


def _record(monkeypatch) -> set:
    """Every way the two modules register something writes the function's name into the set that is returned."""
    names: set = set()

    def keep(fn):
        names.add(fn.__name__)
        return fn

    def effect(fn=None, **_kwargs):
        return keep(fn) if fn is not None else keep

    monkeypatch.setattr(reactive, "Effect", effect)
    monkeypatch.setattr(reactive, "effect", effect)
    monkeypatch.setattr(render, "ui", effect)
    monkeypatch.setattr(render, "download", lambda *a, **k: keep)
    return names


def _session(monkeypatch, loader) -> set:
    names = _record(monkeypatch)
    monkeypatch.setattr(session_handlers, "bootloader", loader)
    session_handlers.define_session_server(MagicMock(), lambda fn: fn, MagicMock(), session_manager=MagicMock(), current_app_features=None,
                                           home_state=reactive.Value({}), chosen_recipe=lambda: "r", safe_input=lambda _i, _k, default: default)
    return names


def _export(monkeypatch, loader) -> set:
    names = _record(monkeypatch)
    export_handlers.define_export_server(MagicMock(), lambda fn: fn, MagicMock(), bootloader=loader, orchestrator=MagicMock(), viz_factory=MagicMock(),
                                         current_app_features=None, active_cfg=MagicMock(), tier1_anchor=MagicMock(), home_state=reactive.Value({}),
                                         chosen_recipe=lambda: "r", safe_input=lambda _i, _k, default: default)
    return names


def _panel_lines(monkeypatch, loader) -> set:
    """The lines of the two panels that other modules hold: the comments lines of HOME and the warning of the ids (HOME's own, its export line)."""
    names = _record(monkeypatch)
    home_theater.register_comments_lines(lambda fn: fn, loader, lambda: None)
    id_warning_handlers.define_server(MagicMock(), lambda fn: fn, MagicMock(), bootloader=loader, chosen_recipe=lambda: "r", safe_input=lambda _i, _k, default: default,
                                      id_run_state=reactive.Value(None))
    return names


# the warning of HOME and its three clicks exist in every setup
ID_WARNING = {"id_warning_ui", "_on_read", "_on_show", "_on_hide"}


def _expected_lines(panel: bool, export: bool) -> set:
    return ID_WARNING | ({"session_comments_line"} if panel else set()) | ({"export_comments_line", "export_id_warning_ui"} if export else set())


def test_every_shipped_file_is_in_the_table():
    assert {p.stem for p in (REPO / "config" / "app_features").glob("*.yaml")} == set(FILES)


@pytest.mark.parametrize("name", sorted(FILES))
def test_the_session_handlers_of_each_file(monkeypatch, name):
    panel, export = FILES[name]
    loader = Bootloader(name)
    assert (loader.is_enabled("session_management_enabled"), loader.is_enabled("export_enabled")) == (panel, export)
    expected = ALWAYS | (PANEL if panel else set()) | (BUNDLE_IMPORT if export else set()) | (IMPORT_ANSWERS if panel or export else set())
    assert _session(monkeypatch, loader) == expected


@pytest.mark.parametrize("name", sorted(FILES))
def test_the_export_handlers_of_each_file(monkeypatch, name):
    loader = Bootloader(name)
    assert _export(monkeypatch, loader) == (EXPORT if FILES[name][1] else set())


@pytest.mark.parametrize("name", sorted(FILES))
def test_the_lines_of_the_panels_of_each_file(monkeypatch, name):
    assert _panel_lines(monkeypatch, Bootloader(name)) == _expected_lines(*FILES[name])


@pytest.mark.parametrize("flags", [(), ("session_management_enabled",), ("export_enabled",)])
def test_each_flag_alone_and_neither(monkeypatch, flags):
    """No shipped file has sessions without export: the combinations are asked directly."""
    loader = MagicMock()
    loader.is_enabled.side_effect = lambda flag: flag in flags
    panel, export = "session_management_enabled" in flags, "export_enabled" in flags
    expected = ALWAYS | (PANEL if panel else set()) | (BUNDLE_IMPORT if export else set()) | (IMPORT_ANSWERS if flags else set())
    assert _session(monkeypatch, loader) == expected
    assert _panel_lines(monkeypatch, loader) == _expected_lines(panel, export)
