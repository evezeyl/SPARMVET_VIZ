"""Boundaries of value_variants: a run of separators, leading zeros inside a number, empty and invisible values, Nordic letters, a Cyrillic a, the similarity threshold and cap, the 'and N more' count."""
import pytest

from utils import value_variants as vv


def members(groups):
    return [tuple(m.value for m in g.members) for g in groups]


def test_nothing_in_gives_no_group():
    assert vv.variant_groups({}) == []


def test_a_value_of_only_spaces_or_invisible_characters_is_no_id_and_is_never_grouped():
    where = {"": [], "  ": [], "\u200b": [], " \u200b ": []}
    assert vv.variant_groups(where) == []


def test_a_cyrillic_a_is_not_a_latin_a_for_any_keyed_kind():
    assert vv.variant_groups({"a": [], "\u0430": []}) == []
    assert vv.variant_groups({"S\u0430": [], "Sa": []}) == []


def test_nordic_capital_and_small_letters_form_a_capitals_group_sorted_by_value():
    groups = vv.variant_groups({"\u00e5": [], "\u00c5": [], "\u00f8": []}, [vv.CAPITALS])
    assert members(groups) == [("\u00c5", "\u00e5")]
    assert groups[0].strength == vv.STRONG


def test_a_letter_with_a_separate_accent_mark_and_the_one_letter_form_are_one_group():
    groups = vv.variant_groups({"A\u030a7": [], "\u00c57": []}, [vv.INVISIBLE_OR_FORM])
    assert members(groups) == [("A\u030a7", "\u00c57")]


def test_a_run_of_separators_is_one_separator_in_the_kind_separator_kind():
    groups = vv.variant_groups({"S1-2": [], "S1-_2": []}, [vv.SEPARATOR_KIND])
    assert members(groups) == [("S1-2", "S1-_2")]


def test_separator_kind_does_not_join_a_value_with_no_separator():
    assert vv.variant_groups({"S1-2": [], "S12": []}, [vv.SEPARATOR_KIND]) == []
    assert members(vv.variant_groups({"S1-2": [], "S12": []}, [vv.SEPARATOR_MISSING])) == [("S1-2", "S12")]


def test_leading_zeros_are_dropped_only_in_front_of_a_number_not_inside_it():
    assert members(vv.variant_groups({"S01": [], "S001": []}, [vv.LEADING_ZEROS])) == [("S001", "S01")]
    assert vv.variant_groups({"S10": [], "S100": []}, [vv.LEADING_ZEROS]) == []


def test_the_input_order_changes_nothing():
    where = {"S010": [("a.tsv", 2)], "s010": [("b.tsv", 1)], "B2": [], "b2": []}
    forward = vv.variant_groups(where)
    backward = vv.variant_groups(dict(reversed(list(where.items()))))
    assert forward == backward and len(forward) == 2


def test_an_unknown_kind_is_refused_by_name():
    with pytest.raises(ValueError, match="nonsense"):
        vv.variant_groups({"a": []}, ["nonsense"])
    with pytest.raises(ValueError, match="nonsense"):
        vv.lookalike_groups({"a": []}, ["t1"], ["nonsense"])


# ---- similar spellings: the threshold and the cap are exact -------------------------------------------------------

def test_a_pair_at_exactly_the_threshold_is_offered_and_one_beyond_it_is_not():
    found_in = {"abcd": {"t1"}, "abcx": {"t2"}}
    result = vv.similar_pairs(found_in, {"t1", "t2"})
    assert [(p.first, p.second, p.ratio, p.differ_by_one) for p in result.pairs] == [("abcd", "abcx", 0.75, True)]
    assert vv.similar_pairs(found_in, {"t1", "t2"}, threshold=0.76).pairs == ()


def test_with_one_file_or_no_id_nothing_is_compared():
    assert vv.similar_pairs({"abcd": {"t1"}, "abcx": {"t1"}}, {"t1"}) == vv.SimilarResult()
    assert vv.similar_pairs({}, {"t1", "t2"}) == vv.SimilarResult()


def test_the_cap_is_the_exact_number_of_pairs_looked_at():
    found_in = {"abcd": {"t1"}, "abcx": {"t2"}}          # 2 candidates times 2 ids = 4 pairs
    assert vv.similar_pairs(found_in, {"t1", "t2"}, cap=4).skipped is None
    skipped = vv.similar_pairs(found_in, {"t1", "t2"}, cap=3)
    assert skipped.pairs == () and "similar spellings were not looked for" in skipped.skipped


def test_an_id_that_is_in_every_file_is_not_offered_as_similar():
    found_in = {"abcd": {"t1", "t2"}, "abcx": {"t1", "t2"}}
    assert vv.similar_pairs(found_in, {"t1", "t2"}).pairs == ()


def test_two_ids_that_differ_in_two_places_are_not_marked_as_one_apart():
    found_in = {"abcde": {"t1"}, "abxye": {"t2"}}
    result = vv.similar_pairs(found_in, {"t1", "t2"}, threshold=0.5)
    assert [p.differ_by_one for p in result.pairs] == [False]


# ---- the Excel date: the whole value must be a date ---------------------------------------------------------------

@pytest.mark.parametrize("text", ["2-Sep", "Sep-2", "02.sep", "1-Mar-23", "12-Sep-2023", " 2-Sep "])
def test_a_value_written_the_way_excel_shows_a_date_is_found(text):
    assert vv.is_excel_date(text) is True


@pytest.mark.parametrize("text", ["", "Sep", "2-Sepx", "2-Sep-x", "S2", "2-Sept"])
def test_a_value_that_only_starts_like_a_date_is_not_found(text):
    assert vv.is_excel_date(text) is False


def test_excel_date_groups_have_one_member_each_and_skip_the_empty_value():
    groups = vv.excel_date_groups({"2-Sep": [("a.tsv", 4)], "S2": [], "": []})
    assert members(groups) == [("2-Sep",)]
    assert groups[0].members[0].places == (("a.tsv", 4),)


# ---- what is shown ------------------------------------------------------------------------------------------------

def test_spelled_writes_out_invisible_and_composing_marks_and_leaves_the_rest():
    assert vv.spelled("S1\u00a0") == "S1<NBSP>"
    assert vv.spelled("S010\u200b") == "S010<U+200B>"
    assert vv.spelled("A\u030a7") == "A<U+030A>7"
    assert vv.spelled("x\u0301") == "x\u0301"            # no one-letter form exists: left as written
    assert vv.spelled("\u00c5 \u0430") == "\u00c5 \u0430"
    assert vv.spelled("") == ""


def test_cleaned_of_empty_and_of_only_spaces_is_empty():
    assert vv.cleaned("") == "" and vv.cleaned("   ") == ""


def _capital_pairs(n):
    where = {}
    for i in range(1, n + 1):
        where[f"X{i}"], where[f"x{i}"] = [], []
    return vv.variant_groups(where, [vv.CAPITALS])


def test_a_line_of_exactly_the_limit_has_no_tail():
    assert vv.kind_sentence(_capital_pairs(3), "sample") == "Only capitals differ: `X1`, `x1`; `X2`, `x2`; `X3`, `x3`."


def test_one_group_beyond_the_limit_says_one_more_group_in_the_singular():
    assert vv.kind_sentence(_capital_pairs(4), "sample") == (
        "Only capitals differ: `X1`, `x1`; `X2`, `x2`; `X3`, `x3`; and 1 more group of this kind (the log of the ids lists them all).")


def test_two_groups_beyond_the_limit_say_two_more_groups_in_the_plural():
    assert "and 2 more groups of this kind" in vv.kind_sentence(_capital_pairs(5), "sample")


def test_kind_sentence_refuses_no_group_and_groups_of_two_kinds():
    with pytest.raises(ValueError):
        vv.kind_sentence([], "sample")
    mixed = vv.variant_groups({"a1": [], "A1": [], "b-1": [], "b\u20131": []})
    assert {g.kind for g in mixed} == {vv.CAPITALS, vv.DASH}
    with pytest.raises(ValueError):
        vv.kind_sentence(mixed, "sample")


def test_a_guess_group_carries_its_risk_sentence_like_a_weak_one():
    groups, skipped = vv.lookalike_groups({"abcd": [("t1", 1)], "abcx": [("t2", 1)]}, ["t1", "t2"], [vv.SIMILAR])
    assert skipped is None and len(groups) == 1
    assert vv.group_sentence(groups[0], "sample") == ("Similar spelling, a guess: `abcd` (t1 line 1), `abcx` (t2 line 1). "
                                                      "They may be two different samples.")


def test_a_strong_group_has_no_risk_sentence():
    groups = vv.variant_groups({"S010": [("a.tsv", 3)], "s010": [("b.tsv", 2)]}, [vv.CAPITALS])
    assert vv.group_sentence(groups[0], "sample") == "Only capitals differ: `S010` (a.tsv line 3), `s010` (b.tsv line 2)."


def test_ids_of_different_length_are_never_marked_as_one_apart():
    result = vv.similar_pairs({"abcx": {"t1"}, "abcdx": {"t2"}}, {"t1", "t2"})
    assert [(p.first, p.second, p.differ_by_one) for p in result.pairs] == [("abcdx", "abcx", False)]


def test_an_id_found_in_no_file_is_not_compared_when_the_set_has_one_file():
    assert vv.similar_pairs({"abcd": set(), "abcx": {"t1"}}, {"t1"}) == vv.SimilarResult()
