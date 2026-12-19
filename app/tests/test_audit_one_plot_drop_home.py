"""HOME's Try and Add of a step for ONE plot (D-1469, D-1612): a column drop alone, and a row filter together with a drop, written at the shared named T3 for one plot only.

Found in the review of S6: the check of a dropped key reads the plan book of the original, which does not know the place the audit made for the plot
(`PlanBookIncomplete: no entry for 'PS:audit_for_...'`). The writer is `utils.audit_copy` (slice S6); HOME's copy (`audit_places.audit_copy_for`) uses the same code, so Try and Add
meet the same fault. These tests go through HOME's own readers: `PlaceAudit` and `PlaceTrial`, with no stand-in for the writer's judgement.

Mutation: with the fault in the writer, the three tests fail with `PlanBookIncomplete`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_one_plot_drop_home.py -q
"""
import polars as pl
import pytest

from app.modules.audit_trial import PlaceTrial
from app.modules.audit_view import PlaceAudit
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from app.tests.test_steps_for_one_plot_build import RECIPE_ID, World
from utils import table_keys
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache

PLACE = "T3:j3"


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    w = World(tmp_path)
    w.audit_dir = tmp_path / "audit"
    loaded = table_keys.load_data_analysis_recipe(w.recipe_path)
    w.plans = compose_plan_book(w.orch, RECIPE_ID, loaded, build_graph(loaded.raw))
    yield w
    clear_data_analysis_recipe_cache()


def drop_node(plot="p_steps"):
    return {**make_audit_step("drop_column", {"column": "mean_score"}, reason="not needed in this plot", place=PLACE), "for_plot": plot}


def filter_node(plot="p_steps"):
    return {**make_audit_step("filter_row", {"column": "group", "op": "ne", "value": "A", "na": "keep"}, reason="group A is a test group", place=PLACE), "for_plot": plot}


@pytest.mark.xfail(strict=True, reason="S6: the key-drop check of utils.audit_copy reads the plan book of the original (no entry for the place the audit made); the fix is the S6 branch")
def test_a_drop_for_one_plot_is_run_and_only_that_plot_changes(world):
    audit = PlaceAudit(world.orch, world.anchors, world.audit_dir)
    nodes = [drop_node()]
    assert audit.affected_plots(RECIPE_ID, nodes, world.plans) == ["p_steps"]
    assert "mean_score" not in audit.plot_lazy(RECIPE_ID, "p_steps", nodes, world.plans).collect().columns
    assert audit.plot_lazy(RECIPE_ID, "p_steps2", nodes, world.plans) is None


@pytest.mark.xfail(strict=True, reason="S6: the key-drop check of utils.audit_copy reads the plan book of the original (no entry for the place the audit made); the fix is the S6 branch")
def test_a_filter_and_a_drop_for_one_plot_together(world):
    audit = PlaceAudit(world.orch, world.anchors, world.audit_dir)
    nodes = [filter_node(), drop_node()]
    table = audit.plot_lazy(RECIPE_ID, "p_steps", nodes, world.plans).collect()
    assert "mean_score" not in table.columns and "A" not in table["group"].to_list()
    assert audit.plot_lazy(RECIPE_ID, "p_steps2", nodes, world.plans) is None


@pytest.mark.xfail(strict=True, reason="S6: the key-drop check of utils.audit_copy reads the plan book of the original (no entry for the place the audit made); the fix is the S6 branch")
def test_try_then_add_of_a_drop_for_one_plot_says_the_place_and_the_plot(world, tmp_path):
    audit = PlaceAudit(world.orch, world.anchors, world.audit_dir)
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    result = trial.try_step(RECIPE_ID, [], [drop_node()], world.plans)
    assert {r.node for r in result.reaches} >= {"P:p_steps"} and "P:p_steps2" not in {r.node for r in result.reaches}
    assert isinstance(audit.plot_lazy(RECIPE_ID, "p_steps", [drop_node()], world.plans), pl.LazyFrame)
