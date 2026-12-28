"""The metadata update of a session (slice S7): the rule of the ids, the steps applied again and re-measured or set aside, the register and the Restore.

Decided (the ledger): the metadata is the only part of a session with versions (D-0713); the set of ids of a session is the ids of its main tables plus the ids of the previous
metadata (D-0985) and an update does not change it: a file that would change it is refused as a FILE, with the ids named (D-0986, D-0763); an update that leaves entities of
the session undescribed is allowed, with a warning that it is not complete (D-0714); repeated ids refuse the file (D-0775, D-0828); after an update each audit step is applied
again and re-measured, a step that cannot run is set aside and not applied (D-0715); there is no "update to the current recipe" (D-0958).

What each test expects is said in its name. Everything runs on small recipes under pytest's `tmp_path`; nothing in `config/` or `assets/` is written.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_metadata_update.py -q
"""
import contextlib
import hashlib
import io
from types import SimpleNamespace
from pathlib import Path

import pytest
import yaml

from app.modules import audit_log_use
from app.modules import metadata_update as mu
from app.modules import session_register as sr
from app.modules.audit_places import place_nodes
from app.modules.audit_trial import PlaceTrial
from app.modules.steps_effect import TRIAL_FOLDER
from app.modules.audit_view import PlaceAudit
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_import_check import Candidate, apply_import, check_candidates
from app.modules.session_data import session_files_of_register
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager, files_now, make_audit_step
from app.tests.live_session import live_session
from utils.recipe_factory import minimal_join, minimal_plot, minimal_recipe, minimal_schema, write_recipe
from app.modules import audit_log as L
from app.modules.audit_steps_table import step_facts
from utils.entity_words import EntityWords

RECIPE = "w"
DATA = "sample_id\tvalue\ns1\t1\ns2\t2\ns3\t3\n"
# the ids of the session: s1, s2, s3 (the data table) and s4 (the metadata alone holds it)
META = "sample_id\tcountry\tyear\ns1\tNO\t2001\ns2\tSE\t2002\ns3\tNO\t2003\ns4\tDK\t2004\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class World:
    """A recipe `w`: a data table A, a metadata file, a join `AM` (A left-joined on the metadata, the year cast to a whole number) and a plot on it."""

    def __init__(self, root: Path):
        self.root = root
        self.data = root / "data"
        self.data.mkdir(parents=True)
        (self.data / "A.tsv").write_text(DATA)
        self.meta = self.data / "meta.tsv"
        self.meta.write_text(META)
        schemas = {"A": minimal_schema({"sample_id": "String", "value": "Float64"}, entity_key="sample_id", label=Path(str(self.data / "A.tsv")).stem)}
        join = minimal_join(["A", "metadata_schema"], [
            {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"},
            {"action": "polars_cast", "columns": ["year"], "dtype": "Int64", "strict": True},
        ])
        recipe = minimal_recipe(RECIPE, schemas=schemas, joins={"AM": join}, plots={"p": minimal_plot("AM", {"x": "country"})})
        recipe["metadata_schema"] = minimal_schema({"sample_id": "String", "country": "String", "year": "String"}, entity_key="sample_id",
                                                   table_id="metadata_schema", label=Path(str(self.meta)).stem)
        self.recipes = root / "recipes"
        self.recipes.mkdir()
        write_recipe(self.recipes / f"{RECIPE}.yaml", recipe, data={"A": "../data/A.tsv", "metadata_schema": "../data/meta.tsv"})      # W5: the files are listed, relative to the recipe's folder (D-1148)
        (root / "raw").mkdir()
        self.orch = DataOrchestrator(self.recipes, example_base=root)
        self.store = root / "user" / "SPARMVET-VIZ_APP" / "session_intake" / "view"      # W4a: the intake folder of the view
        self.uploads = root / "uploads"
        self.uploads.mkdir()

    def upload(self, text: str, ds_id: str = "metadata_schema", name: str = "meta_v2.tsv") -> Candidate:
        path = self.uploads / f"{len(list(self.uploads.iterdir()))}_{name}"
        path.write_text(text)
        return Candidate(name=name, tmp_path=path, ds_id=ds_id)

    def check(self, *candidates):
        with contextlib.redirect_stdout(io.StringIO()):
            return check_candidates(self.orch, RECIPE, list(candidates))

    def apply(self, *candidates):
        with contextlib.redirect_stdout(io.StringIO()):
            return apply_import(self.orch, RECIPE, list(candidates), self.store)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# -- the rule of the ids (D-0985, D-0986, D-0714) ---------------------------------------------------------------------------------------------------------------------

def test_the_same_file_again_is_refused_as_identical(world):
    (verdict,) = world.check(world.upload(META))
    assert not verdict.ok


def test_a_file_that_adds_information_only_is_accepted(world):
    more = META.replace("s3\tNO\t2003", "s3\tFI\t2003")
    (verdict,) = world.check(world.upload(more))
    assert verdict.ok and verdict.warnings == ()


def test_a_new_id_refuses_the_file_names_the_id_and_keeps_nothing(world):
    out = world.apply(world.upload(META + "s9\tNO\t2009\n"))
    assert not out.ok and out.written == []
    error = out.verdicts[0].error
    assert "'s9'" in error and "not ids of this session" in error and "upload it again" in error
    assert world.orch.session_files(RECIPE) == {}, "the view still reads the earlier metadata"


def test_an_id_only_the_earlier_metadata_held_cannot_leave_the_set(world):
    without_s4 = "".join(line for line in META.splitlines(keepends=True) if not line.startswith("s4"))
    (verdict,) = world.check(world.upload(without_s4))
    assert not verdict.ok and "'s4'" in verdict.error and "missing from it" in verdict.error


def test_an_id_of_the_data_the_file_does_not_describe_is_allowed_and_told_not_complete(world):
    without_s3 = "".join(line for line in META.splitlines(keepends=True) if not line.startswith("s3"))
    (verdict,) = world.check(world.upload(without_s3))
    assert verdict.ok, verdict.error
    assert len(verdict.warnings) == 1 and "'s3'" in verdict.warnings[0] and "NOT complete" in verdict.warnings[0]


def test_repeated_ids_and_a_wrong_type_still_refuse_the_file(world):
    (repeated,) = world.check(world.upload(META + "s1\tNO\t2001\n"))
    assert not repeated.ok and "'s1'" in repeated.error
    (wrong,) = world.check(world.upload(META, ds_id="A", name="A.tsv"))
    assert not wrong.ok, "a file without the declared columns is refused by the ingestion's own read"
    (wrong_type,) = world.check(world.upload("sample_id\tvalue\ns1\tabc\n", ds_id="A", name="A.tsv"))
    assert not wrong_type.ok


def test_new_main_data_in_the_same_apply_is_another_session_and_its_metadata_is_not_checked_against_this_one(world):
    other_data = "sample_id\tvalue\ns7\t1\ns8\t2\n"
    other_meta = "sample_id\tcountry\tyear\ns7\tNO\t2001\ns8\tSE\t2002\n"
    verdicts = world.check(world.upload(other_data, ds_id="A", name="A.tsv"), world.upload(other_meta))
    assert all(v.ok for v in verdicts), [v.error for v in verdicts]


def test_the_rule_can_fail_check_id_set(world):
    assert mu.check_id_set({"a", "b"}, {"a", "b", "c"}, {"a", "b", "c", "d"}).new == ("d",)
    assert mu.check_id_set({"a", "b"}, {"a", "b", "c"}, {"a", "b"}).leaving == ("c",)
    check = mu.check_id_set({"a", "b"}, {"a", "b", "c"}, {"a", "c"})
    assert not check.refused and check.not_described == ("b",)


# -- the steps applied again (D-0715) ---------------------------------------------------------------------------------------------------------------------------

def _step(column: str, value, place: str, dtype: str = "String", op: str = "in"):
    return make_audit_step("filter_row", {"column": column, "op": op, "value": value, "dtype": dtype, "na": "remove"}, f"keep {value}", place=place)


def _trial(world, tmp_path):
    base = PlaceAudit(world.orch, tmp_path / "tables", tmp_path / TRIAL_FOLDER / "measure_base")
    return PlaceTrial(world.orch, base, tmp_path / TRIAL_FOLDER)


def _reapply(world, tmp_path, nodes, version="m2"):
    trial = _trial(world, tmp_path)
    sha = hashlib.sha256(Path(files_now(world.orch, RECIPE)["metadata_schema"]["path"]).read_bytes()).hexdigest()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return mu.reapply(nodes, mu.trial_try_step(trial, RECIPE, id_columns=["sample_id"]), version=version, metadata_sha256=sha, now="2026-12-02T10:00:00+01:00"), sha
    finally:
        trial.discard()


def test_after_an_update_each_step_is_re_measured_on_the_new_metadata(world, tmp_path):
    keep_no = _step("country", ["NO"], "T1:AM")
    first, _ = _reapply(world, tmp_path, [keep_no], version="m1")
    assert first.outcomes[0].rows == (4, 2), "s1 and s3 are NO; s4 is a line the completion added to A (D-0572)"
    out = world.apply(world.upload(META.replace("s2\tSE", "s2\tNO")))
    assert out.ok
    result, sha = _reapply(world, tmp_path, first.nodes)
    (outcome,) = result.outcomes
    assert outcome.state == mu.APPLIED_STATE and outcome.rows == (4, 3) and outcome.previous == (4, 2)
    (node,) = result.nodes
    assert node[mu.REMEASURED]["rows_after"] == 3 and node[mu.MEASURED_ON] == sha and mu.SET_ASIDE not in node
    assert "removes 1 of 4 rows here (before the update it removes 2 of 4 rows)" in mu.card_lines(node)[0]


def test_a_step_that_cannot_run_is_set_aside_not_applied_and_comes_back_when_the_metadata_is_fixed(world, tmp_path):
    step_at_join = _step("country", ["NO"], "T1:AM")
    step_at_a = _step("sample_id", ["s1", "s2"], "T1:A")
    # the file is readable (year is declared as text) and the recipe's own cast of the year fails on it: the joined table cannot be built, so a step that needs it cannot run
    assert world.apply(world.upload(META.replace("2002", "x"))).ok
    result, _ = _reapply(world, tmp_path, [step_at_a, step_at_join])
    assert {o.place: o.state for o in result.outcomes} == {"T1:A": mu.SET_ASIDE_STATE, "T1:AM": mu.SET_ASIDE_STATE}, "the plot reads AM, built from A"
    aside = mu.set_aside_nodes(result.nodes)
    assert len(aside) == 2 and aside[1][mu.SET_ASIDE]["metadata_version"] == "m2" and "polars_cast" in aside[1][mu.SET_ASIDE]["reason"]
    assert "No such file" not in aside[1][mu.SET_ASIDE]["reason"], "a file error of the machine is never the reason of a step"
    assert place_nodes(result.nodes) == [], "a step set aside is never applied (the audit copy, the plots, the export)"
    assert "SET ASIDE" in mu.card_lines(aside[0])[0] and any("SET ASIDE" in line for line in mu.result_lines(result))

    assert world.apply(world.upload(META, name="meta_v3.tsv")).ok
    again, _ = _reapply(world, tmp_path, result.nodes, version="m3")
    assert {o.place: o.state for o in again.outcomes} == {"T1:A": mu.BACK_STATE, "T1:AM": mu.BACK_STATE}
    assert not mu.set_aside_nodes(again.nodes) and len(place_nodes(again.nodes)) == 2


def test_a_step_set_aside_is_not_under_the_steps_after_it():
    """Pure: the step after a step that cannot run is tried WITHOUT it (it is not applied), and the order of the list is kept."""
    seen = []

    def try_step(applied, node):
        seen.append((node["id"], [n["id"] for n in applied]))
        return "it cannot run" if node["id"] == "b" else (5, 4, None)
    nodes = [{"id": i, "place": "T1:A"} for i in "abc"]
    result = mu.reapply(nodes, try_step, version="m2", metadata_sha256="h", now="t")
    assert seen == [("a", []), ("b", ["a"]), ("c", ["a"])]
    assert [n["id"] for n in result.nodes] == ["a", "b", "c"] and [o.state for o in result.outcomes] == ["applied", "set aside", "applied"]


def test_needs_reapply_reads_the_hash_each_step_was_measured_on():
    node = {"place": "T1:A", "id": "x", mu.MEASURED_ON: "abc"}
    assert not mu.needs_reapply([node], "abc") and mu.needs_reapply([node], "def")
    assert mu.needs_reapply([{"place": "T1:A", "id": "y"}], "abc"), "a step saved before S7 is applied again once"
    assert not mu.needs_reapply([node], None), "a recipe with no metadata has nothing to apply again"
    assert not mu.needs_reapply([], "abc")


# -- the register and the Restore ---------------------------------------------------------------------------------------------------------------------------

def _files(meta_sha, meta_path="meta.tsv"):
    return {"A": {"path": "A.tsv", "sha256": "aaa"}, "metadata_schema": {"path": meta_path, "sha256": meta_sha}}


def test_going_back_to_a_metadata_the_session_already_had_reuses_its_version():
    reg = sr.new_register(RECIPE, "r1", _files("m-one"))
    assert sr.note_metadata(reg, _files("m-two")) and reg["current_metadata_version"] == "m2"
    assert sr.note_metadata(reg, _files("m-one")) and reg["current_metadata_version"] == "m1"
    assert [v["id"] for v in reg["metadata_versions"]] == ["m1", "m2"], "the same bytes are the same version, not a third one"
    assert reg["events"][-1]["kind"] == "metadata_update" and (reg["events"][-1]["from"], reg["events"][-1]["to"]) == ("m2", "m1")
    assert not sr.note_metadata(reg, _files("m-one"))


def test_a_save_records_the_metadata_it_was_made_on_and_restore_reads_that_version(tmp_path):
    manager = SessionManager(tmp_path / "user")
    reg = manager.ensure_register(RECIPE, _files("m-one"))
    sid = reg["session_id"]
    upload = tmp_path / "intake" / "data" / "m-two.tsv"
    upload.parent.mkdir(parents=True)
    upload.write_text("sample_id\tcountry\nS1\tNO\n")
    stored = {"original_name": "meta_v2.tsv", "sha256": "m-two", "path": str(upload), "source": sr.SOURCE_UPLOADED}      # W4a: copied into the session's folder by `ensure_register`
    manager.ensure_register(RECIPE, _files("m-two"), prefer=sid, intake={"metadata_schema": stored})
    node = _step("country", ["NO"], "T1:A")
    saved = manager.write_t3_ghost(session_id=sid, audit_steps=[node])
    import json
    ghost = json.loads(Path(saved).read_text())
    assert (ghost["metadata_version"], ghost["metadata_sha256"]) == ("m2", "m-two")
    assert manager.list_t3_ghosts(sid)[0]["metadata_version"] == "m2", "the Restore reads it from the scanned save"
    # a reload: the view reads the recipe's own metadata again, the register goes back to m1
    reg = manager.ensure_register(RECIPE, _files("m-one"), prefer=sid)
    assert reg["current_metadata_version"] == "m1"
    mapping = session_files_of_register(reg, manager.folder_of(sid), metadata_version=ghost["metadata_version"])
    assert mapping["metadata_schema"].sha256 == "m-two", "Restore reads the metadata the save was made on"
    assert mapping["metadata_schema"].path.is_file() and mapping["metadata_schema"].path.is_relative_to(manager.folder_of(sid)), "the version is in the session's own folder (D-1036 point 1)"
    assert "metadata_schema" not in session_files_of_register(reg, manager.folder_of(sid)), "without a version: the current one (m1, read at the recipe's place)"


# -- the export: a step set aside is named, never applied, and the rows are the ones measured again -------------------------------------------------------------

def test_the_export_names_a_step_set_aside_and_the_decision_is_partial():
    from app.handlers.export_handlers import _SET_ASIDE_HEADING, _set_aside_lines
    from app.modules.audit_add import coverage_sentences, decisions
    applied = {"id": "d1", "place": "T1:A", "action": "filter_row", "params": {"column": "country"}, "reason": "r", "decision_places": ["T1:A", "T1:AM"],
               "rows_before": 3, "rows_after": 2, "remeasured": {"rows_before": 4, "rows_after": 3}}
    aside = {"id": "d1", "place": "T1:AM", "place_words": "Table AM (tier 1)", "action": "filter_row", "params": {"column": "country"}, "reason": "r",
             "decision_places": ["T1:A", "T1:AM"], "set_aside": {"metadata_version": "m2", "reason": "the join cannot be built"}}
    (d,) = decisions([applied, aside], set_aside=[("d1", "T1:AM")])
    assert d["written"] == ["T1:A"] and d["set_aside"] == ["T1:AM"] and d["not_written"] == [] and d["partial"]
    assert d["rows"]["T1:A"] == (4, 3), "the rows of the export are the ones measured again after the update"
    (sentence,) = coverage_sentences([applied, aside], set_aside=[("d1", "T1:AM")])
    assert "SET ASIDE (written, not applied" in sentence and "PARTIAL DECISION" in sentence and "NOT written" not in sentence
    (line,) = _set_aside_lines([aside])
    assert "Table AM (tier 1)" in line and "set aside on metadata m2: the join cannot be built" in line and "NOT applied" in _SET_ASIDE_HEADING


# -- D-1020, D-1021: an upload identical to the metadata in use is refused; equal to an earlier version it is a change back --------------------------------------------

def _tree(root: Path) -> dict:
    return {str(f): f.read_bytes() for f in sorted(root.rglob("*")) if f.is_file()} if root.exists() else {}


def test_an_upload_identical_to_the_metadata_in_use_is_refused_and_writes_nothing(world):
    before = sorted(world.store.rglob("*")) if world.store.exists() else []
    tree_before = _tree(world.root / "user")
    (verdict,) = world.check(world.upload(META))
    assert not verdict.ok and "already uploaded and in use" in verdict.error
    out = world.apply(world.upload(META))
    assert not out.ok and out.kept == [] and out.tables_written == []
    assert (sorted(world.store.rglob("*")) if world.store.exists() else []) == before, "nothing is written"
    assert _tree(world.root / "user") == tree_before, "no session register, no audit log, no store file is written"


def test_a_table_that_reads_the_metadata_file_is_refused_when_its_upload_is_the_metadata_in_use(tmp_path):
    # D-1018 / D-1020 (PROVISIONAL reading): table B reads the same file as the metadata
    w = World(tmp_path)
    raw = yaml.safe_load((w.recipes / f"{RECIPE}.yaml").read_text())
    raw["data_schemas"]["B"] = minimal_schema({"sample_id": "String", "country": "String", "year": "String"}, entity_key="sample_id", table_id="B", label=Path(str(w.meta)).stem)
    write_recipe(w.recipes / f"{RECIPE}.yaml", raw, data={"A": "../data/A.tsv", "metadata_schema": "../data/meta.tsv", "B": "../data/meta.tsv"})
    clear_data_analysis_recipe_cache()
    (same,) = w.check(w.upload(META, ds_id="B"))
    assert not same.ok and "already uploaded and in use" in same.error
    (other,) = w.check(w.upload(META.replace("2004", "2005"), ds_id="B"))
    assert "already uploaded and in use" not in other.error


def test_same_ids_but_any_other_byte_changed_is_not_identical(world):
    (verdict,) = world.check(world.upload(META.replace("2004", "2005")))
    assert verdict.ok, "the ids are the same, the bytes are not: the normal check"
    (verdict,) = world.check(world.upload(META.rstrip("\n")))
    assert verdict.ok, "a missing final newline is another file"


def test_m1_then_m2_then_m1_again_is_a_change_back_rebuilt_remeasured_and_recorded(world, tmp_path):
    manager = SessionManager(tmp_path / "user")
    keep_no = _step("country", ["NO"], "T1:AM")
    first, _ = _reapply(world, tmp_path, [keep_no], version="m1")
    reg = manager.ensure_register(RECIPE, files_now(world.orch, RECIPE))
    assert world.apply(world.upload(META.replace("s2\tSE", "s2\tNO"))).ok
    manager.ensure_register(RECIPE, files_now(world.orch, RECIPE), prefer=reg["session_id"])
    assert manager.metadata_change["to"] == "m2"
    # m1 again: the bytes of the file the session read at first, and no longer the metadata in use
    assert not world.check(world.upload(META.replace("s2\tSE", "s2\tNO")))[0].ok, "m2 is in use: refused"
    out = world.apply(world.upload(META))
    assert out.ok, "equal to an earlier version, not the current one: accepted"
    back = manager.ensure_register(RECIPE, files_now(world.orch, RECIPE), prefer=reg["session_id"])
    change = manager.metadata_change
    assert (change["from"], change["to"], change["same_bytes_as"]) == ("m2", "m1", "m1") and "metadata_schema" in change["tables_rebuilt"]
    assert back["events"][-1]["kind"] == "metadata_update" and back["current_metadata_version"] == "m1"
    result, _ = _reapply(world, tmp_path, first.nodes, version="m1")
    (outcome,) = result.outcomes
    assert outcome.state == mu.APPLIED_STATE and outcome.rows == (4, 2), "re-applied and re-measured on the metadata of m1 again"
    state = {"session_id": live_session(tmp_path, reg["session_id"]), "data_analysis_recipe_sha256": "r", "data_batch_hash": "d"}
    assert audit_log_use.record_metadata_change(tmp_path, state, RECIPE, change) is None
    assert "metadata_changed" in [r["event"] for r in audit_log_use.log_of(tmp_path, state, RECIPE).read()]


def test_the_samples_removed_are_counted_anew_on_the_new_metadata_and_not_from_the_previous_upload(world, tmp_path):
    """D-1338: the distinct sample ids that lose all their rows are measured again with the rows. m1: keep NO removes s2 and s4; after s2 moves to NO only s4 is removed; an update that
    changes nothing gives the same counts; both against the original recipe's table at the place, never the previous upload."""
    keep_no = _step("country", ["NO"], "T1:AM")
    first, _ = _reapply(world, tmp_path, [keep_no], version="m1")
    assert first.nodes[0][mu.REMEASURED]["samples_removed"] == 2 and first.nodes[0][mu.REMEASURED]["samples_note"] == "by the column sample_id"
    assert world.apply(world.upload(META.replace("s2\tSE", "s2\tNO"))).ok
    moved, _ = _reapply(world, tmp_path, first.nodes)
    again = moved.nodes[0][mu.REMEASURED]
    assert again["rows_after"] == 3 and again["samples_removed"] == 1, "s2 is kept now: only s4 lost all its rows"
    assert moved.outcomes[0].samples == 1 and mu.event_steps(moved)[0]["samples_removed"] == 1
    same, _ = _reapply(world, tmp_path, moved.nodes, version="m3")
    assert same.nodes[0][mu.REMEASURED]["samples_removed"] == 1 and same.nodes[0][mu.REMEASURED]["rows_after"] == 3, "a re-measure on unchanged metadata gives the same counts (the app refuses an identical upload)"
    assert world.apply(world.upload(META.replace("s2\tSE", "s2\tNO").replace("s3\tNO", "s3\tSE"), name="meta_s3_moved.tsv")).ok
    more, _ = _reapply(world, tmp_path, same.nodes, version="m4")
    assert more.nodes[0][mu.REMEASURED]["samples_removed"] == 2, "the count follows the new data (s3 and s4 are out); it is not the previous upload's 1 plus a change"


def test_a_column_drop_is_remeasured_with_no_samples_asked_for(world, tmp_path):
    """A column drop removes no row, so no sample: no ids are asked of the trial for it."""
    class Spy:
        asked = []

        def try_step(self, recipe_id, applied, nodes, plans):
            return SimpleNamespace(error=None, effects=[SimpleNamespace(place=nodes[0]["place"], rows_before=4, rows_after=4)])

        def removed_ids(self, place, id_columns):
            Spy.asked.append(place)
            return {"column": "sample_id", "ids": [], "distinct": 0, "why": ""}
    drop = {"id": "d", "place": "T1:A", "node_type": "drop_column", "params": {"column": "x"}}
    result = mu.reapply([drop], mu.trial_try_step(Spy(), RECIPE, id_columns=["sample_id"]), version="m2", metadata_sha256="h", now="t")
    assert Spy.asked == [] and result.nodes[0][mu.REMEASURED]["samples_removed"] is None


def test_a_step_applied_again_keeps_the_names_it_removes_now_for_the_log_and_the_export_not_the_register(world, tmp_path):
    """D-2064: the names are measured again with the counts; the audit log gets them, the register keeps the number only."""
    first, _ = _reapply(world, tmp_path, [_step("country", ["NO"], "T1:AM")], version="m1")
    (node,) = first.nodes
    names = node[mu.REMEASURED]["samples_removed_ids"]
    assert names and len(names) == node[mu.REMEASURED]["samples_removed"] and "s2" in names and "s1" not in names
    (logged,) = mu.event_steps(first, names=True)
    assert logged["removed_ids"] == names
    assert "removed_ids" not in mu.event_steps(first)[0]
    view = L.render_view([{"seq": 1, "time": "t", "event": L.EVENT_REAPPLIED, "metadata_version": "m1", "step_results": [logged], "hash": "h"}])
    assert f"Ids: {len(names)} lost all their rows here: {', '.join(names)}" in view
    [fact] = step_facts([{**node, "action": node["node_type"]}], [], EntityWords("sample", "samples"))
    assert fact["removed_ids"] == names
