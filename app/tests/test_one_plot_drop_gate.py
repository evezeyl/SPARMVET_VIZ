"""A drop "only <plot>" asks the same rule as a drop for all the plots: a column that plot draws cannot be dropped (D-0782 point b; review of from-one-plot, finding 2).

Both doors ask `utils.key_drop.DropGate`: the Try of HOME judges at the place that will hold the step (`with_place_for_one_plot`), and the audit copy judges it again when the step is written
(`add_step_for_plot`) and when a copy is checked (`integrity_errors`, a hand-made or imported copy). The recipe: two plots read the shared named T3 `t3a`; `p_3` draws `group` (x), `score` (fill)
and `site` (facet); `p_3b` draws `sample_id`. A column only ANOTHER plot draws can be dropped for this plot.

Mutation index (each seen failing): MUTATION G1 `_key_drop` does not ask `later_use_problem` for one plot; MUTATION G2 HOME's Try skips the gate for a plot (as before).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_one_plot_drop_gate.py -q
"""
import copy

import pytest

from app.tests.from_s5_recipes import raw
from utils import audit_copy, key_drop
from utils.audit_copy import AuditCopyError, add_step, add_step_for_plot, integrity_errors, start_audit
from utils.step_for_one_plot import with_place_for_one_plot


def recipe():
    r = raw()
    fields = r["data_schemas"]["T"]["input_fields"]
    fields["score"] = {"type": "Int64"}
    fields["site"] = {"type": "String"}
    plots = r["analysis_groups"]["g"]["plots"]
    plots["p_3"].update({"mapping": {"x": "group", "fill": "score", "facet_by": "site"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]})
    plots["p_3b"].update({"mapping": {"x": "sample_id"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]})
    return r


def drop(column):
    return {"action": "polars_drop", "columns": [column]}


def audit():
    return start_audit(recipe(), "1a2b3c4d")


@pytest.mark.parametrize("column", ["group", "score", "site"])
def test_a_column_the_plot_draws_cannot_be_dropped_for_that_plot(column):
    copy_ = audit()
    with pytest.raises(AuditCopyError) as error:
        add_step_for_plot(copy_, "p_3", drop(column), "not needed")
    assert column in str(error.value) and "p_3" in str(error.value)
    assert audit_copy.all_audit_steps(copy_.recipe) == [] and "audit_for_p_3" not in str(copy_.recipe), "a refused call changes nothing, the made place included"


@pytest.mark.parametrize("plot,column", [("p_3", "sample_id"), ("p_3b", "group"), ("p_3b", "score")])
def test_a_column_only_another_plot_draws_can_be_dropped(plot, column):
    copy_ = audit()
    place, step_id = add_step_for_plot(copy_, plot, drop(column), "only this plot does not need it")
    assert step_id and place.startswith("PS:") or place.startswith("T")
    assert integrity_errors(copy_.recipe, recipe()) == []


def test_the_same_column_is_refused_for_all_the_plots_by_the_same_rule():
    gate = key_drop.DropGate(recipe())
    assert gate.later_use_problem("T3:t3a", ["group"]) and gate.later_use_problem("T3:t3a", ["sample_id"])
    made, plan = with_place_for_one_plot(recipe(), "p_3")
    one = key_drop.DropGate(made).plain_refusal(plan.node, ["group"])
    assert one and "p_3" in one or "Plot three" in one       # the plot is named as the user sees it


def test_the_door_of_the_trial_judges_at_the_place_that_will_hold_the_step():
    made, plan = with_place_for_one_plot(recipe(), "p_3")
    gate = key_drop.DropGate(made)
    assert gate.plain_refusal(plan.node, ["group"]) and gate.plain_refusal(plan.node, ["score"]) and gate.plain_refusal(plan.node, ["site"])
    assert gate.plain_refusal(plan.node, ["sample_id"]) is None
    made_b, plan_b = with_place_for_one_plot(recipe(), "p_3b")
    assert key_drop.DropGate(made_b).plain_refusal(plan_b.node, ["group"]) is None


def test_a_hand_made_copy_with_the_refused_drop_is_refused_by_the_check():
    good = audit()
    add_step_for_plot(good, "p_3", drop("sample_id"), "ok")
    bad = copy.deepcopy(good.recipe)
    for place_id, (_tier, _table, place) in audit_copy.recipe_tiers.named_place_index(bad).items():
        if place_id.startswith("audit_for_"):
            place["steps"][0]["columns"] = ["group"]      # edited by hand to the column the plot draws
    errors = integrity_errors(bad, recipe())
    assert any("group" in e and "Cannot drop" in e for e in errors), errors


def test_an_ordinary_place_is_judged_by_the_same_rule_at_every_door(monkeypatch):
    """D-0782 b at every place and by every door: a drop of a column the plots that read an ORDINARY place draw is refused by `add_step`, and by the check of a copy edited by hand
    (the place was not made by the audit). MUTATION: the later-use rule only where the audit made the place: the hand-made copy passes."""
    copy_ = audit()
    with pytest.raises(AuditCopyError, match="group"):
        add_step(copy_, "T3:t3a", drop("group"), "a drop of a drawn column")
    good = audit()
    with monkeypatch.context() as m:           # every column of this recipe is drawn: the copy that is edited by hand starts from a step written without the rule
        m.setattr(key_drop.DropGate, "later_use_problem", lambda self, place, columns: None)
        add_step(good, "T3:t3a", drop("site"), "written before the rule")
    bad = copy.deepcopy(good.recipe)
    for _id, (_tier, _table, place) in audit_copy.recipe_tiers.named_place_index(bad).items():
        for step in place.get("steps") or []:
            if step.get("id") and step["action"] == "polars_drop":
                step["columns"] = ["group"]           # edited by hand to a column the plots draw
    errors = integrity_errors(bad, recipe())
    assert any("group" in e and "Cannot drop" in e for e in errors), errors


# ---- the door of HOME's Try (the real `_try_drop` of the real trial server; the choice of the plot, the lineage and the engine are stand-ins, the rule is the real one) ----------------

COLUMNS = ["sample_id", "group", "score", "site"]


def _try_for_plot(monkeypatch, dropped, plot="p_3"):
    from types import SimpleNamespace
    import app.handlers.trial_handlers as handlers
    from app.tests.test_audit_join_key_drops import _nodes_of
    from app.tests.test_trial_panel_dependencies import _TrialThatCounts, _flush, _world
    monkeypatch.setattr(handlers.step_reach, "effective_choice", lambda g, p, v: f"plot:{plot}")
    monkeypatch.setattr(handlers.step_reach, "choice_problem", lambda *a: "")
    monkeypatch.setattr(handlers.step_reach, "plot_of_choice", lambda v: plot)
    monkeypatch.setattr(handlers.step_reach, "recipe_after", lambda raw, nodes: raw)
    monkeypatch.setattr(handlers.step_reach, "plan_for", lambda *a: SimpleNamespace(problem="", sentence="for one plot"))
    monkeypatch.setattr(handlers, "drop_fit_problem", lambda *a: "")
    monkeypatch.setattr(handlers, "trial_places", lambda shown_place, chosen, graph, lineage: (("T3:t3a",), ""))
    trial = _TrialThatCounts()
    world = _world(monkeypatch, trial=trial, shown_place=lambda: "T3:t3a", columns_at=lambda p: [(c, "String") for c in COLUMNS],
                   open_graph=lambda: SimpleNamespace(plot_from=lambda p: "T3:t3a"), lineage_calc=lambda: (object(), ""), recipe_raw=recipe, recipe_plans=lambda: None)
    _flush()
    world.live.set("preview_col_selector", [c for c in COLUMNS if c != dropped])
    world.live.set("step_kind", "drop")
    world.live.set("step_try", 1)
    _flush()
    return world, _nodes_of(world)


def test_the_try_of_a_drop_for_one_plot_is_refused_for_a_column_that_plot_draws(monkeypatch):
    world, nodes = _try_for_plot(monkeypatch, "group")
    assert nodes == [] and "group" in world.notes[-1] and world.notes[-1].endswith("Nothing was tried."), world.notes


def test_the_try_of_a_drop_for_one_plot_goes_on_for_a_column_only_another_plot_draws(monkeypatch):
    world, nodes = _try_for_plot(monkeypatch, "sample_id")
    assert [c for c, _ in nodes] == ["sample_id"] and world.notes[-1].startswith("The drop is tried"), world.notes
