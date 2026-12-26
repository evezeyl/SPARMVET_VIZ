"""The bundle exported with automatic saving ON after a real metadata update holds what was measured on the new metadata (METADATA-UPDATE-EXPORT-CONTENT-TEST).

Why this file: `test_export_after_metadata_update_browser.py` runs under qa (saving OFF) and so asserts the refusal of the steps check (C4, D-1324, D-1337). The content of the bundle after an
update lost its test in ES-3. Here the product path runs headless, with saving ON (the handler's own calls, in the order of `metadata_update_handlers._apply_steps_again_on_new_metadata`):
a real session (register, copy of the recipe, data copies), a saved step with its `step_added` record in the audit log, a real metadata update (`apply_import`, then `ensure_register` notes
metadata m2), the steps applied again (`metadata_update.reapply`), the session saved (`save_audit_session`), the register and the audit log told. Then the real download generator is run.

What is proved about the bundle:
- `session.metadata_version` of effective_run.yaml is m2 and its `metadata_sha256` is the one of the new file;
- `data_files.metadata_schema` names the uploaded file (`original_name`) and `read_from` is `app_copy_of_upload`;
- `audit_steps.yaml`: the step has `remeasured` with `rows_after` of the NEW file (3, before the update 2), `rows_removed` is 1 (the re-measure wins), the samples count is measured again on m2 (1, the 2 of m1 is gone) with no stale note; the `decisions` entry gives the same rows;
- the session part of the bundle holds the register on m2 and the newest save (the re-applied steps), equal to the files on disk.

Mutation index (each seen failing, see tmpAI/reports/metadata_export_test.md): MUTATION E1 `_session_record` writes the first metadata version; MUTATION E2 `step_facts` ignores `remeasured`;
MUTATION E3 `step_facts` reads the samples of the step_added record instead of the re-measure; MUTATION E4 `data_file_records` says `usual_place` for every table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_after_metadata_update_content.py -q
"""
import hashlib
import io
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.modules import audit_log, metadata_update as mu, recipe_copy
from app.modules.audit_log_use import record_added, record_steps_reapplied
from app.modules.audit_session_save import save_audit_session
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager, files_now
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_metadata_update import META, RECIPE, World, _reapply, _step
from utils.table_keys import clear_data_analysis_recipe_cache

PLACE = "T1:AM"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class ExportWorld(World):
    """The world of `test_metadata_update` with the attribute the export harness reads (the folder of the recipes)."""

    @property
    def data_analysis_recipes_dir(self):
        return self.recipes


def _open_session(world, manager):
    files = files_now(world.orch, RECIPE)
    copy = recipe_copy.import_template(Path(world.orch.recipe_file(RECIPE)), RECIPE)
    register = manager.ensure_register(RECIPE, files, copy=copy, source="example", intake=session_intake(world.orch.session_files(RECIPE)) or None)
    assert register["current_metadata_version"] == "m1"
    return register["session_id"], register


def _make_the_session_after_an_update(tmp_path):
    """The whole story, through the product's functions. Returns `(world, manager, session id, state of the view, upload name)`."""
    world = ExportWorld(tmp_path)
    manager = SessionManager(world.root / "user")
    sid, register = _open_session(world, manager)
    # the step as it was added on m1: measured (4 rows -> 2), its `step_added` record in the audit log with the samples it removed
    first, _ = _reapply(world, tmp_path, [_step("country", ["NO"], PLACE)], version="m1")
    (node,) = first.nodes
    state = {"session_id": sid, "audit_pipeline": [node], "plot_overrides": {}, "data_analysis_recipe_sha256": register["data_analysis_recipe_sha256"], "data_batch_hash": "dbh"}
    removed = {"column": "sample_id", "ids": ["s2", "s4"], "distinct": 2, "why": ""}
    assert record_added(world.root / "user", state, RECIPE, [node], what_words=lambda n: "keep country in NO", place_words="the joined table AM", initials="XX", removed_ids=removed).written
    assert save_audit_session(state, manager) is None
    # the real update: s2 moves to Norway (the file keeps the same ids); the register notes metadata m2
    upload = world.upload(META.replace("s2\tSE", "s2\tNO"), name="metadata_s2_moved_to_norway.tsv")
    out = world.apply(upload)
    assert out.ok, out
    register = manager.ensure_register(RECIPE, files_now(world.orch, RECIPE), prefer=sid, intake=session_intake(world.orch.session_files(RECIPE)) or None)
    assert register["session_id"] == sid and register["current_metadata_version"] == "m2"
    manager.follow_session_data(world.orch, RECIPE, register)
    # the steps applied again, then (saving ON) the session is saved: the effect of the metadata update handler
    result, _ = _reapply(world, tmp_path, [node], version="m2")
    (new_node,) = result.nodes
    assert new_node[mu.REMEASURED]["rows_after"] == 3
    new_state = {**state, "audit_pipeline": result.nodes}
    assert save_audit_session(new_state, manager) is None
    manager.note_steps_reapplied(sid, "m2", mu.event_steps(result))
    assert record_steps_reapplied(world.root / "user", new_state, RECIPE, result) is None
    return world, manager, sid, new_state, upload.name


def _export(world, manager, state, monkeypatch):
    view = world.orch.compute_data_analysis_recipe_keys(RECIPE)
    kwargs = audit_kwargs(world, state["audit_pipeline"], in_audit=True, recipe_id=RECIPE)
    kwargs["home_state"] = SimpleNamespace(get=lambda: state)
    kwargs["session_manager"] = manager
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, recipe_id=RECIPE, **kwargs))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist() if not n.endswith("/")}


def _yaml(members, name):
    return yaml.safe_load(members[name])


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    world, manager, sid, state, upload = _make_the_session_after_an_update(tmp_path)
    folder = manager.root / sid
    on_disk = {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}      # before the export: the export then adds its own event to the register
    members = _export(world, manager, state, monkeypatch)
    return SimpleNamespace(members=members, world=world, manager=manager, sid=sid, upload=upload, state=state, on_disk=on_disk)


def test_the_export_is_made_not_refused_when_the_save_follows_the_update(bundle):
    assert "EXPORT_NOT_CREATED.txt" not in bundle.members
    assert "effective_run.yaml" in bundle.members and "audit_steps.yaml" in bundle.members


def test_effective_run_records_metadata_m2_and_the_uploaded_metadata_file(bundle):
    run = _yaml(bundle.members, "effective_run.yaml")
    session = run["session"]
    assert session["session_id"] == bundle.sid
    assert session["metadata_version"] == "m2"
    new_sha = hashlib.sha256(Path(bundle.world.orch.session_files(RECIPE)["metadata_schema"].path).read_bytes()).hexdigest()
    assert session["metadata_sha256"] == new_sha
    meta = run["data_files"]["metadata_schema"]
    assert meta["original_name"] == bundle.upload
    assert meta["read_from"] == "app_copy_of_upload"
    assert meta["sha256"] == new_sha
    assert run["data_files"]["A"]["read_from"] == "usual_place" or run["data_files"]["A"]["read_from"].startswith("app_copy"), "the data table is named too"


def test_audit_steps_yaml_lists_the_step_measured_again_with_the_samples_counted_anew(bundle):
    steps = _yaml(bundle.members, "audit_steps.yaml")
    (one,) = steps["steps_by_place"]
    assert one["written_at"] == PLACE
    assert one["remeasured"]["rows_before"] == 4 and one["remeasured"]["rows_after"] == 3, "measured on the new metadata (s1, s2, s3 are NO), not the 2 of m1"
    assert "set_aside" not in one and "steps_set_aside" not in steps
    assert one["rows_removed"] == 1, "the re-measure wins over the rows of the day the step was added"
    assert one["samples_removed"] == 1, "D-1338: counted anew on m2 (only s4 lost all its rows; s2 is NO now), not the 2 of the day the step was added on m1"
    assert one["samples_removed_note"] == "by the column sample_id" and "before the metadata update" not in one["samples_removed_note"], "no stale note"
    (decision,) = steps["decisions"]
    assert decision["rows_before_after"] == {PLACE: [4, 3]} and decision["partial"] is False


def test_readme_and_report_show_the_current_counts_and_no_stale_note(bundle):
    readme = bundle.members["README.txt"].decode("utf-8")
    report = bundle.members["report.qmd"].decode("utf-8")
    assert "rows removed: 1 -- entities removed: 1 (by the column sample_id)" in readme, readme
    assert "| 1 | 1 (by the column sample_id) |" in report, "the report row: rows removed 1, samples removed 1"
    for text in (readme, report):
        assert "before the metadata update" not in text and "samples were not" not in text


def test_the_session_part_holds_the_register_on_m2_and_the_newest_save_equal_to_the_disk(bundle):
    register = json.loads(bundle.members[f"session/{bundle.sid}/session.json"]) if f"session/{bundle.sid}/session.json" in bundle.members else None
    assert register is not None and register["current_metadata_version"] == "m2"
    assert [v["id"] for v in register["metadata_versions"]] == ["m1", "m2"]
    kinds = [e["kind"] for e in register["events"]]
    assert "metadata_update" in kinds and "steps_reapplied" in kinds
    assert bundle.on_disk
    for rel, data in bundle.on_disk.items():
        assert bundle.members[f"session/{bundle.sid}/{rel}"] == data, rel
    newest = bundle.manager.list_t3_ghosts(bundle.sid)[0]
    assert newest["audit_pipeline"][0]["remeasured"]["rows_after"] == 3 and newest["metadata_version"] == "m2"


def test_the_steps_the_view_shows_that_were_not_saved_after_the_update_are_still_refused(tmp_path, monkeypatch):
    """The control: saving OFF (the re-applied steps never saved) is the refusal the browser test asserts; the content above only exists when the save follows the update."""
    world, manager, sid, state, _ = _make_the_session_after_an_update(tmp_path)
    older = {**state, "audit_pipeline": [{k: v for k, v in state["audit_pipeline"][0].items() if k not in (mu.REMEASURED, mu.MEASURED_ON)}]}
    manager.write_t3_ghost(sid, older["audit_pipeline"], {})      # a newer save that is not the view's steps stands where the update's save would be
    members = _export(world, manager, state, monkeypatch)
    assert list(members) == ["EXPORT_NOT_CREATED.txt"]
