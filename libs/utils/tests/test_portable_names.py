"""The portable set of characters for ids and the names the app makes (`utils.portable_names`; D-1279, D-1283, D-1286).

What is checked, with the letters written as code points so that this file holds no doubt about its own encoding:
- the set: the Nordic letters, the other Latin letters with accents, digits, `_` and `-` pass; a space, a dot, a slash, `@`, an emoji, a letter of another script and a combining mark alone do not;
- the Unicode form: an id written with a combining ring (NFD) is the same id as the one-piece letter (NFC), judged and compared as one; nothing here rewrites the id;
- the same id: only capitals, or only the Unicode form, differ -> `collision_groups`; `ae` and the ligature letter, `o` and the slashed o are different ids;
- Windows reserved names (any capitals), the length in bytes (Linux) and in UTF-16 units (Windows, macOS): a name of 3-byte letters under 255 characters is still over the byte limit;
- the plot id form (snake_case with the letters);
- the label as a name (`file_stem`) and the one-to-one internal token (`ascii_token`, `from_ascii_token`).

Mutation index (each was made once and the named test failed):
  M1 `is_portable_letter` accepts any `isalpha` letter (Greek, Cyrillic, CJK)    -> test_a_letter_of_another_script_is_not_in_the_set
  M2 `fold_key` does not normalise                                                  -> test_ids_that_differ_only_in_capitals_or_in_the_unicode_form_are_one_id
  M3 `ascii_token` writes `_` for a character it does not keep (lossy)             -> test_the_token_is_reversible_and_one_to_one
  M4 `name_length_problem` counts characters only                                   -> test_the_byte_limit_counts_bytes_not_characters
"""
from __future__ import annotations

import itertools
import unicodedata

import pytest

from utils import portable_names as pn

AE, OE, AA, UAE, UOE, UAA = "æøåÆØÅ"
AUML, OUML, UUML, EACUTE = "ä", "ö", "ü", "é"
AA_NFD = unicodedata.normalize("NFD", AA)        # a and the combining ring above
VIET = "ế"                                       # a Latin letter of Latin Extended Additional: 3 bytes in UTF-8


@pytest.mark.parametrize("identifier", ["plot_a", "Table-1", "tr" + OE + "ndelag", "m" + AA + "l", "k" + AE + "r", UAA + "se", "str" + AUML + "ng", "f" + UUML + "r", "caf" + EACUTE, "n" + VIET, "2026_run", "a-b_c"])
def test_the_set_holds_latin_letters_with_accents_digits_underscore_hyphen(identifier):
    assert pn.id_problem(identifier) is None, pn.id_problem(identifier)


@pytest.mark.parametrize("identifier, why", [
    ("a b", "a space"), ("a.b", "a dot"), ("a/b", "a slash"), ("a@b", "the @ of the stored names"), ("a:b", "a colon (Windows)"), ("a\\b", "a backslash"), ("a*b", "a star"),
    ("a\U0001F431", "an emoji"), ("a\tb", "a tab"), ("", "empty"),
])
def test_a_character_outside_the_set_is_refused_in_plain_words(identifier, why):
    problem = pn.id_problem(identifier)
    assert problem is not None, why
    assert ("not portable" in problem) or ("empty" in problem), problem


def test_a_letter_of_another_script_is_not_in_the_set():
    """MUTATION M1 fails here: Greek, Cyrillic and CJK letters are letters but not Latin: the set is Latin letters (D-1286)."""
    for char in ("α", "ж", "漢"):
        assert not pn.is_portable_letter(char), char
        assert pn.id_problem("a" + char) is not None


def test_a_combining_mark_alone_is_not_a_letter_but_the_pair_is_the_same_id_as_the_one_piece_letter():
    assert not pn.is_portable_char("̊")                                # the combining ring alone
    assert pn.id_problem("m" + AA_NFD + "l") is None, "judged in NFC: the pair is the letter"
    assert pn.nfc("m" + AA_NFD + "l") == "m" + AA + "l"
    assert pn.id_problem("q" + "̃") is not None, "a letter with no one-piece form stays a letter and a mark: refused with the character told"


def test_ids_that_differ_only_in_capitals_or_in_the_unicode_form_are_one_id():
    """MUTATION M2 fails here: ids are compared after NFC and without capitals (D-1286), and kept as written."""
    names = ["Ase_" + AA, "ase_" + UAA, "ase_" + AA_NFD, "other", "AE", "ae", "ae_x"]
    names[0] = "Ase_" + AA
    groups = pn.collision_groups(names)
    assert {frozenset(g) for g in groups} == {frozenset({"Ase_" + AA, "ase_" + UAA, "ase_" + AA_NFD}), frozenset({"AE", "ae"})}
    assert pn.fold_key(UAA) == pn.fold_key(AA) == pn.fold_key(AA_NFD)
    assert pn.collision_groups(["a", "a"]) == [], "the same spelling twice is one id twice, not two ids"


def test_letters_that_look_alike_but_are_other_letters_stay_other_ids():
    """No automatic transliteration: aa-ring is not `a`, the slashed o is not `o`, the ligature is not `ae` (the user chooses, D-1177)."""
    assert pn.collision_groups(["a", AA, "o", OE, "ae", AE, "aa"]) == []
    assert len({pn.fold_key(x) for x in ["a", AA, "o", OE, "ae", AE, "aa"]}) == 7


@pytest.mark.parametrize("name", ["CON", "con", "Prn", "AUX", "nul", "COM1", "com9", "LPT3", "lpt1"])
def test_a_windows_reserved_name_is_refused_in_any_capitals(name):
    assert "reserves" in (pn.id_problem(name) or "")


@pytest.mark.parametrize("name", ["COM0", "COM10", "CONSOLE", "con1", "nul_", "LPT"])
def test_names_that_only_look_like_a_reserved_name_pass(name):
    assert pn.id_problem(name) is None


def test_the_byte_limit_counts_bytes_not_characters():
    """MUTATION M4 fails here: 130 letters of 2 bytes are 260 bytes (over the 255 of Linux) while only 130 characters; 85 letters of 3 bytes are 255 bytes... one more is over."""
    assert pn.name_length_problem("a" * 255) is None
    assert pn.name_length_problem("a" * 256) is not None
    assert pn.name_length_problem(OE * 127) is None and pn.name_length_problem(OE * 128) is not None, "a Nordic letter takes 2 bytes: 127 fit, 128 are 256 bytes"
    assert "bytes" in pn.name_length_problem(OE * 128)
    assert pn.name_length_problem(VIET * 85) is None and "bytes" in pn.name_length_problem(VIET * 86), "a letter of Latin Extended Additional takes 3 bytes"
    assert pn.id_problem("a" + OE * 128) is not None, "the id function applies the same limit"


def test_the_length_is_judged_in_nfc_so_the_other_unicode_form_is_not_over_counted():
    assert pn.name_length_problem(AA_NFD * 127) is None, "127 letters are 254 bytes in NFC; in NFD they would be 381 bytes"
    assert pn.utf16_length("a" + "\U0001F431") == 3


def test_a_plot_id_is_snake_case_with_the_letters():
    for good in ("kj" + OE + "nn", "pl" + OE + "tt_" + AA + "r_2", "a", "n" + AUML, "a-b"):
        assert pn.is_snake(good), good
    for bad in ("Plot", "-a", "_a", "1a", "pl" + UOE + "tt", "", None, "a b"):
        assert not pn.is_snake(bad), bad


def test_the_recipe_id_form_starts_with_a_letter_or_a_digit():
    form = pn.IdForm()
    assert form.match("1_test_data_ST22_dummy") and form.match("my-recipe") and form.match(UAA + "r_2026") and form.match("tr" + OE + "ndelag")
    assert not form.match("-x") and not form.match("_x") and not form.match("a b") and not form.match("a" + "\U0001F431") and not form.match("") and not form.match(None) and not form.match("CON")


def test_a_label_becomes_a_file_stem_with_its_letters():
    assert pn.file_stem("Pr" + OE + "ve " + UAA + "se!") == "Pr" + OE + "ve_" + UAA + "se_"
    assert pn.file_stem("m" + AA_NFD + "l") == "m" + AA + "l", "NFC"
    assert pn.file_stem("x" * 100, 40) == "x" * 40
    assert pn.file_stem("con") == "con_" and pn.file_stem("a\U0001F431b") == "a_b"


def test_unique_name_gives_two_names_for_two_names_that_a_file_system_would_merge():
    taken: set[str] = set()
    got = [pn.unique_name(n, taken) for n in ["Ase", "ase", "ase", "Ase", UAA + "se", "other"]]
    assert got == ["Ase", "ase_2", "ase_3", "Ase_4", UAA + "se_5", "other"] or len(set(map(pn.fold_key, got))) == 6
    assert len({pn.fold_key(x) for x in got}) == 6, got


def test_the_token_is_ascii_and_an_ascii_snake_id_is_its_own_token():
    for identifier in ("plot_a", "x1", "multi_resistance", "year_distribution"):
        assert pn.ascii_token(identifier) == identifier
    for identifier in (UAA + "se", "pl" + OE + "tt", "a b", "a-b", "\U0001F431", "", "X", "Xx1X"):
        token = pn.ascii_token(identifier)
        assert token.isascii() and token.isidentifier() or token[0].isdigit(), token
        assert "-" not in token, "Shiny reads a hyphen as the separator of a module"


def test_the_token_is_reversible_and_one_to_one():
    """MUTATION M3 fails here: a capital X must not stay as it is, or the token `XE5X` could be read two ways."""
    samples = ["a", "ase", "x", "X", "XE5X", "xe5x", "a_b", "a-b", "a b", AA, OE, AE, AA + "e", "a" + AA, "n" + VIET, "\U0001F431", "tr" + OE + "ndelag", "", "_", "__", "1", "XX", "x" + "X"]
    tokens = {s: pn.ascii_token(s) for s in samples}
    for s, t in tokens.items():
        assert pn.from_ascii_token(t) == pn.fold_key(s), (s, t)
    for a, b in itertools.combinations(samples, 2):
        if pn.fold_key(a) != pn.fold_key(b):
            assert tokens[a] != tokens[b], (a, b)
    assert pn.ascii_token("Åse") == pn.ascii_token("åse") == pn.ascii_token(unicodedata.normalize("NFD", "åse")), "the same id is the same token"
    assert pn.ascii_token(AA + "se") != pn.ascii_token(OE + "se") != pn.ascii_token(AE + "se"), "two ids that differ only in the letter are two tokens"


def test_the_cased_token_keeps_capitals_and_stays_one_to_one():
    """`keep_case=True` is for ids of two kinds that may differ only by capitals (the nodes of the BLUEPRINT graph); a capital X is the escape mark, so it is written out."""
    tokens = [pn.ascii_token(t, keep_case=True) for t in ("Ab", "ab", "X", "x", "XE5X", AA, AA_NFD, "a b", "a_b")]
    assert tokens[0] != tokens[1] and tokens[2] != tokens[3] and tokens[5] == tokens[6]
    assert len(set(tokens)) == len(tokens) - 1, tokens
    assert pn.ascii_token("amr_Heatmap_1", keep_case=True) == "amr_Heatmap_1"
    assert pn.ascii_token("Ab") == pn.ascii_token("ab") == "ab", "the default token folds capitals"


@pytest.mark.parametrize("identifier", ["-a", "-", "--x", "-1", "-" + OE])
def test_a_leading_hyphen_is_refused_in_plain_words_D_1346(identifier):
    """A command-line tool reads a name that starts with a hyphen as an option: refused for the ids that become file names (table, join, recipe)."""
    for kind in ("table id", "join id", "recipe id"):
        problem = pn.id_problem(identifier, kind=kind)
        assert problem is not None and "starts with a hyphen" in problem and repr(identifier) in problem and "option" in problem, (kind, problem)


@pytest.mark.parametrize("identifier", ["1_test_data_ST22_dummy", "3_test_no_joins", "2026-run", "a-b", "a-", "a_-b", "0"])
def test_a_digit_first_and_a_hyphen_inside_or_at_the_end_stay_allowed_D_1346(identifier):
    assert pn.id_problem(identifier, kind="table id") is None, pn.id_problem(identifier, kind="table id")


def test_a_group_id_may_still_start_with_a_hyphen_it_is_free_text_D_1305():
    assert pn.id_problem("-Quality", kind="group id", free_text=True) is None


def test_the_forms_that_make_an_id_refuse_a_leading_hyphen_with_the_same_words():
    for kind in ("table", "recipe"):
        assert pn.slug_problem("-x", kind), kind
    assert "starts with a hyphen" in pn.slug_problem("-x", "table")
    assert pn.slug_problem("1_x", "table") is None and pn.slug_problem("1_x", "recipe") is None
