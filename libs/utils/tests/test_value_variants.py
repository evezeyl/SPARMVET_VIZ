"""Tests of `utils.value_variants` (slice TL1; design round 4, section 6.1 and the rows of section 13).

One test (or one small set) for each rule of the TL1 row: never merges; the order of the groups does not depend on the order of the input; a weak
kind is never reported as a strong one; NFKC is never used; the suggested forms are clean; the spelled forms show what is invisible. The strip
set is checked against Polars, which is what HOME's `strip` calls. Every rule was broken once in the code and a test failed (listed in the report).

# @deps
# consumes: libs/utils/src/utils/value_variants.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (6.1, 13)
# @end_deps
"""
import difflib
import random
import unicodedata

import polars as pl
import pytest

from utils import value_variants as vv
from utils.value_variants import (
    near_miss, HOME_KINDS, KINDS, RULES_VERSION, Group, Member, cleaned, group_sentence, spelled, variant_groups)

ZW = "\u200b"
NBSP = "\u00a0"
NFD_A = "A\u030a7"
NFC_A = "Å7"


def where(*values, file="f.tsv"):
    return {v: [(file, i + 1)] for i, v in enumerate(values)}


def pairs(groups):
    return {(g.kind, tuple(m.value for m in g.members)) for g in groups}


def kinds_of(groups, *values):
    """The kinds of the groups that hold ALL the given values."""
    return {g.kind for g in groups if set(values) <= {m.value for m in g.members}}


# ---- the kinds find what the design says they find

@pytest.mark.parametrize("a,b,kind", [
    ("S010", "S010" + ZW, "invisible_or_form"),
    ("S1", "S1" + NBSP, "invisible_or_form"),
    ("S1", "S1\ufeff", "invisible_or_form"),
    ("S1", "S\u00ad1", "invisible_or_form"),
    ("S1", "S1\u2003", "invisible_or_form"),
    (NFC_A, NFD_A, "invisible_or_form"),
    ("S010", "s010", "capitals"),
    ("Øl", "øl", "capitals"),          # O with stroke: Unicode case folding
    ("Æble", "æble", "capitals"),
    ("S\u2013009", "S-009", "dash"),
    ("S\u2212009", "S-009", "dash"),
    ("S_009", "S-009", "separator_kind"),
    ("S.009", "S-009", "separator_kind"),
    ("S 009", "S-009", "separator_kind"),
    ("S-009", "S009", "separator_missing"),
    ("S1-2", "S12", "separator_missing"),
    ("S01", "S001", "leading_zeros"),
    ("S001", "S1", "leading_zeros"),
    ("S001", "S001_R1", "affix"),
])
def test_each_kind_finds_its_pair(a, b, kind):
    groups = variant_groups(where(a, b))
    assert [g.kind for g in groups] == [kind]
    assert {m.value for m in groups[0].members} == {a, b}


def test_strength_of_each_kind():
    assert {k: vv.STRENGTH[k] for k in KINDS} == {
        "invisible_or_form": "strong", "capitals": "strong", "dash": "medium", "separator_kind": "medium",
        "separator_missing": "weak", "leading_zeros": "weak", "affix": "weak"}
    # D-1287: HOME warns about every kind the function finds (D-1178 limited it to the two strong kinds)
    assert HOME_KINDS == vv.ALL_KINDS == KINDS + ("similar_spelling", "excel_date")
    assert vv.STRENGTH["similar_spelling"] == "guess" and vv.STRENGTH["excel_date"] == "weak"


def test_identical_after_nothing_is_no_group_and_one_value_is_no_group():
    assert variant_groups({}) == []
    assert variant_groups(where("S1")) == []
    assert variant_groups(where("S1", "S2", "S3")) == []


def test_a_stronger_set_is_not_repeated_at_a_weaker_kind():
    groups = variant_groups(where("S1", "s1"))
    assert [g.kind for g in groups] == ["capitals"]            # not again as dash, separator ..., leading zeros


def test_value_with_nothing_visible_is_not_grouped():
    # a missing id is no id (D-0775): an invisible-only value and the empty text are not "the same id"
    assert variant_groups(where("", ZW, " ", NBSP)) == []


# ---- rule: never merges

def test_never_merges_returns_groups_only_and_changes_nothing():
    w = where("S010", "s010", "S010" + ZW, NFC_A, NFD_A, "S-009", "S009")
    before = {k: list(v) for k, v in w.items()}
    groups = variant_groups(w)
    assert w == before                                         # the input is not touched
    assert groups, "this fixture must give groups"
    for g in groups:
        assert isinstance(g, Group)
        assert len(g.members) >= 2
        assert len({m.value for m in g.members}) == len(g.members)   # distinct written forms, none merged
        for m in g.members:
            assert m.value in w                                # a member is a value of the input, written as it was
            assert set(m.places) == set(w[m.value])
    # every written form is still there, none rewritten: the members of all groups are a subset of the input values
    assert {m.value for g in groups for m in g.members} <= set(w)


def test_two_forms_in_one_group_stay_two_members():
    (g,) = variant_groups(where("S010", "s010"))
    assert [m.value for m in g.members] == ["S010", "s010"]


# ---- rule: the order of the output does not depend on the order of the input

def test_order_of_input_changes_nothing():
    base = ["S010", "s010", "S010" + ZW, NFC_A, NFD_A, "S-009", "S009", "S_009", "S1-2", "S12", "S01", "S001", "S1", "S001_R1", "S\u2013009"]
    expected = variant_groups(where(*base))
    assert expected
    rng = random.Random(7)
    for _ in range(25):
        shuffled = base[:]
        rng.shuffle(shuffled)
        # the places stay attached to the values; only the order of the mapping changes
        w = {v: [("f.tsv", base.index(v) + 1)] for v in shuffled}
        assert variant_groups(w) == expected
    assert variant_groups({v: [("f.tsv", base.index(v) + 1)] for v in reversed(base)}) == expected


def test_order_of_places_and_duplicates_change_nothing():
    a = {"S1": [("b.tsv", 3), ("a.tsv", 9), ("a.tsv", 2), ("a.tsv", 2)], "s1": [("a.tsv", None), ("a.tsv", 1)]}
    b = {"s1": [("a.tsv", 1), ("a.tsv", None)], "S1": [("a.tsv", 2), ("a.tsv", 9), ("b.tsv", 3)]}
    assert variant_groups(a) == variant_groups(b)
    (g,) = variant_groups(a)
    assert g.members[0].places == (("a.tsv", 2), ("a.tsv", 9), ("b.tsv", 3))
    assert g.members[1].places == (("a.tsv", 1), ("a.tsv", None))     # a place with a line comes before one without, in its file


def test_one_shot_iterables_of_places_are_read_once():
    w = {"S1": iter([("f", 1)]), "s1": iter([("f", 2)]), "S01": iter([("f", 3)])}      # three groups share a value: S1 is read for each
    groups = variant_groups(w)
    assert all(m.places for g in groups for m in g.members)


def test_groups_come_strongest_kind_first():
    groups = variant_groups(where("S010", "s010", "S-009", "S009", "S_009", "S01", "S001", "S\u2013007", "S-007"))
    order = [KINDS.index(g.kind) for g in groups]
    assert order == sorted(order)


def test_group_id_is_stable_across_runs_and_depends_on_kind_and_members():
    g1 = variant_groups(where("S010", "s010"))[0]
    g2 = variant_groups(where("s010", "S010", file="other.tsv"))[0]
    assert g1.id == g2.id and len(g1.id) == 10
    assert g1.id == vv._group_id("capitals", ["S010", "s010"])   # the hash of the kind and the values, not of the places
    other = variant_groups(where("S011", "s011"))[0]
    assert other.id != g1.id
    # same members, another kind: another id
    assert vv._group_id("capitals", ["a", "b"]) != vv._group_id("dash", ["a", "b"])


# ---- rule: a weak kind is never reported as a strong one

def test_weak_pairs_are_only_in_weak_groups():
    groups = variant_groups(where("S1-2", "S12", "S01", "S001", "S-009", "S009", "S001_R1"))
    assert groups
    for g in groups:
        assert g.strength == "weak", g
    assert kinds_of(groups, "S1-2", "S12") == {"separator_missing"}
    assert kinds_of(groups, "S01", "S001") == {"leading_zeros"}
    assert kinds_of(groups, "S001", "S001_R1") == {"affix"}


def test_a_weak_pair_is_not_a_strong_group_even_when_a_strong_group_is_beside_it():
    groups = variant_groups(where("S010", "s010", "S1-2", "S12"))
    assert kinds_of(groups, "S010", "s010") == {"capitals"}
    assert kinds_of(groups, "S1-2", "S12") == {"separator_missing"}
    for g in groups:
        assert not ({"S1-2", "S12"} & {m.value for m in g.members}) or g.strength == "weak"


def test_a_group_with_a_stronger_pair_inside_is_not_hidden_and_keeps_its_own_kind():
    # S1 and s1 are a capitals group; with S01 the set is a LEADING ZEROS group, reported weak (it joins values written with and without zeros)
    groups = variant_groups(where("S1", "s1", "S01"))
    assert kinds_of(groups, "S1", "s1") == {"capitals", "leading_zeros"}
    assert {g.kind: g.strength for g in groups} == {"capitals": "strong", "leading_zeros": "weak"}


def test_kinds_argument_restricts_and_keeps_the_order_of_the_kinds():
    w = where("S010", "s010", "S010" + ZW, "S-009", "S009")
    strong = ("invisible_or_form", "capitals")
    home = variant_groups(w, strong)
    assert {g.kind for g in home} <= set(strong)
    assert all(g.strength == "strong" for g in home)
    assert not any("S-009" in {m.value for m in g.members} for g in home)
    # the order of the argument does not matter
    assert variant_groups(w, ("capitals", "invisible_or_form")) == home
    assert variant_groups(w, ()) == []


def test_unknown_kind_is_refused_with_the_list():
    with pytest.raises(ValueError, match="separator_missing"):
        variant_groups(where("a", "A"), ("capitals", "similar_spelling"))


def test_similar_spellings_are_not_a_kind_of_this_module():
    # D-1193 / 5.9: a guess is TEST_LAB's own, with difflib; S011 and S001 are never grouped here
    assert variant_groups(where("S011", "S001")) == []


# ---- rule: NFKC is never applied

@pytest.mark.parametrize("a,b", [("²", "2"), ("S²", "S2"), ("１", "1"), ("S１０", "S10"), ("①", "1"), ("½", "1/2"),
                                 ("ﬁle", "ile")])
def test_nfkc_pairs_are_not_grouped(a, b):
    assert variant_groups(where(a, b)) == []


def test_nfkc_changes_are_kept_by_cleaned():
    for s in ("S²", "Ａ１", "x①"):
        assert cleaned(s) == s
        assert cleaned(s) != unicodedata.normalize("NFKC", s)


def test_no_key_function_calls_nfkc_or_nfkd():
    import ast
    import inspect
    calls = [n.args[0].value for n in ast.walk(ast.parse(inspect.getsource(vv)))
             if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "normalize" and n.args and isinstance(n.args[0], ast.Constant)]
    assert calls and set(calls) == {"NFC"}


# ---- rule: the suggested form is clean

CASES = [ZW, NBSP, "\u202f", "\u2003", "\u3000", "\ufeff", "\u00ad", "\u2060", "\u200e", "\u202a", "\u200c", "\u200d", "\u061c"]


@pytest.mark.parametrize("junk", CASES)
def test_cleaned_removes_invisible_and_unusual_spaces(junk):
    out = cleaned("S0" + junk + "10" + junk)
    assert out in ("S010", "S0 10")                             # a format character goes; an inner unusual space becomes a plain space
    assert not any(unicodedata.category(c) == "Cf" for c in out)
    assert not any(unicodedata.category(c) == "Zs" and c != " " for c in out)


def test_cleaned_values():
    assert cleaned("S010" + ZW) == "S010"
    assert cleaned(NFD_A) == NFC_A
    assert unicodedata.is_normalized("NFC", cleaned(NFD_A))
    assert cleaned("  S1" + NBSP) == "S1"                      # ends trimmed with HOME's set, the no-break space at the end too
    assert cleaned("A" + NBSP + "B") == "A B"                  # an inner unusual space is a plain space
    assert cleaned("A  B") == "A  B"                           # inner plain spaces are never collapsed (D-1176)
    assert cleaned("S1\u001f") == "S1"                         # U+001F is a control character (5.8, RULES_VERSION 2): removed, not trimmed
    assert cleaned("\u0085S1\u3000") == "S1"                  # but it removes U+0085 and the ideographic space
    assert cleaned("S\u200b\u200b") == "S" and cleaned(ZW) == ""
    assert cleaned("Tromsø") == "Tromsø" and cleaned("S010") == "S010"
    assert cleaned("S010") == cleaned(cleaned("S010" + ZW))     # idempotent


def test_a_suggestion_is_never_the_raw_form_with_an_invisible_character():
    # F12: "use the metadata's form" picked S010<ZW>. Every member of a group, cleaned, holds no format character and is NFC.
    groups = variant_groups(where("S010" + ZW, "s010", "S010", NFD_A, NFC_A, "S1" + NBSP, "S1"))
    assert groups
    for g in groups:
        for m in g.members:
            c = cleaned(m.value)
            assert unicodedata.is_normalized("NFC", c)
            assert not any(unicodedata.category(ch) == "Cf" for ch in c)
            assert not any(unicodedata.category(ch) == "Zs" and ch != " " for ch in c)


def test_members_of_a_strong_form_group_have_one_cleaned_form():
    (g,) = variant_groups(where(NFD_A, NFC_A))
    assert {cleaned(m.value) for m in g.members} == {NFC_A}
    (g,) = variant_groups(where("S010" + ZW, "S010"))
    assert {cleaned(m.value) for m in g.members} == {"S010"}


def test_strip_set_is_the_set_of_homes_strip():
    # HOME's strip is Polars str.strip_chars() (declared.py): TEST_LAB and the warning must mean the same by "a space at the end"
    code_points = [cp for cp in range(0x110000) if not 0xD800 <= cp <= 0xDFFF]
    stripped = pl.Series(["x" + chr(cp) for cp in code_points]).str.strip_chars().to_list()
    polars_set = {chr(cp) for cp, out in zip(code_points, stripped) if out == "x"}
    assert set(vv.STRIP_SET) == polars_set
    assert len(polars_set) == 25


# ---- rule: spelled forms

@pytest.mark.parametrize("value,expected", [
    ("S010" + ZW, "S010<U+200B>"),
    ("S1" + NBSP, "S1<NBSP>"),
    (NFD_A, "A<U+030A>7"),
    (NFC_A, "Å7"),
    ("S1\u202f", "S1<U+202F>"),
    ("S\ufeff1", "S<U+FEFF>1"),
    ("S\u00ad1", "S<U+00AD>1"),
    ("S1\u0001", "S1<U+0001>"),
    ("S1\t", "S1<U+0009>"),
    ("S1\u2028", "S1<U+2028>"),
    ("a b", "a b"),
    ("Tromsø Ålesund", "Tromsø Ålesund"),
    ("", ""),
])
def test_spelled(value, expected):
    assert spelled(value) == expected


def test_spelled_shows_what_a_screen_hides():
    assert spelled("S010") != spelled("S010" + ZW)
    assert spelled(NFC_A) != spelled(NFD_A)
    assert spelled("S010" + ZW).startswith("S010")


def test_spelled_leaves_a_script_that_has_its_own_combining_marks():
    thai = "ก\u0e34"                      # a Thai consonant and its vowel sign: no precomposed letter exists
    assert unicodedata.category(thai[1]) == "Mn" and unicodedata.normalize("NFC", thai) == thai
    assert spelled(thai) == thai


def test_spelled_two_equal_looking_values_are_not_equal_when_spelled():
    for a, b in [("S010" + ZW, "S010"), (NFD_A, NFC_A), ("S1" + NBSP, "S1")]:
        assert spelled(a) != spelled(b)


# ---- the sentence: one text for HOME and for TEST_LAB

def test_group_sentence_capitals_names_values_files_and_lines():
    w = {"S010": [("metadata.tsv", 157)], "s010": [("amr.csv", 153)]}
    (g,) = variant_groups(w)
    assert group_sentence(g, "sample") == "Only capitals differ: `S010` (metadata.tsv line 157), `s010` (amr.csv line 153)."


def test_group_sentence_spells_invisible_characters():
    (g,) = variant_groups({"S010" + ZW: [("m.tsv", 2)], "S010": [("a.tsv", 4)]})
    text = group_sentence(g, "sample")
    assert "S010<U+200B>" in text and "`S010` (a.tsv line 4)" in text
    (g,) = variant_groups({NFD_A: [("m.tsv", 2)], NFC_A: [("a.tsv", 4)]})
    assert "A<U+030A>7" in group_sentence(g, "sample")


def test_group_sentence_weak_carries_its_risk_and_the_noun():
    (g,) = variant_groups({"S-009": [("m.tsv", 155)], "S009": [("a.tsv", 152)]})
    text = group_sentence(g, "sample")
    assert text.startswith("Possibly the same sample, written with and without a separator: ")
    assert "check before you choose" in text
    assert "check before you choose" not in group_sentence(variant_groups(where("S1", "s1"))[0], "sample")
    assert "Possibly the same id," in group_sentence(g, "id")


def test_group_sentence_several_lines_and_no_place():
    w = {"S1": [("m.tsv", 153), ("m.tsv", 154), ("a.tsv", 12)], "s1": []}
    (g,) = variant_groups(w)
    text = group_sentence(g, "sample")
    assert "`S1` (a.tsv line 12; m.tsv lines 153, 154)" in text
    assert text.endswith("`s1`.")
    (g,) = variant_groups({"S1": [("m.tsv", None)], "s1": [(None, 3)]})
    assert group_sentence(g, "sample") == "Only capitals differ: `S1` (m.tsv), `s1` (line 3)."


@pytest.mark.parametrize("pair", [("S\u2013009", "S-009"), ("S_009", "S-009"), ("S01", "S001"), ("S001", "S001_R1"), (NFD_A, NFC_A)])
def test_every_kind_has_a_sentence(pair):
    (g,) = variant_groups(where(*pair))
    assert group_sentence(g, "sample").endswith(".")


# ---- more edge cases

def test_the_affix_kind_roots_and_shared_values():
    groups = variant_groups(where("S001", "S001_R1", "S001_R2", "S002", "S002-b"))
    members = [tuple(m.value for m in g.members) for g in groups if g.kind == "affix"]
    assert ("S001", "S001_R1", "S001_R2") in members and ("S002", "S002-b") in members
    assert variant_groups(where("S001", "S0011")) == []       # no separator: not "inside"
    assert variant_groups(where("R1_S001", "S001")) == []     # a prefix is not looked for (pipelines add suffixes)


def _affix_by_definition(values):
    """The affix groups written out from their definition, the slow way (every pair compared): a root is a key that continues no other key; a group is a root
    and every value that continues it after a separator, or is equal to it, in dash-key terms. The fast code must give the same groups."""
    keyed = sorted({(vv._dash_key(v), v) for v in values if vv._form_key(v)})
    keys = sorted({k for k, _ in keyed})

    def continues(longer, shorter):
        return longer != shorter and any(longer.startswith(shorter + s) for s in "-_. ")

    roots = [k for k in keys if k and not any(continues(k, o) for o in keys if o)]
    out = []
    for root in roots:
        members = tuple(sorted({v for k, v in keyed if k == root or continues(k, root)}))
        if len(members) > 1:
            out.append(members)
    return sorted(out)


def test_the_fast_path_of_the_form_key_equals_the_slow_one():
    """TL5a: an ASCII printable value skips the per-character loop (that loop made 10,000 numbers take 15 s). Every ASCII string must give the same key either way."""
    rng = random.Random(9)
    alphabet = [chr(c) for c in range(128)]
    for _ in range(3000):
        value = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 8)))
        assert vv._form_key(value) == vv._form_key_slow(value), repr(value)
    for c in range(128):
        assert vv._form_key(chr(c)) == vv._form_key_slow(chr(c)), c
        assert vv._form_key(" " + chr(c) + " ") == vv._form_key_slow(" " + chr(c) + " "), c


def test_the_affix_groups_equal_the_definition_on_random_values():
    rng = random.Random(5)
    alphabet = "aAbB01-_. \u2013"
    for _ in range(600):
        values = {"".join(rng.choice(alphabet) for _ in range(rng.randint(1, 7))) for _ in range(rng.randint(2, 12))}
        assert sorted(vv._affix_groups(sorted(values))) == _affix_by_definition(values), sorted(values)


def test_a_few_thousand_ids_are_grouped_without_comparing_every_pair():
    """TL5a found the affix kind quadratic (1,000 ids took 3.7 s, 6,000 about 130 s, 20,000 half an hour). The bound is generous (the fast code needs under 1 s)."""
    import time
    values = [f"S{n:05d}" for n in range(6000)] + [f"S{n:05d}_R1" for n in range(0, 6000, 500)]
    started = time.perf_counter()
    groups = variant_groups(where(*values))
    assert time.perf_counter() - started < 20
    affix = [g for g in groups if g.kind == "affix"]
    assert len(affix) == 12 and all(len(g.members) == 2 for g in affix)


def test_rules_version_is_a_number_and_unicode_version_is_available():
    assert isinstance(RULES_VERSION, int) and RULES_VERSION >= 1
    assert unicodedata.unidata_version


def test_a_big_set_with_many_values_gives_the_same_result_twice():
    values = [f"S{n:03d}" for n in range(1, 400)] + [f"s{n:03d}" for n in range(1, 400, 7)] + [f"S{n:03d}" + ZW for n in range(1, 400, 11)]
    w = where(*values)
    assert variant_groups(w) == variant_groups(dict(reversed(list(w.items()))))


@pytest.mark.parametrize("ch", ["\u0007", "\u0000", "\u001f", "\u007f", "\u0085", "\u009f"])
def test_control_characters_are_invisible(ch):
    groups = variant_groups({"S010": [("a", 1)], f"S010{ch}": [("b", 2)]})
    assert [g.kind for g in groups] == [vv.INVISIBLE_OR_FORM]
    assert cleaned(f"S0{ch}10") == "S010"


@pytest.mark.parametrize("ch", ["\t", "\n", "\r"])
def test_tab_lf_cr_are_kept_inside_a_value(ch):
    assert cleaned(f"S{ch}1") == f"S{ch}1"
    assert variant_groups({"S1": [("a", 1)], f"S{ch}1": [("b", 2)]}, kinds=(vv.INVISIBLE_OR_FORM,)) == []


def test_rules_version_is_5():
    assert RULES_VERSION == 5      # item 473: pairs that differ only in their numbers are not offered as similar spellings


def test_capitals_rule_uses_lower_not_casefold_d1201():
    # D-1201: sharp s and ligatures are not capitals
    for a, b in [("Straße", "STRASSE"), ("ﬁle", "FILE")]:
        assert variant_groups({a: [("a", 1)], b: [("b", 2)]}, kinds=(vv.CAPITALS,)) == []
    assert len(variant_groups({"S1": [("a", 1)], "s1": [("b", 2)]}, kinds=(vv.CAPITALS,))) == 1


@pytest.mark.parametrize("name, value, near", [
    ("Resistant", "resistant", True), ("a ", "a", True), ("a  b", "a b", True), ("A\u00a0B", "a b", True), ("a\u200b", "a", True),
    ("a", "a", False), ("a_b", "a b", False), ("ab", "a b", False), ("S01", "S1", False), ("", " ", False),
])
def test_a_near_miss_is_capitals_and_spaces_only(name, value, near):
    """Item 610: the names of a legend that are almost a value of the data."""
    assert near_miss(name, value) is near and near_miss(value, name) is near


def test_similar_pairs_with_a_memo_of_the_caller_gives_what_it_gives_without():
    """A caller that checks almost the same ids again keeps a memo: every answer must be the one of a check with none, when ids come and go, move to another
    table (which changes whether a pair that differs only in its numbers is offered), and the value and the numbers check change."""
    rng = random.Random(7)
    pool = ["SAMPLE_001", "SAMPLE_010", "SAMPLE_100", "SAMPLE_012", "SAMPLE_021", "sample 012", "012 sample", "lab A7", "A7 lab", "SAMPLE_0O1", "VET101",
            "VET110", "S1" + ZW, "S1", "S01", ""]
    tables = ("a", "b", "c")
    memo: dict = {}
    offered = left_out = 0
    for _ in range(300):
        found_in = {v: set(rng.sample(tables, rng.choice((1, 1, 2, 3)))) for v in rng.sample(pool, rng.randint(2, len(pool)))}
        threshold = rng.choice((0.0, 0.6, 0.75, 0.9))
        on = rng.random() < 0.7
        plain = vv.similar_pairs(found_in, tables, None, threshold, None, on)
        assert vv.similar_pairs(found_in, tables, None, threshold, None, on, memo=memo) == plain
        offered += len(plain.pairs)
        left_out += len(plain.numbers_only)
    assert offered > 100 and left_out > 100 and memo          # the sets did ask both rules, and the memo was used

# the comparisons of `_counted_call`, as the code before the memo made them (read on a17c27d4b)
ON = {"differ_only_in_numbers": 3400, "numbers_typing_error": 200, "real_quick_ratio": 330, "quick_ratio": 330, "ratio": 225}
OFF = {"differ_only_in_numbers": 3200, "numbers_typing_error": 0, "real_quick_ratio": 330, "quick_ratio": 330, "ratio": 220}


def _counted_call(monkeypatch, numbers_check: bool) -> dict:
    """The comparisons one call of `similar_pairs` with no memo makes, by kind, on numbered ids (most differ only in numbers) and some words."""
    ids = [f"SAMPLE_{n:03d}" for n in range(1, 121)]
    found_in = {v: {"a", "b"} for v in ids}
    for v in ids[::6]:
        found_in[v] = {"a"}
    for n in range(121, 131):
        found_in[f"SAMPLE_{n:03d}"] = {"b"}
    for v in ("lab A7", "A7 lab", "VET101"):
        found_in[v] = {"a"}
    calls: dict = {}

    def counted(holder, name):
        real = getattr(holder, name)
        calls[name] = 0

        def call(*args):
            calls[name] += 1
            return real(*args)
        monkeypatch.setattr(holder, name, call)

    for name in ("differ_only_in_numbers", "numbers_typing_error"):
        counted(vv, name)
    for name in ("real_quick_ratio", "quick_ratio", "ratio"):
        counted(difflib.SequenceMatcher, name)
    vv.similar_pairs(found_in, ("a", "b"), numbers_check=numbers_check)
    monkeypatch.undo()
    return calls


def test_a_call_without_a_memo_makes_the_comparisons_it_needs_and_no_more(monkeypatch):
    """HOME's warning keeps no memo: the typing-error rule runs only for two ids that are each alone in one table and only with the check on. The counts are the ones of
    the code before the memo (commit a17c27d4b), read by running it on these ids."""
    assert _counted_call(monkeypatch, True) == ON
    assert _counted_call(monkeypatch, False) == OFF
