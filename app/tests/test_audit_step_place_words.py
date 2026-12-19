"""The words a user reads when an audit step of a file has no place teach the present form of a place (review of S5): T1:<table>, T2:<named T2>, T3:<named T3> or PS:<steps for this plot>,
never `T3:<plot>` (a plot is never a place, D-1456). Words PROVISIONAL: the test checks what is named."""
from app.modules.renamed_keys import audit_step_defect, refused_audit_step_problem

STEP = {"node_type": "filter_row", "params": {"column": "x", "op": "eq", "value": 1}}


def test_a_step_with_no_place_is_told_with_the_present_form_of_a_place():
    text = audit_step_defect(STEP, place_required=True)
    assert text and "T1:<table>" in text and "T2:<named T2>" in text and "T3:<named T3>" in text and "PS:" in text
    assert "T3:<plot>" not in text and "T2:<table>" not in text


def test_the_same_words_come_through_the_refusal_of_a_list():
    text = refused_audit_step_problem([STEP], "session file", place_required=True)
    assert text and "T3:<named T3>" in text and "T3:<plot>" not in text


def test_a_step_with_a_place_is_not_refused():
    assert audit_step_defect({**STEP, "place": "T1:A"}, place_required=True) is None
