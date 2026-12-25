"""A session is an isolated sandbox (slice W4a of `.claude/design/session_workspace.md`, SESSION-SANDBOX; D-1034, D-1036, D-1024, D-0312, D-0981, D-1023, D-0720, D-0744).

What the design expects (each point is a test below; the run states it before it is made, D-0561):
- an upload lands in the SESSION'S OWN folder (`sessions/<id>/data/<12 hex>.tsv`), the register names it by a path relative to the folder, the view reads that copy, and nothing is kept in a
  shared store (there is no `data_hashed/` any more); the view's intake copy is removed once the session holds it;
- two sessions on the same bytes each hold their own copy (D-1034: once per session), and deleting one leaves the other's files byte-equal;
- a file read by two tables of one session is copied once (D-1036 point 3);
- the zip of a session is its folder: it holds the template copy and the data files, and importing it into an EMPTY app restores the session (the copy runs, the data copies are found and match);
  a zip that lacks a copy, or whose copy was changed, is refused with nothing written; the W8 version refusal and the zip limits still apply;
- a session folder that is MOVED (another place of the user folder, or another machine) still restores: every path the register records is relative to the folder (D-1036 point 2);
- a session of format 9 is refused with one plain line (D-1024, D-0312), never converted;
- the template copy is ONE file named by the template id in the session folder; it is the file that runs, and there is no `recipe_copies/` run folder (D-1034);
- "Start a new session on the new template" (W7, PROVISIONAL reading of D-1028, item 73) gives the new session its OWN copies of the old session's current data, made BEFORE the old folder is deleted;
- the growth warning counts the session folders as they are on disk, duplicates included (D-1036 point 7).

Mutation index (each was made once and the named test failed; see the report of W4a):
  M1 `take_into_session` records `copy_path` but copies nothing                       -> test_an_upload_lands_in_the_session_folder
  M2 `follow_session_data` does nothing (the view keeps reading the intake copy)        -> test_an_upload_lands_in_the_session_folder
  M3 `copy_rel` names a copy outside the session folder (`../shared/...`, one per hash) -> test_two_sessions_on_the_same_bytes_each_hold_their_own_copy
  M4 `delete_session` also removes the same-hash copies of the other sessions            -> test_deleting_one_session_leaves_the_others_files_byte_equal
  M5 `import_session_zip` does not check that the copies are in the zip                  -> test_a_zip_without_a_copy_or_with_a_changed_copy_is_refused
  M6 `describe_files` records the ABSOLUTE path of the copy                              -> test_a_moved_session_folder_still_restores
  M7 `SESSION_FORMAT_VERSION` back to 9                                                   -> test_a_format_9_session_is_refused_with_one_plain_line
  M8 `keep` writes the template copy under the content hash (`<sha>.recipe.yaml`)         -> test_the_template_copy_is_one_file_named_by_the_template_id_and_runs
  M9 `start_new_session` carries the old data over or deletes it                                      -> test_a_new_session_on_the_new_template_carries_no_data
  M10 `data_copies` counts each hash once (the old store's way)                            -> test_the_growth_warning_counts_the_session_folders
  H1 (W4b) `path_in` accepts any non-empty place (no check of `..`, `\\`, absolute)       -> test_a_zip_whose_register_names_a_copy_outside_its_folder_is_refused_with_nothing_written

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_sandbox.py -q
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.modules.import_switch import Uploads
from app.modules import recipe_copy as rc
from app.modules import session_data
from app.modules import session_growth
from app.modules import session_register as sr
from app.modules import template_notice as tn
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_import_check import Candidate, apply_import
from app.modules.orchestrator import DataOrchestrator
from app.tests.listed_data import copy_template, take_example
from app.modules.session_data import session_intake
from app.modules.session_data import SHORT_HASH_LENGTH
from app.modules.session_manager import (LegacySessionError, SessionImportLimits, SessionImportRefused, SessionManager,
                                         data_source_of, files_now)

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RAW = ROOT / "testing" / "data"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"
OTHER = "FastP"
SOURCE = {TABLE: RAW / DEMO / "test_data_Quality_metrics_20260307_105756.tsv", OTHER: RAW / DEMO / "test_data_FastP_20260307_105756.tsv",
          "Summary": RAW / DEMO / "test_data_Summary_20260307_105756.tsv"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _template(folder: Path) -> Path:
    return copy_template(RECIPES, folder, DEMO)


def _view(world, manager: SessionManager | None = None) -> DataOrchestrator:
    """A view of HOME as `server.py` makes it: the opener of the session's copy and an intake folder of its own."""
    manager = manager or world.manager
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(manager), intake_dir=manager.new_intake_dir(), example_base=ROOT)
    take_example(view, DEMO)      # "Continue" (W4b; W5: the recipe names no data file)
    return view


def _sync(view: DataOrchestrator, manager: SessionManager) -> dict:
    """What HOME's sync does (`home_theater._sync_session_provenance`): the register of the data the view reads is found or made with its copy and its uploads, the view then reads the
    session's own copies (`follow_session_data`) and runs the session's own copy of the template (`run_of_session`)."""
    register = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO), source=data_source_of(view, DEMO),
                                       intake=session_intake(view.session_files(DEMO)) or None)
    manager.follow_session_data(view, DEMO, register)
    view.set_recipe_run(DEMO, manager.run_of_session(register))
    return register


def _small(world, table: str, lines: int, name: str | None = None) -> Path:
    """A valid upload for `table`: the recipe's own file cut to its first `lines` data lines (another content, so other main data)."""
    text = SOURCE[table].read_text(encoding="utf-8").splitlines(keepends=True)
    up = world.tmp / "uploads" / f"{lines}_{name or SOURCE[table].name}"
    up.parent.mkdir(parents=True, exist_ok=True)
    up.write_text("".join(text[:lines + 1]), encoding="utf-8")
    return up


def _upload(view: DataOrchestrator, *files: tuple[str, Path]):
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(view, DEMO, [Candidate(name=path.name, tmp_path=path, ds_id=table) for table, path in files], view.intake_dir)
    assert out.ok and not out.write_error, [v.error for v in out.verdicts]
    return out


def _tree(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def _copies(register: dict) -> set:
    """The distinct data copies a register names (main data and every metadata version): W5, a session holds the example data it started from as copies too."""
    files = [r for r in ((register.get("main_data") or {}).get("files") or {}).values()] + list(register.get("metadata_versions") or [])
    return {r["copy_path"] for r in files if r.get("stored") and r.get("copy_path")}


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    manager = SessionManager(tmp_path / "user")
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=manager, app=manager.root.parent)


# -- an upload lands in the session folder ------------------------------------------------------------------------------------

def test_an_upload_lands_in_the_session_folder(world):
    view = _view(world)
    up = _small(world, TABLE, 10)
    out = _upload(view, (TABLE, up))
    assert out.kept[0].path.is_relative_to(view.intake_dir), "before the session exists the upload waits in the view's intake folder"
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    rec = register["main_data"]["files"][TABLE]
    sha = hashlib.sha256(up.read_bytes()).hexdigest()
    assert rec["stored"] is True and rec["copy_path"] == f"data/{sha[:SHORT_HASH_LENGTH]}.tsv" and rec["original_name"] == up.name
    copy = folder / rec["copy_path"]
    assert copy.is_file() and copy.read_bytes() == up.read_bytes()                                        # MUTATION M1 fails here
    held = view.session_files(DEMO)[TABLE]
    assert held.path == copy, "the view reads the session's own copy"                                      # MUTATION M2 fails here
    assert not [p for p in (view.intake_dir / session_data.DATA_FOLDER).glob("*") if p.is_file()], "the intake copy is removed once the session holds it"
    assert not (world.app / "data_hashed").exists() and not (world.app / "recipe_copies").exists(), "there is no shared store any more (D-1034)"
    assert sr.read_register(folder)["schema_version"] == 11


def test_a_file_read_by_two_tables_of_one_session_is_copied_once(world):
    """In the demo, `Summary` and `Summary_quality` read one data file: an upload for one of them is read by both, and the session holds ONE copy (D-1036 point 3)."""
    view = _view(world)
    out = _upload(view, ("Summary", _small(world, "Summary", 5)))
    assert sorted(out.tables_written) == ["Summary", "Summary_quality"]
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    files = register["main_data"]["files"]
    assert files["Summary"]["copy_path"] == files["Summary_quality"]["copy_path"]
    on_disk = [p for p in (folder / session_data.DATA_FOLDER).iterdir() if p.is_file()]
    assert len(on_disk) == len(_copies(register)), "one file per distinct copy the register names"
    assert len([p for p in on_disk if p.name == Path(files["Summary"]["copy_path"]).name]) == 1


# -- two sessions on the same bytes, and a deletion ---------------------------------------------------------------------------

def _two_sessions(world):
    """Session A: an upload X of Quality_metrics. Session B: the same bytes X and an upload Y of FastP (other main data, so another session)."""
    x = _small(world, TABLE, 10)
    view_a = _view(world)
    _upload(view_a, (TABLE, x))
    a = _sync(view_a, world.manager)
    view_b = _view(world)
    _upload(view_b, (TABLE, x), (OTHER, _small(world, OTHER, 12)))
    b = _sync(view_b, world.manager)
    return x, a, b, view_a, view_b


def test_two_sessions_on_the_same_bytes_each_hold_their_own_copy(world):
    x, a, b, _view_a, _view_b = _two_sessions(world)
    assert a["session_id"] != b["session_id"]
    sha = hashlib.sha256(x.read_bytes()).hexdigest()
    in_a = world.manager.folder_of(a["session_id"]) / a["main_data"]["files"][TABLE]["copy_path"]
    in_b = world.manager.folder_of(b["session_id"]) / b["main_data"]["files"][TABLE]["copy_path"]
    assert in_a != in_b and in_a.is_relative_to(world.manager.folder_of(a["session_id"])) and in_b.is_relative_to(world.manager.folder_of(b["session_id"]))   # MUTATION M3 fails here
    assert hashlib.sha256(in_a.read_bytes()).hexdigest() == hashlib.sha256(in_b.read_bytes()).hexdigest() == sha
    assert not [p for p in world.app.rglob(f"{sha}*") if not (p.is_relative_to(world.manager.folder_of(a["session_id"])) or p.is_relative_to(world.manager.folder_of(b["session_id"])))]


def test_deleting_one_session_leaves_the_others_files_byte_equal(world):
    _x, a, b, view_a, view_b = _two_sessions(world)
    folder_b = world.manager.folder_of(b["session_id"])
    before = _tree(folder_b)
    contents = world.manager.session_contents([a["session_id"]])
    assert contents.files == len(_copies(a)) and contents.size > 0 and contents.template, "the confirmation names how many data files, their size and the template copy (D-1036 point 6)"
    deleted = world.manager.delete_session(a["session_id"])
    assert deleted.copies == contents and not world.manager.folder_of(a["session_id"]).exists()
    assert _tree(folder_b) == before, "the other session's folder is byte-equal"                          # MUTATION M4 fails here
    assert view_a.forget_copies_in([world.manager.folder_of(a["session_id"])]) == [DEMO], "the view of the deleted session forgets its copies"
    assert view_b.forget_copies_in([world.manager.folder_of(a["session_id"])]) == []


# -- the zip is the folder ----------------------------------------------------------------------------------------------------

def test_the_zip_of_a_session_holds_its_template_copy_and_data_and_restores_in_an_empty_app(world, tmp_path):
    view = _view(world)
    up = _small(world, TABLE, 10)
    _upload(view, (TABLE, up))
    register = _sync(view, world.manager)
    sid = register["session_id"]
    data = world.manager.export_session_zip(sid)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = set(zf.namelist())
    assert f"{sid}/{DEMO}.yaml" in names and f"{sid}/{register['main_data']['files'][TABLE]['copy_path']}" in names and f"{sid}/{sr.REGISTER_FILE}" in names
    empty = SessionManager(tmp_path / "other_machine" / "user")      # another app: no template, no session, no data of it
    assert empty.import_session_zip(data) == sid
    restored = empty.read_register(sid)
    folder = empty.folder_of(sid)
    assert rc.read_kept(folder, sr.copy_record(restored)).sha256 == register["data_analysis_recipe_sha256"], "the copy of the template came with the zip"
    from app.modules.session_data import session_files_of_register, stored_data_problem
    assert stored_data_problem(restored, folder, uploads=Uploads(True, True)) is None
    held = session_files_of_register(restored, folder)
    assert held[TABLE].path.read_bytes() == up.read_bytes() and held[TABLE].path.is_relative_to(folder)
    run = empty.run_of_session(restored)
    assert run.path == folder / f"{DEMO}.yaml" and "!include" not in run.path.read_text(encoding="utf-8")
    other_view = DataOrchestrator(tmp_path / "no_templates", intake_dir=empty.new_intake_dir())
    other_view.set_session_files(DEMO, held)
    other_view.set_recipe_run(DEMO, run)
    with contextlib.redirect_stdout(io.StringIO()):
        rows = other_view.materialize_tier1(DEMO, TABLE, tmp_path / "tables" / f"{DEMO}@{TABLE}.parquet").collect()
        made_here = view.materialize_tier1(DEMO, TABLE, world.tmp / "first_tables" / f"{DEMO}@{TABLE}.parquet").collect()
    assert rows.equals(made_here), "the imported session runs on its own copies in the empty app: the same rows as where it was made"


def test_a_zip_without_a_copy_or_with_a_changed_copy_is_refused(world, tmp_path):
    view = _view(world)
    _upload(view, (TABLE, _small(world, TABLE, 10)))
    register = _sync(view, world.manager)
    sid = register["session_id"]
    data = world.manager.export_session_zip(sid)
    copy_member = f"{sid}/{register['main_data']['files'][TABLE]['copy_path']}"

    def rezip(drop: str | None = None, change: str | None = None) -> bytes:
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w") as dst:
            for info in src.infolist():
                if info.filename == drop:
                    continue
                body = src.read(info.filename)
                dst.writestr(info.filename, body + b"x\n" if info.filename == change else body)
        return out.getvalue()

    empty = SessionManager(tmp_path / "other" / "user")
    for bad, words in ((rezip(drop=copy_member), "does not hold"), (rezip(change=copy_member), "not the file the session recorded"),
                       (rezip(drop=f"{sid}/{DEMO}.yaml"), "does not hold")):
        with pytest.raises(SessionImportRefused) as refused:                                                  # MUTATION M5 fails here
            empty.import_session_zip(bad)
        assert words in str(refused.value) and "nothing was written" in str(refused.value)
        assert not empty.root.exists() or not [p for p in empty.root.iterdir() if p.is_dir()], "nothing was written"
    with pytest.raises(SessionImportRefused, match="limit"):
        empty.import_session_zip(data, limits=SessionImportLimits(max_zip_bytes=100, max_unpacked_bytes=10_000_000, where="the test"))


@pytest.mark.parametrize("hostile", ["../outside.tsv", "data/../../outside.tsv", "/etc/passwd", "data\\..\\x.tsv"])
def test_a_zip_whose_register_names_a_copy_outside_its_folder_is_refused_with_nothing_written(world, tmp_path, hostile):
    """A register edited by hand (or a hostile zip) that names a copy outside the session's own folder is refused before anything is written (follow-up of the W4a review)."""
    view = _view(world)
    _upload(view, (TABLE, _small(world, TABLE, 10)))
    register = _sync(view, world.manager)
    sid = register["session_id"]
    data = world.manager.export_session_zip(sid)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w") as dst:
        for info in src.infolist():
            body = src.read(info.filename)
            if info.filename == f"{sid}/{sr.REGISTER_FILE}":
                reg = json.loads(body)
                reg["main_data"]["files"][TABLE]["copy_path"] = hostile
                body = json.dumps(reg).encode("utf-8")
            dst.writestr(info.filename, body)
    target = tmp_path / "other" / "user"
    empty = SessionManager(target)
    with pytest.raises(SessionImportRefused) as refused:
        empty.import_session_zip(out.getvalue())
    assert "nothing was written" in str(refused.value) and "outside the session folder" in str(refused.value)      # the place is refused, not only the missing member
    assert not empty.root.exists() or not [p for p in empty.root.iterdir() if p.is_dir()], "no session folder was written"
    assert not (target / "SPARMVET-VIZ_APP" / "outside.tsv").exists() and not (tmp_path / "other" / "outside.tsv").exists()


def test_a_zip_of_another_app_version_is_still_refused(world, tmp_path, monkeypatch):
    view = _view(world)
    register = _sync(view, world.manager)
    sr.update_register(world.manager.folder_of(register["session_id"]), lambda reg: reg["versions"].__setitem__("polars", "0.0.1"))
    data = world.manager.export_session_zip(register["session_id"])
    empty = SessionManager(tmp_path / "other" / "user")
    with pytest.raises(SessionImportRefused, match="polars"):
        empty.import_session_zip(data)


# -- a moved folder still restores --------------------------------------------------------------------------------------------

def test_a_moved_session_folder_still_restores(world, tmp_path):
    view = _view(world)
    up = _small(world, TABLE, 10)
    _upload(view, (TABLE, up))
    register = _sync(view, world.manager)
    sid = register["session_id"]
    text = (world.manager.folder_of(sid) / sr.REGISTER_FILE).read_text(encoding="utf-8")
    assert str(world.tmp) not in text and str(world.manager.root) not in text, "the register records no path of this machine"   # MUTATION M6 fails here
    moved_user = tmp_path / "moved" / "user"
    shutil.copytree(world.tmp / "user", moved_user)
    shutil.rmtree(world.tmp / "user")
    moved = SessionManager(moved_user)
    restored = moved.read_register(sid)
    folder = moved.folder_of(sid)
    from app.modules.session_data import session_files_of_register, stored_data_problem
    assert stored_data_problem(restored, folder, uploads=Uploads(True, True)) is None
    assert session_files_of_register(restored, folder)[TABLE].path.read_bytes() == up.read_bytes()
    assert moved.run_of_session(restored).path == folder / f"{DEMO}.yaml"


# -- format 10 ---------------------------------------------------------------------------------------------------------------

def test_a_format_9_session_is_refused_with_one_plain_line(world):
    view = _view(world)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    old = json.loads((folder / sr.REGISTER_FILE).read_text(encoding="utf-8"))
    old["schema_version"] = 9
    (folder / sr.REGISTER_FILE).write_text(json.dumps(old), encoding="utf-8")
    with pytest.raises(LegacySessionError) as refused:                                                           # MUTATION M7 fails here
        world.manager.read_register(register["session_id"])
    line = str(refused.value)
    assert "older version of the app" in line and "\n" not in line
    sessions, _ = world.manager.scan_sessions()
    assert [s["legacy_problem"] for s in sessions if s["session_id"] == register["session_id"]] == [line], "listed with its one line and a Delete button, never converted"


# -- the template copy is one file named by the template id ---------------------------------------------------------------------

def test_the_template_copy_is_one_file_named_by_the_template_id_and_runs(world):
    view = _view(world)
    fresh = view.recipe_run(DEMO)
    assert fresh.session_id == "" and fresh.path.is_relative_to(view.intake_dir), "before the session exists the fresh copy waits in the intake folder"
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    record = sr.copy_record(register)
    assert record["copy_path"] == f"{DEMO}.yaml" and [p.name for p in folder.glob("*.yaml")] == [f"{DEMO}.yaml"]   # MUTATION M8 fails here
    assert view.recipe_file(DEMO) == folder / f"{DEMO}.yaml", "the record is the file that runs"
    assert not (world.app / "recipe_copies").exists()
    with contextlib.redirect_stdout(io.StringIO()):
        rows = view.materialize_tier1(DEMO, TABLE, world.tmp / "tables" / f"{DEMO}@{TABLE}.parquet").collect()
    assert rows.height > 0
    (folder / f"{DEMO}.yaml").write_text("id: tampered\n", encoding="utf-8")
    with pytest.raises(rc.CopyError):
        view.recipe_file(DEMO), "a copy changed outside the app is never written again by a run (D-0960)"


# -- W7: the new session holds copies of the old data -------------------------------------------------------------------------

def test_a_new_session_on_the_new_template_carries_no_data(world):
    """Eve, 2026-12-06 (D-1057, D-1058): the old session stays; the new session runs on data the user chooses."""
    view = _view(world)
    up = _small(world, TABLE, 10)
    _upload(view, (TABLE, up))
    old = _sync(view, world.manager)
    text = world.template.read_text(encoding="utf-8")
    world.template.write_text(text.replace("info:", "info:\n  note_w4a_test: changed", 1), encoding="utf-8")
    clear_data_analysis_recipe_cache()
    started = tn.start_new_session(world.manager, view, old["session_id"], DEMO, world.template, lambda _p: [])
    assert world.manager.folder_of(old["session_id"]).is_dir() and DEMO in started.data_changed, "the old session stays (Eve, 2026-12-06, option a)"
    assert view.session_files(DEMO) == {}, "the view reads no file of the old session"


# -- the growth warning counts the folders as they are -------------------------------------------------------------------------

def test_the_growth_warning_counts_the_session_folders(world):
    x = _small(world, TABLE, 40)
    view_a = _view(world)
    _upload(view_a, (TABLE, x))
    _sync(view_a, world.manager)
    one = session_growth.app_folder_bytes(world.app)
    view_b = _view(world)
    _upload(view_b, (TABLE, x), (OTHER, _small(world, OTHER, 12)))
    _sync(view_b, world.manager)
    two = session_growth.app_folder_bytes(world.app)
    assert two - one >= x.stat().st_size, "the second session's copy of the same bytes is counted (D-1036 point 7)"
    both = world.manager.session_contents([s["session_id"] for s in world.manager.list_all_sessions()])
    assert both.files == sum(len(_copies(world.manager.read_register(s["session_id"]))) for s in world.manager.list_all_sessions()) and both.size >= 2 * x.stat().st_size      # MUTATION M10 fails here
    limits = session_growth.GrowthLimits(folder_limit=two - 1)
    assert world.manager.__class__(world.tmp / "user", growth_limits=limits).growth()["level"] == "warning"
