"""What a failed import of a reproducibility bundle tells and leaves behind (ADR-097; ui_implementation_contract.md section 7.2).

Part 1 (the importer, headless, on the real bundle builder of `test_bundle_importer.py`): a file that is not a zip, a user folder that cannot be written, and a session record that cannot
be made all refuse the import in plain words and leave NOTHING behind (no recipe file, no data folder, no session).
Part 2 (the Import control of the Export panel): the effect tells the user, in the notice and in the report block, and does not claim an import that did not happen.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_bundle_import_failures.py -q
"""
from types import SimpleNamespace

import pytest
from shiny import reactive

from app.handlers import export_handlers
from app.modules import bundle_importer
from app.modules.bundle_importer import BundleImportError, import_bundle
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.session_manager import SessionManager
from app.tests.test_bundle_importer import _build_bundle, _fresh_bootloader, _tree


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _nothing_left(tmp_path):
    assert list((tmp_path / "recipes").iterdir()) == [] and _tree(tmp_path / "user_data") == set()


def test_a_file_that_is_not_a_zip_is_refused_in_plain_words(tmp_path):
    with pytest.raises(BundleImportError, match=r"^The file is not a readable zip \("):
        import_bundle(b"this is not a zip file at all", bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)


def test_a_user_folder_that_cannot_be_written_refuses_the_import_and_removes_what_was_unpacked(tmp_path, monkeypatch):
    zb, _run, _orig = _build_bundle(tmp_path)
    monkeypatch.setattr(SessionManager, "_probe_writable", lambda self: False)
    with pytest.raises(BundleImportError, match=r"The bundle was not imported and nothing was written\. The user folder cannot be written"):
        import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)
    assert not (tmp_path / "recipes" / "imports").exists() or list((tmp_path / "recipes" / "imports").iterdir()) == []


def test_a_session_record_that_cannot_be_made_leaves_nothing_and_says_so(tmp_path, monkeypatch):
    zb, _run, _orig = _build_bundle(tmp_path)

    def broken(self, *a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(SessionManager, "ensure_register", broken)
    with pytest.raises(BundleImportError, match="disk full"):
        import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)
    leftovers = [p for p in tmp_path.rglob("*") if p.is_file() and "imports" in p.parts and p.suffix in (".tsv", ".parquet", ".yaml")]
    assert leftovers == [], leftovers


# -- the Import control of the Export panel ----------------------------------------------------------------------------------------------

class _Panel:
    def __init__(self, monkeypatch, tmp_path, upload):
        self.told, self.effects, self.outputs = [], {}, {}
        monkeypatch.setattr(export_handlers.reactive, "Effect", lambda fn: self.effects.setdefault(fn.__name__, fn) and fn)
        monkeypatch.setattr(export_handlers.reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(export_handlers.render, "download", lambda **k: (lambda fn: fn))
        monkeypatch.setattr(export_handlers.render, "ui", lambda fn: fn)
        monkeypatch.setattr("app.modules.notification_utils.ui.notification_show", lambda msg, type="message", duration=5, **kw: self.told.append((type, str(msg))))
        from app.tests.test_export_download_path import _Bootloader
        from app.tests.test_cache_chain import World
        world = World(tmp_path)
        self.upload_path = tmp_path / "upload.zip"
        self.upload_path.write_bytes(upload)
        export_handlers.define_export_server(
            SimpleNamespace(import_bundle_upload=lambda: [{"datapath": str(self.upload_path)}], export_field_change=None),
            lambda fn: self.outputs.setdefault(fn.__name__, fn) and fn, None, bootloader=_Bootloader(world), orchestrator=world.orch, viz_factory=None,
            current_app_features=SimpleNamespace(get=lambda: "qa"), active_cfg=lambda: None, tier1_anchor=lambda: None, home_state=None,
            screen_view=lambda: "", safe_input=lambda i, k, d: d, view_keys=lambda: None)

    def run(self):
        with reactive.isolate():
            self.effects["_handle_import_bundle_upload"]()

    def report(self):
        with reactive.isolate():
            return str(self.outputs["import_bundle_report"]())


def test_an_import_that_is_refused_says_so_in_the_notice_and_in_the_report_block(monkeypatch, tmp_path):
    panel = _Panel(monkeypatch, tmp_path, b"not a zip")
    panel.run()
    ((kind, text),) = panel.told
    assert kind == "error" and text.startswith("❌ Import failed: The file is not a readable zip")
    html = panel.report()
    assert "Import failed" in html and "not a readable zip" in html and "Imported as" not in html


def test_an_import_that_fails_for_another_reason_says_so_too_and_claims_nothing(monkeypatch, tmp_path):
    panel = _Panel(monkeypatch, tmp_path, b"x")

    def boom(*a, **k):
        raise RuntimeError("something unexpected")
    monkeypatch.setattr(bundle_importer, "import_bundle", boom)
    panel.run()
    ((kind, text),) = panel.told
    assert kind == "error" and text == "❌ Import failed unexpectedly: something unexpected"
    assert "Import failed" in panel.report() and "Imported as" not in panel.report()
