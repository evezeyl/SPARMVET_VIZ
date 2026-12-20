"""A session works on its own flat copy of its template (slice W2 of `.claude/design/session_workspace.md`; D-0954, D-0975, D-0977, D-0999, D-1002, D-0960, D-0978).

What the design expects (each point is a test below):
- (a) a session opened from a template that is then edited keeps the same rows and the same plot (its copy is read, never the template again);
- (b) the flat copy, loaded, is the resolved template (the same dictionary), and it holds no `!include`: on every shipped recipe;
- (c) the flat copy gives the same table keys as the template, so a stored table of the template is reused and nothing is rebuilt;
- (e) every reader of a view reads the copy: `recipe_file` of a view with an opener never names the template (the source rule is `test_recipe_file_authority.py`);
- (f) two sessions of one template on different main data, made before and after an edit of the template, each keep their own copy, and their rows do not mix although their stored
  tables share one name (D-0771: `<recipe id>@<table>`; the key decides);
- (g) a copy that cannot be used (gone or changed outside the app) or that fails its own structure check runs nothing, says why, and is never replaced by the template;
- the register is of format 9 and records ONE copy; the same template on the same data reopens the same session and its copy (D-0999).
(d) the audit recipe of the export is in `test_audit_recipe_runs_alone.py`.

Mutation index (each was made once and the named test failed; see the report of W2):
  M1 `recipe_file` ignores the opener (the template on disk is read)                        -> test_a_session_opened_from_a_template_that_is_then_edited_keeps_its_rows_and_plot
  M2 the opener imports the template again for a session found (does not read its copy)    -> test_a_session_opened_from_a_template_that_is_then_edited_keeps_its_rows_and_plot
  M3 `flat_recipe_of` keeps the loader's `plots` mirror                                    -> test_the_flat_copy_loaded_is_the_resolved_template_and_holds_no_include
  M4 `read_kept` does not compare the content hash                                         -> test_a_copy_changed_outside_the_app_runs_nothing_and_says_why
  M5 `set_session_files` keeps the run when the data changes (the second session reads the first one's copy) -> test_two_sessions_of_one_template_keep_their_own_copies_and_rows

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_flat_copy.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import polars as pl
import pytest

from app.handlers.recipe_gate_handlers import usable_config, view_data_status
from app.modules import session_data
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from utils.table_keys import clear_data_analysis_recipe_cache, data_analysis_recipe_keys, dataset_file_hashes, load_data_analysis_recipe
from app.modules.flat_recipe import flat_recipe_of
from app.modules.orchestrator import DataOrchestrator
from app.tests.listed_data import copy_template, take_example
from app.modules.session_manager import SessionManager, files_now

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RAW = ROOT / "testing" / "data"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"
PLOT_NOT_TOUCHED = "amr_heatmap"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _template(folder: Path) -> Path:
    return copy_template(RECIPES, folder, DEMO)


def _edit_template(path: Path, n: int = 3) -> None:
    """Another version of the template: the table `Quality_metrics` keeps only its first `n` rows."""
    text = path.read_text(encoding="utf-8")
    start = text.index(f"  {TABLE}:")
    at = text.index("    tier1: {steps: []}", start)
    path.write_text(text[:at] + f"    tier1: {{steps: [{{action: polars_head, n: {n}}}]}}" + text[at + len("    tier1: {steps: []}"):], encoding="utf-8")
    clear_data_analysis_recipe_cache()


def _view(recipes: Path, manager: SessionManager) -> DataOrchestrator:
    """A view of HOME: an orchestrator with the opener of the session's copy (as `server.py` makes it), on the example data of the template ("Continue", W4b; W5: the
    recipe names no data file)."""
    view = DataOrchestrator(recipes, copy_opener=rc.CopyOpener(manager), intake_dir=manager.new_intake_dir(), example_base=ROOT)
    take_example(view, DEMO)
    return view


def _sync(view: DataOrchestrator, manager: SessionManager) -> dict:
    """What HOME's sync does after the first read: the register of this data is found or made with the view's copy."""
    return manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO))


def _rows(view: DataOrchestrator, anchors: Path, table: str = TABLE) -> pl.DataFrame:
    return view.materialize_tier1(DEMO, table, anchors / f"{DEMO}@{table}.parquet").collect()


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    manager = SessionManager(tmp_path / "user")
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=manager, anchors=tmp_path / "tables")


# -- (b) the flat copy is the resolved template -----------------------------------------------------------------------------

@pytest.mark.parametrize("path", sorted(p for p in RECIPES.glob("*.yaml") if not p.name.endswith(".data.yaml")) + sorted(p for p in (RECIPES / "retest").glob("retest_*.yaml") if not p.name.endswith(".data.yaml")), ids=lambda p: p.stem)
def test_the_flat_copy_loaded_is_the_resolved_template_and_holds_no_include(path, tmp_path):
    copy = rc.import_template(path)
    assert "!include" not in copy.text
    run = rc.run_on(tmp_path / "copies", copy, rc.fresh_record(copy, "2026-12-03T10:00:00"))
    assert run.path.name == f"{path.stem}.yaml" and run.path.read_text(encoding="utf-8") == copy.text
    loaded_template, loaded_copy = load_data_analysis_recipe(path), load_data_analysis_recipe(run.path)
    assert loaded_copy.raw == loaded_template.raw                                                   # MUTATION M3 fails here
    assert copy.raw == flat_recipe_of(loaded_template.raw)
    assert loaded_copy.data_analysis_recipe_sha256 == copy.sha256 == run.sha256, "the register, the keys and the saves record one number for the copy"


def test_the_same_template_gives_the_same_copy_text_and_one_file_per_session_named_by_the_template_id(world):
    a, b = rc.import_template(world.template), rc.import_template(world.template)
    assert a.text == b.text
    first = rc.keep(world.tmp / "s_1", a, "2026-12-03T10:00:00")
    again = rc.keep(world.tmp / "s_1", b, "2026-12-03T11:00:00")      # the same content kept twice in one folder: one file, never written over
    other = rc.keep(world.tmp / "s_2", b, "2026-12-03T11:00:00")
    assert first["copy_path"] == again["copy_path"] == other["copy_path"] == f"{DEMO}.yaml"
    assert sorted(world.tmp.glob("s_*/*.yaml")) == [world.tmp / "s_1" / f"{DEMO}.yaml", world.tmp / "s_2" / f"{DEMO}.yaml"], "once per session (D-1034)"
    with pytest.raises(rc.CopyError, match="already holds another copy"):
        rc.keep(world.tmp / "s_1", rc.FlatCopy(recipe_id=DEMO, text=a.text + "\n# other\n"), "2026-12-03T12:00:00")


# -- (c) the same keys, nothing rebuilt ---------------------------------------------------------------------------------------

def test_the_flat_copy_gives_the_same_table_keys_and_rebuilds_nothing(world):
    plain = DataOrchestrator(world.recipes)                                                    # the template, no session
    view = _view(world.recipes, world.manager)
    assert view.recipe_file(DEMO) != world.template
    hashes = dataset_file_hashes(plain.get_source_files(DEMO))
    keys_template = data_analysis_recipe_keys(load_data_analysis_recipe(world.template), hashes)
    keys_copy = data_analysis_recipe_keys(load_data_analysis_recipe(view.recipe_file(DEMO)), hashes)
    assert keys_template.tier1_keys == keys_copy.tier1_keys and keys_template.place_keys == keys_copy.place_keys and keys_template.plot_keys == keys_copy.plot_keys
    stored = world.anchors / f"{DEMO}@{TABLE}.parquet"
    built = _rows(plain, world.anchors)
    stamp = stored.stat().st_mtime_ns
    again = _rows(view, world.anchors)
    assert stored.stat().st_mtime_ns == stamp, "the table stored from the template is reused by the copy: nothing is rebuilt"
    assert again.equals(built)


# -- (a) an edited template does not change a session -----------------------------------------------------------------------

def test_a_session_opened_from_a_template_that_is_then_edited_keeps_its_rows_and_plot(world):
    first = _view(world.recipes, world.manager)
    register = _sync(first, world.manager)
    assert register["schema_version"] == sr.SESSION_FORMAT_VERSION == 11
    record = sr.copy_record(register)
    assert record and record["stored"] and register["data_analysis_recipe_sha256"] == record["sha256"] == first.recipe_run(DEMO).sha256
    rows_before = _rows(first, world.anchors)
    plot_key_before = first.compute_data_analysis_recipe_keys(DEMO).plot_key_of(PLOT_NOT_TOUCHED)
    _edit_template(world.template)
    edited_rows = _rows(DataOrchestrator(world.recipes), world.tmp / "plain_tables")
    assert edited_rows.height < rows_before.height, "the edit of the template changes the rows of the template"
    fresh = _view(world.recipes, world.manager)                                                     # a new view: the EDITED template on the same data
    assert fresh.recipe_run(DEMO).session_id == "", "D-1062: another template content on the same data is NOT the old session (it gets a new one when it is synced)"
    assert fresh.recipe_run(DEMO).content_sha256 != record["content_sha256"]
    # the old session is reached as Restore / "Continue this session" reach it: its own kept copy is the run of the view (D-1060, D-1061)
    second = _view(world.recipes, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    second.set_recipe_run(DEMO, rc.run_on_session(folder, rc.read_kept(folder, record), record, register["session_id"]))
    assert second.recipe_file(DEMO) != world.template                                              # MUTATION M1 fails here
    assert second.recipe_run(DEMO).session_id == register["session_id"]
    assert second.recipe_run(DEMO).content_sha256 == record["content_sha256"]                       # MUTATION M2 fails here
    assert _rows(second, world.tmp / "second_tables").equals(rows_before), "the session keeps its rows"
    assert second.compute_data_analysis_recipe_keys(DEMO).plot_key_of(PLOT_NOT_TOUCHED) == plot_key_before, "and the table of its plot"
    again = _sync(second, world.manager)
    assert again["session_id"] == register["session_id"] and sr.copy_record(again) == record, "the session found keeps its own copy (no update act, D-0958)"
    assert not [e for e in again["events"] if e["kind"] == "recipe_change"]


def test_the_template_removed_from_disk_after_the_session_was_made_does_not_stop_its_copy(world):
    first = _view(world.recipes, world.manager)
    _sync(first, world.manager)
    rows = _rows(first, world.anchors)
    second = _view(world.recipes, world.manager)
    second.recipe_file(DEMO)
    world.template.unlink()
    shutil.rmtree(world.recipes / DEMO)
    clear_data_analysis_recipe_cache()
    assert _rows(second, world.tmp / "t2").equals(rows), "a view that runs the copy needs no template file"


def test_a_view_on_unwritable_user_folder_still_runs_a_flat_copy_never_the_template(world, monkeypatch):
    monkeypatch.setattr(world.manager, "writable", False)
    view = _view(world.recipes, world.manager)
    path = view.recipe_file(DEMO)
    assert path != world.template and "!include" not in path.read_text(encoding="utf-8")
    assert view.recipe_run(DEMO).record["stored"] is False


# -- (f) two sessions, two copies, no mixing ---------------------------------------------------------------------------------

def _other_main_data(world) -> dict:
    """The per-session mapping of an upload that changes one main table (`Quality_metrics` with its first 10 data lines): other main data, so another session."""
    source = RAW / DEMO / "test_data_Quality_metrics_20260307_105756.tsv"
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    up = world.tmp / "upload" / "Quality_metrics_small.tsv"
    up.parent.mkdir(parents=True, exist_ok=True)
    up.write_text("".join(lines[:11]), encoding="utf-8")
    stored, _ = session_data.put(world.manager.new_intake_dir(), up, up.name, ".tsv")
    return {TABLE: stored}


def test_two_sessions_of_one_template_keep_their_own_copies_and_rows(world):
    view_a = _view(world.recipes, world.manager)
    session_a = _sync(view_a, world.manager)
    rows_a = _rows(view_a, world.anchors, "Quality_metrics")
    _edit_template(world.template, n=2)
    view_b = _view(world.recipes, world.manager)
    view_b.set_session_files(DEMO, {**view_b.session_files(DEMO), **_other_main_data(world)})      # the other tables stay the example data
    session_b = _sync(view_b, world.manager)
    assert session_b["session_id"] != session_a["session_id"], "other main data is another session (D-0999)"
    assert sr.copy_record(session_b)["content_sha256"] != sr.copy_record(session_a)["content_sha256"], "the new session starts from the template as it is now (D-1006)"
    rows_b = _rows(view_b, world.anchors, "Quality_metrics")                                       # the same stored name `<id>@Quality_metrics` (D-0771): the key decides
    assert rows_b.height == 2 and rows_a.height > 2
    assert _rows(view_a, world.anchors, "Quality_metrics").equals(rows_a), "back to the first session: its rows, not the second's"
    assert _rows(view_b, world.anchors, "Quality_metrics").equals(rows_b)
    # the first view now reads the second session's data: its run follows that session (the mapping changed, the run is opened again)
    view_a.set_session_files(DEMO, {**view_a.session_files(DEMO), **_other_main_data(world)})
    assert view_a.recipe_run(DEMO).session_id == session_b["session_id"]                           # MUTATION M5 fails here


def test_a_metadata_only_change_keeps_the_session_and_its_copy(world):
    view = _view(world.recipes, world.manager)
    register = _sync(view, world.manager)
    meta = view.locate_dataset_file(DEMO, "metadata_schema", load_data_analysis_recipe(view.recipe_file(DEMO)).raw["metadata_schema"])
    up = world.tmp / "meta" / "meta.tsv"
    up.parent.mkdir(parents=True)
    text = meta.read_text(encoding="utf-8")
    # other bytes, the same table (W5: the view already reads a copy of the metadata; the same bytes read from another place are the same data, W4a)
    up.write_text(text.rstrip("\n") if text.endswith("\n") else text + "\n", encoding="utf-8")
    stored, _ = session_data.put(world.manager.new_intake_dir(), up, up.name, ".tsv")
    held = view.session_files(DEMO)
    # as Data Import does: every table that reads the metadata file (the same bytes, D-0969, D-1018) reads the upload
    view.set_session_files(DEMO, {**held, **{t: stored for t, f in held.items() if f.sha256 == held["metadata_schema"].sha256}})
    assert view.recipe_run(DEMO).session_id == register["session_id"]


# -- (g) a copy that cannot be used runs nothing ----------------------------------------------------------------------------

def _boot(path: Path):
    """A bootloader stand-in with the real checks; the template is listed."""
    from app.src.bootloader import Bootloader
    boot = Bootloader.__new__(Bootloader)
    boot._recipe_scan_cache, boot._data_status_cache, boot._copy_gate_cache = {}, {}, {}
    boot.deployment_config = {}
    boot.flags = {}
    boot.allowed_data_folders = None      # D-1596: a stand-in with no deployment: the project folder
    boot._all_data_analysis_recipes = {DEMO: str(path)}
    boot.available_data_analysis_recipes = {DEMO: str(path)}
    boot.get_location = lambda key: path.parent
    return boot


@pytest.mark.parametrize("how", ["deleted", "changed"])
def test_a_copy_changed_outside_the_app_runs_nothing_and_says_why(world, how):
    register = _sync(_view(world.recipes, world.manager), world.manager)
    stored = world.manager.folder_of(register["session_id"]) / sr.copy_record(register)["copy_path"]
    if how == "deleted":
        stored.unlink()
    else:
        stored.write_bytes(stored.read_bytes() + b"\n# edited by hand\n")
    view = _view(world.recipes, world.manager)
    with pytest.raises(rc.CopyError, match={"deleted": "deleted outside the app", "changed": "changed outside the app"}[how]):     # MUTATION M4 fails here
        view.recipe_file(DEMO)
    boot = _boot(world.template)
    status = view_data_status(boot, view, DEMO)
    assert not status.usable and "copy of the template cannot be used" in status.other[0]
    assert usable_config(boot, DEMO, load_data_analysis_recipe, view).raw_config == {}, "nothing is read, and the template is never used instead"


def test_a_copy_that_fails_its_structure_check_runs_nothing_and_says_why(world):
    view = _view(world.recipes, world.manager)
    run = view.recipe_run(DEMO)
    broken = rc.FlatCopy(recipe_id=DEMO, text=run.text + "\nnot_a_key_of_the_format: 1\n")
    view.set_recipe_run(DEMO, rc.run_on(world.manager.new_intake_dir(), broken, rc.fresh_record(broken, "2026-12-03T10:00:00")))
    boot = _boot(world.template)
    status = view_data_status(boot, view, DEMO)
    assert not status.usable and "does not pass its checks" in " ".join(status.other)
    assert usable_config(boot, DEMO, load_data_analysis_recipe, view).raw_config == {}
    assert boot.copy_gate(str(world.template)) == [], "the template itself passes: the check is on the copy (D-1002)"


def test_a_good_copy_passes_its_checks_and_is_what_the_view_loads(world):
    view = _view(world.recipes, world.manager)
    boot = _boot(world.template)
    assert view_data_status(boot, view, DEMO).usable
    cfg = usable_config(boot, DEMO, load_data_analysis_recipe, view)
    assert cfg.raw_config == load_data_analysis_recipe(world.template).raw


# -- format 9 ------------------------------------------------------------------------------------------------------------------

def test_a_register_of_format_8_is_refused_and_not_found(world):
    register = _sync(_view(world.recipes, world.manager), world.manager)
    folder = world.manager.root / register["session_id"]
    import json
    body = json.loads((folder / sr.REGISTER_FILE).read_text())
    body["schema_version"] = 8
    (folder / sr.REGISTER_FILE).write_text(json.dumps(body))
    skipped: list = []
    assert sr.find_registers(world.manager.root, DEMO, register["main_data"]["data_hash"], skipped) == []
    assert skipped and "older version of the app" in skipped[0]["reason"]
