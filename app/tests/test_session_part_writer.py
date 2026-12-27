"""EXPORT-AS-SESSION, slice ES-2: the ONE writer of the session part, used by the Export panel and by the session zip of Session panel.

The real download generator is run headless on the recipe of `test_export_unread_tables.Wide` (as `test_export_audited_tables.py` runs it). A real session is made with a real
`SessionManager` (register, the copy of the original recipe, the data copies, saves of the audit steps).

What is proved (decisions: D-1292, D-1315, D-1317, D-1318, D-1321, D-1324, D-1330; design: `.claude/design/studies/export_as_session_2026-12/DESIGN.md` sections 2, 9, 10):
- every member of `session/<id>/` of the bundle equals the file of the session folder on disk, byte for byte; the id log and the audit log are copied beside them;
- no member under `audit_recipe/`, `data_analysis_recipes_reproducibility/` or `data_reproducibility/`; the tick box of the reproducibility part is gone;
- a bundle exported with no saved session still holds a session part, with the audit steps of the view saved in it, and the temporary folder is gone afterwards;
- the session zip of Session panel and the session part of the bundle are written by the same function and agree member by member;
- `effective_run.yaml` records the fingerprint (sha256) of `audit_steps.yaml`, of every output file and of every file of the session part, and each one equals the file in the zip;
- C4: a view whose audit steps (or Reshuffle pins) differ from the newest save of its session gives `EXPORT_NOT_CREATED.txt` and nothing else.

Mutation index (each seen failing, see tmpAI/reports/es2.md): MUTATION W1 the writer skips the first save file; MUTATION W2 the writer writes a bundle member under `audit_recipe/`;
MUTATION W3 the temporary folder is not removed; MUTATION W4 `export_session_zip` does not call the writer; MUTATION W5 the fingerprint of a member is recorded wrong;
MUTATION W6 `steps_check` always says "real".

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_part_writer.py -q
"""
import hashlib
import io
import json
import tempfile
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.modules import audit_log, recipe_copy, session_part
from app.modules.app_root import app_folder
from app.modules.session_manager import SessionManager, files_now, make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_export_unread_tables import Wide
from utils.id_log import log_path as id_log_path
from utils.table_keys import audit_steps_hash, clear_data_analysis_recipe_cache

REMOVED_FOLDERS = ("audit_recipe/", "data_analysis_recipes_reproducibility/", "data_reproducibility/")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def step(place, reason="keep group A", value="A"):
    return make_audit_step("filter_row", {"column": "group", "op": "eq", "value": value, "dtype": "Categorical", "na": "remove"}, reason=reason, place=place, started_from="subtab_p")


def make_session(world, nodes=(), overrides=None, saves=1):
    """A real session in the user folder of the world: its register, its copy of the recipe, its data copies and `saves` saves of the steps. Returns `(manager, session id)`."""
    manager = SessionManager(world.root / "user")
    files = files_now(world.orch, "tiny")
    intake = {t: {"sha256": e["sha256"], "original_name": Path(e["path"]).name, "source": "example", "original_path": e["path"], "path": e["path"]} for t, e in files.items()}
    register = manager.ensure_register("tiny", files, copy=recipe_copy.import_template(Path(world.orch.recipe_file("tiny")), "tiny"), source="example", intake=intake)
    session_id = register["session_id"]
    for _ in range(saves):
        manager.write_t3_ghost(session_id, list(nodes), dict(overrides or {}))
    return manager, session_id


def export(world, monkeypatch, nodes, manager=None, session_id="", overrides=None, in_audit=True):
    """The bundle of one export: `(members {name below the folder of the export: bytes}, everything the generator yielded)`."""
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    kwargs = audit_kwargs(world, nodes, in_audit=in_audit)
    state = {"audit_pipeline": list(nodes), "session_id": session_id, "plot_overrides": dict(overrides or {})}
    kwargs["home_state"] = SimpleNamespace(get=lambda: state)
    kwargs["session_manager"] = manager
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **kwargs))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist() if not n.endswith("/")}, yielded


def session_files_on_disk(manager, session_id):
    folder = manager.root / session_id
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def test_every_member_of_the_session_part_equals_the_file_on_disk_byte_for_byte(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes, saves=2)
    on_disk = session_files_on_disk(manager, sid)
    assert any(name.startswith("audits/") for name in on_disk) and "session.json" in on_disk and len([n for n in on_disk if n.startswith("data/")]) >= 1
    assert sum(1 for n in on_disk if n.startswith("audits/")) == 2, "two saves"
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    for rel, data in on_disk.items():
        assert members.get(f"session/{sid}/{rel}") == data, rel
    inside = {n for n in members if n.startswith(f"session/{sid}/")}
    extra = inside - {f"session/{sid}/{r}" for r in on_disk}
    assert extra <= {f"session/{sid}/{audit_log.log_path(Path('.'), sid).name}", f"session/{sid}/{id_log_path(Path('.'), sid).name}"}, "only the two logs are beside the files of the folder"


def test_the_two_logs_are_copied_beside_the_session_files(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    idl = id_log_path(app_folder(world.root / "user", "id_logs"), sid)
    idl.parent.mkdir(parents=True, exist_ok=True)
    idl.write_text("checks: []\n", encoding="utf-8")
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    assert members[f"session/{sid}/{idl.name}"] == idl.read_bytes()
    audit_copy = members[f"session/{sid}/{audit_log.log_path(Path('.'), sid).name}"]
    assert audit_copy == members["audit_log.jsonl"], "the log inside the session part is the log the bundle holds (it ends before the export of this bundle)"
    assert audit_copy.strip(), "the log has its first record"


def test_the_three_removed_folders_are_not_written_and_the_tick_is_gone(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    for with_steps in (True, False):
        members, _ = export(world, monkeypatch, nodes if with_steps else [], manager if with_steps else None, sid if with_steps else "")
        assert not [n for n in members if any(n.startswith(folder) for folder in REMOVED_FOLDERS)], sorted(members)
        assert not [n for n in members if "reproducibility" in n.lower()], "no reproducibility folder or file"
        readme = members["README.txt"].decode()
        assert "audit_recipe" not in readme and "data_reproducibility" not in readme and "reproducibility/reimport" not in readme
        assert "session/<session id>/" in readme
        report = members["report.qmd"].decode()
        assert "audit_recipe" not in report and "reproducibility/reimport" not in report
        run = yaml.safe_load(members["effective_run.yaml"])
        assert "seeds_added_to_recipe" not in run
    from app.modules.export_fields_store import EXPORT_FIELD_DEFAULTS
    from app.handlers.export_handlers import EXPORT_PANEL_FIELDS
    assert "export_include_reproducibility" not in EXPORT_FIELD_DEFAULTS and "export_include_reproducibility" not in EXPORT_PANEL_FIELDS


def test_a_bundle_with_no_saved_session_holds_a_session_part_built_at_export_and_the_temporary_folder_is_gone(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    nodes = [step("T1:T")]
    members, _ = export(world, monkeypatch, nodes)      # no session manager, no session id: nothing was saved
    registers = [n for n in members if n.startswith("session/") and n.endswith("/session.json")]
    assert len(registers) == 1, sorted(members)
    sid = registers[0].split("/")[1]
    assert [n for n in members if n.startswith(f"session/{sid}/data/")], "the data copies are in the session part"
    copies = [n for n in members if n.startswith(f"session/{sid}/") and n.endswith("tiny.yaml")]
    assert len(copies) == 1, "the copy of the ORIGINAL recipe"
    assert "audit_of" not in members[copies[0]].decode(), "no audit step and no audit id inside the recipe copy (D-1290)"
    saves = [n for n in members if n.startswith(f"session/{sid}/audits/")]
    assert len(saves) == 1, "the audit steps of the view are saved in the session built at export"
    import json
    saved = json.loads(members[saves[0]])
    assert saved["audit_steps_sha256"] == audit_steps_hash(saved["audit_pipeline"], saved["plot_overrides"])
    assert [s["id"] for s in saved["audit_pipeline"]] == [nodes[0]["id"]]
    run = yaml.safe_load(members["effective_run.yaml"])
    assert run["session_part"]["built_at_export"] is True and run["session_part"]["folder"] == f"session/{sid}"
    assert not list(scratch.glob("sparmvet_export_session_*")), "the temporary folder is removed afterwards"
    assert not (world.root / "user" / "SPARMVET-VIZ_APP" / "sessions").exists() or not any((world.root / "user" / "SPARMVET-VIZ_APP" / "sessions").iterdir()), "nothing was stored in the user's sessions"


def test_a_bundle_with_no_audit_step_and_no_session_has_a_session_part_without_saves(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    members, _ = export(world, monkeypatch, [])
    assert [n for n in members if n.startswith("session/") and n.endswith("/session.json")]
    assert not [n for n in members if "/audits/" in n], "nothing to save"


def test_a_session_with_no_save_and_a_view_with_steps_is_built_at_export(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, [], saves=0)
    members, yielded = export(world, monkeypatch, nodes, manager, sid)
    assert "EXPORT_NOT_CREATED.txt" not in members
    saves = [n for n in members if "/audits/" in n]
    assert len(saves) == 1, "the steps of the view are in the part"
    assert run_of(members)["session_part"]["built_at_export"] is True


def run_of(members):
    return yaml.safe_load(members["effective_run.yaml"])


def test_the_session_zip_and_the_session_part_of_the_bundle_are_written_by_the_same_function_and_agree(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes, saves=2)
    calls = []
    real = session_part.write_session_part

    def spy(zf, folder, session_id, **kwargs):
        calls.append(kwargs.get("prefix", ""))
        return real(zf, folder, session_id, **kwargs)

    monkeypatch.setattr(session_part, "write_session_part", spy)
    from app.modules.audit_log_use import log_of
    log_of(world.root / "user", {"session_id": sid}, "tiny")      # the log of the session exists before the zip is made
    zip_bytes = manager.export_session_zip(sid)      # made before the export: the export adds its own event to the register and its record to the log only after the bundle is made
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    assert len(calls) == 2 and calls[0] == "" and calls[1].endswith("/session/"), calls
    archive = zipfile.ZipFile(io.BytesIO(zip_bytes))
    session_zip = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    bundle_part = {n[len("session/"):]: d for n, d in members.items() if n.startswith("session/")}
    assert set(session_zip) == set(bundle_part)
    assert f"{sid}/{audit_log.log_path(Path('.'), sid).name}" in session_zip, "the session zip carries the audit log too (D-1318)"
    for name, data in session_zip.items():
        assert bundle_part[name] == data, name


def test_effective_run_records_the_fingerprint_of_every_output_file_and_of_the_session_part(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [step("T1:T"), step("T1:C", reason="drop s2", value="B")]
    manager, sid = make_session(world, nodes)
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    fingerprints = run_of(members)["fingerprints"]
    assert fingerprints["audit_steps_yaml"] == sha(members["audit_steps.yaml"])
    recorded = {**fingerprints["output_files"], **fingerprints["session_files"]}
    assert set(recorded) == set(members) - {"effective_run.yaml"}, "every file of the bundle but the record itself has a fingerprint"
    for name, digest in recorded.items():
        assert digest == sha(members[name]), name
    assert all(n.startswith("session/") for n in fingerprints["session_files"]) and fingerprints["session_files"]
    assert any(n.endswith(".tsv") for n in fingerprints["output_files"]) and any(n.endswith(".png") or n.endswith(".svg") for n in fingerprints["output_files"]), "tables and plots"
    assert any(n.startswith("report.") for n in fingerprints["output_files"]) or "report.qmd" in fingerprints["output_files"], "the report"
    assert run_of(members)["audit_steps_sha256"] == audit_steps_hash(
        __import__("json").loads(members[[n for n in members if "/audits/" in n][0]])["audit_pipeline"], {}), "the steps hash is D-1330's: the saved steps hash to it"


def test_a_view_whose_steps_differ_from_the_newest_save_is_not_exported(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    saved = [step("T1:T")]
    manager, sid = make_session(world, saved)
    more = saved + [step("T1:C", reason="drop s2", value="B")]
    members, yielded = export(world, monkeypatch, more, manager, sid)
    assert list(members) == ["EXPORT_NOT_CREATED.txt"], sorted(members)
    text = members["EXPORT_NOT_CREATED.txt"].decode()
    assert "not the ones saved in the session" in text and "nothing was exported" in text
    assert len(yielded) == 1
    ok, _ = export(world, monkeypatch, saved, manager, sid)      # the control: the same session with the steps it saved is exported
    assert "EXPORT_NOT_CREATED.txt" not in ok


def test_a_reshuffle_pin_that_is_not_saved_is_a_difference_too(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    saved = [step("T1:T")]
    manager, sid = make_session(world, saved, overrides={})
    members, _ = export(world, monkeypatch, saved, manager, sid, overrides={"p": {"random_state": 5}})
    assert list(members) == ["EXPORT_NOT_CREATED.txt"]
    ok, _ = export(world, monkeypatch, saved, manager, sid, overrides={})
    assert "EXPORT_NOT_CREATED.txt" not in ok
    manager2, sid2 = make_session(Wide(tmp_path / "second"), saved, overrides={"p": {"random_state": 5}})
    ok2, _ = export(Wide(tmp_path / "second"), monkeypatch, saved, manager2, sid2, overrides={"p": {"random_state": 5}})
    assert "EXPORT_NOT_CREATED.txt" not in ok2, "a saved pin is exported"


def test_steps_removed_in_the_view_but_still_in_the_newest_save_are_a_difference(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    manager, sid = make_session(world, [step("T1:T")])
    members, _ = export(world, monkeypatch, [], manager, sid)
    assert list(members) == ["EXPORT_NOT_CREATED.txt"]


def test_steps_check_cases():
    class Manager:
        def __init__(self, register, saves):
            self.register, self.saves = register, saves

        def read_register(self, sid):
            return self.register

        def list_t3_ghosts(self, sid):
            return self.saves

    node = [{"id": "x"}]
    save = {"audit_pipeline": node, "plot_overrides": {}, "saved_at": "2026-12-14T10:00:00"}
    assert session_part.steps_check(None, "s", node, {})[0] == "temporary"
    assert session_part.steps_check(Manager({}, [save]), "", node, {})[0] == "temporary", "no session id"
    assert session_part.steps_check(Manager(None, [save]), "s", node, {})[0] == "temporary", "no register"
    assert session_part.steps_check(Manager({}, []), "s", [], {})[0] == "real", "no save and no step"
    assert session_part.steps_check(Manager({}, []), "s", node, {})[0] == "temporary", "no save, a step"
    assert session_part.steps_check(Manager({}, [save]), "s", node, {})[0] == "real"
    assert session_part.steps_check(Manager({}, [save]), "s", node, {"p": {"random_state": 1}})[0] == "refused"
    assert session_part.steps_check(Manager({}, [save]), "s", [], {})[0] == "refused"


def test_the_members_of_a_part_are_in_a_fixed_order_and_a_log_is_never_written_twice(tmp_path):
    folder = tmp_path / "s_1"
    (folder / "audits" / "a1").mkdir(parents=True)
    (folder / "session.json").write_text("{}")
    (folder / "audits" / "a1" / "audit_1.json").write_text("{}")
    log = tmp_path / "s_1.audit_log.jsonl"
    log.write_text("x")
    names = [n for _, n in session_part.session_part_members(folder, "s_1", audit_log=log, id_log=tmp_path / "missing.yaml")]
    assert names == ["s_1/audits/a1/audit_1.json", "s_1/session.json", "s_1/s_1.audit_log.jsonl"]
    (folder / log.name).write_text("inside the folder")
    names = [n for _, n in session_part.session_part_members(folder, "s_1", audit_log=log)]
    assert names.count("s_1/s_1.audit_log.jsonl") == 1
    with zipfile.ZipFile(io.BytesIO(), "w") as zf:
        written = session_part.write_session_part(zf, folder, "s_1", audit_log=log, prefix="p/")
        assert set(written) == {"p/s_1/audits/a1/audit_1.json", "p/s_1/session.json", "p/s_1/s_1.audit_log.jsonl"}


def test_a_session_part_that_cannot_be_built_refuses_the_export(tmp_path, monkeypatch):
    """D-1315, D-1321: every bundle holds the session part; when it cannot be written nothing is exported (EXPORT_NOT_CREATED.txt, a plain line), no session_ERROR.txt."""
    from unittest import mock
    world = Wide(tmp_path)
    monkeypatch.setattr("app.handlers.export_handlers.build_temporary_session", mock.Mock(side_effect=ValueError("cannot build")))
    members, yielded = export(world, monkeypatch, [step("T1:T")])
    assert list(members) == ["EXPORT_NOT_CREATED.txt"] and len(yielded) == 1
    text = members["EXPORT_NOT_CREATED.txt"].decode()
    assert "session part" in text and "a fault inside the app" in text and "nothing was exported" in text and "Suggestion" in text
    assert "ValueError" not in text and "cannot build" not in text, "no error name and no foreign words for the reader; the log has them"
    monkeypatch.undo()
    ok, _ = export(Wide(tmp_path / "ok"), monkeypatch, [step("T1:T")])
    assert "EXPORT_NOT_CREATED.txt" not in ok, "the control"


def test_after_a_reshuffle_saved_as_the_handler_saves_it_the_export_is_made_and_its_steps_hash_is_the_newest_save(tmp_path, monkeypatch):
    """D-1337 (question 224): the Reshuffle saves the session, through `save_audit_session`, the function the handler calls; C4 then does not refuse."""
    from app.modules.audit_session_save import save_audit_session
    world = Wide(tmp_path)
    saved = [step("T1:T")]
    manager, sid = make_session(world, saved, overrides={})
    pins = {"p": {"random_state": 5}}
    assert save_audit_session({"session_id": sid, "audit_pipeline": saved, "plot_overrides": pins}, manager) is None
    members, _ = export(world, monkeypatch, saved, manager, sid, overrides=pins)
    assert "EXPORT_NOT_CREATED.txt" not in members
    newest = manager.list_t3_ghosts(sid)[0]
    assert newest["audit_steps_sha256"] == audit_steps_hash(saved, pins), "the newest save holds the pin"
    assert run_of(members)["audit_steps_sha256"] == newest["audit_steps_sha256"]


def test_the_reshuffle_and_the_unpin_handlers_save_the_session():
    """The wiring: both handlers call `_pin_seed`, which writes the line of the log (item 577) and calls `_save_pins_of_session` (the browser walk of the Reshuffle runs with saving off, so this is checked here)."""
    import ast
    src = (Path(__file__).resolve().parents[1] / "handlers" / "home_theater.py").read_text()
    tree = ast.parse(src)
    for name, called in (("_handle_reshuffle", "_pin_seed"), ("_handle_unpin", "_pin_seed"), ("_pin_seed", "_save_pins_of_session")):
        funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
        assert funcs, name
        assert any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == called for c in ast.walk(funcs[0])), (name, called)


def _saves_on_disk(manager, sid):
    return sorted(p.name for p in (manager.root / sid).rglob("audit_*.json"))


def _reshuffle(manager, sid, steps, seed):
    from app.modules.audit_session_save import save_audit_session
    state = {"session_id": sid, "audit_pipeline": steps, "plot_overrides": {"p": {"random_state": seed}}}
    assert save_audit_session(state, manager, from_reshuffle=True) is None


def test_two_reshuffles_leave_one_save_with_the_last_seed(tmp_path):
    """D-1337: repeated clicks do not pile up saved versions; the last arrangement and its seed stay saved. MUTATION R1 (the replace removed) leaves three saves."""
    manager, sid = make_session(Wide(tmp_path), [step("T1:T")], overrides={})
    assert len(_saves_on_disk(manager, sid)) == 1
    _reshuffle(manager, sid, [step("T1:T")], 11)
    _reshuffle(manager, sid, [step("T1:T")], 22)
    files = _saves_on_disk(manager, sid)
    assert len(files) == 2, "the save of the step stays, the two reshuffles are ONE save"
    newest = manager.list_t3_ghosts(sid)[0]
    assert newest["plot_overrides"] == {"p": {"random_state": 22}}
    register = json.loads((manager.root / sid / "session.json").read_text())
    assert sorted(Path(s).name for a in register["audits"] for s in a["saves"]) == files, "the register names exactly the files on disk"


def test_a_reshuffle_never_replaces_the_save_of_a_step_and_a_step_after_it_starts_a_new_save(tmp_path):
    from app.modules.audit_session_save import save_audit_session
    manager, sid = make_session(Wide(tmp_path), [step("T1:T")], overrides={})
    first = _saves_on_disk(manager, sid)
    _reshuffle(manager, sid, [step("T1:T")], 5)
    assert set(first) < set(_saves_on_disk(manager, sid)) and len(_saves_on_disk(manager, sid)) == 2
    two_steps = [step("T1:T"), step("T1:U", reason="second")]
    assert save_audit_session({"session_id": sid, "audit_pipeline": two_steps, "plot_overrides": {"p": {"random_state": 5}}}, manager) is None
    _reshuffle(manager, sid, two_steps, 6)
    assert len(_saves_on_disk(manager, sid)) == 4, "the save of the step stays between the two reshuffles' saves: nothing is replaced"
    assert len(manager.list_t3_ghosts(sid)) == 4


def test_after_a_metadata_update_with_saving_on_the_newest_save_equals_the_view_and_the_steps_check_passes(tmp_path):
    """D-1337 (the session is saved in its final state), C4, D-1324: the metadata update re-applies the steps (`remeasured` and `measured_on` are put on them) and then saves through
    `_save_session_after_step` (the handler's `save_session`). With saving on, the newest save then holds the steps the view shows, so the export is not refused. With the save left out
    (what a setup with saving off, such as qa, does) the steps check refuses: MUTATION M1 (the save removed) fails the first assert of the second half."""
    import ast
    from app.modules import metadata_update as mu
    from app.modules.audit_session_save import save_audit_session
    manager, sid = make_session(Wide(tmp_path), [step("T1:T")], overrides={})
    before = [step("T1:T")]
    result = mu.reapply(before, lambda applied, node: (10, 7, None), version="m2", metadata_sha256="abc", now="2026-12-14T10:00:00")
    view = list(result.nodes)
    assert view[0].get("remeasured"), "the re-applied step carries the new measure: the view differs from the older save"
    assert session_part.steps_check(manager, sid, view, {})[0] == "refused", "before the save the newest save is the older one"
    assert save_audit_session({"session_id": sid, "audit_pipeline": view, "plot_overrides": {}}, manager) is None
    assert session_part.steps_check(manager, sid, view, {})[0] == "real"
    # the wiring: the handler's effect saves after it sets the new state (read from the source)
    src = (Path(__file__).resolve().parents[1] / "handlers" / "metadata_update_handlers.py").read_text()
    effect = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "_apply_steps_again_on_new_metadata")
    calls = [n.func.id for n in ast.walk(effect) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert "save_session" in calls, "the effect saves the session after the steps are applied again"
