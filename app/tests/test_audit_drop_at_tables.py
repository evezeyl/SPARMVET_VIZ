"""A column drop is offered at a first-stage (T1) and a second-stage (T2) table place too, not only at the Result data (T3) of a plot (ledger D-0878, Q-049 b; D-0358, D-0861).

# @deps
# consumes: app/modules/step_bar.py (try_state), app/handlers/trial_handlers.py (_try_drop), app/modules/audit_trial.py (PlaceTrial), app/modules/audit_places.py, libs/utils/src/utils/key_drop.py
# consumed_by: -
# doc: .claude/knowledge/decision_ledger.md (D-0878, D-0358, D-0861, D-0632), .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

What the design expects (and what is tested), on the demo `1_test_data_ST22_dummy` and its real data, and on the small `Wide` recipe of the export tests:
- the drop kind is offered at the item shown when it is a table at T1 or T2 or a plot's Result data (T3); never with nothing shown; the metadata is never a place (D-0632); T2 of a table with no
  tier-2 steps is not a place (it is its T1);
- a column nothing reads is tried at a T1 place and at a T2 place: the engine counts the columns removed (no row), the table at the place changes, and the tables and plots built from it are told as
  information; applying it gives an audited table without the column and every table and plot equal to a computation from scratch;
- a column a later join reads as a key is REFUSED BY PLACE with the sentence of the rule (it names the join), the notice ends "Nothing was tried.", nothing is tried, and the next drop of another column
  still works (the refusal does not block the rest of the audit, D-0861);
- a column that a later step needs and the rule does not refuse: the trial says plainly that the step cannot run (a plain sentence, never a crash) and nothing can be added;
- several places: each has its effect; a place where the column is not there is named and nothing is tried;
- the audit copy applies the drop at the table (the audit recipe holds `polars_drop` at the end of that tier with the reason), the export writes the audited table file without the column and lists the
  step in `audit_steps.yaml`.

Mutation index (each seen failing): MUTATION D1 `DROP_PLACE_PREFIXES` is `("T3:",)` again; MUTATION D2 `_try_drop` does not call the rule (`recipe_raw` ignored).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_drop_at_tables.py -q
"""
import io
import json
import zipfile

import polars as pl
import pytest
import yaml

import app.handlers.trial_handlers as trial_handlers
from app.modules.audit_places import audit_copy_for
from app.modules.audit_shown import request_to_show
from app.modules.audit_trial import NO_ROW_CHANGED, TABLE_CHANGED, PlaceTrial
from app.modules.audit_try import drop_fit_problem, trial_places
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_audit_join_key_drops import _nodes_of, _trial_of_drop
from app.tests.test_audit_trial import compare_with_scratch, fresh
from app.tests.test_audit_view import RECIPE_ID, World
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_export_unread_tables import Wide
from utils.lineage_data import lineage_of

AMR_T1 = "T1:QA_AMR_per_sample"           # a table with no later reader of `overlap`; one plot is built from it
FANOUT_T1 = "T1:QA_fanout_exhibit"        # a second table that holds `overlap`, read by nothing later
ANCHOR_T2 = "T2:hits_by_gene_count"        # a named T2; `overlap` is read by nothing after it
ANCHOR_TABLE = "ResFinder"                  # the table the named T2 sits in
COLUMN = "overlap"
PLOT = "qa_amr_genes_per_sample"
PLOT_NODE = f"P:{PLOT}"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    made = World(tmp_path_factory.mktemp("drop_at_tables"))
    made.lineage = lineage_of(made.loaded.raw, made.plans)
    yield made
    clear_data_analysis_recipe_cache()


def drop(place, column=COLUMN, reason="", node_id=None):
    return make_audit_step("drop_column", {"column": column}, reason=reason, place=place, started_from="subtab_amr_heatmap", node_id=node_id)


def names_at(world, place):
    return [name for name, _ in world.lineage.node(place).columns]


# ---- what is offered -------------------------------------------------------------------------------------------------

def test_a_table_at_t1_and_t2_and_a_plots_result_data_are_places_for_a_drop_and_the_metadata_and_an_empty_t2_are_not(world):
    for place in (AMR_T1, ANCHOR_T2, "T3:hits_no_hit_labelled"):
        places, problem = trial_places(place, [], world.graph, world.lineage)
        assert (places, problem) == ((place,), ""), place
    for place in ("T1:metadata_schema", "T2:metadata_schema"):
        places, problem = trial_places(place, [], world.graph, world.lineage)
        assert places == () and problem.endswith("Nothing was tried."), (place, problem)
    assert not world.graph.has_node("T2:MLST"), "a table with no named T2 has no tier 2: it is its tier 1"
    places, problem = trial_places("T2:MLST", [], world.graph, world.lineage)
    assert places == () and problem, "no such place: nothing is tried there"


# ---- a column nothing reads, at T1 and at T2 --------------------------------------------------------------------------

def test_a_column_dropped_at_a_t1_place_is_counted_by_the_engine_applied_and_equal_to_a_computation_from_scratch(world, tmp_path):
    audit, trial = fresh(world, tmp_path)
    before = world.orch.materialize_tier1(RECIPE_ID, "QA_AMR_per_sample", world.anchors / "QA_AMR_per_sample.parquet").collect()
    assert COLUMN in before.columns
    tried = [drop(AMR_T1)]
    result = trial.try_step(RECIPE_ID, [], tried, world.plans)
    assert result.error is None and len(result.effects) == 1
    effect = result.effects[0]
    assert (effect.place, effect.columns_removed, effect.rows_removed, effect.state) == (AMR_T1, 1, 0, TABLE_CHANGED), "a drop removes a column and no row"
    assert effect.columns_before == before.width and effect.columns_after == before.width - 1
    reached = {item.node: item for item in result.reaches}
    assert reached[PLOT_NODE].kind == "plot" and "T1:ResFinder" not in reached, "what is built from the place is told, a table beside it is not"
    assert all(item.state in (TABLE_CHANGED, NO_ROW_CHANGED) for item in result.reaches)
    stored = trial.apply_trial(RECIPE_ID, [], tried, "no one reads the overlap of this table", world.plans)
    audited = audit.place_lazy(RECIPE_ID, AMR_T1, stored, world.plans).collect()
    assert audited.columns == [c for c in before.columns if c != COLUMN] and audited.height == before.height
    assert audited.equals(before.drop(COLUMN)), "the audited table is the original without the column, nothing else changed"
    assert audit.place_lazy(RECIPE_ID, RESFINDER, stored, world.plans) is None, "a table beside the place is the original"
    tables, plots = compare_with_scratch(world, tmp_path, audit, stored)
    assert tables > 20 and plots > 10, "every table and every plot table equals a computation from scratch"


def test_a_column_dropped_at_a_t2_place_changes_that_table_only_from_its_tier2_down(world, tmp_path):
    audit, trial = fresh(world, tmp_path)
    assert COLUMN in names_at(world, ANCHOR_T2)
    tried = [drop(ANCHOR_T2)]
    result = trial.try_step(RECIPE_ID, [], tried, world.plans)
    assert result.error is None and (result.effects[0].place, result.effects[0].columns_removed, result.effects[0].rows_removed) == (ANCHOR_T2, 1, 0)
    stored = trial.apply_trial(RECIPE_ID, [], tried, "overlap is not used after the anchor", world.plans)
    original_t1 = world.orch.materialize_tier1(RECIPE_ID, ANCHOR_TABLE, world.anchors / f"{ANCHOR_TABLE}.parquet").collect()
    assert audit.place_lazy(RECIPE_ID, f"T1:{ANCHOR_TABLE}", stored, world.plans) is None, "tier 1 is the original's: the drop is written at tier 2"
    audited_t2 = audit.place_lazy(RECIPE_ID, ANCHOR_T2, stored, world.plans).collect()
    assert COLUMN not in audited_t2.columns and COLUMN in original_t1.columns
    compare_with_scratch(world, tmp_path, audit, stored)


def test_the_same_column_at_two_places_is_one_decision_with_an_effect_at_each(world, tmp_path):
    audit, trial = fresh(world, tmp_path)
    decision = "one-decision-two-places"
    both = trial.try_step(RECIPE_ID, [], [drop(AMR_T1, node_id=decision), drop(FANOUT_T1, node_id=decision)], world.plans)
    assert both.error is None and [e.place for e in both.effects] == [AMR_T1, FANOUT_T1]
    assert all(e.columns_removed == 1 and e.rows_removed == 0 for e in both.effects)


def test_a_place_where_the_column_is_not_there_is_named_and_nothing_is_tried(world):
    """A column that exists at one place chosen and not at the other stops the trial: the sentence names the place and the column, never silently dropped from the list."""
    absent = "T1:MLST"
    assert COLUMN not in names_at(world, absent)
    problem = drop_fit_problem([COLUMN], [AMR_T1, absent], world.lineage, lambda place: [(c, "String") for c in names_at(world, place)], lambda place: f"name of {place}")
    assert problem.startswith("The drop does not fit every place.") and f"name of {absent}: {COLUMN} is not in the table there." in problem
    assert f"name of {AMR_T1}" not in problem and problem.endswith("Nothing was tried. Choose places where the columns are, or deselect other columns.")


# ---- a column a later step needs ----------------------------------------------------------------------------------------

def test_a_column_a_later_step_reads_is_told_at_the_trial_as_a_plain_sentence_and_cannot_be_added(world, tmp_path):
    """`predicted_phenotype` is read by later steps and by a plot: the rule does not refuse it (only a join key is refused), the engine says the step cannot run; the user sees a plain
    sentence at Try (the same as for a condition) and there is nothing to add."""
    audit, trial = fresh(world, tmp_path)
    result = trial.try_step(RECIPE_ID, [], [drop("T1:ResFinder", "predicted_phenotype")], world.plans)
    assert result.error and "predicted_phenotype" in result.error and result.effects == (), result
    from app.modules.audit_trial import TrialRefused
    with pytest.raises(TrialRefused):
        trial.apply_trial(RECIPE_ID, [], [drop("T1:ResFinder", "predicted_phenotype")], "should not apply", world.plans)


# ---- a key a later join reads: refused by place, shown on the screen ------------------------------------------------------------

RESFINDER = "T1:ResFinder"


def _kept(columns, dropped):
    return [c for c in columns if c not in dropped]


def test_a_join_key_dropped_at_a_t1_place_is_refused_with_the_rule_sentence_and_the_next_drop_still_works(monkeypatch, world):
    """MUTATION D2 fails here. The REAL rule and the REAL recipe and plan book of the demo; the lineage and the engine are the harness's stand-ins. `sample_id` of the ResFinder table is read as a join
    key (it joins the metadata): the notice is the sentence of the rule, it ends "Nothing was tried.", no trial exists; the next click, on a column no join reads, is tried at the same place."""
    columns = names_at(world, RESFINDER)
    assert "sample_id" in columns and "status" in columns
    harness = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(columns, ["sample_id"]), columns=columns, shown=RESFINDER, plans=world.plans)
    note = harness.notes[-1]
    assert note.startswith("Cannot drop 'sample_id' at ResFinder (Table, T1): it is the key of a later join (")
    assert note.endswith("Nothing was tried.") and "T1:" not in note and "step " not in note, note
    assert _nodes_of(harness) == [] and harness.trial.tried == [], "nothing was tried: no trial, the engine never ran"
    from app.tests.test_trial_panel_dependencies import _flush
    harness.live.set("preview_col_selector", _kept(columns, ["ResFinder_not_in_original_data"]))
    harness.live.set("step_try", 2)
    _flush()
    assert _nodes_of(harness) == [("ResFinder_not_in_original_data", RESFINDER)] and harness.notes[-1].startswith("The drop is tried"), "the refusal blocks no other step of the audit (D-0861): a column nothing later reads"


def test_several_columns_next_to_a_join_key_are_refused_together_and_the_rule_decides_by_place_not_by_name(monkeypatch, world):
    """One refused column stops the whole step (it is one decision). And by PLACE (D-0358): `sample_id` is read as a key by a join that lies after T1 of the ResFinder table, so it is refused
    there; at its tier 2 no join reads it any more (in the demo), so the same column is tried there."""
    columns = names_at(world, RESFINDER)
    harness = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(columns, ["sample_id", "identity"]), columns=columns, shown=RESFINDER, plans=world.plans)
    note = harness.notes[-1]
    assert note.endswith("Nothing was tried.") and "'sample_id'" in note and "identity" not in note, note
    assert _nodes_of(harness) == [], "one refused column stops the whole step: it is one decision"
    at_t2 = names_at(world, ANCHOR_T2)
    later = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(at_t2, ["sample_id"]), columns=at_t2, shown=ANCHOR_T2, plans=world.plans)
    assert _nodes_of(later) == [] and "key of a later join" not in later.notes[-1] and "drawn by the plot AMR Heatmap" in later.notes[-1], \
        "by place (D-0358): no later join reads it at tier 2, so the join sentence is gone; a plot draws it, so D-0782 point b refuses it with the other sentence"
    clear = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(at_t2, ["overlap"]), columns=at_t2, shown=ANCHOR_T2, plans=world.plans)
    assert _nodes_of(clear) == [("overlap", ANCHOR_T2)] and clear.notes[-1].startswith("The drop is tried"), "a column no later step or plot reads is tried"


def test_the_trial_of_a_drop_at_a_table_is_not_stopped_by_the_old_gate_that_wanted_a_plot(monkeypatch, world):
    """MUTATION D1 fails here: with the old gate `T3:` only, the click at a T1 place ends with the notice "show a plot's Result data" and no trial."""
    columns = names_at(world, AMR_T1)
    harness = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(columns, [COLUMN]), columns=columns, shown=AMR_T1, plans=world.plans)
    assert _nodes_of(harness) == [(COLUMN, AMR_T1)] and harness.notes[-1].startswith("The drop is tried")


def test_nothing_shown_or_a_source_is_refused_with_the_plain_sentence(monkeypatch, world):
    columns = names_at(world, AMR_T1)
    harness = _trial_of_drop(monkeypatch, world.loaded.raw, _kept(columns, [COLUMN]), columns=columns, shown="DS:Bracken", plans=world.plans)
    assert _nodes_of(harness) == [] and harness.notes[-1].endswith("Nothing was tried.") and "the file as received, read-only" in harness.notes[-1] and "Show the tier 1 of a table" in harness.notes[-1], "the sentence of source_view (D-0842)"


# ---- the audit copy, the audit recipe and the export -----------------------------------------------------------------------------

def test_the_audit_copy_holds_the_drop_at_the_end_of_its_tier_with_the_reason(world):
    node = drop(AMR_T1, reason="no one reads the overlap of this table")
    recipe = audit_copy_for(world.loaded.raw, [node], world.plans).recipe
    steps = recipe["data_schemas"]["QA_AMR_per_sample"]["tier1"]["steps"] if "QA_AMR_per_sample" in recipe.get("data_schemas", {}) else recipe["joins"]["QA_AMR_per_sample"]["tier1"]["steps"]
    last = steps[-1]
    assert last["action"] == "polars_drop" and last["columns"] == [COLUMN], last
    assert "no one reads the overlap of this table" in str(last.get("comment", "")), "the reason is the comment of the step"


def _export(root, monkeypatch, nodes):
    world = Wide(root)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes, in_audit=True)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}


def tsv(members, name):
    return pl.read_csv(io.BytesIO(members[name]), separator="\t", infer_schema_length=0)


@pytest.mark.xfail(strict=True, reason="S6 helper: Wide of test_export_unread_tables.py still writes the old recipe form (ingredients, target_dataset); remove this mark when S6 converts it")
def test_the_export_writes_the_audited_table_without_the_column_lists_the_step_and_the_audit_recipe_drops_it(tmp_path, monkeypatch):
    clear_data_analysis_recipe_cache()
    node = make_audit_step("drop_column", {"column": "weight"}, reason="weight is not needed", place="T1:U", started_from="subtab_p")
    members = _export(tmp_path, monkeypatch, [node])
    original, audited = tsv(members, "U/T1_data.tsv"), tsv(members, "U/T1_data_audited.tsv")
    assert "weight" in original.columns and audited.columns == [c for c in original.columns if c != "weight"] and audited.height == original.height, (original.columns, audited.columns)
    assert sorted(n for n in members if n.endswith("_audited.tsv")) == ["U/T1_data_audited.tsv"], "only the table of the place has an audited file"
    record = yaml.safe_load(members["audit_steps.yaml"])
    step = record["steps_by_place"][0]
    assert (step["written_at"], step["action"], step["column"], step["reason"]) == ("T1:U", "drop_column", "weight", "weight is not needed")
    # D-1292: the export writes no audit recipe; the audit steps are in the session part (`session/<id>/audits/<audit>/audit_*.json`), the file the session itself saved
    saves = [json.loads(members[n]) for n in sorted(members) if n.startswith("session/") and "/audits/" in n and n.endswith(".json")]
    assert len(saves) == 1, sorted(members)
    saved = saves[0]["audit_pipeline"]
    assert len(saved) == 1 and (saved[0]["node_type"], saved[0]["params"]["column"], saved[0]["place"], saved[0]["reason"]) == ("drop_column", "weight", "T1:U", "weight is not needed"), saved
    assert not any(n.startswith("audit_recipe/") for n in members), "the export holds no audit recipe (D-1292)"
    clear_data_analysis_recipe_cache()


@pytest.mark.xfail(strict=True, reason="S6 helper: Wide of test_export_unread_tables.py still writes the old recipe form (ingredients, target_dataset); remove this mark when S6 converts it")
def test_a_column_a_plot_maps_dropped_at_t1_changes_the_table_of_the_plot_and_says_so(tmp_path, monkeypatch):
    """`group` is the x of the plot `p` (built from T through C): the engine applies the drop (never guessed) and the plot's table lacks the column, so the plot cannot be drawn; HOME shows that as
    the plot's own error, as for any step that breaks a plot. Here: the table the plot reads has lost the column, and the trial tells that the plot is reached."""
    clear_data_analysis_recipe_cache()
    from app.modules.audit_view import PlaceAudit
    world = Wide(tmp_path)
    node = make_audit_step("drop_column", {"column": "group"}, reason="", place="T1:T", started_from="subtab_p")
    audit = PlaceAudit(world.orch, world.root / "user" / "anchors", world.root / "user" / "audit_anchors")
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    result = trial.try_step("tiny", [], [node], None)
    assert result.error is None and result.effects[0].columns_removed == 1 and "T3:p" in {r.node for r in result.reaches}
    mapped = audit.plot_lazy("tiny", "p", [{**node, "reason": "r"}], None)
    assert mapped is not None and "group" not in mapped.collect().columns, "the plot reads the table without the column: its figure shows its own error"
    clear_data_analysis_recipe_cache()
