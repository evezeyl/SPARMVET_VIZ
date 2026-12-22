"""The trial panel warns when the step tried is the same as a step already applied at the same place (D-0819; wording PROVISIONAL).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_same_step.py -q
The warning blocks nothing: the trial is still offered and the step can still be added.
"""
from types import SimpleNamespace

from app.modules.audit_try import panel_model, tried_nodes


def row(value=99.0, column="identity", op="lt"):
    return {"column": column, "op": op, "value": value, "dtype": "Float64", "na": "keep"}


def applied(rows, places, reason="poor quality", day="2026-11-29T10:00"):
    nodes = tried_nodes(rows, places)
    for n in nodes:
        n["reason"] = reason
        n["applied_at"] = day
    return nodes


def result_for(places):
    effects = [SimpleNamespace(place=p, rows_removed=3, rows_before=10, columns_removed=0, columns_before=3, state="no row changed") for p in places]
    return SimpleNamespace(error=None, effects=effects, reaches=[])


def model(rows, places, already):
    return panel_model(result_for(places), [], lambda n: n, "filter", nodes=tried_nodes(rows, places), applied=already)


def test_the_same_step_at_the_same_place_warns_with_date_and_reason():
    m = model([row()], ["T1:A"], applied([row()], ["T1:A"]))
    assert len(m.warnings) == 1
    w = m.warnings[0]
    assert "already applied" in w and "2026-11-29" in w and "poor quality" in w and "changes nothing" in w and "T1:A" in w


def test_a_different_reason_is_still_the_same_step():
    assert model([row()], ["T1:A"], applied([row()], ["T1:A"], reason="other")).warnings


def test_a_different_value_or_operator_or_column_does_not_warn():
    for other in (row(98.0), row(op="le"), row(column="length")):
        assert not model([row()], ["T1:A"], applied([other], ["T1:A"])).warnings


def test_the_same_condition_at_another_place_does_not_warn():
    assert not model([row()], ["T2:A"], applied([row()], ["T1:A"])).warnings


def test_a_step_at_a_place_above_is_a_different_step():
    assert not model([row()], ["T2:A"], applied([row()], ["T1:A"])).warnings
    assert not model([row()], ["T1:A"], applied([row()], ["T2:A"])).warnings


def test_several_places_name_only_the_places_that_repeat():
    m = model([row()], ["T1:A", "T1:B"], applied([row()], ["T1:B"]))
    assert len(m.warnings) == 1 and "T1:B" in m.warnings[0] and "T1:A" not in m.warnings[0]


def test_nothing_applied_nothing_warned_and_a_drop_repeats_too():
    assert not model([row()], ["T1:A"], []).warnings
    from app.modules.audit_try import tried_drop_nodes
    drop = tried_drop_nodes(["x"], ["T3:p"])
    for n in drop:
        n["reason"] = "r"
    m = panel_model(result_for(["T3:p"]), [], lambda n: n, "drop", nodes=tried_drop_nodes(["x"], ["T3:p"]), applied=drop)
    assert m.warnings
