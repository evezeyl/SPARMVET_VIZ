"""Restore splits off a stored drop that a later step or a plot needs, as it does for a key drop (coordinator's PROVISIONAL choice until Eve answers; D-0782 b).

`session_manager.split_key_drops` asks the key rule (`DropGate.problem`) and, for the same step, the later-use rule through `audit_places.audit_copy_for` (the one function that writes a step
into the audit copy): there is no second copy of the rule. The refused step is told once (`key_drop_notice`) and every other step is kept, so the audit view works.
The recipe is the one of `test_one_plot_drop_gate.py`: `p_3` draws `group`, `score`, `site`; `p_3b` draws `sample_id`.

Mutation index (each seen failing): R1 `_copy_refusal` returns None; R2 `split_key_drops` does not ask it; R3 the drop is judged on the recipe without the made places.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_later_use_drop.py -q
"""
from app.modules.audit_places import audit_copy_for
from app.modules.session_manager import key_drop_notice, split_key_drops
from app.tests.test_one_plot_drop_gate import recipe

REASON_FILTER = "a harmless filter"


def node(step_id, params, place="T3:t3a", node_type="drop_column", **extra):
    return {"id": step_id, "node_type": node_type, "params": params, "place": place, "reason": extra.pop("reason", "old drop"), "na": "remove", **extra}


def test_a_stored_drop_of_a_column_a_plot_draws_is_split_off_and_the_filter_is_kept():
    keep = node("f1", {"column": "score", "op": "ge", "value": 2, "dtype": "Int64", "na": "remove"}, node_type="filter_row", reason=REASON_FILTER)
    bad = node("d1", {"column": "group"})
    kept, refused = split_key_drops([keep, bad], recipe())
    assert [n["id"] for n in kept] == ["f1"]
    assert [r["id"] for r in refused] == ["d1"] and refused[0]["column"] == "group" and refused[0]["reason"] == "old drop"
    assert "p_3" in refused[0]["problem"] and "draws" in refused[0]["problem"]
    notice = key_drop_notice(refused, len(kept))
    assert "group" in notice and "old drop" in notice and "p_3" in notice and "1 step(s)" in notice
    audit_copy_for(recipe(), kept)       # the audit view works with what is kept


def test_a_drop_for_one_plot_of_a_column_that_plot_draws_is_split_off_too():
    kept, refused = split_key_drops([node("d1", {"column": "site"}, for_plot="p_3")], recipe())
    assert kept == [] and [r["id"] for r in refused] == ["d1"]


def test_a_drop_that_was_fine_and_a_recipe_that_changed_so_that_a_plot_draws_the_column():
    step = node("d1", {"column": "site"})
    changed = recipe()
    plots = changed["analysis_groups"]["g"]["plots"]
    plots["p_3"]["mapping"] = {"x": "group", "fill": "score"}       # no plot draws site: the drop was fine
    assert split_key_drops([step], changed)[1] == []
    plots["p_3"]["mapping"] = {"x": "group", "fill": "score", "facet_by": "site"}       # the recipe changed: p_3 draws it now
    kept, refused = split_key_drops([step], changed)
    assert kept == [] and refused[0]["column"] == "site"


def test_a_drop_of_a_column_no_plot_draws_is_kept_and_the_key_rule_is_unchanged():
    ok = node("d1", {"column": "sample_id"}, for_plot="p_3")       # only p_3: it does not draw sample_id
    kept, refused = split_key_drops([ok], recipe())
    assert [n["id"] for n in kept] == ["d1"] and refused == []
    assert split_key_drops([ok], None) == ([ok], [])      # without a recipe nothing is judged


def _try_refuses(raw, place, column, plot):
    """What Try does (`trial_handlers._try_drop`): the gate judges at the place that will hold the step; for one plot at the place the audit writes it at."""
    from utils import key_drop
    from utils.step_for_one_plot import NoPlaceError, with_place_for_one_plot
    judged = [place]
    if plot:
        try:
            raw, plan = with_place_for_one_plot(raw, plot)
            judged = [plan.node]
        except NoPlaceError:
            judged = []
    gate = key_drop.DropGate(raw)
    return any(gate.plain_refusal(p, [column]) for p in judged)


def test_restore_refuses_a_stored_drop_if_and_only_if_try_refuses_it():
    """Every (place, column, whole place or one plot) of a small recipe with a join: refused at restore exactly when Try refuses it. MUTATION: for a step for one plot ask the key rule at
    the stored place first (the older, stricter form): a step Try accepts is lost at restore."""
    raw = recipe()
    raw["joins"]["J"]["tier1"]["steps"] = [{"action": "polars_join", "right_ingredient": "U", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}]      # a join key
    places = ["T1:T", "T1:U", "T1:J", "T2:t2a", "T3:t3a", "T3:t3b"]
    columns = ["sample_id", "group", "score", "site"]
    plots = [None, "p_t", "p_a", "p_3", "p_3b", "p_b", "p_j"]
    seen_accept = seen_refuse = 0
    for place in places:
        for column in columns:
            for plot in plots:
                step = node("d1", {"column": column}, place=place, **({"for_plot": plot} if plot else {}))
                at_restore = bool(split_key_drops([step], raw)[1])
                at_try = _try_refuses(raw, place, column, plot)
                assert at_restore == at_try, (place, column, plot, at_restore, at_try)
                seen_refuse += at_try
                seen_accept += not at_try
    assert seen_accept and seen_refuse


def test_a_stored_drop_that_only_a_formula_reads_is_restored_as_try_accepts_it_and_a_named_reader_still_splits_it_off():
    """The app does not read inside a formula (D-0356, D-0927): the step and the others are kept and the audit copy is written with them. MUTATION: `later_use_problem` counts a formula as a reader."""
    raw = recipe()
    steps = raw["data_schemas"]["T"]["tier3"]["t3b"]["steps"]
    steps.append({"action": "polars_with_columns", "named_exprs": {"z": "pl.col('score') + 1"}})
    keep = node("f1", {"column": "score", "op": "ge", "value": 2, "dtype": "Int64", "na": "remove"}, place="T2:t2b", node_type="filter_row", reason=REASON_FILTER)
    drop = node("d1", {"column": "score"}, place="T2:t2b")
    assert not _try_refuses(raw, "T2:t2b", "score", None)
    kept, refused = split_key_drops([keep, drop], raw)
    assert [n["id"] for n in kept] == ["f1", "d1"] and refused == []
    audit_copy_for(raw, kept)
    steps.append({"action": "polars_cast", "columns": ["score"], "dtype": "String"})          # now a step names it
    kept, refused = split_key_drops([keep, drop], raw)
    assert [n["id"] for n in kept] == ["f1"] and [r["id"] for r in refused] == ["d1"]


def test_a_drop_written_at_a_place_the_audit_made_is_judged_like_the_others():
    """After a step "only for this plot" the place made for it can take a step of its own (no `for_plot` on it). The recipe on disk does not have that place."""
    from utils.step_for_one_plot import with_place_for_one_plot
    plan = with_place_for_one_plot(recipe(), "p_3")[1]
    assert plan.is_new
    maker = node("f1", {"column": "score", "op": "ge", "value": 2, "dtype": "Int64", "na": "remove"}, node_type="filter_row", reason=REASON_FILTER, for_plot="p_3")
    bad = node("d1", {"column": "group"}, place=plan.node)       # p_3 draws group
    ok = node("d2", {"column": "sample_id"}, place=plan.node)    # p_3 does not draw sample_id
    audit_copy_for(recipe(), [maker, ok])
    kept, refused = split_key_drops([maker, bad, ok], recipe())
    assert [n["id"] for n in kept] == ["f1", "d2"] and [r["id"] for r in refused] == ["d1"]
    assert "p_3" in refused[0]["problem"] and "draws" in refused[0]["problem"]
    audit_copy_for(recipe(), kept)
