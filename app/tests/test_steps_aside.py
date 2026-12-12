"""The audit state of a session (applied steps and Reshuffle seed pins) is set aside per session and given back on return (D-0771, D-1168).

A seed pin is keyed by plot id; two recipes may share a plot id, so a pin of recipe A must never be read for recipe B.
"""
from app.modules.steps_aside import swap

STEP = {"id": "s1", "place": "T3:p"}


def test_pin_of_a_is_set_aside_and_b_starts_without_it():
    aside: dict = {}
    after = swap({"audit_pipeline": [STEP], "t3_plot_overrides": {"subtab_p": {"seed": 7}}},
                 {"audit_pipeline": [STEP], "t3_plot_overrides": {"subtab_p": {"seed": 7}}}, aside, "A", "B", 1)
    assert after["t3_plot_overrides"] == {} and after["audit_pipeline"] == []
    assert aside["A"]["t3_plot_overrides"] == {"subtab_p": {"seed": 7}}


def test_pin_comes_back_on_return():
    aside: dict = {"A": {"audit_pipeline": [STEP], "t3_plot_overrides": {"subtab_p": {"seed": 7}}}}
    after = swap({"audit_pipeline": [], "t3_plot_overrides": {}}, {"audit_pipeline": [], "t3_plot_overrides": {}}, aside, "B", "A", 0)
    assert after["t3_plot_overrides"] == {"subtab_p": {"seed": 7}} and after["audit_pipeline"] == [STEP]
    assert "A" not in aside


def test_pin_only_no_steps_is_still_set_aside():
    aside: dict = {}
    cur = {"audit_pipeline": [], "t3_plot_overrides": {"subtab_p": {"seed": 3}}}
    after = swap(dict(cur), cur, aside, "A", "B", 0)
    assert after["t3_plot_overrides"] == {} and aside["A"]["t3_plot_overrides"] == {"subtab_p": {"seed": 3}}


def test_nothing_to_move_changes_nothing():
    aside: dict = {}
    cur = {"audit_pipeline": [], "t3_plot_overrides": {}, "x": 1}
    assert swap(dict(cur), cur, aside, "A", "B", 0) == cur and aside == {}
