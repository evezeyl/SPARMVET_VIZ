"""After an applied audit step is removed, nothing of it is left in what the export writes or in any table it reached (task HOME-REMOVED-STEP-TEST-1; D-0817, D-0314, D-0622).

Her words (D-0817): "verify removed from the audit_recipe and that all calculations depending on it are tested". The bin of a card removes the step from every place it was written at
(`audit_stack._handle_delete`, driven here through the real handler, `Screen` of test_removed_applied_step_is_saved.py). What remains is handed to the readers HOME and the export use.

What is proved, on the small staged recipe of `test_audit_run.World` (A and B, the join J with a tier 2, X, plots pj, px, pa; pa has a tier 3 of its own), never on the demo recipe:
- the audit recipe the export writes (`audit_places.audit_recipe_of`) and `steps_by_place` of `audit_steps.yaml` (`place_step_records`, `steps_by_place_yaml`) hold no trace of the removed step (its id, its
  reason) and equal what they are made from a list the step was never added to; run alone by a fresh orchestrator, the recipe gives the tables HOME shows;
- every table at T1 and T2 and every plot table (T3) that the step reached is recomputed without it: after the removal each equals the same table computed with the step never added, on a fresh folder;
  a table the step did not reach is untouched; this for the only step, for one of two steps at different tiers (the other still applies) and for a step written at several places (every copy goes);
- the audited table of the old list, still stored in the shared audit folder, is not served for the new list (the key in its footer is not the key now wanted), and a run made for the old list
  that is read later still builds its own table (the key check, ADR-089).
Existing tests this builds on: test_audit_run.py (`remove_step` on the audit copy: the original back, one of two steps), test_audit_view.py (the folder is emptied with the last step),
test_removed_applied_step_is_saved.py (the session file and the count of saves), test_audit_recipe_runs_alone.py (the recipe run alone, with the steps still there), test_audit_shared_folder.py (the key
check between two sessions).

Mutation index (each seen failing): MUTATION D1 `_handle_delete` removes nothing; MUTATION D2 `PlaceAudit.run_of` keys its memo without the steps (the run of the old list is served); MUTATION D3 `AuditRun._stored_scan` serves
the stored file with no key check; MUTATION D4 `bake_place_steps` bakes the steps it was handed from the first list.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removed_step_recompute.py -q

# @deps
# consumes: app/handlers/audit_stack.py (_handle_delete), app/modules/audit_view.py (PlaceAudit), app/modules/audit_places.py, app/tests/test_audit_run.py (World), app/tests/test_removed_applied_step_is_saved.py (Screen)
# doc: .claude/knowledge/decision_ledger.md (D-0817, D-0314), .claude/rules/ui_implementation_contract.md (7.2 rules 8 and 10, 12g.10)
# @end_deps
"""
import asyncio

import polars as pl
import pytest
import yaml

from app.modules.audit_places import audit_recipe_of, place_step_records, steps_by_place_yaml
from app.modules.audit_view import PlaceAudit
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import TIER2_KEY_META
from app.modules.session_manager import make_audit_step
from app.tests.test_audit_run import World
from app.tests.test_removed_applied_step_is_saved import KEY, Screen, _flush
from transformer.anchor import read_anchor_if_key
from utils.recipe_graph import build_graph

RECIPE = "staged"
ROWS = "sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\ns4\tA\n"
TABLES = ("A", "B", "X", "J")
PLOTS = ("pj", "px", "pa")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    w = World(tmp_path)
    for name in ("A", "B", "X"):
        w.write_data(name, ROWS)           # four samples, so that a filter on one sample changes a table and leaves rows
    clear_data_analysis_recipe_cache()
    w.build_all()
    return w


def drop_sample(place, sample, node_id=None, reason=None):
    """A node as "Add to audit pipeline" writes it: remove one sample at `place`."""
    return make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": sample, "na": "keep"}, reason=reason or f"drop {sample} at {place}", place=place,
                           started_from="subtab_pj", node_id=node_id)


def views(world, audit, nodes):
    """What HOME shows in Audit mode for every table (T1, T2) and every plot table (T3): the audit copy's table where the steps change it, the original's elsewhere. {(name, tier): frame}."""
    shown = {}
    for table in TABLES:
        t1 = world.orch.materialize_tier1(RECIPE, table, world.anchor(table)).collect()
        has_t2 = table in ("J", "X")
        t2 = world.orch.materialize_tier2(RECIPE, table, world.anchor(table)).collect() if has_t2 else t1
        a1 = audit.table_lazy(RECIPE, table, "T1", nodes)
        a2 = audit.table_lazy(RECIPE, table, "T2", nodes)
        shown[(table, "T1")] = t1 if a1 is None else a1.collect()
        shown[(table, "T2")] = t2 if a2 is None else a2.collect()
    for plot in PLOTS:
        lazy = audit.plot_lazy(RECIPE, plot, nodes)
        shown[(plot, "T3")] = world.orch.materialize_tier3(RECIPE, plot, world.anchors).collect() if lazy is None else lazy.collect()
    return shown


def never_added(world, tmp_path, nodes):
    """The same views computed for `nodes` on folders of their own: the step was never added, nothing was stored before."""
    clear_data_analysis_recipe_cache()
    return views(world, PlaceAudit(world.orch, world.anchors, tmp_path / "never_added_audit"), nodes)


def equal_views(first, second):
    assert first.keys() == second.keys()
    return sorted(key for key in first if not (first[key].columns == second[key].columns and first[key].equals(second[key])))


def remove_through_the_bin(tmp_path, monkeypatch, nodes, remove_id):
    """Put `nodes` in the state of the real screen and click the bin of `remove_id`: the nodes that remain after `audit_stack._handle_delete`."""
    async def scenario():
        s = Screen(tmp_path / "screen", monkeypatch)
        with reactive_isolate():
            s.state.set({**s.state.get(), "audit_pipeline": list(nodes)})
        bin_of = lambda n: f"t3_delete_{n['id']}_{n['place'].replace(':', '_')}"   # noqa: E731 - the bin of a card is per (decision, place), D-0780
        for n in nodes:
            s.input.set(bin_of(n), 0)
        await _flush()
        for n in nodes:
            if n["id"] == remove_id:                                       # a decision written at several places is removed from all of them by removing it at each
                s.input.set(bin_of(n), 1)
        await _flush()
        with reactive_isolate():
            remaining = list(s.state.get()["audit_pipeline"])
        import json
        saved = json.loads(sorted(s.manager.session_dir(KEY).glob("audits/*/audit_*.json"))[-1].read_text())["audit_pipeline"]
        assert [n["id"] for n in saved] == [n["id"] for n in remaining], "the session file holds what the screen holds"
        return remaining
    return asyncio.run(scenario())


def reactive_isolate():
    from shiny import reactive
    return reactive.isolate()


def export_texts(world, nodes):
    """What the export writes of the steps: the audit recipe and the `steps_by_place` of `audit_steps.yaml`, as the YAML text the files hold."""
    raw = world.original_raw()
    recipe = audit_recipe_of(raw, nodes, RECIPE, "2026-11-29", None)
    records = place_step_records(build_graph(raw), nodes)
    return recipe, steps_by_place_yaml(records)


def assert_no_trace(world, nodes_before, removed_ids, remaining):
    """The export of the remaining steps holds nothing of the removed ones and equals the export of a list the removed step was never added to."""
    recipe, steps = export_texts(world, remaining)
    text = yaml.safe_dump(recipe) + yaml.safe_dump(steps)
    for node in nodes_before:
        if node["id"] in removed_ids:
            assert node["id"] not in text and node["reason"] not in text, f"{node['id']} is still written in the export"
    assert {s["id"] for s in steps} == {n["id"] for n in remaining}
    kept = [n for n in nodes_before if n["id"] not in removed_ids]
    assert (recipe, steps) == export_texts(world, kept)
    return recipe


def run_recipe_alone(world, recipe, tmp_path):
    folder = tmp_path / "audit_recipe"
    folder.mkdir()
    (folder / f"{recipe['id']}.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    # W5 (D-0967): the audit recipe names no data file; to run it alone, the original's files are listed next to it
    listing = (world.recipes / "staged.data.yaml").read_text(encoding="utf-8")
    (folder / f"{recipe['id']}.data.yaml").write_text(listing.replace("recipe_id: staged\n", f"recipe_id: {recipe['id']}\n", 1), encoding="utf-8")
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(folder, example_base=world.orch.example_base)
    found = {}
    for table in TABLES:
        found[(table, "T1")] = orch.materialize_tier1(recipe["id"], table, tmp_path / "alone" / f"{table}.parquet").collect()
        found[(table, "T2")] = orch.materialize_tier2(recipe["id"], table, tmp_path / "alone" / f"{table}.parquet").collect() if table in ("J", "X") else found[(table, "T1")]
    for plot in PLOTS:
        found[(plot, "T3")] = orch.materialize_tier3(recipe["id"], plot, tmp_path / "alone").collect()
    return found


def test_removing_the_only_step_gives_the_original_everywhere_and_leaves_nothing_in_the_export(world, tmp_path, monkeypatch):
    step = drop_sample("T1:A", "s1")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    with_step = views(world, audit, [step])
    originals = never_added(world, tmp_path, [])
    changed = equal_views(with_step, originals)
    assert {("A", "T1"), ("J", "T1"), ("J", "T2"), ("pj", "T3"), ("pa", "T3")} <= set(changed) and ("X", "T1") not in changed, "the step changed what it reaches (sanity)"
    assert world.audit_files() != []
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [step], step["id"])
    assert remaining == []
    after = views(world, audit, remaining)
    assert equal_views(after, originals) == [], "every table and plot table is the original again"
    assert world.audit_files() == [] and not world.audit.exists(), "what the step built is removed with it"
    recipe = assert_no_trace(world, [step], {step["id"]}, remaining)
    assert recipe["data_schemas"]["A"]["tier1"]["steps"] == world.original_raw()["data_schemas"]["A"]["tier1"]["steps"], "no step is baked"


def test_removing_one_of_two_steps_at_different_tiers_recomputes_what_it_reached_and_the_other_still_applies(world, tmp_path, monkeypatch):
    t1_a, t2_j = drop_sample("T1:A", "s1"), drop_sample("T2:J", "s2")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    both = views(world, audit, [t1_a, t2_j])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t1_a, t2_j], t1_a["id"])
    assert [n["id"] for n in remaining] == [t2_j["id"]]
    after = views(world, audit, remaining)                     # the SAME PlaceAudit and folder: what was stored for the old list is there
    assert equal_views(after, never_added(world, tmp_path, [t2_j])) == [], "each table equals the one computed with the removed step never added"
    assert equal_views(after, both), "the removal changed something (sanity)"
    assert "s1" in after[("A", "T1")]["sample_id"].to_list() and "s1" in after[("J", "T1")]["sample_id"].to_list(), "what the removed step took out is back in the table it was written at and below"
    assert "s2" not in after[("J", "T2")]["sample_id"].to_list(), "the other step still applies"
    recipe = assert_no_trace(world, [t1_a, t2_j], {t1_a["id"]}, remaining)
    alone = run_recipe_alone(world, recipe, tmp_path)
    assert equal_views(alone, after) == [], "the audit recipe of what remains, run alone, gives the tables HOME shows"


def test_removing_the_other_step_instead_keeps_the_first_and_recomputes_the_tier_3_table(world, tmp_path, monkeypatch):
    t2_j, t3_pa = drop_sample("T2:J", "s2"), drop_sample("T3:pa", "s4")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    views(world, audit, [t2_j, t3_pa])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t2_j, t3_pa], t3_pa["id"])
    after = views(world, audit, remaining)
    assert equal_views(after, never_added(world, tmp_path, [t2_j])) == []
    assert "s4" in after[("pa", "T3")]["sample_id"].to_list(), "the plot table the removed tier 3 step reached has its row back"
    assert "s2" not in after[("pj", "T3")]["sample_id"].to_list()
    assert_no_trace(world, [t2_j, t3_pa], {t3_pa["id"]}, remaining)


def test_a_step_written_at_several_places_is_removed_from_all_of_them(world, tmp_path, monkeypatch):
    shared = "d" * 32
    copies = [drop_sample("T1:A", "s1", node_id=shared, reason="one decision"), drop_sample("T1:X", "s1", node_id=shared, reason="one decision"),
              drop_sample("T3:pa", "s1", node_id=shared, reason="one decision")]
    other = drop_sample("T2:J", "s3")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    views(world, audit, copies[:2] + [other])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, copies[:2] + [other], shared)
    assert [n["id"] for n in remaining] == [other["id"]], "every copy of the decision is gone"
    after = views(world, audit, remaining)
    assert equal_views(after, never_added(world, tmp_path, [other])) == []
    assert "s1" in after[("X", "T1")]["sample_id"].to_list() and "s1" in after[("A", "T1")]["sample_id"].to_list()
    recipe, steps = export_texts(world, remaining)
    assert shared not in yaml.safe_dump(recipe) + yaml.safe_dump(steps) and "one decision" not in yaml.safe_dump(recipe) + yaml.safe_dump(steps)
    assert [s["written_at"] for s in steps] == ["T2:J"]


def test_a_table_the_step_did_not_reach_is_not_touched_by_its_removal(world, tmp_path, monkeypatch):
    keep, gone = drop_sample("T1:X", "s3"), drop_sample("T1:A", "s1")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    before = views(world, audit, [keep, gone])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [keep, gone], gone["id"])
    after = views(world, audit, remaining)
    for key in (("X", "T1"), ("X", "T2"), ("px", "T3"), ("B", "T1")):
        assert after[key].equals(before[key]), key


def test_the_stored_table_of_the_old_list_is_not_served_for_the_new_one(world, tmp_path, monkeypatch):
    """The audit folder is shared and its files are named by table. J__T2.parquet holds J after BOTH steps; after the removal the new run wants another key and must not read that file."""
    t1_a, t2_j = drop_sample("T1:A", "s1"), drop_sample("T2:J", "s2")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    old_run = audit.run_of(RECIPE, [t1_a, t2_j])
    old_key = old_run.tables["J"].t2_key_audit
    old_table = old_run.audited_table_lazy("J", "T2").collect()
    assert read_anchor_if_key(old_run.tables["J"].t2_path, TIER2_KEY_META, old_key) is not None
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t1_a, t2_j], t1_a["id"])
    new_run = audit.run_of(RECIPE, remaining)
    assert new_run is not old_run and new_run.tables["J"].t2_key_audit != old_key
    assert read_anchor_if_key(new_run.tables["J"].t2_path, TIER2_KEY_META, old_key) is None, "the stored file no longer carries the old list's key"
    served = new_run.audited_table_lazy("J", "T2").collect()
    assert not served.equals(old_table) and "s1" in served["sample_id"].to_list()
    assert served.equals(never_added(world, tmp_path, remaining)[("J", "T2")])
    # a run kept from before (another tab) that reads its table now still gets the table of ITS list, never the new list's file
    assert old_run.audited_table_lazy("J", "T2").collect().equals(old_table)
