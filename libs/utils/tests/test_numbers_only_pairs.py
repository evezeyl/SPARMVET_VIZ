"""Item 473: ids that differ only in their numbers are never offered as similar spellings (`utils.value_variants.similar_pairs`, used by TEST_LAB and HOME)."""
import random

import pytest

from utils import value_variants as vv


def similar(first: str, second: str, threshold: float = 0.5) -> vv.SimilarResult:
    return vv.similar_pairs({first: {"a"}, second: {"b"}}, {"a", "b"}, None, threshold, 1000)


# (format, the two numbers); the formats look like real identifiers, with letters, dashes, years and long accession numbers
FORMATS = ["S{}", "sample_{}", "2023-VET-{}", "ST{}-isolate", "GCF_{}.1", "ERR{}", "NC_{}", "farm 3/{}", "iso-{}-blood", "{}"]
NUMBERS = [("1", "2"), ("001", "011"), ("2022", "2023"), ("4095021", "4095022"), ("000123456789", "000123456798"), ("7", "17"), ("100", "1000")]


@pytest.mark.parametrize("form", FORMATS)
@pytest.mark.parametrize("numbers", NUMBERS)
def test_a_pair_that_differs_only_in_its_numbers_is_not_offered_and_is_counted(form, numbers):
    first, second = (form.format(n) for n in numbers)
    result = similar(first, second, 0.0)
    assert result.pairs == ()
    assert result.numbers_only == (tuple(sorted((first, second))),)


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


def test_a_pair_below_the_value_is_not_counted():
    assert similar("abc1", "abc2", 0.99).numbers_only == ()


def test_leading_zeros_stays_its_own_kind():
    groups, _ = vv.lookalike_groups({"S1": [("a", None)], "S01": [("b", None)]}, ["a", "b"], vv.HOME_KINDS)
    assert [g.kind for g in groups] == ["leading_zeros"]
