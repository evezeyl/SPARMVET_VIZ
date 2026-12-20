"""Try of a step for ONE plot when other steps are already applied (D-1469, D-1612; FROM-ONEPLOT-TRIAL, fault 1 of the browser tests).

The fault: with a step already applied, `PlaceTrial.try_step` compared the table of the place the tried step MAKES with the audited state before the trial, which has no such place:
"no node 'T2:audit_for_per_year' in the recipe graph", and no trial. What must be compared is the table the plot reads in the audited state before the trial with the table it reads with the step
tried, on the same place it read before. The world is the shared one of `test_export_audited_tables` (T, the join C, the named T2 `c_t2`, the named T3 `p_steps_t3`, three plots).

Each case goes through HOME's own readers (`PlaceAudit`, `PlaceTrial`) and an oracle that does not use the trial: the table of the plot with the applied steps alone, and with the applied and the
tried steps, read by `PlaceAudit.plot_lazy`. Proved for the three places a step for one plot is written at (a table, a named T2, a named T3 that two plots read), for a step already written for the
same plot (the place exists), for the audit log's removed ids, for what the step reaches, and for the stored list after Add.

Mutation index (each seen failing): MUTATION F1 `PlaceTrial._place_before` returns the node itself (the old fault: no node in the audited state).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_after_applied_steps.py -q
"""
import pytest
import yaml

from app.modules.audit_trial import PlaceTrial
from app.modules.audit_view import PlaceAudit
from app.modules.audit_places import audit_copy_for
from app.tests.test_export_audited_tables import step, world_of
from utils.table_keys import clear_data_analysis_recipe_cache

PLOTS = ["p_plain", "p_steps", "p_other"]
# (the place of the step for one plot, the plot): a table (tier 1 of C), a named T2, a named T3 that two plots read
CASES = [("T1:C", "p_steps"), ("T2:c_t2", "p_plain"), ("T3:p_steps_t3", "p_other")]
EARLIER = step("T1:T", op="ne", value=4, reason="s4 failed")                      # applied before: at the source table, reaches every plot


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def audit_of(world, tmp_path):
    return PlaceAudit(world.orch, world.root / "user" / "anchors", tmp_path / "audit_anchors")


def plot_rows(audit, nodes, plot, world):
    """The table a plot reads with `nodes` applied (the oracle: no trial involved); the original when no step reaches it."""
    lazy = audit.plot_lazy("tiny", plot, nodes)
    return (world.orch.materialize_plot_table("tiny", plot, world.anchors) if lazy is None else lazy).collect()


def tried(place, plot, **kwargs):
    return {**step(place, reason="", **kwargs), "for_plot": plot}


@pytest.mark.parametrize("place, plot", CASES)
def test_a_step_for_one_plot_is_tried_when_a_step_is_already_applied(tmp_path, place, plot):
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    node = tried(place, plot, op="ne", value=5)
    result = trial.try_step("tiny", [EARLIER], [node])
    assert result.error is None, result.error

    # the effect: the plot's table before (the earlier step applied) and with the step tried, read by the oracle
    before = plot_rows(audit, [EARLIER], plot, world)
    after = plot_rows(audit, [EARLIER, {**node, "reason": "r"}], plot, world)
    assert before.height > after.height > 0
    [effect] = result.effects
    assert (effect.rows_before, effect.rows_after) == (before.height, after.height)
    assert effect.state != "no row changed"

    # the plot is told as reached, the others are not
    reached = {r.node for r in result.reaches}
    assert f"P:{plot}" in reached and not ({f"P:{p}" for p in PLOTS if p != plot} & reached), reached

    # the audit log: the entity the step removed, from the pair of tables the trial holds
    removed = trial.removed_ids(effect.place, ["sample_id"])
    assert removed["ids"] == sorted(set(before["sample_id"]) - set(after["sample_id"])) == ["s5"], removed


@pytest.mark.parametrize("place, plot", CASES)
def test_the_trial_with_an_earlier_step_equals_the_trial_without_it_on_the_plots_rows(tmp_path, place, plot):
    """With no earlier step the same step removes one row more (s4 is still there); with the earlier step it removes the same row. The trial reads the same place in both."""
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    node = tried(place, plot, op="ne", value=5)
    alone = PlaceTrial(world.orch, audit, tmp_path / "alone" / "audit_trial").try_step("tiny", [], [node])
    both = PlaceTrial(world.orch, audit, tmp_path / "both" / "audit_trial").try_step("tiny", [EARLIER], [node])
    assert alone.error is None and both.error is None
    assert alone.effects[0].rows_before - alone.effects[0].rows_after == both.effects[0].rows_before - both.effects[0].rows_after == 1
    assert alone.effects[0].rows_before == both.effects[0].rows_before + 1


@pytest.mark.parametrize("place, plot", CASES)
def test_add_after_try_stores_the_earlier_steps_and_the_new_one_and_the_plot_reads_both(tmp_path, place, plot):
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    node = tried(place, plot, op="ne", value=5)
    trial.try_step("tiny", [EARLIER], [node])
    stored = trial.apply_trial("tiny", [EARLIER], [node], "s5 is a test sample")
    assert stored[0] == EARLIER and stored[1]["for_plot"] == plot and stored[1]["reason"] == "s5 is a test sample"
    table = plot_rows(audit_of(world, tmp_path / "fresh"), stored, plot, world)
    assert "s4" not in table["sample_id"].to_list() and "s5" not in table["sample_id"].to_list()
    for other in [p for p in PLOTS if p != plot]:
        assert "s5" in plot_rows(audit_of(world, tmp_path / "fresh"), stored, other, world)["sample_id"].to_list() or other == "p_steps"


def test_a_second_step_for_the_same_plot_is_tried_on_the_place_the_first_one_made(tmp_path):
    """The place exists already in the audited state: the trial compares the table the first step gave with the table the second one gives."""
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    first = {**tried("T2:c_t2", "p_plain", op="ne", value=5), "reason": "s5 failed"}
    second = tried("T2:c_t2", "p_plain", op="ne", value=3)
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    result = trial.try_step("tiny", [first], [second])
    assert result.error is None, result.error
    before = plot_rows(audit, [first], "p_plain", world)
    after = plot_rows(audit, [first, {**second, "reason": "r"}], "p_plain", world)
    [effect] = result.effects
    assert (effect.rows_before, effect.rows_after) == (before.height, after.height) and before.height - after.height == 1
    assert trial.removed_ids(effect.place, ["sample_id"])["ids"] == ["s3"]


def test_the_bin_removes_the_first_step_and_the_second_is_still_a_step_for_that_plot(tmp_path):
    """Two steps for one plot, the first one removed (the bin): the copy of the remaining step alone builds, and the plot reads what that step alone gives."""
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    first = {**tried("T2:c_t2", "p_plain", op="ne", value=5), "reason": "s5 failed"}
    second = {**tried("T2:c_t2", "p_plain", op="ne", value=3), "reason": "s3 failed"}
    both = plot_rows(audit, [first, second], "p_plain", world)
    only_second = plot_rows(audit, [second], "p_plain", world)
    assert sorted(both["sample_id"]) == ["s2", "s4"] and sorted(only_second["sample_id"]) == ["s2", "s4", "s5"]
    raw = yaml.safe_load((world.data_analysis_recipes_dir / "tiny.yaml").read_text())
    assert audit_copy_for(raw, []).recipe == raw
    # a trial after the bin: the first step is gone from the applied list, the second is applied
    trial = PlaceTrial(world.orch, audit, tmp_path / "audit_trial")
    result = trial.try_step("tiny", [second], [tried("T2:c_t2", "p_plain", op="ne", value=5)])
    assert result.error is None and (result.effects[0].rows_before, result.effects[0].rows_after) == (only_second.height, only_second.height - 1)


def test_a_step_for_one_plot_then_a_step_for_all_plots_at_the_table(tmp_path):
    """The other order: the one-plot place exists in the audited state, the tried step is for every plot. Its effect at the table is the table's, nothing of the plot's place is looked up."""
    world = world_of(tmp_path, shared_t3=True)
    audit = audit_of(world, tmp_path)
    first = {**tried("T2:c_t2", "p_plain", op="ne", value=5), "reason": "s5 failed"}
    result = PlaceTrial(world.orch, audit, tmp_path / "audit_trial").try_step("tiny", [first], [step("T1:T", op="ne", value=4, reason="")])
    assert result.error is None, result.error
    assert result.effects[0].place == "T1:T" and result.effects[0].rows_before - result.effects[0].rows_after == 1
    assert {"P:p_plain", "P:p_steps", "P:p_other"} <= {r.node for r in result.reaches}


def test_a_step_written_at_the_place_a_one_plot_step_made_needs_that_step(tmp_path):
    """A regular step written AT the place the audit made for a plot depends on the step that made it: with both the copy builds; with the later one alone (the first removed by the bin) the copy
    refuses in one sentence that names the place (current_limits.md)."""
    from app.modules.audit_places import effective_place
    from app.modules.audit_places import audited_shape
    from utils.audit_copy import AuditCopyError
    from utils.recipe_graph import build_graph
    world = world_of(tmp_path, shared_t3=True)
    raw = yaml.safe_load((world.data_analysis_recipes_dir / "tiny.yaml").read_text())
    first = {**tried("T1:C", "p_steps", op="ne", value=5), "reason": "s5 failed"}
    made = effective_place(build_graph(audited_shape(raw, [first])), first)
    assert made != "T1:C"
    later = step(made, op="ne", value=3, reason="s3 failed")
    assert audit_copy_for(raw, [first, later]).recipe is not None
    with pytest.raises(AuditCopyError) as refused:
        audit_copy_for(raw, [later])
    assert made.split(":", 1)[1] in str(refused.value)
