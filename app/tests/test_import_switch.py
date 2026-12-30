"""One switch per kind of import, set per setup (D-1322, D-1334; EXPORT-IMPORT-SWITCH-PER-SETUP; words PROVISIONAL).

Headless: the rule (`import_switch`), the values per app features file (a table), the handler's refusal on the server side, the panels'
controls (positive inclusion), and that the deployment can lock a switch.

MUTATION (seen failing, then restored): `_start_import` without the refusal; `import_allowed` always True; a file of the table with the
wrong value; the controls drawn without their flag.
"""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from shiny import reactive, render, ui

import app.handlers.export_handlers as export_handlers
import app.handlers.session_handlers as session_handlers
from app.modules.import_switch import IMPORT_KINDS, import_allowed, import_refusal
from app.modules.session_manager import SessionImportLimits
from app.tests.test_session_clicks_once import LiveInput
from app.tests.test_session_panel_dependencies import _flush

REPO = Path(__file__).resolve().parents[2]
FLAGS = ("bundle_import_enabled", "session_zip_import_enabled")

# D-1334: static setups cannot import; web-demo, demo-vetinst and simple exploration (item 593) have both off; the others on.
EXPECTED = {
    "pipeline-static": (False, False),
    "web-demo": (False, False),
    "demo-vetinst": (False, False),
    "pipeline-exploration-simple": (False, False),      # no Session panel there (item 593)
    "pipeline-exploration-advanced": (True, True),
    "standalone": (True, True),
    "developer": (True, True),
    "qa": (True, True),
}


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_constructor("!include", lambda loader, node: None)


def _flags_of(name):
    return yaml.load((REPO / f"config/app_features/{name}.yaml").read_text(encoding="utf-8"), _Loader)["flags"]


def test_the_table_covers_every_shipped_file():
    assert {p.stem for p in (REPO / "config/app_features").glob("*.yaml")} == set(EXPECTED)


@pytest.mark.parametrize("name, expected", sorted(EXPECTED.items()))
def test_values_per_app_features_file(name, expected):
    flags = _flags_of(name)
    assert tuple(flags.get(f) for f in FLAGS) == expected, name


def test_rule_on_off_and_unknown_kind():
    assert import_refusal(lambda f: True, "bundle") is None
    assert import_allowed(lambda f: True, "session_zip")
    off = import_refusal(lambda f: False, "bundle")
    assert off and "bundle_import_enabled" in off
    # each kind asks its own flag, not the other one
    only_bundle = lambda f: f == "bundle_import_enabled"   # noqa: E731
    assert import_allowed(only_bundle, "bundle") and not import_allowed(only_bundle, "session_zip")
    assert set(IMPORT_KINDS) == {"bundle", "session_zip"}
    with pytest.raises(KeyError):
        import_allowed(lambda f: True, "data")


def test_a_flag_that_is_not_written_counts_as_on_and_the_deployment_can_lock_it():
    from app.src.bootloader import Bootloader
    assert {"bundle_import_enabled", "session_zip_import_enabled"} <= Bootloader._FEATURES_DEFAULT_TRUE
    boot = Bootloader.__new__(Bootloader)
    boot.flags = {}
    assert boot.is_enabled("bundle_import_enabled") and boot.is_enabled("session_zip_import_enabled")
    boot.flags = {"bundle_import_enabled": False}      # what app_features_override puts over the file
    assert not boot.is_enabled("bundle_import_enabled") and boot.is_enabled("session_zip_import_enabled")


class _Manager:
    index_write_problem = None

    def __init__(self):
        self.imported = []
        self.expects = []

    def growth(self):
        return {"level": None, "lines": []}

    def scan_sessions(self):
        return [], []

    def list_all_sessions(self):
        return []

    def get_session_import_limits(self):
        return None

    def import_session_zip(self, zip_bytes, limits=None, on_exists=None, expect=None):
        self.imported.append(zip_bytes)
        self.expects.append(expect)
        return "s_key"

    def read_register(self, sid):
        return {}


PANELS = {"export_enabled", "session_management_enabled"}      # the panels that hold the two import controls: without them the handlers are not registered


def _session_world(monkeypatch, tmp_path, enabled):
    shown = []
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(render, "download", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(ui, "notification_show", lambda msg, **k: shown.append(str(msg)))
    monkeypatch.setattr(ui, "modal_show", lambda *a, **k: None)
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(
        is_enabled=lambda flag: flag in enabled, get_session_import_limits=SessionImportLimits.default))
    found = {}

    def output(fn):
        found[fn.__name__] = fn
        return fn
    manager = _Manager()
    live_input = LiveInput()
    for name in ("session_import_upload", "import_bundle_upload", "session_delete_all_btn", "session_delete_all_confirm", "session_delete_one_confirm"):
        live_input.set(name, None)
    session_handlers.define_session_server(
        live_input, output, SimpleNamespace(on_flushed=lambda fn, once=True: fn()), chosen_recipe=lambda: None, session_manager=manager, current_app_features=None,
        home_state=reactive.Value({}), notification_log=reactive.Value([]), session_processing_issues=reactive.Value([]), safe_input=lambda i, k, d: d)
    zip_path = tmp_path / "x.zip"
    zip_path.write_bytes(b"PK-not-read")
    _flush()
    return live_input, manager, shown, found, [{"datapath": str(zip_path), "name": "x.zip"}]


@pytest.mark.parametrize("button, flag, other", [("import_bundle_upload", "bundle_import_enabled", "session_zip_import_enabled"),
                                                  ("session_import_upload", "session_zip_import_enabled", "bundle_import_enabled")])
def test_a_request_that_reaches_the_handler_is_refused_when_its_switch_is_off(monkeypatch, tmp_path, button, flag, other):
    live_input, manager, shown, _, info = _session_world(monkeypatch, tmp_path, enabled=PANELS | {other})
    live_input.set(button, info)
    _flush()
    assert manager.imported == [], "the import ran although its switch is off"
    assert any(flag in line for line in shown), shown


@pytest.mark.parametrize("button, flag", [("import_bundle_upload", "bundle_import_enabled"), ("session_import_upload", "session_zip_import_enabled")])
def test_the_import_works_when_its_switch_is_on(monkeypatch, tmp_path, button, flag):
    live_input, manager, shown, _, info = _session_world(monkeypatch, tmp_path, enabled=PANELS | {flag})
    live_input.set(button, info)
    _flush()
    assert len(manager.imported) == 1, shown


def _html(tag):
    return str(tag)


def test_the_session_panel_creates_the_upload_only_when_on(monkeypatch, tmp_path):
    for enabled, present in (({"session_management_enabled", "session_zip_import_enabled"}, True), ({"session_management_enabled"}, False)):
        _, _, _, found, _ = _session_world(monkeypatch, tmp_path, enabled=enabled)
        with reactive.isolate():
            html = _html(found["session_management_ui"]())
        assert ('id="session_import_upload"' in html) is present, enabled
        if not present:
            assert "Import session (.zip)" not in html, "off means not created, not hidden"


def test_the_export_panel_creates_the_bundle_import_only_when_on(monkeypatch):
    source = (REPO / "app/handlers/export_handlers.py").read_text(encoding="utf-8")
    assert 'import_allowed(bootloader.is_enabled, "bundle")' in source, "the bundle import block must be built only when its switch is on"
    assert "import_bundle_upload" in source


@pytest.mark.parametrize("button, flag, expected", [("import_bundle_upload", "bundle_import_enabled", "bundle"), ("session_import_upload", "session_zip_import_enabled", "session")])
def test_each_button_hands_the_reader_its_own_kind(monkeypatch, tmp_path, button, flag, expected):
    """D-1342: the handler of each button asks the reader for its own kind, so the other kind of zip is refused there."""
    live_input, manager, shown, _, info = _session_world(monkeypatch, tmp_path, enabled=PANELS | {flag})
    live_input.set(button, info)
    _flush()
    assert manager.expects == [expected], (manager.expects, shown)


def test_the_labels_and_the_texts_name_one_kind_each(monkeypatch, tmp_path):
    source = (REPO / "app/handlers/export_handlers.py").read_text(encoding="utf-8")
    assert "Import bundle (.zip)" in source and "Either zip" not in source
    _, _, _, found, _ = _session_world(monkeypatch, tmp_path, enabled={"session_management_enabled", "session_zip_import_enabled"})
    with reactive.isolate():
        html = _html(found["session_management_ui"]())
    assert "Import session (.zip)" in html and "Either zip" not in html
