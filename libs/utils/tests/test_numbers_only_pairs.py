"""Items 473 and 515: two ids that differ only in their numbers are offered as similar spellings only when neither has a match and the numbers look like a typing error
(`utils.value_variants.similar_pairs`, used by TEST_LAB and HOME)."""
import random

import pytest

from utils import value_variants as vv


def similar(first: str, second: str, threshold: float = 0.5) -> vv.SimilarResult:
    return vv.similar_pairs({first: {"a"}, second: {"b"}}, {"a", "b"}, None, threshold, 1000)


# (format, the two numbers); the formats look like real identifiers, with letters, dashes, years and long accession numbers
FORMATS = ["S{}", "sample_{}", "2023-VET-{}", "ST{}-isolate", "GCF_{}.1", "ERR{}", "NC_{}", "farm 3/{}", "iso-{}-blood", "{}"]
NUMBERS = [("1", "2"), ("001", "011"), ("2022", "2023"), ("4095021", "4095022"), ("000123456789", "000123456798"), ("7", "17"), ("100", "1000")]


def offered(result: vv.SimilarResult) -> list:
    return [(p.first, p.second) for p in result.pairs]


@pytest.mark.parametrize("form", FORMATS)
@pytest.mark.parametrize("numbers", NUMBERS)
def test_a_number_only_pair_is_left_out_and_counted_when_one_id_has_a_match(form, numbers):
    first, second = (form.format(n) for n in numbers)
    result = vv.similar_pairs({first: {"a", "c"}, second: {"b"}}, {"a", "b", "c"}, None, 0.0, 1000)
    assert result.pairs == ()
    assert result.numbers_only == (tuple(sorted((first, second))),)


# one digit different, or two neighbouring digits swapped
TYPOS = [("1", "2"), ("001", "011"), ("012", "021"), ("2022", "2023"), ("4095021", "4095022"), ("000123456789", "000123456798")]
# a digit too many or too few, more than one digit different, digits swapped that are not neighbours
NOT_TYPOS = [("7", "17"), ("01", "011"), ("100", "1000"), ("4095021", "4095832"), ("0123", "0321"), ("1-2", "2-1")]


@pytest.mark.parametrize("form", FORMATS)
@pytest.mark.parametrize("numbers", TYPOS)
def test_a_likely_typing_error_between_two_ids_without_a_match_is_offered(form, numbers):
    first, second = (form.format(n) for n in numbers)
    result = similar(first, second, 0.0)
    assert offered(result) == [tuple(sorted((first, second)))] and result.numbers_only == ()
    off = vv.similar_pairs({first: {"a"}, second: {"b"}}, {"a", "b"}, None, 0.0, 1000, numbers_check=False)
    assert off.pairs == () and off.numbers_only == (tuple(sorted((first, second))),)


@pytest.mark.parametrize("form", FORMATS)
@pytest.mark.parametrize("numbers", NOT_TYPOS)
def test_any_other_number_only_pair_is_left_out_and_counted(form, numbers):
    first, second = (form.format(n) for n in numbers)
    result = similar(first, second, 0.0)
    assert result.pairs == () and result.numbers_only == (tuple(sorted((first, second))),)


def test_two_ids_of_one_table_are_not_a_guess():
    assert not vv.numbers_pair_suggested("S011", "S001", {"a"}, {"a"})
    assert similar_pairs_of({"S011": {"a"}, "S001": {"a"}}).pairs == ()


def similar_pairs_of(found_in: dict) -> vv.SimilarResult:
    return vv.similar_pairs(found_in, {"a", "b", "c"}, None, 0.5, 1000)


def test_three_tables_and_several_candidates():
    result = similar_pairs_of({"sample_11": {"a"}, "sample_12": {"b"}, "sample_13": {"c"}, "sample_21": {"a", "b"}})
    assert offered(result) == [("sample_11", "sample_12"), ("sample_11", "sample_13"), ("sample_12", "sample_13")]
    assert ("sample_11", "sample_21") in result.numbers_only                 # sample_21 has a match


def test_the_rule_reads_every_script_of_digits_and_nordic_letters():
    assert not vv.differ_only_in_numbers("S\uff11", "S1")                       # a full-width digit is the same number
    assert not vv.differ_only_in_numbers("S\uff10\uff11", "S1")
    assert vv.numbers_typing_error("S\uff11\uff12", "S13")
    assert vv.numbers_typing_error("\u00c5s-12", "\u00c5s-13") and not vv.numbers_typing_error("\u00c5s-12", "\u00e5s-13")   # capitals differ too
    assert vv.numbers_typing_error("\u00d8y-12", "\u00d8y-21")
    assert not vv.numbers_typing_error("", "") and not vv.numbers_typing_error("S11", "S11")


def test_generated_long_accession_numbers():
    rng = random.Random(473)
    for _ in range(200):
        a, b = rng.sample(range(10**9, 10**10), 2)
        result = similar(f"SAMEA{a}", f"SAMEA{b}")
        assert result.pairs == (), (a, b)


@pytest.mark.parametrize("first,second", [
    ("sample_2023_A1", "sample_2023_B2"),          # digits and letters differ
    ("Oslo-isolate-17", "Os1o-isolate-17"),        # a letter written as a digit changes the shape
    ("VET-2023-001", "VTE-2023-001"),              # letters only
    ("VET-2023-001", "VET_2023_002"),              # a separator and a number
])
def test_a_pair_that_differs_in_more_than_numbers_is_offered_as_before(first, second):
    result = similar(first, second)
    assert [(p.first, p.second) for p in result.pairs] == [tuple(sorted((first, second)))]
    assert result.numbers_only == ()


@pytest.mark.parametrize("first,second", [("S1", "S01"), ("lab-007-x", "lab-7-x")])
def test_the_same_number_written_otherwise_is_not_a_difference_of_numbers(first, second):
    assert not vv.differ_only_in_numbers(first, second)
    assert similar(first, second).numbers_only == ()


@pytest.mark.parametrize("check", [True, False])
@pytest.mark.parametrize("threshold", [0.75, 0.99, 1.0])
@pytest.mark.parametrize("first,second", [("S1", "S234"), ("S12", "S34"), ("A100", "A2000"), ("7", "4095")])
def test_a_left_out_pair_is_counted_whatever_the_value(first, second, threshold, check):
    result = vv.similar_pairs({first: {"a"}, second: {"b"}}, {"a", "b"}, None, threshold, 1000, numbers_check=check)
    assert result.pairs == () and result.numbers_only == (tuple(sorted((first, second))),)


@pytest.mark.parametrize("threshold", [0.75, 1.0])
def test_a_short_pair_with_the_check_off_is_counted(threshold):
    result = vv.similar_pairs({"S1": {"a"}, "S2": {"b"}}, {"a", "b"}, None, threshold, 1000, numbers_check=False)
    assert result.pairs == () and result.numbers_only == (("S1", "S2"),)


def test_an_id_without_a_match_is_counted_against_one_with_a_match_and_not_two_matched_ids():
    result = vv.similar_pairs({"S1": {"a", "b"}, "S2": {"a", "b"}, "S3": {"a"}}, {"a", "b"}, None, 1.0, 1000)
    assert result.numbers_only == (("S1", "S3"), ("S2", "S3"))


def test_leading_zeros_stays_its_own_kind():
    groups, _ = vv.lookalike_groups({"S1": [("a", None)], "S01": [("b", None)]}, ["a", "b"], vv.HOME_KINDS)
    assert [g.kind for g in groups] == ["leading_zeros"]


# ---- a likely typing error is a guess of its own, whatever the value of the similar spellings (its rule names no value)

@pytest.mark.parametrize("first,second", [("S1", "S2"), ("S12", "S21"), ("7", "8"), ("A1", "A2")])
def test_a_short_pair_below_the_value_is_offered_by_the_rule_and_not_when_the_check_is_off(first, second):
    result = similar(first, second, 1.0)
    assert offered(result) == [(first, second)] and result.pairs[0].ratio < 1.0 and result.numbers_only == ()
    off = vv.similar_pairs({first: {"a"}, second: {"b"}}, {"a", "b"}, None, 0.5, 1000, numbers_check=False)
    assert off.pairs == () and off.numbers_only == ((first, second),)


def test_the_value_does_not_bring_in_a_short_pair_that_does_not_meet_the_rule():
    assert vv.similar_pairs({"S1": {"a", "c"}, "S2": {"b"}}, {"a", "b", "c"}, None, 1.0, 1000).pairs == ()       # S1 has a match
    assert similar("S1", "S11", 1.0).pairs == () and similar("S12", "S34", 1.0).pairs == ()
    assert similar("ab", "ac", 1.0).pairs == ()                                                                # no number differs


def test_home_warns_of_a_short_pair_that_meets_the_rule():
    groups, _ = vv.lookalike_groups({"S1": [("a", None)], "S2": [("b", None)]}, ["a", "b"], vv.HOME_KINDS)
    assert [(g.kind, [m.value for m in g.members]) for g in groups] == [("similar_spelling", ["S1", "S2"])]
