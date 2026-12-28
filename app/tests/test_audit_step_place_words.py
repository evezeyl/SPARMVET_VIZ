"""A step of a file with no place is told in plain words: no form of a place as the file writes it (AUDIT-MESSAGES-PLAIN-1). Words PROVISIONAL: the test checks what is named."""
from app.modules.renamed_keys import audit_step_defect, refused_audit_step_problem

STEP = {"node_type": "filter_row", "params": {"column": "x", "op": "eq", "value": 1}}


def test_a_step_with_no_place_is_told_in_plain_words():
    text = audit_step_defect(STEP, place_required=True)
    assert text and "at which table or plot it is written" in text
    assert "T1:" not in text and "PS:" not in text


def test_the_same_words_come_through_the_refusal_of_a_list():
    text = refused_audit_step_problem([STEP], "session file", place_required=True)
    assert text and "at which table or plot" in text and "T3:" not in text


def test_a_step_with_a_place_is_not_refused():
    assert audit_step_defect({**STEP, "place": "T1:A"}, place_required=True) is None
