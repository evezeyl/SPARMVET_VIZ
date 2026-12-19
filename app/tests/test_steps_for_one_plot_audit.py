"""The run of an audit copy that holds places the audit made for ONE plot (D-1514, D-1612): `app/modules/audit_run.py`, `audit_trial.py`, `plan_composer.py`, `opening_build.py`.

The world is the one of `test_steps_for_one_plot_build.py`: a mean per group in the named T3 `j3`, read by p_steps and p_steps2. Proved on the copy handed in (nothing is written in the recipe file):
the place "steps for this plot" of p_steps is the audited table of p_steps, with the mean of the shared T3 not computed again; p_steps2 is not affected; what the place was before the step is the
shared T3 of the original; nothing of it is stored; a step at the shared T3 and one for the plot alone add up; a named T2 and a named T3 the audit made for a plot that read a table or a named T2
run too; a trial shows the place as the one that changes; every place has a plan; the opening builds the place after the T3 it reads and sweeps its leftover file.

The engine is tested alone: the refusal of an unsound copy (`utils.audit_copy.integrity_errors`) belongs to the writer of the copy (slice S6) and is answered here by the fixture `sound`; the last test
asks the real one.

Mutation index (each seen failing): MUTATION A1 the place is left out of the audited tables; MUTATION A2 the original of a made place is looked up under its own name; MUTATION A3 the named T2 above the
place is not found; MUTATION A4 a made T2 is taken for the original's; MUTATION A5 a trial does not know the kind; MUTATION C1 the composer plans the place as a figure; MUTATION C2 the composer reads
the tables of a join from the old key; MUTATION O1 the opening builds the place before the T3 it reads; MUTATION O2 the opening leaves the file of a place that is gone; MUTATION O3 it removes the
file of a place that is there.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_for_one_plot_audit.py -q
"""
import copy

import polars as pl
import pytest

from app.modules import audit_run, opening_build
from app.modules.audit_trial import PlaceTrial
from app.modules.opening_build import build_plan, orphan_tier3_files, plan_places, run_opening
from app.modules.plan_composer import compose_plan_book, composition_order
from app.shared.build import named_place_path_for
from app.tests.test_steps_for_one_plot_build import OWN, RECIPE_ID, SHARED, World, audit_filter
from utils import table_keys
from utils.plan_book import PlanFailure
from utils.recipe_graph import build_graph
from utils.recipe_tiers import named_place_index
from utils.step_for_one_plot import with_place_for_one_plot
from utils.table_keys import clear_data_analysis_recipe_cache

NODE = "PS:audit_for_p_steps"


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    w = World(tmp_path)
    w.audit_dir = tmp_path / "audit"
    yield w
    clear_data_analysis_recipe_cache()


@pytest.fixture()
def sound(monkeypatch):
    """The writer's judgement of the copy is not under test here."""
    for module in (audit_run, table_keys):
        monkeypatch.setattr(module, "integrity_errors", lambda *a, **k: [])


def original(world):
    """The recipe as the app loads it: an audit copy is made from this."""
    return copy.deepcopy(table_keys.load_data_analysis_recipe(world.recipe_path).raw)


def copy_with(world, plot, *steps, raw=None):
    made, plan = with_place_for_one_plot(raw or original(world), plot)
    named_place_index(made)[plan.place_id][2]["steps"].extend(copy.deepcopy(list(steps)))
    return made, plan


def run(world, made):
    return audit_run.run_audit(world.orch, RECIPE_ID, made, world.anchors, world.audit_dir)


def test_the_place_is_the_audited_table_of_its_plot_and_of_no_other(world, sound):          # MUTATIONS A1, A2
    made, plan = copy_with(world, "p_steps", audit_filter("group", "ne", "A"))
    done = run(world, made)
    want = world.direct().filter(pl.col("group") != "A")
    assert plan.node == NODE and done.affected_plots == ["p_steps"]
    assert done.plot_table("p_steps").collect().equals(want) and done.place_lazy(NODE).collect().equals(want)
    assert done.plot_table("p_steps2") is None and done.place_lazy("T3:j3") is None and done.place_lazy("T2:j2") is None
    assert {node: frame.height for node, frame in done.audited_place_frames().items()} == {NODE: 3}
    assert done.original_place_lazy(NODE).collect().equals(world.direct()) and done.original_plot_lazy("p_steps").collect().equals(world.direct())
    assert not any(world.audit_dir.glob("*.parquet")) and OWN not in world.stored()          # as a named T3 of a copy, the place is stored nowhere
    assert world.recipe_path.read_text().count("audit_for_") == 0


def test_a_step_at_the_shared_t3_and_one_for_the_plot_add_up(world, sound):
    both = original(world)
    both["joins"]["J"]["tier3"]["j3"]["steps"].append(audit_filter("group", "ne", "D", number=2))
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "A"), raw=both)
    done = run(world, made)
    assert done.affected_plots == ["p_steps", "p_steps2"]
    assert done.plot_table("p_steps").collect()["group"].to_list() == ["B", "C"] and done.plot_table("p_steps2").collect()["group"].to_list() == ["A", "B", "C"]


def test_a_removal_above_the_mean_computes_it_again_for_both_plots(world, sound):          # MUTATION A3
    above = original(world)
    above["joins"]["J"]["tier2"]["j2"]["steps"].append(audit_filter("sample_id", "ne", "s3", number=2))
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "A"), raw=above)
    for plot in ("p_steps", "p_steps2"):
        world.table(plot)
    first = world.stored()
    done = run(world, made)
    assert done.plot_table("p_steps").collect().to_dict(as_series=False) == {"group": ["B", "C", "D"], "mean_score": [4.0, None, 4.0]}
    assert done.plot_table("p_steps2").collect()["mean_score"].to_list() == [2.0, 4.0, None, 4.0]
    assert {name: held for name, held in world.stored().items() if name in first} == first          # the audited named T2 above it is never written over the original's


def test_a_step_that_changes_no_row_is_run_and_the_plot_is_not_affected(world, sound):
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "not there"))
    done = run(world, made)
    assert done.affected_plots == [] and done.place_lazy(NODE).collect().equals(world.direct())


@pytest.mark.parametrize("plot, node, original", [("p_table", "T2:audit_for_p_table", "T1:T"), ("p_join", "T3:audit_for_p_join", "T2:j2")])
def test_a_named_t2_or_t3_the_audit_made_runs_and_starts_from_the_place_the_plot_read(world, sound, plot, node, original):          # MUTATION A4
    made, plan = copy_with(world, plot, audit_filter("score", "eq", 4))
    done = run(world, made)
    before = world.table(plot)
    assert plan.node == node and done.affected_plots == [plot]
    assert done.plot_table(plot).collect().equals(before.filter((pl.col("score") == 4) | pl.col("score").is_null()))
    assert done.original_place_lazy(node).collect().equals(before) and done.original_place_lazy(original).collect().equals(before)
    stored = {"tiny@T__T2_audit_for_p_table.parquet"} if plot == "p_table" else set()
    assert {p.name for p in world.audit_dir.glob("*.parquet")} == stored and not any("audit_for" in name for name in world.stored())


def test_a_made_place_with_no_step_yet_is_the_place_it_reads(world, sound):
    for plot in ("p_table", "p_join", "p_steps"):
        made, plan = copy_with(world, plot)
        done = run(world, made)
        assert done.affected_plots == [] and done.place_lazy(plan.node) is None and done.original_place_lazy(plan.node).collect().equals(world.table(plot))


def test_the_effects_of_a_tried_step_name_the_place_and_the_plot(world, sound):          # MUTATION A5
    """The comparison a trial shows, on the run of the copy with the step (the copy itself is written by slice S6)."""
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "A"))
    trial = PlaceTrial.__new__(PlaceTrial)
    effects, reaches, changed, _pairs = trial._compare(build_graph(made), run(world, made), None, [NODE])
    assert [(e.place, e.rows_before, e.rows_after) for e in effects] == [(NODE, 4, 3)] and changed == {NODE, "P:p_steps"}
    assert [(r.node, r.kind) for r in reaches] == [("P:p_steps", "plot")]
    above = copy.deepcopy(made)
    above["joins"]["J"]["tier3"]["j3"]["steps"].append(audit_filter("group", "ne", "D", number=2))
    _, reaches, _, _ = trial._compare(build_graph(above), run(world, above), None, ["T3:j3"])
    assert {(r.node, r.kind) for r in reaches} == {(NODE, "table"), ("P:p_steps", "plot"), ("P:p_steps2", "plot")}


def test_every_place_has_a_plan_the_place_for_one_plot_too(world):          # MUTATIONS C1, C2
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "A"), {"action": "polars_drop", "columns": ["mean_score"], "id": "audit_0a1b2c3d_2", "comment": "not shown"}, raw=world.raw)
    world.write(made)
    loaded = table_keys.load_data_analysis_recipe(world.recipe_path)
    book, graph = compose_plan_book(world.orch, RECIPE_ID, loaded), build_graph(made)
    for node in graph.nodes():
        for k in range(len(graph.node(node).steps) + 1):
            assert not isinstance(book.get(node, k), PlanFailure), (node, k, book.get(node, k))
    columns = lambda node, k: [name for name, _ in book.get(node, k).columns]  # noqa: E731
    assert columns(NODE, 0) == columns(NODE, 1) == columns("T3:j3", 1) == ["group", "mean_score"] and columns(NODE, 2) == columns("P:p_steps", 0) == ["group"]
    order = composition_order(made, graph)
    assert order.index("T3:j3") < order.index(NODE) < order.index("P:p_steps") and set(order) == set(graph.nodes())


def test_the_opening_builds_the_place_after_the_t3_it_reads_and_sweeps_what_is_gone(world):          # MUTATIONS O1, O2, O3
    made, plan = copy_with(world, "p_steps", audit_filter("group", "ne", "A"), raw=world.raw)
    tier3 = made["joins"]["J"]["tier3"]
    made["joins"]["J"]["tier3"] = {plan.place_id: tier3[plan.place_id], "j3": tier3["j3"]}          # written first, built after
    assert [ident for kind, ident, _ in plan_places(made) if kind == opening_build.TIER3] == ["j3", plan.place_id]
    world.write(made)
    keys = world.orch.compute_data_analysis_recipe_keys(RECIPE_ID)
    drawn = {}

    def open_it(raw, keys):
        return run_opening(world.orch, RECIPE_ID, raw, keys, world.anchors, draw=lambda plot, table: drawn.__setitem__(plot, table.collect().height))

    done = open_it(made, keys)
    assert done.ok, done
    assert drawn["p_steps"] == 3 and drawn["p_steps2"] == 4 and {OWN, SHARED} <= set(world.stored())
    assert orphan_tier3_files(world.anchors, RECIPE_ID, made, build_plan(made, keys)) == [] and open_it(made, keys).swept == []
    world.write(world.raw)
    gone = open_it(world.raw, world.orch.compute_data_analysis_recipe_keys(RECIPE_ID))
    assert gone.swept == [OWN] and OWN not in world.stored() and SHARED in world.stored() and drawn["p_steps"] == 4
    assert named_place_path_for(made, world.anchors, RECIPE_ID, plan.place_id).name == OWN


@pytest.mark.xfail(reason="S6: the judgement of a copy with places the audit made is slice S6 (utils/audit_copy.py in the from: form)", strict=True)
def test_the_real_judgement_accepts_the_place(world):
    made, _ = copy_with(world, "p_steps", audit_filter("group", "ne", "A"))
    assert run(world, made).affected_plots == ["p_steps"]

