"""After an applied audit step is removed, nothing of it is left in what the export writes or in any table it reached (task HOME-REMOVED-STEP-TEST-1; D-0817, D-0314, D-0622).

Her words (D-0817): "verify removed from the audit_recipe and that all calculations depending on it are tested". The bin of a card removes the step from every place it was written at
(`audit_stack._handle_delete`, driven here through the real handler, `Screen` of test_removed_applied_step_is_saved.py). What remains is handed to the readers HOME and the export use.

What is proved, on the small staged recipe of `from_s5_world.FromWorld` (A and B, the join J with a tier 2, X, plots pj, px, pa; pa has a tier 3 of its own), never on the demo recipe:
- the audit copy (`audit_places.audit_copy_for`) and `steps_by_place` of `audit_steps.yaml` (`place_step_records`, `steps_by_place_yaml`) hold no trace of the removed step (its id, its
  reason) and equal what they are made from a list the step was never added to;
- every table at T1 and T2 and every plot table (T3) that the step reached is recomputed without it: after the removal each equals the same table computed with the step never added, on a fresh folder;
  a table the step did not reach is untouched; this for the only step, for one of two steps at different tiers (the other still applies) and for a step written at several places (every copy goes);
- the audited table of the old list, still stored in the shared audit folder, is not served for the new list (the key in its footer is not the key now wanted), and a run made for the old list
  that is read later still builds its own table (the key check, ADR-089).
Existing tests this builds on: test_audit_run.py (`remove_step` on the audit copy: the original back, one of two steps), test_audit_view.py (the folder is emptied with the last step),
test_removed_applied_step_is_saved.py (the session file and the count of saves), test_audit_shared_folder.py (the key
check between two sessions).

Mutation index (each seen failing): MUTATION D1 `_handle_delete` removes nothing; MUTATION D2 `PlaceAudit.run_of` keys its memo without the steps (the run of the old list is served); MUTATION D3 `AuditRun._stored_scan` serves
the stored file with no key check; MUTATION D4 `audit_copy_for` writes the steps it was handed from the first list.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removed_step_recompute.py -q

# @deps
# consumes: app/handlers/audit_stack.py (_handle_delete), app/modules/audit_view.py (PlaceAudit), app/modules/audit_places.py, app/tests/from_s5_world.py (FromWorld), app/tests/test_removed_applied_step_is_saved.py (Screen)
# doc: .claude/knowledge/decision_ledger.md (D-0817, D-0314), .claude/design/export_specification.md (old rules 8 and 10), .claude/design/spaces/HOME.md sections 8, 11, 13
# @end_deps
"""

import asyncio
import json

import pytest
import yaml
from shiny import reactive

from app.modules.audit_places import audit_copy_for, place_step_records, steps_by_place_yaml
from app.modules.audit_view import PlaceAudit
from app.modules.session_manager import make_audit_step
from app.shared.build import tier1_path_for
from app.tests.from_s5_world import FromWorld
from app.tests.test_removed_applied_step_is_saved import KEY, Screen, _flush
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

RECIPE = "tiny"
PLACES = ("T1:T", "T1:M", "T1:J", "T2:j2", "T3:j3")
PLOTS = ("p_table", "p_join", "p_steps", "p_steps2")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class Staged(FromWorld):
    """The staged recipe of `from_s5_world` with the folder of the audit copy and the readers of the original tables."""

    def __init__(self, root):
        super().__init__(root)
        self.audit = self.root / "audit_anchors"
        self.build_all()

    def original_raw(self) -> dict:
        return load_data_analysis_recipe(self.data_analysis_recipes_dir / "tiny.yaml").raw

    def original_place(self, node: str):
        kind, _, name = node.partition(":")
        if kind == "T1":
            return self.orch.materialize_tier1(RECIPE, name, tier1_path_for(self.anchors, RECIPE, name)).collect()
        table = self.original_raw() and build_graph(self.original_raw()).node(node).table
        if kind == "T2":
            return self.orch.materialize_tier2(RECIPE, name, tier1_path_for(self.anchors, RECIPE, table)).collect()
        return self.orch.materialize_tier3(RECIPE, name, self.anchors).collect()

    def build_all(self) -> None:
        for node in PLACES:
            self.original_place(node)
        for plot in PLOTS:
            self.orch.materialize_plot_table(RECIPE, plot, self.anchors).collect()

    def audit_files(self) -> list:
        return sorted(p.name for p in self.audit.rglob("*.parquet")) if self.audit.exists() else []


ROWS = "sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\ns4\tA\n"


@pytest.fixture
def world(tmp_path):
    w = Staged(tmp_path)
    return w


def drop_sample(place, sample, node_id=None, reason=None):
    """A node as "Add to audit pipeline" writes it: remove one sample at `place`."""
    return make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": sample, "na": "keep"}, reason=reason or f"drop {sample} at {place}", place=place,
                           started_from="subtab_p_join", node_id=node_id)


def views(world, audit, nodes):
    """What HOME shows in Audit mode for every place and every plot: the audit copy's table where the steps change it, the original's elsewhere. {name: frame}."""
    shown = {}
    for node in PLACES:
        lazy = audit.place_lazy(RECIPE, node, nodes)
        shown[node] = world.original_place(node) if lazy is None else lazy.collect()
    for plot in PLOTS:
        lazy = audit.plot_lazy(RECIPE, plot, nodes)
        shown[plot] = world.orch.materialize_plot_table(RECIPE, plot, world.anchors).collect() if lazy is None else lazy.collect()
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
        with reactive.isolate():
            s.state.set({**s.state.get(), "audit_pipeline": list(nodes)})
        bin_of = lambda n: f"t3_delete_{n['id']}_{n['place'].replace(':', '_')}"   # noqa: E731 - the bin of a card is per (decision, place), D-0780
        for n in nodes:
            s.input.set(bin_of(n), 0)
        await _flush()
        for n in nodes:
            if n["id"] == remove_id:                                       # a decision written at several places is removed from all of them by removing it at each
                s.input.set(bin_of(n), 1)
        await _flush()
        with reactive.isolate():
            remaining = list(s.state.get()["audit_pipeline"])
        saved = json.loads(sorted(s.manager.session_dir(KEY).glob("audits/*/audit_*.json"))[-1].read_text())["audit_pipeline"]
        assert [n["id"] for n in saved] == [n["id"] for n in remaining], "the session file holds what the screen holds"
        return remaining
    return asyncio.run(scenario())


def export_texts(world, nodes):
    """What the export writes of the steps: the audit recipe and the `steps_by_place` of `audit_steps.yaml`, as the YAML text the files hold."""
    raw = world.original_raw()
    recipe = audit_copy_for(raw, nodes, None).recipe
    records = place_step_records(build_graph(raw), nodes, raw)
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


def test_removing_the_only_step_gives_the_original_everywhere_and_leaves_nothing_in_the_export(world, tmp_path, monkeypatch):
    step = drop_sample("T1:T", "s3")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    with_step = views(world, audit, [step])
    originals = never_added(world, tmp_path, [])
    changed = equal_views(with_step, originals)
    assert {"T1:T", "T1:J", "T2:j2", "T3:j3", "p_table", "p_join", "p_steps"} <= set(changed) and "T1:M" not in changed, "the step changed what it reaches (sanity)"
    assert world.audit_files() != []
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [step], step["id"])
    assert remaining == []
    after = views(world, audit, remaining)
    assert equal_views(after, originals) == [], "every table and plot table is the original again"
    assert world.audit_files() == [] and not world.audit.exists(), "what the step built is removed with it"
    recipe = assert_no_trace(world, [step], {step["id"]}, remaining)
    assert recipe["data_schemas"]["T"]["tier1"]["steps"] == world.original_raw()["data_schemas"]["T"]["tier1"]["steps"], "no step is written in a recipe of the original"


def test_removing_one_of_two_steps_at_different_places_recomputes_what_it_reached_and_the_other_still_applies(world, tmp_path, monkeypatch):
    t1_t, t2_j = drop_sample("T1:T", "s3"), drop_sample("T2:j2", "s2")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    both = views(world, audit, [t1_t, t2_j])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t1_t, t2_j], t1_t["id"])
    assert [n["id"] for n in remaining] == [t2_j["id"]]
    after = views(world, audit, remaining)                     # the SAME PlaceAudit and folder: what was stored for the old list is there
    assert equal_views(after, never_added(world, tmp_path, [t2_j])) == [], "each table equals the one computed with the removed step never added"
    assert equal_views(after, both), "the removal changed something (sanity)"
    assert "s3" in after["T1:T"]["sample_id"].to_list() and "s3" in after["T1:J"]["sample_id"].to_list(), "what the removed step took out is back in the table it was written at and below"
    assert "s2" not in after["T2:j2"]["sample_id"].to_list(), "the other step still applies"
    assert_no_trace(world, [t1_t, t2_j], {t1_t["id"]}, remaining)


def test_removing_the_other_step_instead_keeps_the_first_and_recomputes_the_named_t3(world, tmp_path, monkeypatch):
    t2_j, t3 = drop_sample("T2:j2", "s2"), drop_sample("T3:j3", "s4")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    views(world, audit, [t2_j, t3])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t2_j, t3], t3["id"])
    after = views(world, audit, remaining)
    assert equal_views(after, never_added(world, tmp_path, [t2_j])) == []
    assert "s4" in after["T3:j3"]["sample_id"].to_list() and "s4" in after["p_steps"]["sample_id"].to_list(), "the table the removed step reached has its row back"
    assert "s2" not in after["p_join"]["sample_id"].to_list()
    assert_no_trace(world, [t2_j, t3], {t3["id"]}, remaining)


def test_a_step_for_one_plot_makes_a_place_and_its_removal_takes_the_place_away(world, tmp_path, monkeypatch):
    """A step for ONE plot of a shared named T3 is written in the place the audit makes for that plot (D-1469, D-1612); removing it gives the plot back its table and the copy its recipe."""
    step = {**drop_sample("T3:j3", "s4"), "for_plot": "p_steps"}
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    with_step = views(world, audit, [step])
    assert "s4" not in with_step["p_steps"]["sample_id"].to_list() and "s4" in with_step["p_steps2"]["sample_id"].to_list(), "only the plot the step is for is changed"
    assert "T3:j3" in with_step and with_step["T3:j3"].equals(world.original_place("T3:j3")), "the shared place is not changed"
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [step], step["id"])
    assert remaining == []
    after = views(world, audit, remaining)
    assert equal_views(after, never_added(world, tmp_path, [])) == [] and world.audit_files() == []
    assert "p_steps" not in yaml.safe_dump(audit_copy_for(world.original_raw(), remaining, None).recipe).replace("p_steps2", "").split("analysis_groups")[0], "no place for the plot is left in the copy"


def test_a_step_written_at_several_places_is_removed_from_all_of_them(world, tmp_path, monkeypatch):
    shared = "d" * 32
    copies = [drop_sample("T1:T", "s3", node_id=shared, reason="one decision"), drop_sample("T1:M", "s3", node_id=shared, reason="one decision")]
    other = drop_sample("T2:j2", "s2")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    views(world, audit, copies + [other])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, copies + [other], shared)
    assert [n["id"] for n in remaining] == [other["id"]], "every copy of the decision is gone"
    after = views(world, audit, remaining)
    assert equal_views(after, never_added(world, tmp_path, [other])) == []
    assert "s3" in after["T1:M"]["sample_id"].to_list() and "s3" in after["T1:T"]["sample_id"].to_list()
    recipe, steps = export_texts(world, remaining)
    assert shared not in yaml.safe_dump(recipe) + yaml.safe_dump(steps) and "one decision" not in yaml.safe_dump(recipe) + yaml.safe_dump(steps)
    assert [s["written_at"] for s in steps] == ["T2:j2"]


def test_a_table_the_step_did_not_reach_is_not_touched_by_its_removal(world, tmp_path, monkeypatch):
    keep, gone = drop_sample("T1:M", "s2"), drop_sample("T1:T", "s3")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    before = views(world, audit, [keep, gone])
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [keep, gone], gone["id"])
    after = views(world, audit, remaining)
    assert after["T1:M"].equals(before["T1:M"])


def test_the_stored_table_of_the_old_list_is_not_served_for_the_new_one(world, tmp_path, monkeypatch):
    """The audit folder is shared and its files are named by place. After the removal the new run wants another key and must not serve what was stored for the old list."""
    t1_t, t2_j = drop_sample("T1:T", "s3"), drop_sample("T2:j2", "s2")
    audit = PlaceAudit(world.orch, world.anchors, world.audit)
    old_run = audit.run_of(RECIPE, [t1_t, t2_j])
    old_key = old_run.places["T2:j2"].key_audit
    old_table = old_run.place_lazy("T2:j2").collect()
    remaining = remove_through_the_bin(tmp_path, monkeypatch, [t1_t, t2_j], t1_t["id"])
    new_run = audit.run_of(RECIPE, remaining)
    assert new_run is not old_run and new_run.places["T2:j2"].key_audit != old_key
    served = new_run.place_lazy("T2:j2").collect()
    assert not served.equals(old_table) and "s3" in served["sample_id"].to_list()
    assert served.equals(never_added(world, tmp_path, remaining)["T2:j2"])
    # a run kept from before (another tab) that reads its table now still gets the table of ITS list, never the new list's file
    assert old_run.place_lazy("T2:j2").collect().equals(old_table)
