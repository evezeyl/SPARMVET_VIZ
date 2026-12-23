"""Boundaries of the join diagnosis that the existing tests do not pin (found by hand mutation of join_diagnosis.py).

Promises pinned here (module docstring of join_diagnosis.py): POLARS decides whether a join fails; this module only explains
afterwards. It never invents a reason, it names the repeated key value that really repeats (the most frequent one as the
example), a missing key is a repeat only with nulls_equal, and an error that is not a validation error gives None.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_join_diagnosis_boundaries.py -q
"""
import polars as pl
import pytest

from transformer.join_diagnosis import JoinCheck, _polars_refuses, _repeated, explain_validation_error
from utils.errors import TransformationError


def check(left, right, validate="m:1", how="left", **extra):
    return JoinCheck(location="assembly step 1", right_id="R", left=left.lazy(), right=right.lazy(), validate=validate,
                     left_keys=["k"], right_keys=["k"], how=how, **extra)


REFUSED = pl.exceptions.ComputeError("join keys did not fulfill m:1 validation")


def test_a_key_that_appears_once_is_not_a_repeat_and_one_that_appears_twice_is():
    out = _repeated(pl.DataFrame({"k": [1, 2, 2, 3]}).lazy(), ["k"], False)
    assert out.to_dicts() == [{"k": 2, "len": 2}]


def test_repeats_are_listed_with_the_most_frequent_first():
    out = _repeated(pl.DataFrame({"k": [1, 1, 2, 2, 2, 3, 3]}).lazy(), ["k"], False)
    assert out["len"].to_list() == [3, 2, 2] and out["k"][0] == 2


def test_a_repeated_missing_key_is_a_repeat_only_with_nulls_equal():
    lf = pl.DataFrame({"k": [None, None, 1]}).lazy()
    assert _repeated(lf, ["k"], False).height == 0
    assert _repeated(lf, ["k"], True).to_dicts() == [{"k": None, "len": 2}]


def test_a_table_without_rows_has_no_repeat():
    assert _repeated(pl.DataFrame({"k": []}, schema={"k": pl.Int64}).lazy(), ["k"], True).height == 0


def test_the_example_is_the_most_frequent_repeated_key_and_its_count_is_shown():
    right = pl.DataFrame({"k": [1, 1, 2, 2, 2], "w": range(5)})
    left = pl.DataFrame({"k": [1, 2]})
    error = explain_validation_error(REFUSED, [check(left, right)])
    assert isinstance(error, TransformationError)
    text = str(error)
    assert "k=2" in text and "3 times" in text and "2 key value(s) repeat" in text and "second table 'R'" in text


def test_m_to_1_looks_only_at_the_second_table_and_1_to_m_only_at_the_first():
    repeating, unique = pl.DataFrame({"k": [1, 1]}), pl.DataFrame({"k": [1, 2]})
    # m:1 asks the second table to be unique: the repeat in the first table is not the reason, so no repeat is shown
    only_left = str(explain_validation_error(REFUSED, [check(repeating, unique, "m:1")]) or "")
    assert "repeat there" not in only_left
    # 1:m asks the first table to be unique: the repeat in the second table is not the reason
    only_right = str(explain_validation_error(pl.exceptions.ComputeError("did not fulfill 1:m validation"),
                                              [check(unique, repeating, "1:m")]) or "")
    assert "repeat there" not in only_right


def test_1_to_1_names_the_first_table_when_only_the_first_repeats():
    error = explain_validation_error(pl.exceptions.ComputeError("did not fulfill 1:1 validation"),
                                     [check(pl.DataFrame({"k": [5, 5]}), pl.DataFrame({"k": [5]}), "1:1")])
    assert "first table" in str(error) and "k=5" in str(error) and "2 times" in str(error)


def test_a_repeated_missing_key_that_polars_refuses_is_shown_as_a_fact_with_nulls_equal_off():
    left = pl.DataFrame({"k": [1]})
    right = pl.DataFrame({"k": [None, None]})
    # Polars accepts this with nulls_equal off, so no join is refused and the generic list of joins is the answer
    error = explain_validation_error(REFUSED, [check(left, right)])
    assert "polars_join: Polars refused validate 'm:1' in one of these joins" in str(error)
    assert "assembly step 1" in str(error)


def test_an_error_that_is_not_a_validation_error_gives_none():
    assert explain_validation_error(ValueError("something else"), [check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1]}))]) is None


def test_no_listed_join_gives_none_even_for_a_validation_error():
    assert explain_validation_error(REFUSED, []) is None and explain_validation_error(REFUSED, None) is None


def test_a_validate_that_cannot_be_used_with_how_names_the_matching_join_not_the_first():
    first = check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1]}), "m:1", "left")
    second = check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1]}), "1:1", "semi")
    second.location, second.right_id = "assembly step 2", "B"
    error = explain_validation_error(pl.exceptions.ComputeError("1:1 validation on a SEMI join is not supported"), [first, second])
    text = str(error)
    assert "assembly step 2" in text and "'B'" in text and "how 'semi'" in text and "assembly step 1" not in text
    assert error.tip and "validate" in error.tip


def test_a_validate_that_cannot_be_used_with_how_and_matches_no_join_names_the_first_one():
    only = check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1]}), "m:1", "left")
    error = explain_validation_error(pl.exceptions.ComputeError("1:1 validation on a anti join is not supported"), [only])
    assert "assembly step 1" in str(error) and "how 'anti'" in str(error)


def test_the_tip_is_the_one_of_the_first_refused_join():
    a = check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1, 1]}), "m:1")
    b = check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [2, 2]}), "m:1")
    b.location, b.right_id = "assembly step 2", "B"
    error = explain_validation_error(REFUSED, [a, b])
    assert "assembly step 1" in str(error) and "assembly step 2" in str(error)
    assert "second table 'R'" in error.tip and "second table 'B'" not in error.tip


def test_a_join_check_compares_missing_keys_as_different_unless_nulls_equal_is_written():
    assert JoinCheck("s", "R", pl.DataFrame({"k": [1]}).lazy(), pl.DataFrame({"k": [1]}).lazy(), "m:1", ["k"], ["k"]).nulls_equal is False


def test_a_compute_error_that_is_not_a_validation_refusal_is_not_taken_for_one():
    # Polars stops a 1:1 validate on a semi join with another ComputeError: that is not a refused validation
    semi = check(pl.DataFrame({"k": [None, 1]}), pl.DataFrame({"k": [None, None]}), "1:1", "semi")
    assert _polars_refuses(semi) is False


def test_polars_refuses_is_true_for_a_repeated_key_and_false_for_a_unique_one():
    assert _polars_refuses(check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1, 1]}), "m:1")) is True
    assert _polars_refuses(check(pl.DataFrame({"k": [1]}), pl.DataFrame({"k": [1, 2]}), "m:1")) is False
