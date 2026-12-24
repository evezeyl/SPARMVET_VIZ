"""Tests of the kinds that HOME's id warning added to `utils.value_variants` (slice TL2, task ID-LOOKALIKE-WARN-1; D-1287, D-1205, D-1161).

What is checked: HOME now warns about EVERY kind the function finds (`HOME_KINDS` is `ALL_KINDS`); the similar-spelling kind is found only for an id that has no match in
another table, and never between two ids that both match; the Excel-date kind finds the day-and-month forms Excel makes of a name and nothing else; the groups do not
depend on the order of the input; one group that holds another is still reported (D-1205); a line says ONE kind once, lists a few groups and counts the rest; nothing is
merged or changed. Every rule was broken once in the code and a test failed (the list is in the report of the slice).

# @deps
# consumes: libs/utils/src/utils/value_variants.py
# doc: .claude/knowledge/decision_ledger.md (D-1287, D-1205, D-1161)
# @end_deps
"""
import random

import pytest

from utils import value_variants as vv

ZW = "\u200b"
T = ("meta", "amr")


def found(**ids):
    """{value: [(table, None)...]} from keyword lists: `found(meta=["S1"], amr=["S1", "S2"])`."""
    where = {}
    for table, values in ids.items():
        for v in values:
            where.setdefault(v, []).append((table, None))
    return where


def kinds(groups):
    return {(g.kind, tuple(m.value for m in g.members)) for g in groups}


# ---- HOME warns about every kind (D-1287)

def test_home_kinds_are_every_kind_the_function_finds():
    assert vv.HOME_KINDS == vv.ALL_KINDS and set(vv.KINDS) < set(vv.ALL_KINDS) and {vv.SIMILAR, vv.EXCEL_DATE} <= set(vv.HOME_KINDS)


def test_lookalike_groups_runs_every_kind_and_the_strongest_comes_first():
    where = found(meta=["S010", "S-009", "Sx01", "S001", "2-Sep"], amr=["s010", "S009", "S001"])
    groups, skipped = vv.lookalike_groups(where, T)
    assert skipped is None
    order = [vv.ALL_KINDS.index(g.kind) for g in groups]
    assert order == sorted(order)
    assert {g.kind for g in groups} >= {"capitals", "separator_missing", "similar_spelling", "excel_date"}


def test_an_unknown_kind_is_refused():
    with pytest.raises(ValueError, match="Unknown kind"):
        vv.lookalike_groups({"a": [("t", None)]}, T, ("capitals", "nonsense"))


def test_the_kinds_asked_for_are_the_only_ones_found():
    where = found(meta=["S010", "2-Sep"], amr=["s010"])
    groups, _ = vv.lookalike_groups(where, T, (vv.EXCEL_DATE,))
    assert {g.kind for g in groups} == {"excel_date"}


# ---- similar spelling: only for an id with no match in another table (D-1287)

def test_a_similar_spelling_is_found_for_an_id_missing_from_a_table_the_other_is_in():
    # Sx01 is only in the metadata, S001 is in both tables: they differ by one character
    groups, _ = vv.lookalike_groups(found(meta=["Sx01", "S001"], amr=["S001"]), T, (vv.SIMILAR,))
    assert kinds(groups) == {("similar_spelling", ("S001", "Sx01"))}
    assert groups[0].strength == "guess"


def test_no_similar_spelling_between_two_ids_that_both_match():
    # every id is in every table: nothing is missing, so nothing is a candidate, however alike they are
    groups, _ = vv.lookalike_groups(found(meta=["Sx01", "S001"], amr=["Sx01", "S001"]), T, (vv.SIMILAR,))
    assert groups == []


def test_no_similar_spelling_between_two_ids_that_are_missing_from_the_same_table():
    # both are missing from the third table and both are in the other two: they match each other everywhere they could, so neither is "an id with no match"
    where = found(meta=["Sx01", "S001"], amr=["Sx01", "S001"], third=["Z999"])
    groups, _ = vv.lookalike_groups(where, ("meta", "amr", "third"), (vv.SIMILAR,))
    assert groups == []
    # the same ids, but Sx01 is also missing from amr: now Sx01 has no match in a table that S001 is in
    where = found(meta=["Sx01", "S001"], amr=["S001"], third=["Z999"])
    groups, _ = vv.lookalike_groups(where, ("meta", "amr", "third"), (vv.SIMILAR,))
    assert kinds(groups) == {("similar_spelling", ("S001", "Sx01"))}


def test_no_similar_spelling_when_there_is_only_one_table():
    groups, _ = vv.lookalike_groups(found(meta=["Sx01", "S001"]), ("meta",), (vv.SIMILAR,))
    assert groups == []


def test_a_pair_that_is_already_in_a_group_is_not_offered_again_as_similar():
    # S010 and s010 are a capitals group; they are also alike, but they are listed once
    groups, _ = vv.lookalike_groups(found(meta=["S010"], amr=["s010"]), T)
    assert [g.kind for g in groups] == ["capitals"]


def test_two_unlike_ids_are_not_similar():
    groups, _ = vv.lookalike_groups(found(meta=["AAAA"], amr=["ZZZZ"]), T, (vv.SIMILAR,))
    assert groups == []


def test_too_many_pairs_are_not_compared_and_the_sentence_says_so(monkeypatch):
    monkeypatch.setattr(vv, "SIMILAR_CAP", 3)
    groups, skipped = vv.lookalike_groups(found(meta=["Sx01", "S001", "S002", "S003"], amr=["S001"]), T, (vv.SIMILAR,))
    assert groups == [] and skipped and "similar spellings were not looked for" in skipped


def test_the_similar_pairs_function_gives_the_ratio_and_the_one_character_flag():
    result = vv.similar_pairs({"Sx01": {"meta"}, "S001": {"meta", "amr"}}, {"meta", "amr"})
    (pair,) = result.pairs
    assert (pair.first, pair.second) == ("S001", "Sx01") and pair.differ_by_one and 0.75 <= pair.ratio < 1 and result.compared == 1


# ---- the Excel date

@pytest.mark.parametrize("value", ["2-Sep", "02-Sep", "Sep-2", "1-Mar", "1-mar", "2.sep", "2 Sep", "1-Mar-23", "1-Okt", "3-des", "2-Sep" + ZW])
def test_a_name_that_excel_turned_into_a_date_is_found(value):
    groups = vv.excel_date_groups({value: [("meta", 5)]})
    assert [g.kind for g in groups] == ["excel_date"] and groups[0].members[0].value == value and groups[0].strength == "weak"


@pytest.mark.parametrize("value", ["SEPT2", "S-009", "S2-3", "Sep", "Mar", "2023-09-02", "12", "A-Sep", "Sep-2x", "", "   ", ZW])
def test_an_ordinary_id_is_not_an_excel_date(value):
    assert vv.excel_date_groups({value: [("meta", 5)]}) == []


def test_an_excel_date_group_has_one_member_with_its_place():
    (g,) = vv.excel_date_groups({"2-Sep": [("mlst.tsv", 5)], "S1": [("mlst.tsv", 6)]})
    assert [(m.value, m.places) for m in g.members] == [("2-Sep", (("mlst.tsv", 5),))]
    assert "Excel turned into a date" in vv.group_sentence(g, "id") and "`2-Sep` (mlst.tsv line 5)" in vv.group_sentence(g, "id")


# ---- the order of the input changes nothing

def test_the_groups_do_not_depend_on_the_order_of_the_input():
    items = [("meta", v) for v in ["S010", "S-009", "Sx01", "S001", "2-Sep", "\u00c57"]] + [("amr", v) for v in ["s010", "S009", "S001", "A\u030a7"]]
    first, first_skipped = None, None
    rng = random.Random(7)
    for _ in range(8):
        rng.shuffle(items)
        where = {}
        for table, v in items:
            where.setdefault(v, []).append((table, None))
        groups, skipped = vv.lookalike_groups(dict(reversed(list(where.items()))) if _ % 2 else where, T if _ % 3 else tuple(reversed(T)))
        if first is None:
            first, first_skipped = groups, skipped
        assert groups == first and skipped == first_skipped
    assert {g.kind for g in first} >= {"capitals", "invisible_or_form", "similar_spelling", "excel_date"}


# ---- one group that holds another is still reported (D-1205)

def test_a_group_that_holds_another_is_reported_beside_it():
    # S1 and S1<ZW> are one group (an invisible character); with s1 the capitals group holds them both. Two lines, one for each kind.
    groups, _ = vv.lookalike_groups(found(meta=["S1", "S1" + ZW], amr=["s1"]), T, vv.KINDS)
    assert ("invisible_or_form", ("S1", "S1" + ZW)) in kinds(groups)
    assert ("capitals", ("S1", "S1" + ZW, "s1")) in kinds(groups)


# ---- one line for one kind

def groups_of_one_kind(n):
    return [vv.Group(f"g{i}", vv.CAPITALS, vv.STRONG, (vv.Member(f"S{i}", (("meta", None),)), vv.Member(f"s{i}", (("amr", None),)))) for i in range(n)]


def test_a_kind_sentence_names_the_kind_once_and_lists_a_few_groups_then_counts_the_rest():
    text = vv.kind_sentence(groups_of_one_kind(5), "id")
    assert text.count("Only capitals differ") == 1 and "`S0`" in text and "`S2`" in text and "`S3`" not in text
    assert "and 2 more groups of this kind" in text


def test_a_kind_sentence_with_every_group_listed_has_no_count():
    text = vv.kind_sentence(groups_of_one_kind(5), "id", limit=5)
    assert "more group" not in text and "`S4`" in text


def test_a_kind_sentence_refuses_nothing_and_mixed_kinds():
    with pytest.raises(ValueError):
        vv.kind_sentence([], "id")
    mixed = groups_of_one_kind(1) + [vv.Group("x", vv.DASH, vv.MEDIUM, (vv.Member("a-b", ()), vv.Member("a\u2013b", ())))]
    with pytest.raises(ValueError):
        vv.kind_sentence(mixed, "id")


def test_every_kind_has_its_section_its_words_and_its_strength():
    assert set(vv.SECTIONS) == set(vv.ALL_KINDS) and set(vv.STRENGTH) == set(vv.ALL_KINDS)
    assert {vv.section_of(k) for k in vv.ALL_KINDS} == {"Sure", "Likely", "Possible, check", "Similar spelling", "Excel date (possible, check)"}
    for kind in vv.ALL_KINDS:
        assert vv._PHRASES[kind]


def test_nothing_is_merged_or_changed():
    where = found(meta=["S010", "2-Sep"], amr=["s010"])
    before = {k: list(v) for k, v in where.items()}
    vv.lookalike_groups(where, T)
    assert where == before
