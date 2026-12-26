"""TEST_LAB findings (TL5a): what the set check finds in a set of files, never decided, never written.

Design: .claude/design/studies/testlab_2026-12/round4/design.md sections 5, 6.1 and 13 (the TL5a row). Decisions: D-1160, D-1161, D-1175, D-1176, D-1177, D-1181,
D-1186, D-1187, D-1192, D-1193.

Each group below can fail: the mutations tried by hand when the module was built are listed in tmpAI/reports/tl5a_builder.md of the main checkout.
Invisible characters are written as code points (`chr(0x200B)`), never as the literal character.

# @deps
# consumes: libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/src/test_lab/reading.py, libs/utils/src/utils/value_variants.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (5, 13)
# @end_deps
"""
import dataclasses
import re
import time
import unicodedata
from pathlib import Path

import pytest
from openpyxl import Workbook

from test_lab import cleaning
from test_lab.cleaning import CleaningInputError, Table, findings, fix_value, similar_sentence
from test_lab.reading import automatic, read_text, read_workbook
from utils import value_variants as vv

FIXTURES = Path(__file__).parent / "fixtures"
ZW = chr(0x200B)
NBSP = chr(0xA0)
ZWNJ = chr(0x200C)
ZWJ = chr(0x200D)
NFD_A = "A" + chr(0x30A) + "7"
NFC_A = "Å7"


def tab(tmp_path, name, text, id_column="sample_id", is_metadata=False, marked=(), encoding="utf-8", separator="\t"):
    path = tmp_path / name
    path.write_bytes(text.encode(encoding))
    return Table(automatic(read_text(path, encoding, separator)), id_column=id_column, is_metadata=is_metadata, marked=tuple(marked))


def tsv(header, *rows):
    return "\n".join(["\t".join(header)] + ["\t".join(r) for r in rows]) + "\n"


def meta(tmp_path, *ids, extra=None):
    """A metadata table: one id column and one `country` column."""
    return tab(tmp_path, "meta.tsv", tsv(["sample_id", "country"], *[(i, (extra or {}).get(i, "Norway")) for i in ids]), is_metadata=True)


def data(tmp_path, *ids, name="amr.tsv"):
    return tab(tmp_path, name, tsv(["sample_id", "gene"], *[(i, "g") for i in ids]))


def group_values(f, scope="ids"):
    return [tuple(m.value for m in g.group.members) for g in f.groups if g.scope == scope]


# --- the kinds of 5.8, with counts, ticked ----------------------------------------------------------------------------------------------

KINDS = [
    (0xA0, "no_break_space"), (0x202F, "no_break_space"), (0x2007, "no_break_space"),
    (0x2003, "other_space"), (0x3000, "other_space"), (0x1680, "other_space"),
    (0x200B, "zero_width"), (0x2060, "zero_width"), (0xFEFF, "zero_width"),
    (0xAD, "soft_hyphen"),
    (0x200E, "direction_mark"), (0x202A, "direction_mark"), (0x2066, "direction_mark"),
    (0x2064, "other_format:U+2064"), (0x61C, "other_format:U+061C"),
    (0x07, "control"), (0x7F, "control"), (0x85, "control"), (0x9F, "control"),
]


@pytest.mark.parametrize("code, key", KINDS)
def test_each_kind_of_5_8_is_listed_with_its_count_ticked_and_its_fix(tmp_path, code, key):
    ch = chr(code)
    f = findings([meta(tmp_path, "S1" + ch + "0", "S2", "S3" + ch + ch + "3")], similar=False)
    (found,) = [i for i in f.inside_values if i.key == key]
    assert found.ticked is True and found.cell_count == 2 and found.character_count == 3
    assert {o.value for o in found.occurrences} == {"S1" + ch + "0", "S3" + ch + ch + "3"}
    expected = " " if key.startswith(("no_break", "other_space")) else ""
    assert {o.after for o in found.occurrences} == {"S1" + expected + "0", "S3" + expected * 2 + "3"}
    assert key in f.ticked


def test_a_kind_that_is_not_in_the_files_is_not_listed_and_nothing_else_is_reported_as_one(tmp_path):
    f = findings([meta(tmp_path, "S1", "S2 x", "S3\ty")])           # a plain inner space and a tab are never a kind of 5.8
    assert f.inside_values == () and f.ticked == frozenset()


def test_a_line_break_is_an_item_of_its_own_not_a_kind_of_5_8(tmp_path):
    t = tab(tmp_path, "m.tsv", 'sample_id\tnote\nS1\t"a\nb"\nS2\tc\n', is_metadata=True)
    f = findings([t])
    assert f.inside_values == ()
    (single,) = f.singles
    assert (single.kind, single.column, single.suggestion, single.places) == ("line_break", "note", "a b", (("m.tsv", 2),))


def test_nothing_changes_before_the_user_accepts(tmp_path):
    t = meta(tmp_path, "S1" + ZW, "S2" + NBSP + "x")
    before = (t.auto.rows, t.auto.lines, t.auto.changes)
    f = findings([t])
    assert (t.auto.rows, t.auto.lines, t.auto.changes) == before
    assert all(o.value != o.after for i in f.inside_values for o in i.occurrences)             # the fix is shown as `after`; the cells are untouched


def test_the_joiners_are_not_ticked_where_they_do_a_job_and_are_ticked_in_latin_text(tmp_path):
    persian = "می" + ZWNJ + "خواهم"
    emoji = chr(0x1F468) + ZWJ + chr(0x1F469)
    latin = "S1" + ZWNJ + "0"
    f = findings([tab(tmp_path, "m.tsv", tsv(["sample_id", "t"], ("S1", persian), ("S2", emoji), ("S3", latin)), is_metadata=True)], similar=False)
    by = {i.key: i for i in f.inside_values}
    assert by["other_format:U+200C"].ticked is False and by["other_format:U+200C"].note
    assert by["other_format:U+200D"].ticked is False
    assert "other_format:U+200C" not in f.ticked
    only_latin = findings([tab(tmp_path, "n.tsv", tsv(["sample_id", "t"], ("S1", latin)), is_metadata=True)], similar=False)
    assert only_latin.inside_values[0].ticked is True and only_latin.inside_values[0].note == ""


def test_fix_value_applies_only_the_ticked_kinds_and_trims_what_a_removal_exposes():
    assert fix_value("a" + NBSP + "b" + ZW + "c", {"no_break_space", "zero_width"}) == "a bc"
    assert fix_value("a" + NBSP + "b" + ZW + "c", {"zero_width"}) == "a" + NBSP + "bc"            # an unticked kind is left as written
    assert fix_value("S1 " + ZW, {"zero_width"}) == "S1"                                          # the space the removal exposed goes with the trim
    assert fix_value("S1 x", {"zero_width"}) == "S1 x"                                            # inner plain spaces are never touched
    assert fix_value("plain", set()) == "plain"


def test_a_header_with_an_invisible_character_is_listed_as_a_header_and_never_changed(tmp_path):
    t = tab(tmp_path, "m.tsv", tsv(["sample_id", "country" + ZW], ("S1", "x")), is_metadata=True)
    f = findings([t])
    (found,) = f.inside_values
    assert [(o.where, o.column) for o in found.occurrences] == [("header", "country" + ZW)]
    assert [h.kinds for h in f.tables[0].header_items] == [("unusual",)]
    assert t.read.headers[1] == "country" + ZW


def test_unticking_a_fix_shows_its_look_alikes_as_a_group_and_ticking_it_makes_them_one_value(tmp_path):
    t1 = meta(tmp_path, "Saba", "Sabb")
    t2 = data(tmp_path, "Saba" + ZW, "Sabb")
    default = findings([t1, t2])
    assert group_values(default) == []                                                           # the ticked fix made them one value
    assert default.set_check.missing[0].ids == ()
    unticked = findings([t1, t2], ticked=[])
    assert group_values(unticked) == [("Saba", "Saba" + ZW)]
    assert unticked.groups[0].category == "group_strong" and unticked.groups[0].group.kind == vv.INVISIBLE_OR_FORM


def test_a_fix_to_tick_that_is_not_in_the_files_is_refused_with_the_kinds_found(tmp_path):
    with pytest.raises(CleaningInputError, match="zero_width"):
        findings([meta(tmp_path, "S1" + ZW)], ticked=["soft_hyphen"])


# --- groups: never merges, across files, suggestions ------------------------------------------------------------------------------------

def test_a_group_never_merges_and_the_input_order_changes_nothing(tmp_path):
    a, b = meta(tmp_path, "Saba", "Sabb", "S1"), data(tmp_path, "saba", "S01", "Saac")
    cells = ([t.auto.rows for t in (a, b)], [t.auto.lines for t in (a, b)])
    f = findings([a, b])
    g = findings([b, a])
    assert [(x.id, [m.value for m in x.group.members]) for x in f.groups] == [(x.id, [m.value for m in x.group.members]) for x in g.groups]
    assert [i.id for i in f.items] == [i.id for i in g.items]
    assert cells == ([t.auto.rows for t in (a, b)], [t.auto.lines for t in (a, b)])              # no cell was merged or changed
    for item in f.groups:
        values = [m.value for m in item.group.members]
        assert len(values) == len(set(values)) >= 2                                                # distinct written forms, listed; none replaced by another


def test_the_groups_are_the_ones_of_the_shared_function_and_no_second_grouping(tmp_path):
    a, b = meta(tmp_path, "Saba", "Sabb", "S1"), data(tmp_path, "saba", "S01", "Saac")
    f = findings([a, b])
    where = {}
    for t in (a, b):
        for row, line in zip(t.auto.rows, t.auto.lines):
            where.setdefault(row[0], []).append((t.label, line))
    expected = vv.variant_groups(where)
    assert [(g.group.kind, tuple(m.value for m in g.group.members)) for g in f.groups if g.scope == "ids"] == [(g.kind, tuple(m.value for m in g.members)) for g in
            sorted(expected, key=lambda g: (cleaning.CATEGORY_ORDER.index(cleaning._NAMED_STRENGTH[g.strength]), g.members[0].value))]
    assert not [n for n in dir(cleaning) if n.lower() in ("variant_groups", "_group_by", "_keys")]       # nothing here groups by itself


def test_a_group_can_span_the_metadata_and_a_data_table(tmp_path):
    f = findings([meta(tmp_path, "Saba", "Sabb"), data(tmp_path, "saba", "Sabb")], similar=False)
    (item,) = f.groups
    assert item.scope == "ids" and item.tables == ("amr.tsv", "meta.tsv")
    places = {m.value: m.places for m in item.group.members}
    assert places == {"Saba": (("meta.tsv", 2),), "saba": (("amr.tsv", 2),)}
    assert "meta.tsv line 2" in item.sentence and "amr.tsv line 2" in item.sentence
    assert item.suggestions[0].value == "Saba" and item.suggestions[0].in_metadata      # the form in the metadata first


def test_weak_kinds_are_weak_and_never_listed_as_strong(tmp_path):
    f = findings([meta(tmp_path, "S01", "S001", "S1-2", "S12")], similar=False)
    assert {g.group.kind: g.category for g in f.groups} == {vv.LEADING_ZEROS: "group_weak", vv.SEPARATOR_MISSING: "group_weak"}
    assert all(g.group.strength == vv.WEAK for g in f.groups)
    assert not [g for g in f.groups if g.category in ("group_strong", "group_medium")]


def test_the_suggestions_are_clean_forms_and_never_the_raw_form_with_an_invisible_character(tmp_path):
    # the fix is unticked, so the metadata's own form holds the zero-width space: it must not be suggested (F12)
    f = findings([meta(tmp_path, "Saba" + ZW, "Sabb"), data(tmp_path, "Saba", "sabb")], ticked=[])
    assert f.groups
    for item in f.groups:
        for s in item.suggestions:
            assert not any(unicodedata.category(c) in ("Cf", "Cc") for c in s.value), s
            assert unicodedata.is_normalized("NFC", s.value) and s.value == vv.cleaned(s.value)
    (g,) = [x for x in f.groups if {m.value for m in x.group.members} == {"Saba" + ZW, "Saba"}]
    assert [s.value for s in g.suggestions] == ["Saba"]
    nfd = findings([meta(tmp_path, NFD_A), data(tmp_path, NFC_A)], similar=False)
    assert [s.value for s in nfd.groups[0].suggestions] == [NFC_A]                                  # the other Unicode form is suggested in its one-letter form


def test_nothing_is_preselected_and_the_user_keeps_every_choice(tmp_path):
    f = findings([meta(tmp_path, "Saba"), data(tmp_path, "saba")], similar=False)
    fields = {x.name for x in dataclasses.fields(cleaning.GroupItem)} | {x.name for x in dataclasses.fields(cleaning.Suggestion)}
    assert not {"selected", "chosen", "accepted", "default"} & fields
    assert len(f.groups[0].suggestions) == 2


def test_overlapping_groups_are_both_listed_and_each_says_which_others_share_a_value(tmp_path):
    f = findings([meta(tmp_path, "S1", "S1" + ZW, "s1")], ticked=[], similar=False)
    sets = sorted(sorted(m.value for m in g.group.members) for g in f.groups)
    assert sets == [sorted(["S1", "S1" + ZW]), sorted(["S1", "S1" + ZW, "s1"])]                    # question 144: the smaller one sits inside the bigger one; both are kept
    a, b = f.groups
    assert a.id in b.overlaps and b.id in a.overlaps


# --- fields: the scope is one column of one file ---------------------------------------------------------------------------------------

def test_a_group_in_a_field_stays_in_its_column_and_its_file(tmp_path):
    m = tab(tmp_path, "meta.tsv", tsv(["sample_id", "country", "code"], ("S1", "NO", "no"), ("S2", "no", "SE"), ("S3", "Sweden", "se")), is_metadata=True)
    other = tab(tmp_path, "other.tsv", tsv(["sample_id", "country"], ("S1", "NO"), ("S2", "NO")))
    f = findings([m, other], similar=False)
    fields = [(g.table, g.column, sorted(x.value for x in g.group.members)) for g in f.groups if g.scope == "field"]
    assert fields == [("meta.tsv", "code", ["SE", "se"]), ("meta.tsv", "country", ["NO", "no"])]
    # "no" in `code` is not grouped with "NO" in `country`, and `other.tsv` (one spelling in its column) has no group
    assert not [g for g in f.groups if g.table == "other.tsv"]


def test_the_same_values_in_two_columns_are_two_items(tmp_path):
    m = tab(tmp_path, "meta.tsv", tsv(["sample_id", "a", "b"], ("S1", "NO", "NO"), ("S2", "no", "no")), is_metadata=True)
    ids = [g.id for g in findings([m]).groups]
    assert len(ids) == 2 and len(set(ids)) == 2


def test_the_fields_use_the_strong_and_medium_kinds_only(tmp_path):
    m = tab(tmp_path, "meta.tsv", tsv(["sample_id", "c"], ("S1", "01"), ("S2", "1"), ("S3", "x-1"), ("S4", "x_1"), ("S5", "x1")), is_metadata=True)
    f = findings([m], similar=False)
    assert [(g.group.kind, sorted(x.value for x in g.group.members)) for g in f.groups if g.scope == "field"] == [(vv.SEPARATOR_KIND, ["x-1", "x_1"])]


def test_the_id_column_is_not_also_grouped_as_a_field(tmp_path):
    f = findings([meta(tmp_path, "Saba", "saba")], similar=False)
    assert [g.scope for g in f.groups] == ["ids"]


# --- single values and whole columns ----------------------------------------------------------------------------------------------------

def test_a_value_in_the_other_unicode_form_is_an_item_of_one_unless_it_is_in_a_group(tmp_path):
    alone = findings([meta(tmp_path, NFD_A, "S2")], similar=False)
    (s,) = alone.singles
    assert (s.kind, s.scope, s.value, s.suggestion, s.spelled) == ("unicode_form", "ids", NFD_A, NFC_A, "A<U+030A>7")
    with_twin = findings([meta(tmp_path, NFD_A, "S2"), data(tmp_path, NFC_A)], similar=False)
    assert with_twin.singles == () and group_values(with_twin) == [(NFD_A, NFC_A)]                  # the twin makes it a group: not listed twice


def test_text_decoded_twice_is_an_item_of_its_column_with_the_right_text_as_the_suggestion(tmp_path):
    wrong = "Troms" + chr(0xC3) + chr(0xB8)
    t = tab(tmp_path, "meta.tsv", tsv(["sample_id", "place"], ("S1", wrong), ("S2", "Tromsø"), ("S3", wrong)), is_metadata=True)
    (item,) = [c for c in findings([t]).column_items if c.kind == "decoded_twice"]
    assert (item.column, item.cell_count) == ("place", 2)
    assert [(v.value, v.suggestion, v.lines) for v in item.values] == [(wrong, "Tromsø", (2, 4))]


def test_a_decimal_comma_column_is_offered_only_when_every_value_has_the_form(tmp_path):
    t = tab(tmp_path, "meta.tsv", tsv(["sample_id", "mic", "weight"], ("S1", "0,5", "1,25"), ("S2", "NA", "1.024"), ("S3", "2,0", "3,5")), is_metadata=True)
    items = {c.column: c for c in findings([t]).column_items if c.kind == "decimal_comma"}
    assert items["mic"].convertible is True and items["mic"].others == ()                         # a missing-value word does not count against it
    assert [(v.value, v.suggestion) for v in items["mic"].values] == [("0,5", "0.5"), ("2,0", "2.0")]
    assert items["weight"].convertible is False and items["weight"].others == ("1.024",)           # `1.024` is listed and never converted


# --- repeats and the re-check ------------------------------------------------------------------------------------------------------------

def test_a_repeat_created_by_the_trim_is_an_item_with_the_lines_of_the_original_file(tmp_path):
    rows = ["S%03d\tNorway" % n for n in range(1, 151)]
    rows.insert(49, "")                                                                              # an empty line (it is removed; the numbers of the file stay)
    text = "sample_id\tcountry\n" + "\n".join(rows) + "\nS1\tNorway\nS1 \tSweden\n"
    t = tab(tmp_path, "meta.tsv", text, is_metadata=True)
    assert t.auto.lines[-2:] == (153, 154)
    f = findings([t], similar=False)
    (r,) = [x for x in f.repeats if x.value == "S1"]
    assert (r.lines, r.created_by, r.item, r.identical, r.differing_columns) == ((153, 154), ("trim",), True, False, ("country",))
    assert r.raw_ids == ("S1", "S1 ")
    assert r.id in [i.id for i in f.of_category("repeat")]


def test_a_repeat_created_by_a_ticked_fix_is_an_item_and_an_unticked_fix_shows_a_group_instead(tmp_path):
    t = meta(tmp_path, "S1", "S1" + ZW, "S2")
    f = findings([t], similar=False)
    (r,) = f.repeats
    assert (r.value, r.created_by, r.lines) == ("S1", ("fix",), (2, 3))
    off = findings([t], ticked=[], similar=False)
    assert off.repeats == () and group_values(off) == [("S1", "S1" + ZW)]


def test_a_plain_repeat_and_a_repeat_with_identical_rows_are_told_as_they_are(tmp_path):
    t = tab(tmp_path, "meta.tsv", tsv(["sample_id", "country"], ("S1", "Norway"), ("S1", "Norway"), ("S2", "a"), ("S2", "b")), is_metadata=True)
    by = {r.value: r for r in findings([t], similar=False).repeats}
    assert (by["S1"].created_by, by["S1"].identical) == ((), True)
    assert (by["S2"].identical, by["S2"].differing_columns) == (False, ("country",))


def test_repeats_in_a_data_table_are_information_not_items(tmp_path):
    d = tab(tmp_path, "amr.tsv", tsv(["sample_id", "gene"], ("S1", "a"), ("S1", "b"), ("S2", "c"), ("S2", "c")))
    f = findings([meta(tmp_path, "S1", "S2"), d], similar=False)
    assert f.repeats == () and f.of_category("repeat") == ()
    info = f.tables[1].data_repeats
    assert (info.ids_with_several_rows, info.rows_in_them, info.identical_rows) == (2, 4, ((4, 5),))


def test_the_recheck_on_cells_a_decision_changed_finds_the_repeat_that_decision_made(tmp_path):
    t = meta(tmp_path, "S1", "S2")
    assert findings([t]).repeats == ()
    changed = dataclasses.replace(t.auto, rows=(("S1", "Norway"), ("S1", "Norway")))              # what a "use S1 for all" would write
    again = findings([dataclasses.replace(t, auto=changed)])
    assert [r.value for r in again.repeats] == ["S1"]


# --- similar spellings ---------------------------------------------------------------------------------------------------------------

def test_a_similar_spelling_is_a_suggestion_with_its_risk_and_never_a_group_or_an_applied_change(tmp_path):
    a, b = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("Sabb", "1"), ("Saac", "2"))), tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("Saab", "1"), ("Saac", "2")))
    f = findings([a, b])
    by = {(p.first.value, p.second.value): p for p in f.similar.pairs}
    assert set(by) == {("Saab", "Saac"), ("Saab", "Sabb")}                                           # Saab is missing from a.tsv, where Saac and Sabb are
    pair = by[("Saab", "Sabb")]
    assert (pair.ratio, pair.differ_by_one) == (0.75, True)
    assert pair.first.missing_from == ("a.tsv",) and pair.second.missing_from == ("b.tsv",)
    assert by[("Saab", "Saac")].second.missing_from == ()                                            # Saac is in every file: only Saab can be the misspelling
    assert "may be two different entities" in similar_sentence(pair) and "a guess" in similar_sentence(pair)
    assert f.groups == () and {i.category for i in f.items} == {"similar"}
    assert not {"selected", "chosen", "accepted", "default"} & {x.name for x in dataclasses.fields(cleaning.SimilarPair)}
    assert a.auto.rows == (("Sabb", "1"), ("Saac", "2"))                                             # nothing was changed


def test_an_id_that_is_in_every_file_is_never_offered_against_another_that_is_too(tmp_path):
    a, b = meta(tmp_path, "Saab", "Sabb"), data(tmp_path, "Saab", "Sabb")
    assert findings([a, b]).similar.pairs == ()
    c = data(tmp_path, "Saab", name="c.tsv")
    f = findings([a, b, c])
    assert [(p.first.value, p.second.value) for p in f.similar.pairs] == [("Saab", "Sabb")]       # Sabb is missing from c, where Saab is


def test_two_ids_that_live_in_the_same_files_are_not_offered_as_spellings_of_each_other(tmp_path):
    a, b = meta(tmp_path, "Saab", "Sabb", "Sfaa"), data(tmp_path, "Sfaa", "Sjaa")
    f = findings([a, b])
    shown = {(p.first.value, p.second.value) for p in f.similar.pairs}
    assert ("Saab", "Sabb") not in shown                                                              # both are only in meta.tsv: one is not the other's misspelling
    assert shown == {("Saab", "Sfaa"), ("Saab", "Sjaa"), ("Sfaa", "Sjaa")}


def test_rearranged_words_are_found_by_the_sorted_form(tmp_path):
    a, b = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("S 009", "1"))), tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("009 S", "1")))
    (pair,) = findings([a, b]).similar.pairs
    assert pair.ratio == 1.0 and {pair.first.value, pair.second.value} == {"S 009", "009 S"}


def test_a_pair_already_in_a_group_is_not_offered_twice_and_a_single_file_offers_none(tmp_path):
    f = findings([meta(tmp_path, "Saba"), data(tmp_path, "saba")])
    assert len(f.groups) == 1 and f.similar.pairs == ()
    assert findings([meta(tmp_path, "Sabb", "Saab")]).similar.pairs == ()


def test_too_many_pairs_are_not_compared_and_the_findings_carry_what_the_stop_says(tmp_path):
    f = cleaning.findings([meta(tmp_path, "Saab", "Saac", "Saad"), data(tmp_path, "Sabb", "Sabc", "Sabd")], similar_cap=3)
    assert f.similar.pairs == () and f.similar.compared == 0
    assert "not looked for" in f.similar.skipped and "similar spellings" in f.similar.skipped
    assert f.similar.cap == 3 and f.similar.ids == 6 and f.similar.candidates == 6
    assert dict(f.similar.unmatched) == {t: 3 for t, _ in f.similar.unmatched} and len(f.similar.unmatched) == 2


def test_similar_spellings_can_be_left_out_and_come_in_a_fixed_order(tmp_path):
    a, b = meta(tmp_path, "Saab", "Saac", "Sabc"), data(tmp_path, "Sabb", "Saac")
    assert findings([a, b], similar=False).similar == cleaning.Similar()
    one = [p.id for p in findings([a, b]).similar.pairs]
    two = [p.id for p in findings([b, a]).similar.pairs]
    assert one == two and one


# --- the set check, headers, errors ------------------------------------------------------------------------------------------------------

def test_the_set_check_tells_the_ids_each_file_lacks_in_both_directions_and_the_empty_ids(tmp_path):
    a = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("S1", "1"), ("S2", "2"), ("", "3")), is_metadata=True)
    b = tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("S2", "1"), ("S3", "2")))
    f = findings([a, b], similar=False)
    assert {m.table: m.ids for m in f.set_check.missing} == {"a.tsv": (("S3", ("b.tsv",)),), "b.tsv": (("S1", ("a.tsv",)),)}
    counts = {c.table: c for c in f.set_check.counts}
    assert (counts["a.tsv"].distinct_ids, counts["a.tsv"].empty_id_lines, counts["a.tsv"].rows) == (2, (4,), 3)


def test_two_headers_equal_after_the_trim_are_an_item_and_the_id_column_can_still_be_named(tmp_path):
    t = tab(tmp_path, "m.tsv", tsv(["sample_id", "country", "country "], ("S1", "a", "b")), is_metadata=True)
    f = findings([t])
    kinds = {h.column: h.kinds for h in f.tables[0].header_items}
    assert kinds == {1: ("same_after_trim",), 2: ("trim", "same_after_trim")}
    assert [i.category for i in f.items] == ["header", "header"]
    assert t.read.headers == ("sample_id", "country", "country ")                                      # a header is never changed here


def test_an_id_column_written_twice_cannot_be_told_and_a_missing_one_is_refused(tmp_path):
    twice = tab(tmp_path, "m.tsv", tsv(["sample_id", "sample_id"], ("S1", "S2")))
    with pytest.raises(CleaningInputError, match="written 2 times"):
        findings([twice])
    with pytest.raises(CleaningInputError, match="no header 'nope'"):
        findings([tab(tmp_path, "m.tsv", tsv(["sample_id", "x"], ("S1", "a")), id_column="nope")])


def test_the_tables_of_a_set_have_their_own_names_and_one_metadata_at_most(tmp_path):
    a = meta(tmp_path, "S1")
    with pytest.raises(CleaningInputError, match="own name"):
        findings([a, a])
    with pytest.raises(CleaningInputError, match="At most one"):
        findings([a, tab(tmp_path, "b.tsv", tsv(["sample_id"], ("S1",)), is_metadata=True)])


def test_a_look_up_table_with_no_id_column_is_grouped_by_its_fields_only(tmp_path):
    lookup = tab(tmp_path, "lookup.tsv", tsv(["code", "name"], ("NO", "Norway"), ("no", "norway")), id_column=None)
    f = findings([meta(tmp_path, "S1"), lookup])
    assert [(g.scope, g.table, g.column) for g in f.groups] == [("field", "lookup.tsv", "code"), ("field", "lookup.tsv", "name")]
    assert [c.table for c in f.set_check.counts] == ["meta.tsv"]


def test_an_empty_table_and_a_header_only_file_are_not_a_crash(tmp_path):
    f = findings([tab(tmp_path, "m.tsv", "sample_id\tcountry\n", is_metadata=True), data(tmp_path)])
    assert f.items == () and f.groups == () and f.similar.pairs == () and f.tables[0].rows == 0


def test_the_automatic_counts_of_all_the_files_are_added(tmp_path):
    a = tab(tmp_path, "a.tsv", "sample_id\tx\r\nS1 \t1\r\nS2\t2\r\n", is_metadata=True)
    b = tab(tmp_path, "b.tsv", "sample_id\tx\nS1 \t1\n\n")
    f = findings([a, b], similar=False)
    assert (f.counts.end_spaces, f.counts.windows_line_ends, f.counts.empty_lines) == (a.auto.counts.end_spaces + b.auto.counts.end_spaces, 3, 1)


def test_information_missing_words_few_values_and_rows_of_another_width(tmp_path):
    t = tab(tmp_path, "m.tsv", tsv(["sample_id", "country", "mic"], ("S1", "NO", "NA"), ("S2", "SE", "-"), ("S3", "NO", "0.5")) + "S4\tNO\n", is_metadata=True)
    tf = findings([t]).tables[0]
    assert {(w.column, w.words) for w in tf.missing_words} == {("mic", (("-", 1), ("NA", 1)))}
    assert {(v.column, v.values) for v in tf.few_values} >= {("country", (("NO", 3), ("SE", 1)))}
    assert tf.width_problems == ((5, 2),)


# --- Excel: what TL4 found is carried as items ------------------------------------------------------------------------------------------

def test_excel_facts_of_the_reading_are_items_of_the_set_check(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "s"
    ws.append(["sample", "n"])
    for i in (1, 2, 10):
        ws.append([i, i])
    for c in ws["A"][1:]:
        c.number_format = "000"
    wb.save(tmp_path / "b.xlsx")
    table = read_workbook(tmp_path / "b.xlsx").tables[0]
    f = findings([Table(automatic(table), id_column="sample")])
    (item,) = f.of_category("excel")
    assert item.table == "b.xlsx (s)" and item.payload.header == "sample" and item.payload.cells[0] == (2, "001", "1")


def test_the_whole_number_columns_of_an_xls_are_items_only_when_marked():
    t = automatic(read_workbook(FIXTURES / "tricky.xls").tables[0])
    off = findings([Table(t)])
    assert off.tables[0].xls_whole_numbers == ()
    on = findings([Table(t, id_column="sample", marked=("whole",))])
    assert [(x.header, x.count) for x in on.tables[0].xls_whole_numbers] == [("sample", 3), ("whole", 3)]
    assert len(on.of_category("excel")) >= 2


# --- order, stability, speed, no assumed name --------------------------------------------------------------------------------------------

def test_the_items_come_strong_first_then_single_then_columns_repeats_headers_excel_and_similar(tmp_path):
    t = tab(tmp_path, "m.tsv", tsv(["sample_id", "country", "country "], ("Saba", "NO", "x"), ("saba", "x", "x"), ("S1", "a", "b"), ("S1 ", "c", "d"), ("S02", "e", "f"), ("S2", "g", "h")), is_metadata=True)
    other = tab(tmp_path, "o.tsv", tsv(["sample_id", "v"], ("Saba", "1"), ("S9", "2")))
    cats = [i.category for i in findings([t, other]).items]
    assert cats == sorted(cats, key=cleaning.CATEGORY_ORDER.index)
    assert {"group_strong", "group_weak", "repeat", "header"} <= set(cats)


def test_the_item_ids_do_not_depend_on_the_order_of_the_files_or_of_the_run(tmp_path):
    a, b = meta(tmp_path, "Saba", "Sabb", "S1"), data(tmp_path, "saba", "S01", "Sabc")
    ids = [i.id for i in findings([a, b]).items]
    assert ids == [i.id for i in findings([a, b]).items] == [i.id for i in findings([b, a]).items]
    assert len(ids) == len(set(ids))


def test_a_few_thousand_rows_are_checked_in_seconds(tmp_path):
    rows = [("S%05d" % n, "Norway", "x%d" % (n % 40), "%.4f" % (n / 7)) for n in range(8000)]
    t = tab(tmp_path, "big.tsv", tsv(["sample_id", "country", "cat", "num"], *rows), is_metadata=True)
    started = time.perf_counter()
    f = findings([t])
    assert time.perf_counter() - started < 30                                                        # generous: about 1 s here; the quadratic affix kind needed minutes
    assert f.items == ()


def test_no_column_name_is_assumed_in_the_code_of_the_findings():
    code = (Path(cleaning.__file__)).read_text(encoding="utf-8")
    assert not re.search(r"sample_id|isolate_id", code)                                              # D-1181: the id column is named by the user


def test_the_findings_module_writes_no_file_and_decides_nothing():
    code = Path(cleaning.__file__).read_text(encoding="utf-8")
    assert not re.search(r"\.write_text|\.write_bytes|open\(|to_csv|write_csv|shutil|\.unlink", code)
    names = {n for n in dir(cleaning) if not n.startswith("_")}
    assert not {"apply", "write", "write_copy", "decide", "undo"} & names


def test_no_literal_invisible_character_in_the_source_of_this_slice():
    for path in (Path(cleaning.__file__), Path(__file__)):
        text = path.read_text(encoding="utf-8")
        bad = [(i, hex(ord(c))) for i, c in enumerate(text) if unicodedata.category(c) in ("Cf", "Cc", "Zs", "Zl", "Zp") and c not in "\n\t "]
        assert not bad, (path.name, bad[:5])


def test_ids_that_differ_only_in_numbers_are_not_suggested_and_the_count_is_kept(tmp_path):
    a = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("VET-2023-001", "1"), ("oslo-7", "2")))
    b = tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("VET-2023-052", "1"), ("osol-7", "2")))
    f = findings([a, b])
    assert [(p.first.value, p.second.value) for p in f.similar.pairs] == [("oslo-7", "osol-7")]
    assert f.similar.numbers_only == 2                                                             # both ids have no match


def test_a_likely_typing_error_between_two_ids_without_a_match_is_suggested_unless_the_check_is_off(tmp_path):
    a = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("S011", "1"), ("S011", "3"), ("zz", "2")))          # the same id twice in one file
    b = tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("S001", "1"), ("zz", "2")))
    on = findings([a, b])
    assert [(p.first.value, p.second.value) for p in on.similar.pairs] == [("S001", "S011")] and on.similar.numbers_only == 0
    off = findings([a, b], numbers_check=False)
    assert off.similar.pairs == () and off.similar.numbers_only == 2


def test_the_count_of_left_out_pairs_counts_only_ids_without_a_match(tmp_path):
    a = tab(tmp_path, "a.tsv", tsv(["sample_id", "x"], ("VET-001", "1"), ("VET-059", "2")))
    b = tab(tmp_path, "b.tsv", tsv(["sample_id", "x"], ("VET-001", "1")))
    f = findings([a, b])
    assert f.similar.pairs == () and f.similar.numbers_only == 1                                     # VET-059; VET-001 has a match
