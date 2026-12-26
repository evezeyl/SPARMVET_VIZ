"""What the export says of audit steps written at a table (HOME audit, demo step 4): `audit_places.place_step_records`, and what HOME's audit copy (`audit_places.audit_copy_for`) writes.

The export writes no recipe with the steps baked in any more (ES-6, ADR-108, D-1311): the steps travel as the saved steps of the session part.

Proved on the demo `1_test_data_ST22_dummy` (the engine builds the tables):
- the record of a step names its place in words, the plot it was started from, the reason and the plots built from the place (the graph's, not a guess);
- a step at a table the recipe does not have, or a defective step, is refused with its id and place; the plan book reaches the key-drop rule;
- the comment of a step is reason, note and date (D-1291).

Mutation index (each seen failing): MUTATION X2 `place_step_records` lists no plot.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_places_export.py -q
"""
from pathlib import Path

import pytest
from utils import key_drop
from utils.entity_words import EntityWords
from app.tests.listed_data import copy_listing
import yaml
from utils.strict_yaml import dump_plain

from utils.audit_copy import AuditCopyError, all_audit_steps
from app.modules.audit_places import audit_copy_for, place_namer, place_step_records
from utils.declared_plans import declared_plan_book
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from utils.recipe_graph import build_graph

ROOT = Path(__file__).resolve().parents[2]
RECIPE_ID = "1_test_data_ST22_dummy"
PIPELINES = ROOT / "testing" / "recipes"


def node(place="T1:ResFinder", column="identity", op="lt", value=99, reason="keep the hits below 99 for this check"):
    return make_audit_step("filter_row", {"column": column, "op": op, "value": value, "na": "remove"}, reason=reason,
                           place=place, started_from="subtab_amr_heatmap")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(PIPELINES, example_base=ROOT)
    loaded = load_data_analysis_recipe(PIPELINES / f"{RECIPE_ID}.yaml")
    graph = build_graph(loaded.raw)
    yield {"orch": orch, "loaded": loaded, "graph": graph, "plans": compose_plan_book(orch, RECIPE_ID, loaded, graph), "root": tmp_path_factory.mktemp("export")}
    clear_data_analysis_recipe_cache()


def test_the_record_of_a_step_names_the_place_the_reason_and_the_plots_built_from_it(world):
    n = node()
    (record,) = place_step_records(world["graph"], [n], world["loaded"].raw)
    assert record["place"] == "T1:ResFinder" and record["place_words"] == "T1: ResFinder" == place_namer(world["loaded"].raw, world["graph"])("T1:ResFinder")
    assert record["started_from"] == "amr_heatmap" and record["reason"].startswith("keep the hits") and record["action"] == "filter_row"
    assert record["params"]["column"] == "identity" and record["id"] == n["id"]
    assert record["plots"] == [p for p in world["graph"].plots() if f"P:{p}" in world["graph"].below("T1:ResFinder")]
    assert record["plots"], "the plots built from the table are not empty (a test that compares two empty lists proves nothing)"
    assert "amr_heatmap" in record["plots"] and "mlst_bar" not in record["plots"]
    assert place_step_records(world["graph"], [], world["loaded"].raw) == []


def test_the_audit_copy_of_a_list_with_a_note_at_the_place_carries_it_after_the_reason(world):
    """D-0782 point 1: the optional note of a place is written with the reason in the step's comment of HOME's audit copy (D-1291)."""
    noted = {**node(), "place_note": "second plate"}
    step = audit_copy_for(world["loaded"].raw, [noted], world["plans"]).recipe["data_schemas"]["ResFinder"]["tier1"]["steps"][-1]
    assert step["comment"] == "keep the hits below 99 for this check; Note at this place: second plate"   # no verified_at on this node: no date part
    assert audit_copy_for(world["loaded"].raw, [node()], world["plans"]).recipe["data_schemas"]["ResFinder"]["tier1"]["steps"][-1]["comment"] == "keep the hits below 99 for this check"


def test_a_step_at_a_table_the_recipe_does_not_have_is_refused(world):
    with pytest.raises(AuditCopyError, match="no_such_table"):
        audit_copy_for(world["loaded"].raw, [node(place="T1:no_such_table")], world["plans"])


# ------------------------------------------------------------------ the export re-checks every step as "Add to audit pipeline" did
def _bad_steps(world):
    drop_key = make_audit_step("drop_column", {"column": "sample_id"}, reason="drop the key", place="T1:ResFinder", started_from="subtab_amr_heatmap")
    return {
        "join key drop": (drop_key, "sample_id"),
        "step at the metadata": (node(place="T1:metadata_schema", column="Year", op="gt", value=1), "metadata"),
        "empty reason": (node(reason=""), "reason"),
        "table gone": (node(place="T1:no_such_table"), "no_such_table"),
    }


@pytest.mark.parametrize("case", ["join key drop", "step at the metadata", "empty reason", "table gone"])
def test_a_defective_step_is_refused_by_the_audit_copy_with_its_id_and_place(world, case):
    bad, word = _bad_steps(world)[case]
    with pytest.raises(AuditCopyError) as err:
        audit_copy_for(world["loaded"].raw, [node(), bad], world["plans"])
    assert bad["id"] in str(err.value) and word in str(err.value), str(err.value)


def test_a_valid_list_still_makes_the_audit_copy(world):
    assert audit_copy_for(world["loaded"].raw, [node()], world["plans"]).recipe["data_schemas"]["ResFinder"]["tier1"]["steps"][-1]["column"] == "identity"


# ------------------------------------------------------------------ the session keeps a step written at a table
def test_a_saved_and_restored_session_keeps_the_step_with_its_place_and_the_format_number_is_the_current_one(tmp_path):
    from app.modules.session_manager import SESSION_FORMAT_VERSION, SessionManager, split_key_drops
    assert SESSION_FORMAT_VERSION == 11, "the stored form changed (S1: a session is a register with a stable id; FLOW-3: the steps are ONE flat list `audit_pipeline`, each with its place T1, T2 or T3; W4a: the session is a sandbox folder, D-1024): an older file is refused, never converted"
    sm = SessionManager(tmp_path)
    from app.tests.register_seed import data_files, write_register
    key = "s_20261128T100215_aaaaaa"
    write_register(sm, key, data_files(tmp_path / "d"), recipe_id=RECIPE_ID)
    step = node()
    sm.write_t3_ghost(key, audit_steps=[step])
    saves, skipped = sm.scan_t3_ghosts(key)
    assert skipped == [] and saves[0]["schema_version"] == SESSION_FORMAT_VERSION
    back = saves[0]["audit_pipeline"]
    assert back == [step] and back[0]["place"] == "T1:ResFinder" and back[0]["started_from"] == "subtab_amr_heatmap" and back[0]["reason"]


def test_a_save_with_the_old_file_name_is_not_read(tmp_path):
    """D-0823: the save of the audit steps is `audits/<id>/audit_<time>.json`; a file named `t3_<time>.json` is of an older version and is not read (MUTATION: the scan reads both names)."""
    from app.modules.session_manager import SESSION_FORMAT_VERSION, SessionManager
    from app.tests.register_seed import write_raw_save
    sm = SessionManager(tmp_path)
    key = "s_20261128T100215_aaaaaa"
    ghost = {"session_id": key, "saved_at": "2026-12-01T00:00:00", "schema_version": SESSION_FORMAT_VERSION, "audit_pipeline": [], "plot_overrides": {}}
    write_raw_save(sm, key, ghost, "t3_20261201T000000.json")
    assert sm.scan_t3_ghosts(key)[0] == [], "an older file name is not a save"
    write_raw_save(sm, key, ghost, "audit_20261201T000001.json")
    assert len(sm.scan_t3_ghosts(key)[0]) == 1


@pytest.mark.parametrize("old_number", [3, 4, 5, 6, 7])
def test_a_file_of_the_older_format_is_refused_not_converted(tmp_path, old_number):
    """3: before the steps written at a table; 4: before the steps written at a plot's tier 3 went into the same list (format 5); 5: before the one flat list `audit_pipeline` (format 6, FLOW-3)."""
    import json
    from app.modules.session_manager import LegacySessionError, SessionManager
    sm = SessionManager(tmp_path)
    from app.tests.register_seed import write_raw_save
    key = "s_20261128T100215_aaaaaa"
    write_raw_save(sm, key, {"session_id": key, "saved_at": "2026-11-01T00:00:00", "schema_version": old_number, "audit_pipeline": [], "plot_overrides": {}}, "audit_20261101T000000.json")
    with pytest.raises(LegacySessionError, match="older version of the app and cannot be opened"):
        sm.scan_t3_ghosts(key)


def test_restore_judges_a_stored_key_drop_at_its_own_place_and_keeps_the_filter(world):
    from app.modules.session_manager import split_key_drops
    keep = node()
    drop_key = make_audit_step("drop_column", {"column": "sample_id"}, reason="no", place="T1:ResFinder", started_from="subtab_amr_heatmap")
    kept, refused = split_key_drops([keep, drop_key], world["loaded"].raw, world["plans"])
    assert kept == [keep], "the filter is restored"
    assert [r["id"] for r in refused] == [drop_key["id"]] and "sample_id" in refused[0]["problem"]


def test_the_plan_book_reaches_the_key_drop_rule_of_the_audit_copy(world, monkeypatch):
    """MUTATION P1 (seen failing): `audit_copy_for` does not hand `plans` on. With the engine's plan book this drop of a key is followed and accepted; without it (names only) the rule refuses it."""
    drop = make_audit_step("drop_column", {"column": "year"}, reason="drop it", place="T2:samples_with_era", started_from="subtab_mlst_bar")
    raw = world["loaded"].raw
    monkeypatch.setattr(key_drop.DropGate, "later_use_problem", lambda self, place, columns: None)     # this test is about the KEY rule; a plot draws `year` (the later-use rule has its own tests)
    assert audit_copy_for(raw, [drop], world["plans"]).recipe
    with pytest.raises(AuditCopyError):
        audit_copy_for(raw, [drop], declared_plan_book(world["graph"]))


def test_an_audit_recipe_with_a_drop_of_a_followed_key_is_refused_by_the_recipes_folder_only_as_an_audit_recipe(world, tmp_path, monkeypatch):
    """D-1280, D-1290: an audit recipe (HOME's audit copy, `audit_copy_for` with the engine's plan book, under the id `<id>_audit` with `info.audit_of`; the export writes none now, ADR-108) holds a drop of a key the plan follows. It no longer opens in the recipes
    folder: the gate refuses it as an audit recipe (AU05) and on no other ground (a session opens it). The key-drop part of ST08 is judged in the profile `audit` only, where an audit
    step is accepted: by the plan when it is given, else by names, as AU04 did. Before D-1290 `run` also judged it, so that the app's own export passed HOME's gate.
    MUTATION K1 (seen failing): `is_audit_recipe` is true in every profile -> the run check judges the drop (ST08) and the gate does not name AU05."""
    from app.modules.name_budget import name_problem
    from app.shared.gate import validate_data_analysis_recipe
    from utils.recipe_check import check_recipe
    drop = make_audit_step("drop_column", {"column": "year"}, reason="drop it", place="T2:samples_with_era", started_from="subtab_mlst_bar")
    monkeypatch.setattr(key_drop.DropGate, "later_use_problem", lambda self, place, columns: None)     # the copy is made as an older session made it; the KEY rule is what is judged here
    exported = audit_copy_for(world["loaded"].raw, [drop], world["plans"]).recipe
    exported["id"] = f"{RECIPE_ID}_audit"
    exported["info"] = {**(exported.get("info") or {}), "audit_of": RECIPE_ID}
    st08 = lambda result: [p for p in result.problems if p.code == "ST08"]          # noqa: E731
    assert st08(check_recipe(exported, "run")) == [], "the run check does not judge a key drop (it refuses the audit step as such, AU05)"
    assert st08(check_recipe(exported, "build")) == []
    path = tmp_path / f"{exported['id']}.yaml"
    path.write_text(dump_plain(exported, sort_keys=False, allow_unicode=True), encoding="utf-8")
    copy_listing(Path(__file__).resolve().parents[2] / "testing" / "recipes" / f"{RECIPE_ID}.data.yaml", tmp_path / f"{exported['id']}.data.yaml", RECIPE_ID)
    problems = validate_data_analysis_recipe(path, name_check=name_problem)
    assert [p.location for p in problems if "AU05" in str(p)] and not [p for p in problems if "YET follow" in str(p) or "ST08" in str(p)], "D-1290: the recipes folder refuses it as an audit recipe (AU05), on no other ground"
    # the rule is still there, in the profile of a session: with a plan given it judges, and without one it judges by names, as AU04 did
    assert st08(check_recipe(exported, "audit", plans=declared_plan_book(world["graph"]))), "names-only plan: the drop is refused when the plan is given"
    assert st08(check_recipe(exported, "audit")), "profile audit without a plan judges by names (AU04)"


# --- D-1291: the comment of an audit step is "<reason>; Note at this place: <note>; <date>" ---------------------------------------------------------------------------------
WHEN = "2026-12-13T10:20:30+01:00"
DAY = "2026-12-13"
REASON = "keep the hits below 99 for this check"


@pytest.mark.parametrize("fields, expected", [
    ({}, REASON),                                                                                        # no note, no date (an unstamped node)
    ({"verified_at": WHEN}, f"{REASON}; {DAY}"),                                                        # no note: the note part is left out
    ({"place_note": "second plate", "verified_at": WHEN}, f"{REASON}; Note at this place: second plate; {DAY}"),
    ({"place_note": "second plate"}, f"{REASON}; Note at this place: second plate"),
    ({"place_note": "   ", "verified_at": WHEN}, f"{REASON}; {DAY}"),                                   # a note of spaces only is no note
    ({"place_note": "", "verified_at": WHEN}, f"{REASON}; {DAY}"),
    ({"place_note": "  padded  ", "verified_at": WHEN}, f"{REASON}; Note at this place: padded; {DAY}"),
    ({"place_note": "a; b", "verified_at": WHEN}, f"{REASON}; Note at this place: a; b; {DAY}"),       # "; " inside the note: nothing splits the comment back
])
def test_the_comment_of_an_audit_step_is_reason_note_date(fields, expected):
    from app.modules.audit_places import audit_comment
    assert audit_comment({**node(), **fields}) == expected


@pytest.mark.parametrize("when, day", [
    ("2026-12-13T23:59:30+01:00", "2026-12-13"),    # just before local midnight: the local day, not the UTC one
    ("2026-12-13T00:00:30+01:00", "2026-12-13"),    # just after local midnight (UTC is the 12th)
    ("2026-12-13T23:59:30-08:00", "2026-12-13"),
    ("2026-12-13", "2026-12-13"),
    ("2026-12-13T10:20:30", "2026-12-13"),
])
def test_the_date_is_the_local_day_of_verified_at(when, day):
    from app.modules.audit_places import audit_comment
    assert audit_comment({**node(), "verified_at": when}) == f"{REASON}; {day}"


@pytest.mark.parametrize("when", ["yesterday", "2026-13-45T10:00:00", "13/12/2026", "2026-12-1", "2026-12-13T99:00:00"])
def test_an_invalid_verified_at_leaves_the_date_out_never_a_broken_date(when):
    from app.modules.audit_places import audit_comment
    assert audit_comment({**node(), "verified_at": when}) == REASON


def test_a_reason_with_a_semicolon_is_kept_whole():
    from app.modules.audit_places import audit_comment
    assert audit_comment({"reason": "low quality; resequenced", "verified_at": WHEN}) == f"low quality; resequenced; {DAY}"


@pytest.mark.parametrize("reason", ["", "   ", "\t\n", None, 5])
@pytest.mark.parametrize("extra", [{}, {"place_note": "a note"}, {"verified_at": WHEN}, {"place_note": "a note", "verified_at": WHEN}])
def test_a_blank_or_missing_reason_is_refused_before_the_comment_is_built(reason, extra):
    from app.modules.audit_places import audit_comment
    with pytest.raises(AuditCopyError, match="needs its reason"):
        audit_comment({**node(), "reason": reason, **extra})


def test_a_node_without_a_reason_key_is_refused():
    from app.modules.audit_places import audit_comment
    n = node()
    n.pop("reason", None)
    with pytest.raises(AuditCopyError, match="needs its reason"):
        audit_comment(n)


def test_a_date_of_spaces_gives_no_date_part_and_a_non_string_note_gives_clean_text():
    """A missing `verified_at` leaves the date part out, so spaces only do too; a note that is not text is written as text, None is no note (never the word None)."""
    from app.modules.audit_places import audit_comment
    assert audit_comment({**node(), "verified_at": "   "}) == REASON
    assert audit_comment({**node(), "place_note": None, "verified_at": None}) == REASON
    assert audit_comment({**node(), "place_note": 7}) == f"{REASON}; Note at this place: 7"


def test_audit_copy_for_refuses_a_blank_reason_in_a_node_list(world):
    n = {**node(), "reason": "  "}
    with pytest.raises(AuditCopyError, match="needs its reason"):
        audit_copy_for({"id": "x", "data_schemas": {}}, [n])


def test_the_audit_copy_writes_the_comment_with_the_note_and_the_date(world):
    """D-1280 one form: the comment of a step of HOME's audit copy holds the reason, the note and the date."""
    noted = {**node(), "place_note": "second plate", "verified_at": WHEN}
    (found,) = all_audit_steps(audit_copy_for(world["loaded"].raw, [noted], world["plans"]).recipe)
    assert found.step["comment"] == f"{REASON}; Note at this place: second plate; {DAY}"


def test_the_note_and_the_date_are_not_in_the_user_verified_record_only_in_the_comment(world):
    """"User verified" stays in audit_steps.yaml: the recipe step carries no `user_verified` key."""
    noted = {**node(), "place_note": "n", "verified_at": WHEN, "user_verified": True}
    baked = audit_copy_for(world["loaded"].raw, [noted], world["plans"]).recipe["data_schemas"]["ResFinder"]["tier1"]["steps"][-1]
    assert "user_verified" not in baked and "verified_at" not in baked and "verified_by" not in baked


# ------------------------------------------------------------------ walk W3: the id of a step in the report is the id of audit_steps.yaml, in words
def _two_nodes():
    return [node(), node(place="T1:ResFinder", column="identity", op="gt", value=50, reason="and nothing above 50")]


def test_every_id_of_the_audit_copy_maps_to_the_node_audit_steps_yaml_holds(world):
    """The copy writes `audit_<8 hex>_<k>` for every step; `node_of_copy_step` gives back the node whose id audit_steps.yaml holds. The keys are EXACTLY the copy's ids."""
    from app.modules.audit_places import node_of_copy_step
    nodes = _two_nodes()
    copy = audit_copy_for(world["loaded"].raw, nodes, world["plans"])
    found = node_of_copy_step(nodes)
    assert set(found) == {s.step_id for s in all_audit_steps(copy.recipe)} and len(found) == 2
    assert [found[s.step_id] for s in all_audit_steps(copy.recipe)] == [n["id"] for n in nodes]      # the k-th step is the k-th node
    assert node_of_copy_step([]) == {}


def test_the_report_line_names_the_step_by_its_words_and_the_id_audit_steps_yaml_holds(world):
    from app.modules import export_places as ep
    from app.modules.audit_steps_table import step_facts
    nodes = _two_nodes()
    copy = audit_copy_for(world["loaded"].raw, nodes, world["plans"])
    audit_graph = build_graph(copy.recipe)
    place = ep.place_file_of(audit_graph, "T1:ResFinder")
    index = ep.ExportIndex(world["graph"], [ep.WrittenFile(place, True, "ResFinder/T1_audited.tsv", rows=1, columns=1)], lambda t: t, audit_graph,
                           name_of=place_namer(world["loaded"].raw, audit_graph))
    from app.modules.audit_places import node_of_copy_step
    records = place_step_records(world["graph"], nodes, world["loaded"].raw)
    facts = dict(zip([r["id"] for r in records], step_facts(records, [], EntityWords())))
    words = {cid: f"{facts[nid]['what']} at {facts[nid]['where']} (step {nid} in audit_steps.yaml)" for cid, nid in node_of_copy_step(nodes).items()}
    line = ep.audited_file_sentences(index, step_words=words)[0]
    assert all(n["id"] in line for n in nodes), "the id audit_steps.yaml holds is in the line"
    assert "T1: ResFinder" in line and "identity" in line, "the place and the condition are in the line"
    assert not any(s.step_id in line for s in all_audit_steps(copy.recipe)), "the audit recipe's own id is not what the reader gets"
    # an id that has no words is written as it is and says so, never dropped
    unknown = ep.audited_file_sentences(index)[0]
    assert "is not in audit_steps.yaml" in unknown
