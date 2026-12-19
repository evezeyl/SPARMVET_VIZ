"""The audit run and its readers work on the places of the `from:` form (FROM-KEYWORD-FORMAT, slice S5): `app/modules/audit_run.py`, `audit_view.py`.

Proved on `from_s5_world.FromWorld` (a table T, a join J, a named T2 j2, a named T3 j3, plots on a table, on j2 and two plots on j3):
- a filter written at the tier 1 of T reaches the places below T that read it: the named T2 j2 and the named T3 j3 and the plots that read them are rebuilt, a plot on T itself too;
  a place no step reaches is the original's (None);
- the table of a place is read by the node id (`place_lazy('T2:j2')`), the figure of a plot reads the place its `from:` names (`plot_table`), and two plots that read ONE named T3
  read ONE table (D-1466);
- a named place with no steps of its own is the place it reads (D-1470);
- the original's stored tables are not changed by the audit.
Writing an audit step at a named T2 or T3 needs the audit copy writer in the `from:` form (slice S6): those cases are `xfail` with "S6", strict.

Mutation index (each seen failing): MUTATION R1 `_Run.plot_lazy` reads the plot's table `T` instead of its `from:`; MUTATION R2 `_Run.audited_place` returns None for every place.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_run_places.py -q
"""
import hashlib

import pytest

from app.modules.audit_view import PlaceAudit
from app.modules.session_manager import make_audit_step
from app.tests.from_s5_world import FromWorld
from utils.table_keys import clear_data_analysis_recipe_cache

RECIPE_ID = "tiny"


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    w = FromWorld(tmp_path)
    w.audit_dir = tmp_path / "audit_anchors"
    yield w
    clear_data_analysis_recipe_cache()


def _node(place, column="sample_id", value="s1", reason="the sample was resequenced"):
    return make_audit_step("filter_row", {"column": column, "op": "ne", "value": value, "na": "keep"}, reason=reason, place=place, started_from="subtab_p_join")


def _stored(world):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(world.anchors.glob("*.parquet"))}


def _original(world, plot):
    return world.orch.materialize_plot_table(RECIPE_ID, plot, world.anchors).collect()


def _audit(world):
    original = world.orch
    for plot in ("p_table", "p_join", "p_steps", "p_steps2"):
        original.materialize_plot_table(RECIPE_ID, plot, world.anchors)       # the original is stored first, as the app does
    return PlaceAudit(world.orch, world.anchors, world.audit_dir)


def test_a_filter_at_tier1_of_t_reaches_the_places_and_plots_below_it(world):
    audit = _audit(world)
    nodes = [_node("T1:T", value="s4")]          # s4 (score 4) survives every filter of the recipe, so the step removes a row everywhere
    run = audit.run_of(RECIPE_ID, nodes)
    assert run is not None and "T1:T" in run.places and run.places["T1:T"].source == "built"
    assert set(run.affected_plots) == {"p_table", "p_join", "p_steps", "p_steps2"}
    for plot in ("p_table", "p_join", "p_steps", "p_steps2"):
        audited = audit.plot_lazy(RECIPE_ID, plot, nodes).collect()
        assert "s4" not in audited["sample_id"].to_list() and "s4" in _original(world, plot)["sample_id"].to_list()


def test_a_step_that_removes_nothing_of_a_place_affects_no_plot_there(world):
    audit = _audit(world)
    run = audit.run_of(RECIPE_ID, [_node("T1:T", value="s1")])        # s1 (score 1) is dropped by the named T2 anyway: only the plot on T changes
    assert run.affected_plots == ["p_table"]


def test_a_place_no_step_reaches_is_the_original(world):
    audit = _audit(world)
    nodes = [_node("T1:M", column="sample_id", value="s1")]
    assert audit.place_lazy(RECIPE_ID, "T1:T", nodes) is None          # T does not read M
    assert audit.plot_lazy(RECIPE_ID, "p_table", nodes) is None          # a plot that reads only T is not reached
    assert audit.place_lazy(RECIPE_ID, "T3:j3", nodes) is not None       # the join reads M: the named T3 below it is reached


def test_the_table_of_a_named_place_is_read_by_its_node_id(world):
    audit = _audit(world)
    nodes = [_node("T1:T", value="s4")]
    j2 = audit.place_lazy(RECIPE_ID, "T2:j2", nodes).collect()
    j3 = audit.place_lazy(RECIPE_ID, "T3:j3", nodes).collect()
    assert "s4" not in j2["sample_id"].to_list() and "s4" not in j3["sample_id"].to_list()
    assert j2.height == _original(world, "p_join").height - 1
    assert "site" not in j3.columns and "site" in j2.columns        # the steps of j3 ran on top of j2 (D-1473)


def test_two_plots_that_read_one_named_t3_read_one_table(world):
    audit = _audit(world)
    nodes = [_node("T1:T", value="s4")]
    first = audit.plot_lazy(RECIPE_ID, "p_steps", nodes).collect()
    second = audit.plot_lazy(RECIPE_ID, "p_steps2", nodes).collect()
    assert first.equals(second)
    assert first.equals(audit.place_lazy(RECIPE_ID, "T3:j3", nodes).collect())


def test_the_original_stored_tables_are_not_changed_by_the_audit(world):
    audit = _audit(world)
    before = _stored(world)
    audit.run_of(RECIPE_ID, [_node("T1:T", value="s4")])
    after = _stored(world)
    assert before and all(after[name] == digest for name, digest in before.items())      # the run may store a table the original lacked (M), never change one


def test_the_original_place_is_read_by_its_node_id(world):
    audit = _audit(world)
    run = audit.run_of(RECIPE_ID, [_node("T1:T", value="s4")])
    assert run.original_place_lazy("T3:j3").collect().equals(_original(world, "p_steps"))
    assert run.original_place_lazy("T2:j2").collect().equals(_original(world, "p_join"))
    assert run.original_plot_lazy("p_table").collect().equals(_original(world, "p_table"))


def test_no_node_gives_no_run_and_no_audited_table(world):
    audit = _audit(world)
    assert audit.run_of(RECIPE_ID, []) is None
    assert audit.place_lazy(RECIPE_ID, "T2:j2", []) is None and audit.plot_lazy(RECIPE_ID, "p_join", []) is None


@pytest.mark.xfail(strict=True, reason="S6: the audit copy writer does not write a step at a named T2 yet")
def test_a_filter_at_a_named_t2_reaches_only_what_reads_it(world):
    audit = _audit(world)
    nodes = [_node("T2:j2", value="s3")]
    assert audit.place_lazy(RECIPE_ID, "T1:J", nodes) is None
    assert "s3" not in audit.place_lazy(RECIPE_ID, "T3:j3", nodes).collect()["sample_id"].to_list()
    assert audit.plot_lazy(RECIPE_ID, "p_table", nodes) is None
