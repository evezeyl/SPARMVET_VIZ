"""The copies a session holds in its own folder and the per-session mapping (S5; W4a SESSION-SANDBOX, D-1034, D-1036, D-0720, D-0744; `.claude/design/session_register.md` section 5).

What the design expects:
- an upload is COPIED (into the view's intake folder, then into the session's own folder, `data/<12 hex><suffix>`) under the hash of its content, taken once; the same bytes are kept once
  in one folder; the user's files are never written;
- a view reads a table of its session from the copy (the orchestrator's per-session mapping, one function: `locate_dataset_file`); a table with no upload is read as before;
  two views (two tabs) with different uploads read different data; a copy that is gone is told plainly, never replaced by the recipe's own file in silence;
- the register records the copy per table (`stored`, `copy_path`, relative to the session folder); the same bytes uploaded again for the data a session already has mark it kept;
- Restore reads the session's own data from its folder (checked at Restore: a copy deleted or changed by hand is refused, naming the file); a refused Restore changes nothing;
- deleting a session deletes its folder and names how many data files it held and their size (D-1036 point 6); the other sessions are the job of `test_session_sandbox.py`;
- the cache keys are content keys: the same bytes read from a copy or from elsewhere give the same key.

Mutation index (each was made once and the named test failed; see the builder's reports of S5 and W4a):
  M1 `locate_dataset_file` ignores the mapping                       -> test_every_reader_reads_the_kept_copy_*, test_two_views_*
  M2 `session_data.put` writes the same bytes again under a new name  -> test_the_same_bytes_uploaded_twice_are_kept_once
  M4 Restore does not check the copies (`stored_data_problem` -> None) -> test_restore_with_a_copy_deleted_by_hand_is_refused_*
  M5 a missing copy falls back to the recipe's file                    -> test_a_copy_deleted_by_hand_is_told_plainly_*
  M6 a refused Restore keeps the session's mapping                     -> test_a_refused_restore_leaves_the_view_on_its_own_data
  M7 the record of an upload is read without its recipe (all recipes) -> test_an_upload_in_one_recipe_never_labels_a_table_of_another_recipe
  M8 the export records no `data_files`                              -> test_the_export_names_the_uploaded_file_*

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_data.py -q
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import shutil
from pathlib import Path

import polars as pl
from types import SimpleNamespace
import pytest
from shiny import reactive

from app.modules.import_switch import Uploads
from app.modules import session_data
from app.modules import session_register as sr
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.data_import_check import Candidate, apply_import
from app.modules.session_data import SessionFile, put, session_intake
from app.modules.session_data import SHORT_HASH_LENGTH
from app.modules.orchestrator import DataOrchestrator, StoredFileMissing
from app.shared.build import tier1_path_for
from app.modules.session_manager import SessionManager, files_now
from app.tests.register_seed import kept_tiny_copy, data_files
from app.tests.test_session_errors_visible import DELETE, KEY, RESTORE, Screen

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing" / "recipes"
DEMO = "1_test_data_ST22_dummy"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file(folder: Path, name: str, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(text)
    return path


class TinyView(DataOrchestrator):
    """A view's real file lookup (the per-session mapping of `DataOrchestrator`, and where there is no session the files the example-data file lists) over a recipe of
    two tables, `amr` and `metadata_schema`, whose listed files are the `data_files` of `register_seed`. Only the recipe's list of tables and its listing are given
    here, so that no recipe file is needed (W5: a recipe names no data file, D-0967)."""

    def __init__(self, files: dict, folder: Path):
        from utils.example_data import ExampleEntry
        super().__init__(folder)
        self._schemas = {t: {"source": {"type": "local_tsv"}} for t in files}
        self._listed = {t: ExampleEntry(t, f["path"], Path(f["path"])) for t, f in files.items()}

    def dataset_schemas(self, data_analysis_recipe_id):
        return dict(self._schemas)

    def _example_entries(self, data_analysis_recipe_id):
        from utils.example_data import ExampleEntry
        return {t: (e if e.path.is_file() else ExampleEntry(t, e.text, e.path, "", "the file is not there")) for t, e in self._listed.items()}


# -- a folder of copies --------------------------------------------------------------------------------------------------

def test_the_same_bytes_uploaded_twice_are_kept_once_and_the_hash_is_taken_at_upload(tmp_path):
    store = tmp_path / "session"
    a = _file(tmp_path / "up", "first name.tsv", "id\nx\n")
    b = _file(tmp_path / "up2", "other name.tsv", "id\nx\n")
    first, new_first = put(store, a, "first name.tsv", ".tsv")
    second, new_second = put(store, b, "other name.tsv", ".tsv")             # MUTATION M2 fails here
    assert new_first and not new_second and first.path == second.path and first.sha256 == _sha(b"id\nx\n")
    assert first.rel == f"data/{first.sha256[:SHORT_HASH_LENGTH]}.tsv" and first.path.read_text() == "id\nx\n"
    assert [p for p in store.rglob("*") if p.is_file()] == [first.path]          # one copy, no temporary file left


def test_a_place_outside_the_folder_is_refused(tmp_path):
    for bad in ("../x.tsv", "", "/etc/passwd", "ab/../../x", "data\\..\\x", None):
        with pytest.raises(ValueError):
            session_data.path_in(tmp_path, bad)


def test_a_copy_that_fails_midway_leaves_no_file_in_the_folder(tmp_path, monkeypatch):
    src = _file(tmp_path / "up", "a.tsv", "id\nx\n")

    def broken(s, d):
        Path(d).write_bytes(b"half")
        raise OSError("disk full")
    monkeypatch.setattr(session_data.shutil, "copyfile", broken)
    with pytest.raises(OSError):
        put(tmp_path / "session", src, "a.tsv", ".tsv")
    assert not [p for p in (tmp_path / "session").rglob("*") if p.is_file()]


# -- the per-session mapping: one function decides which file a table is read from ---------------------------------------

def test_a_table_of_the_mapping_is_read_from_its_copy_and_the_others_from_their_usual_place(tmp_path):
    files = data_files(tmp_path / "data")
    view = TinyView(files, tmp_path)
    copy, _ = put(tmp_path / "store", _file(tmp_path / "up", "amr_v2.tsv", "sample_id\tgene\nS1\tmecA\n"), "amr_v2.tsv", ".tsv")
    assert view.get_source_files("tiny") == {t: Path(f["path"]) for t, f in files.items()}      # no mapping: as before S5
    view.set_session_files("tiny", {"amr": copy})
    got = view.get_source_files("tiny")
    assert got["amr"] == copy.path and got["metadata_schema"] == Path(files["metadata_schema"]["path"])
    assert view.session_files("other recipe") == {} and view.get_source_files("other recipe")["amr"] == Path(files["amr"]["path"])   # per recipe
    view.set_session_files("tiny", {})
    assert view.get_source_files("tiny")["amr"] == Path(files["amr"]["path"])


def test_a_copy_deleted_by_hand_is_told_plainly_and_the_recipes_own_file_is_never_read_in_its_place(tmp_path):
    files = data_files(tmp_path / "data")
    view = TinyView(files, tmp_path)
    view.uploads = Uploads(data=True, metadata=True)      # a setup with data upload
    copy, _ = put(tmp_path / "store", _file(tmp_path / "up", "amr_v2.tsv", "sample_id\tgene\nS1\tmecA\n"), "amr_v2.tsv", ".tsv")
    view.set_session_files("tiny", {"amr": copy})
    copy.path.unlink()
    with pytest.raises(StoredFileMissing) as gone:                                # MUTATION M5 fails here
        view.get_source_files("tiny")
    text = str(gone.value)
    assert "'amr'" in text and "amr_v2.tsv" in text and "deleted outside the app" in text and "Upload the same file again" in gone.value.tip


def test_two_views_on_one_recipe_with_different_uploads_read_different_data_and_share_one_copy_of_equal_bytes(tmp_path):
    files = data_files(tmp_path / "data")
    store = tmp_path / "store"
    tab1, tab2 = TinyView(files, tmp_path), TinyView(files, tmp_path)
    one, _ = put(store, _file(tmp_path / "u1", "a.tsv", "sample_id\tgene\nS1\tmecA\n"), "a.tsv", ".tsv")
    two, _ = put(store, _file(tmp_path / "u2", "b.tsv", "sample_id\tgene\nS2\tblaZ\n"), "b.tsv", ".tsv")
    tab1.set_session_files("tiny", {"amr": one})
    tab2.set_session_files("tiny", {"amr": two})
    assert tab1.get_source_files("tiny")["amr"] == one.path and tab2.get_source_files("tiny")["amr"] == two.path      # MUTATION M1 fails here
    same, new = put(store, _file(tmp_path / "u3", "c.tsv", "sample_id\tgene\nS1\tmecA\n"), "c.tsv", ".tsv")         # tab 2 uploads tab 1's bytes
    assert not new and same.path == one.path


def test_forget_copies_drops_only_the_tables_of_a_deleted_session_folder(tmp_path):
    files = data_files(tmp_path / "data")
    view = TinyView(files, tmp_path)
    a = SessionFile(tmp_path / "s_a" / "data" / "x.tsv", "data/x.tsv", "a" * 64, "a.tsv")
    m = SessionFile(tmp_path / "s_b" / "data" / "y.tsv", "data/y.tsv", "b" * 64, "m.tsv")
    view.set_session_files("tiny", {"amr": a, "metadata_schema": m})
    view.set_session_files("other", {"amr": a})
    assert sorted(view.forget_copies_in([tmp_path / "s_a"])) == ["other", "tiny"]
    assert view.session_files("tiny") == {"metadata_schema": m} and view.session_files("other") == {}


# -- every reader of HOME reads the same file: the view, the export, the opening, the audit run, the trial ---------------

@pytest.fixture(scope="module")
def demo_upload(tmp_path_factory):
    """The demo recipe and its real data; an upload of ResFinder without the rows of one sample, kept in the intake folder of a view."""
    root = tmp_path_factory.mktemp("demo_upload")
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(PIPELINES)
    loaded = load_data_analysis_recipe(PIPELINES / f"{DEMO}.yaml")
    schema = orch.dataset_schemas(DEMO)["ResFinder"]
    own = orch.locate_dataset_file(DEMO, "ResFinder", schema)
    own_bytes = own.read_bytes()
    table = pl.read_csv(own, separator="\t", infer_schema=False)
    id_column = table.columns[0]
    counts = table.group_by(id_column).len().sort(["len", id_column], descending=[True, False])
    victim = counts[id_column][0]          # the sample with the most result lines: its table rows cannot equal the one line the completion gives it
    upload = root / "ResFinder_without_one_sample.tsv"
    table.filter(pl.col(id_column) != victim).write_csv(upload, separator="\t")
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(orch, DEMO, [Candidate(upload.name, upload, "ResFinder")], root / "intake")
    assert out.ok and out.kept, [v.error for v in out.verdicts]
    yield {"orch": orch, "loaded": loaded, "own": own, "own_bytes": own_bytes, "copy": out.kept[0], "victim": victim, "root": root}
    clear_data_analysis_recipe_cache()


def _rows_of(frame, sample) -> int:
    frame = frame.collect() if hasattr(frame, "collect") else frame
    return frame.filter(pl.col("sample_id") == sample).height


def test_every_reader_reads_the_kept_copy_and_the_users_file_is_unchanged(demo_upload):
    """HOME (the Source view, a table, a plot's table), the export (`get_source_files`), the opening, the audit run: one file, the copy. Before S5 each read the recipe's file.
    The victim's rows are gone from the upload; the completion of the ids gives the victim back ONE line (D-0613), so the test compares whole tables, not ids."""
    from app.modules.audit_run import run_audit
    from app.shared.opening_build import run_opening
    from utils.audit_copy import start_audit
    d = demo_upload
    orch, victim, root = d["orch"], d["victim"], d["root"]
    plain = DataOrchestrator(PIPELINES)      # a view with no upload: the recipe's own file
    assert d["own"].read_bytes() == d["own_bytes"]                                                   # the recipe's own file is never written
    assert orch.get_source_files(DEMO)["ResFinder"] == d["copy"].path                                # the export reads these paths  (MUTATION M1 fails here)
    with contextlib.redirect_stdout(io.StringIO()):
        assert _rows_of(orch.read_source(DEMO, "ResFinder"), victim) == 0 < _rows_of(plain.read_source(DEMO, "ResFinder"), victim)
        keys = orch.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])
        home_t1 = orch.materialize_tier1(DEMO, "ResFinder", tier1_path_for(root / "home", DEMO, "ResFinder"), keys=keys).collect()
        plain_t1 = plain.materialize_tier1(DEMO, "ResFinder", tier1_path_for(root / "plain", DEMO, "ResFinder"),
                                           keys=plain.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])).collect()
        assert not home_t1.equals(plain_t1)
        assert not home_t1.filter(pl.col("sample_id") == victim).equals(plain_t1.filter(pl.col("sample_id") == victim))
        home_plot = orch.materialize_plot_table(DEMO, "amr_heatmap", root / "home", keys=keys).collect()
        # the opening builds and stores the tables from the same file
        run_opening(orch, DEMO, d["loaded"].raw, keys, root / "opening", draw=lambda *a: None)
        # the opening stores the joined tables, not the table ResFinder: the heatmaps start from the join ResFinder_genes, which reads it
        home_join = orch.materialize_tier1(DEMO, "ResFinder_genes", tier1_path_for(root / "home", DEMO, "ResFinder_genes"), keys=keys).collect()
        assert pl.read_parquet(tier1_path_for(root / "opening", DEMO, "ResFinder_genes")).equals(home_join)
        plain_join = plain.materialize_tier1(DEMO, "ResFinder_genes", tier1_path_for(root / "plain", DEMO, "ResFinder_genes"),
                                             keys=plain.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])).collect()
        assert not home_join.equals(plain_join)
        assert orch.materialize_plot_table(DEMO, "amr_heatmap", root / "opening", keys=keys).collect().equals(home_plot)
        # the audit run (the tables of an audit copy with no step: the original's tables)
        base = run_audit(orch, DEMO, start_audit(d["loaded"].raw, "1a2b3c4d").recipe, root / "audit_original", root / "audit_tables")
        assert pl.read_parquet(base.places["T1:ResFinder"].path).equals(home_t1)
    d["home_t1"] = home_t1


def test_the_trial_reads_the_kept_copy(demo_upload):
    from app.modules.audit_trial import PlaceTrial
    from app.modules.steps_effect import TRIAL_FOLDER
    from app.modules.audit_view import PlaceAudit
    from app.modules.plan_composer import compose_plan_book
    from app.modules.session_manager import make_audit_step
    d = demo_upload
    orch, root = d["orch"], d["root"]
    with contextlib.redirect_stdout(io.StringIO()):
        keys = orch.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])
        home_t1 = orch.materialize_tier1(DEMO, "ResFinder", tier1_path_for(root / "trial_home", DEMO, "ResFinder"), keys=keys).collect()
        other = sorted(s for s in home_t1["sample_id"].drop_nulls().unique().to_list() if s != d["victim"])[0]
        plans = compose_plan_book(orch, DEMO, d["loaded"])
        trial = PlaceTrial(orch, PlaceAudit(orch, root / "t_original", root / "t_audit"), root / TRIAL_FOLDER)
        tried = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": other, "na": "keep"}, reason="", place="T1:ResFinder",
                                started_from="subtab_amr_heatmap")
        result = trial.try_step(DEMO, [], [tried], plans)
        assert not result.error, result.error
        t1 = trial.trial_place("T1:ResFinder")
        assert t1 is not None
        expected = home_t1.filter((pl.col("sample_id") != other) | pl.col("sample_id").is_null())
        assert t1.collect().sort(t1.collect().columns).equals(expected.sort(expected.columns))      # the trial is the copy's table minus the tried sample
    trial.discard()


def test_the_same_bytes_give_the_same_key_whether_they_are_read_from_a_copy_or_from_another_place(demo_upload, tmp_path):
    d = demo_upload
    elsewhere = tmp_path / "elsewhere.tsv"
    shutil.copyfile(d["copy"].path, elsewhere)
    other_view = DataOrchestrator(PIPELINES)
    other_view.set_session_files(DEMO, {"ResFinder": SessionFile(elsewhere, "data/elsewhere.tsv", d["copy"].sha256, "x.tsv")})
    plain = DataOrchestrator(PIPELINES)
    with contextlib.redirect_stdout(io.StringIO()):
        k_store = d["orch"].compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])
        k_else = other_view.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])
        k_plain = plain.compute_data_analysis_recipe_keys(DEMO, loaded=d["loaded"])
    assert k_store.data_batch_hash == k_else.data_batch_hash and k_store.tier1_key_of("ResFinder") == k_else.tier1_key_of("ResFinder")
    assert k_store.tier1_key_of("ResFinder") != k_plain.tier1_key_of("ResFinder")          # other bytes, another key
    # (every table that takes part in the completion of the ids holds the files of all of them in its key, so MLST's key changes too: rules section 13)


def test_the_data_check_of_a_view_follows_its_mapping(tmp_path):
    from app.modules.home_data_check import check_data_analysis_recipe_data
    from app.tests.test_data_import_check import T_OWN, World
    w = World(tmp_path)
    assert not w.w.exists()                                    # the file of W is missing: the recipe waits for an upload
    path = w.recipes / "tiny.yaml"
    without = check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=(tmp_path,))
    assert any(p.table == "W" and p.kind == "missing_file" for p in without.problems)
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(w.orch, "tiny", [w.upload("W.tsv", "id\nw1\n", "W")], w.store)
    assert out.ok
    with_upload = check_data_analysis_recipe_data(path, with_ids=False, session_files=w.orch.session_files("tiny"), allowed_data_folders=(tmp_path,))
    assert not [p for p in with_upload.problems if p.table == "W"], with_upload.problems
    out.kept[0].path.unlink()                                  # the copy deleted by hand: told as a missing file, at the copy
    gone = check_data_analysis_recipe_data(path, with_ids=False, session_files=w.orch.session_files("tiny"), allowed_data_folders=(tmp_path,))
    assert any(p.table == "W" and p.kind == "missing_file" and p.file == str(out.kept[0].path) for p in gone.problems), gone.problems


# -- the register records the copies ------------------------------------------------------------------------------------

def test_a_new_register_on_an_upload_records_the_copy_and_the_event_data_kept(tmp_path):
    files = data_files(tmp_path / "data")
    folder = tmp_path / "s_1"
    copy, _ = put(tmp_path / "intake", _file(tmp_path / "up", "my amr.tsv", "sample_id\tgene\nS1\tmecA\n"), "my amr.tsv", ".tsv")
    now = {**files, "amr": {"path": str(copy.path), "sha256": copy.sha256}}
    held = session_data.take_into_session(folder, session_intake({"amr": copy}), now)
    reg = sr.new_register("tiny", "a" * 64, now, source="recipe_path", intake=held)
    rec = reg["main_data"]["files"]["amr"]
    assert rec["stored"] is True and rec["copy_path"] == f"data/{copy.sha256[:SHORT_HASH_LENGTH]}.tsv" and rec["original_name"] == "my amr.tsv" and rec["source"] == "uploaded"
    assert (folder / rec["copy_path"]).read_bytes() == copy.path.read_bytes(), "the copy is in the session folder"
    assert (sr.current_metadata(reg) or {}).get("stored") is False                       # the metadata was found at the recipe's place
    kept = [e for e in reg["events"] if e["kind"] == "data_kept"]
    assert len(kept) == 1 and kept[0]["tables"] == ["amr"] and "my amr.tsv" in kept[0]["detail"]
    assert session_data.session_files_of_register(reg, folder) == {"amr": SessionFile(folder / rec["copy_path"], rec["copy_path"], copy.sha256, "my amr.tsv")}


def test_the_same_bytes_uploaded_for_the_data_a_session_has_mark_it_kept_and_another_hash_never(tmp_path):
    sm = SessionManager(tmp_path / "user")
    files = data_files(tmp_path / "data")
    reg = sm.ensure_register("tiny", files)
    assert reg["main_data"]["files"]["amr"]["stored"] is False
    copy, _ = put(sm.new_intake_dir(), Path(files["amr"]["path"]), "same bytes.tsv", ".tsv")
    after = sm.ensure_register("tiny", {**files, "amr": {"path": str(copy.path), "sha256": copy.sha256}}, prefer=reg["session_id"],
                               intake=session_intake({"amr": copy}))
    assert after["session_id"] == reg["session_id"] and after["main_data"]["files"]["amr"]["stored"] is True
    assert after["main_data"]["files"]["amr"]["copy_path"] == copy.rel and after["events"][-1]["kind"] == "data_kept"
    assert (sm.folder_of(reg["session_id"]) / copy.rel).read_bytes() == copy.path.read_bytes(), "the copy is now in the session's own folder"
    assert "same bytes.tsv" not in after["main_data"]["files"]["amr"]["original_name"]      # the record keeps the name it was made with
    stale = SessionFile(copy.path, copy.rel, "0" * 64, "x.tsv")
    assert sr.note_stored(sr.read_register(sm.root / reg["session_id"]), session_data.take_into_session(sm.folder_of(reg["session_id"]), session_intake({"metadata_schema": stale}), files)) == []


# -- deletion: the session's folder, with its copies (W4a, D-1034) -------------------------------------------------------------

def _session_on(sm: SessionManager, tmp_path: Path, name: str, text: str, recipe="tiny") -> tuple[dict, SessionFile]:
    files = data_files(tmp_path / f"data_{name}")
    copy, _ = put(sm.new_intake_dir(), _file(tmp_path / f"up_{name}", f"{name}.tsv", text), f"{name}.tsv", ".tsv")
    reg = sm.ensure_register(recipe, {**files, "amr": {"path": str(copy.path), "sha256": copy.sha256}}, intake=session_intake({"amr": copy}))
    return reg, copy


def test_deleting_a_session_deletes_its_folder_and_names_its_data_files(tmp_path):
    sm = SessionManager(tmp_path / "user")
    a, copy = _session_on(sm, tmp_path, "own", "sample_id\tgene\nS9\tblaZ\n")
    held = sm.folder_of(a["session_id"]) / a["main_data"]["files"]["amr"]["copy_path"]
    contents = sm.session_contents([a["session_id"]])
    assert contents.files == 1 and contents.size == held.stat().st_size and contents.template is False      # this register was made with no copy of a template
    removed = sm.delete_session(a["session_id"])
    assert removed.copies == contents and not held.exists() and not sm.folder_of(a["session_id"]).exists()


def test_delete_all_deletes_the_folders_of_all_sessions(tmp_path):
    sm = SessionManager(tmp_path / "user")
    one, _ = _session_on(sm, tmp_path, "one", "sample_id\tgene\nS1\tmecA\n")
    two, _ = _session_on(sm, tmp_path, "two", "sample_id\tgene\nS2\tmecA\n")
    assert sm.delete_all_sessions() == 2 and not sm.folder_of(one["session_id"]).exists() and not sm.folder_of(two["session_id"]).exists()


# -- Restore reads the session's own data; Delete names the copies (the handlers, through the session screen) ----------

def _upload_session_as_key(screen, tmp_path, text="sample_id\tgene\nS7\tmecA\n", name="my_amr.tsv") -> SessionFile:
    """Make the session KEY of the screen a session whose `amr` is a copy the session holds of an upload (in its folder), with one save of steps."""
    sm = screen.manager
    shutil.rmtree(sm.root / KEY)
    copy, _ = put(sm.root / KEY, _file(tmp_path / "upload", name, text), name, ".tsv")
    files = {**screen.files, "amr": {"path": str(copy.path), "sha256": copy.sha256}}
    sr.write_register(sm.root / KEY, sr.new_register("tiny", "a" * 64, files, session_id=KEY, intake=session_data.take_into_session(sm.root / KEY, session_intake({"amr": copy}), files),
                                                     recipe_copy=kept_tiny_copy(sm, KEY)))
    from app.tests.test_session_unreadable_files_told import _save
    _save(sm, "made on the upload")
    return copy


def _screen(tmp_path, monkeypatch, inputs):
    view = TinyView(data_files(tmp_path / "data"), tmp_path)
    trigger = reactive.Value(0)
    screen = Screen(tmp_path, monkeypatch, inputs, extra={"orchestrator": view, "data_refresh_trigger": trigger})
    return screen, view, trigger


def test_restore_of_a_session_on_an_upload_reads_its_copy_and_puts_its_steps_into_the_view(tmp_path, monkeypatch):
    screen, view, trigger = _screen(tmp_path, monkeypatch, {RESTORE: 1})
    copy = _upload_session_as_key(screen, tmp_path)
    with reactive.isolate():
        screen.home_state.set({"data_analysis_recipe_sha256": "a" * 64, "data_files": screen.files, "session_id": "s_other"})
    screen.run("_handle_session_actions")
    with reactive.isolate():
        state, bumped = screen.home_state.get(), trigger.get()
    assert view.session_files("tiny") == {"amr": SessionFile(copy.path, copy.rel, copy.sha256, "my_amr.tsv")}
    assert state["session_id"] == KEY and state["audit_pipeline"] and bumped == 2, screen.notes      # W2: the data, and the session's copy of its template (this view had none)
    assert any("The data of this session is loaded" in m and "my_amr.tsv" in m for m in screen.texts())
    assert not screen.texts("error"), screen.notes


def test_restore_with_a_copy_deleted_by_hand_is_refused_naming_the_file_and_nothing_changes(tmp_path, monkeypatch):
    screen, view, trigger = _screen(tmp_path, monkeypatch, {RESTORE: 1})
    copy = _upload_session_as_key(screen, tmp_path)
    copy.path.unlink()
    with reactive.isolate():
        before = dict(screen.home_state.get())
    screen.run("_handle_session_actions")                                              # MUTATION M4 fails here
    errors = screen.texts("error")
    assert len(errors) == 1 and "my_amr.tsv" in errors[0] and "deleted outside the app" in errors[0] and "upload the same file again" in errors[0], screen.notes
    with reactive.isolate():
        assert screen.home_state.get() == before and trigger.get() == 0
    assert view.session_files("tiny") == {}
    events = sr.read_register(screen.manager.root / KEY)["events"]
    assert events[-1]["kind"] == "restore" and events[-1]["outcome"] == "refused"


def test_restore_with_a_copy_changed_by_hand_is_refused(tmp_path, monkeypatch):
    screen, view, _ = _screen(tmp_path, monkeypatch, {RESTORE: 1})
    copy = _upload_session_as_key(screen, tmp_path)
    copy.path.write_text("sample_id\tgene\nS7\tEDITED\n")
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and "changed outside the app" in errors[0] and view.session_files("tiny") == {}


def test_a_refused_restore_leaves_the_view_on_its_own_data(tmp_path, monkeypatch):
    """The session's copy is fine, but another main table it read at the recipe's place has changed since: refused AFTER the session's data were looked at, and the view
    must read what it read before (its own upload), not the session's copy."""
    extra = _file(tmp_path / "data", "extra.tsv", "sample_id\tx\nS1\t1\n")
    view = TinyView({**data_files(tmp_path / "data"), "extra": {"path": str(extra)}}, tmp_path)
    trigger = reactive.Value(0)
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, extra={"orchestrator": view, "data_refresh_trigger": trigger})
    sm = screen.manager
    shutil.rmtree(sm.root / KEY)
    copy, _ = put(sm.root / KEY, _file(tmp_path / "upload", "my_amr.tsv", "sample_id\tgene\nS7\tmecA\n"), "my_amr.tsv", ".tsv")
    files = {**screen.files, "amr": {"path": str(copy.path), "sha256": copy.sha256}, "extra": {"path": str(extra), "sha256": _sha(extra.read_bytes())}}
    sr.write_register(sm.root / KEY, sr.new_register("tiny", "a" * 64, files, session_id=KEY, intake=session_data.take_into_session(sm.root / KEY, session_intake({"amr": copy}), files),
                                                     recipe_copy=kept_tiny_copy(sm, KEY)))
    extra.write_text("sample_id\tx\nS1\t2\n")                                       # the table read at the recipe's place changed since the session
    mine, _ = put(sm.new_intake_dir(), _file(tmp_path / "mine", "mine.tsv", "sample_id\tgene\nS1\tX\n"), "mine.tsv", ".tsv")
    view.set_session_files("tiny", {"amr": mine})
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and "was made on other data" in errors[0] and "extra" in errors[0], screen.notes
    assert view.session_files("tiny") == {"amr": mine}                                   # MUTATION M6 fails here
    with reactive.isolate():
        assert trigger.get() == 0


def test_restore_of_a_session_on_the_recipes_own_data_leaves_the_upload_of_the_view(tmp_path, monkeypatch):
    screen, view, trigger = _screen(tmp_path, monkeypatch, {RESTORE: 1})
    from app.tests.test_session_unreadable_files_told import _save
    _save(screen.manager, "made on the recipe's own data")
    mine, _ = put(screen.manager.new_intake_dir(), _file(tmp_path / "mine", "mine.tsv", "sample_id\tgene\nS1\tX\n"), "mine.tsv", ".tsv")
    view.set_session_files("tiny", {"amr": mine})
    screen.run("_handle_session_actions")
    assert view.session_files("tiny") == {} and not screen.texts("error"), screen.notes
    with reactive.isolate():
        # W2: once for the data (the view's upload is left), once for the session's copy of its template that the view now runs (this view had none: no opener here)
        assert trigger.get() == 2 and screen.home_state.get()["session_id"] == KEY


def test_delete_names_the_data_files_of_the_session_folder_and_the_view_forgets_them(tmp_path, monkeypatch):
    screen, view, trigger = _screen(tmp_path, monkeypatch, {DELETE: 1})
    copy = _upload_session_as_key(screen, tmp_path, name="kept upload.tsv")
    view.set_session_files("tiny", {"amr": SessionFile(copy.path, copy.rel, copy.sha256, "kept upload.tsv")})
    screen.delete_confirmed()
    modal = screen.modals[-1]
    assert "1 data file(s)" in modal and "own copy of its template" in modal and "deleted with it" in modal and "Your own files are not touched" in modal and "template file itself is not touched" in modal
    assert not copy.path.exists() and not (screen.manager.root / KEY).exists()
    assert view.session_files("tiny") == {} and Path(screen.files["amr"]["path"]).exists()
    with reactive.isolate():
        assert trigger.get() == 1
    assert any("it reads the template's own data again" in m for m in screen.texts()) and not any("asks which data" in m for m in screen.texts())


def test_the_words_after_a_delete_are_true_where_the_view_asks_which_data_to_use_and_where_it_has_none(tmp_path):
    """In HOME the view reads a recipe only from a session: after the copies are gone it reads nothing, so "it reads the template's own data again" would be untrue."""
    from app.handlers.session_handlers import deleted_copies_words

    class View:
        def __init__(self, only_session, offer):
            self._o, self._f = only_session, offer

        def reads_only_session(self, rid):
            return self._o

        def example_offer(self, rid):
            return self._f
    again = deleted_copies_words(["tiny"], View(False, False))
    asks = deleted_copies_words(["tiny"], View(True, True))
    none = deleted_copies_words(["tiny"], View(True, False))
    assert again.endswith("it reads the template's own data again.")
    assert asks.endswith("it holds no data now and asks which data to use.") and "own data again" not in asks
    assert none.endswith("it holds no data now.") and "own data again" not in none and "asks" not in none


def test_delete_of_a_session_with_no_copy_of_data_names_only_its_copy_of_the_template(tmp_path, monkeypatch):
    """W2: every session holds its own copy of its template; a session with no uploaded data names only that copy (and says the template file is not touched)."""
    screen, view, _ = _screen(tmp_path, monkeypatch, {DELETE: 1})
    screen.delete_confirmed()
    modal = screen.modals[-1]
    assert "own copy of its template" in modal and "data file" not in modal and not (screen.manager.root / KEY).exists()


def test_an_upload_in_one_recipe_never_labels_a_table_of_another_recipe(tmp_path):
    """DATA-INTAKE-PER-RECIPE (finding F4 of the S4 review): the record of an upload was a table-keyed note in the view's state, not cleared on a recipe change; a table of
    the same name and the same bytes in another recipe was then recorded as "uploaded". The record is now the mapping of ONE recipe (what HOME's sync hands the register)."""
    sm = SessionManager(tmp_path / "user")
    files = data_files(tmp_path / "data")
    view = TinyView(files, tmp_path)
    copy, _ = put(sm.new_intake_dir(), Path(files["amr"]["path"]), "uploaded for tiny.tsv", ".tsv")      # the same bytes as the other recipe's amr
    view.set_session_files("tiny", {"amr": copy})
    other = sm.ensure_register("other", files, intake=session_intake(view.session_files("other")) or None, source="recipe_path")
    rec = other["main_data"]["files"]["amr"]
    assert rec["source"] == "recipe_path" and rec["original_name"] == "amr.tsv" and rec["stored"] is False      # MUTATION M7 fails here
    mine = sm.ensure_register("tiny", files_now(view, "tiny"), intake=session_intake(view.session_files("tiny")), source="recipe_path")
    assert mine["main_data"]["files"]["amr"]["source"] == "uploaded" and mine["main_data"]["files"]["amr"]["stored"] is True


# -- the export says which data the figures came from (traceability; rules_verification_testing section 9, export_specification.md, old rule 5) ----

def test_the_export_names_the_uploaded_file_its_date_and_hash_and_that_it_was_read_from_the_sessions_copy(tmp_path, monkeypatch):
    """A table read from an upload is named in README.txt, report.qmd and effective_run.yaml by the name it was uploaded under, the day the app kept it and its
    sha256 (the path of the copy stays as a detail); a table read at its usual place by its file name, date and hash. MUTATION M8 (no `data_files`) fails here."""
    import yaml
    import zipfile
    from app.tests.test_cache_chain import World as ExportWorld
    from app.tests.test_export_download_path import _download_function, _run
    world = ExportWorld(tmp_path / "w")
    upload = _file(tmp_path / "up", "my upload v2.tsv", "sample_id\tgroup\ns1\tA\ns9\tB\n")
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(world.orch, "tiny", [Candidate("my upload v2.tsv", upload, "T")], tmp_path / "intake")
    assert out.ok, [v.error for v in out.verdicts]
    copy = out.kept[0]
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch))[0]))
    read = lambda suffix: archive.read(next(n for n in archive.namelist() if n.endswith(suffix))).decode()      # noqa: E731
    run = yaml.safe_load(read("/effective_run.yaml"))
    rec = run["data_files"]["T"]
    assert rec["original_name"] == "my upload v2.tsv" and rec["sha256"] == copy.sha256 and rec["read_from"] == "app_copy_of_upload"
    assert rec["date"] and rec["path"] == f"data/{copy.path.name}", "D-1460: the path in the record is the place in the session folder, never a machine path"
    assert str(tmp_path) not in rec["path"]
    readme = read("/README.txt")
    assert f"T: the uploaded file 'my upload v2.tsv', kept by the app on {rec['date']}, sha256 {copy.sha256}; read from the session's copy" in readme
    report = read("/report.qmd")
    assert "Data files read" in report and copy.sha256 in report and "kept by the app on" in report
    assert world.data_file.read_text() == "sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\n"      # the recipe's file was never written


def test_data_file_records_name_a_file_read_at_its_usual_place_and_a_file_that_is_not_there(tmp_path):
    from app.handlers.export_handlers import data_file_lines, data_file_records
    here = _file(tmp_path, "T.tsv", "a\n1\n")
    records = data_file_records(SimpleNamespace(get_source_files=None), "r", {"T": str(here), "G": str(tmp_path / "gone.tsv")})
    assert records["T"] == {"original_name": "T.tsv", "date": records["T"]["date"], "sha256": _sha(b"a\n1\n"), "read_from": "usual_place", "path": "T.tsv"}
    assert str(tmp_path) not in str(records), "D-1460: no machine path in the record: the file name only"
    assert records["G"]["sha256"] is None and records["G"]["date"] is None
    lines = data_file_lines(records)
    assert lines[0].startswith("G: 'gone.tsv', last modified unknown (the file is not there), sha256 not readable") and lines[1].startswith("T: 'T.tsv', last modified ")
