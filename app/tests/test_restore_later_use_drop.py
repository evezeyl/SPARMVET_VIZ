"""Restore splits off a stored drop that a later step or a plot needs, as it does for a key drop (coordinator's PROVISIONAL choice until Eve answers; D-0782 b).

`session_manager.split_key_drops` asks the key rule (`DropGate.problem`) and, for the same step, the later-use rule through `audit_places.audit_copy_for` (the one function that writes a step
into the audit copy): there is no second copy of the rule. The refused step is told once (`key_drop_notice`) and every other step is kept, so the audit view works.
The recipe is the one of `test_one_plot_drop_gate.py`: `p_3` draws `group`, `score`, `site`; `p_3b` draws `sample_id`.

Mutation index (each seen failing): R1 `_later_use_refusal` returns None; R2 `split_key_drops` does not ask it.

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
