"""What a failed import of a reproducibility bundle tells and leaves behind (ADR-097; ui_implementation_contract.md section 7.2).

Part 1 (the importer, headless, on the real bundle builder of `test_bundle_importer.py`): a file that is not a zip, a user folder that cannot be written, and a session record that cannot
be made all refuse the import in plain words and leave NOTHING behind (no recipe file, no data folder, no session).
Part 2 (the Import control of the Export panel): the effect tells the user, in the notice and in the report block, and does not claim an import that did not happen.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_bundle_import_failures.py -q
"""
from pathlib import Path
from types import SimpleNamespace

import pytest
from shiny import reactive

from app.handlers import export_handlers
from app.modules import bundle_importer
from app.modules.bundle_importer import BundleImportError, import_bundle
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules import session_register as sr
from app.modules.recipe_copy import CopyOpener, TemplateUnreadable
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


def test_a_failed_bundle_event_leaves_no_session_and_says_so(tmp_path, monkeypatch):
    zb, _run, _orig = _build_bundle(tmp_path)
    zb = _with_session_block(zb)

    def broken(self, *a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(SessionManager, "add_event", broken)
    with pytest.raises(BundleImportError, match="disk full"):
        import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)
    sessions = tmp_path / "user_data" / "SPARMVET-VIZ_APP" / "sessions"
    assert not sessions.exists() or list(sessions.iterdir()) == []


def test_a_scratch_folder_that_cannot_be_made_is_told_plainly_and_leaves_nothing(tmp_path, monkeypatch):
    zb, _run, _orig = _build_bundle(tmp_path)
    from pathlib import Path
    real = Path.mkdir

    def broken(self, *a, **k):
        if "intake" in str(self) or self.parent.name.startswith("intake"):
            raise OSError("no space left")
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "mkdir", broken)
    with pytest.raises(BundleImportError, match="no space left"):
        import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)


def _with_old_audit_list(zb: bytes) -> bytes:
    """The bundle with the removed `audit_steps` key written in the tier 1 of its first table (the shape of the two-list form that D-1280 removed)."""
    import io
    import zipfile
    import yaml
    out = io.BytesIO()
    put = 0
    with zipfile.ZipFile(io.BytesIO(zb)) as zin, zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if "/data_analysis_recipes_reproducibility/" in info.filename:
                recipe = yaml.safe_load(data)
                schema = next(iter(recipe["data_schemas"].values()))
                schema.setdefault("tier1", {"steps": []})["audit_steps"] = []
                put += 1
                data = yaml.safe_dump(recipe, sort_keys=False).encode()
            zout.writestr(info, data)
    assert put == 1
    return out.getvalue()


def test_a_bundle_whose_recipe_holds_the_removed_audit_steps_key_is_refused_naming_the_new_form_and_leaves_nothing(tmp_path):
    """D-1280: the removed two-list key is not read and not skipped at the import either: the recipe of the bundle goes through the gate's checker, and the refusal says how audit steps are written now."""
    zb, _run, _orig = _build_bundle(tmp_path)
    with pytest.raises(BundleImportError, match=r"could not be loaded.*audit_steps.*plain step"):
        import_bundle(_with_old_audit_list(zb), bootloader=_fresh_bootloader(tmp_path))
    _nothing_left(tmp_path)


def _with_session_block(zb: bytes) -> bytes:
    import io
    import zipfile
    import yaml
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zb)) as zin, zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith("effective_run.yaml"):
                run = yaml.safe_load(data)
                run["session"] = {"session_id": "s_other", "audit_id": None, "metadata_version": None, "events": []}
                data = yaml.safe_dump(run).encode()
            zout.writestr(info, data)
    return out.getvalue()


# -- the Import control of the Export panel ----------------------------------------------------------------------------------------------

class _Panel:
    def __init__(self, monkeypatch, tmp_path, upload):
        self.told, self.effects, self.outputs = [], {}, {}
        monkeypatch.setattr(export_handlers.reactive, "Effect", lambda fn: self.effects.setdefault(fn.__name__, fn) and fn)
        monkeypatch.setattr(export_handlers.reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(export_handlers.render, "download", lambda **k: (lambda fn: fn))
        monkeypatch.setattr(export_handlers.render, "ui", lambda fn: fn)
        monkeypatch.setattr("app.shared.notices.ui.notification_show", lambda msg, type="message", duration=5, **kw: self.told.append((type, str(msg))))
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


def test_an_imported_session_whose_template_is_absent_runs_on_its_own_copy_in_a_view_that_lists_it_only_as_a_copy(tmp_path):
    """D-1252: with no template of that id in the deployment the session is not refused for "no recipe is open": its recipe is listed in the view that restores it, as
    running only on the session's own copy, and the session's copy is the file that runs. The template is never run instead (D-0960)."""
    from app.handlers.recipe_gate_handlers import usable_config, view_data_status
    from app.modules.orchestrator import DataOrchestrator
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    assert "tiny" not in bl.available_data_analysis_recipes
    result = import_bundle(zb, bootloader=bl)
    assert result.template_listed is False
    sm = SessionManager(tmp_path / "user_data")
    copy = sm.folder_of(result.session_id) / "tiny.yaml"
    assert copy.is_file()
    orch = DataOrchestrator(tmp_path / "no_templates", copy_opener=CopyOpener(sm))
    assert "tiny" not in orch.listed_recipes(bl.available_data_analysis_recipes)
    assert usable_config(bl, "tiny", lambda f: None, orch).raw_config == {}      # not listed in this view: nothing runs
    from app.modules import recipe_copy
    run, refusal = None, None
    try:
        kept = recipe_copy.read_kept(sm.folder_of(result.session_id), sr.copy_record(sm.read_register(result.session_id)))
        run = recipe_copy.run_on_session(sm.folder_of(result.session_id), kept, sr.copy_record(sm.read_register(result.session_id)), result.session_id)
    except recipe_copy.CopyError as exc:      # pragma: no cover - the copy is intact in this test
        refusal = exc
    assert refusal is None
    orch.add_copy_only("tiny")
    orch.set_recipe_run("tiny", run)
    assert "tiny" in orch.listed_recipes(bl.available_data_analysis_recipes)
    assert orch.is_copy_only("tiny")
    assert orch.recipe_file("tiny") == run.ensure() and Path(orch.recipe_file("tiny")).parent == sm.folder_of(result.session_id)
    seen = {}
    bl.data_status = lambda name, files, path=None, **kw: seen.update(path=path) or "checked"      # the real check is the bootloader's; what matters here is the file it is asked about
    assert view_data_status(bl, orch, "tiny") == "checked"
    assert Path(seen["path"]) == sm.folder_of(result.session_id) / "tiny.yaml", "the data check must run on the session's own copy"
    orch.remove_copy_only("tiny")
    assert not orch.is_copy_only("tiny") and "tiny" not in orch.listed_recipes(bl.available_data_analysis_recipes)
    with pytest.raises(TemplateUnreadable):      # forgotten: there is no template to import it from, and the template is never run in its place
        orch.recipe_run("tiny")
