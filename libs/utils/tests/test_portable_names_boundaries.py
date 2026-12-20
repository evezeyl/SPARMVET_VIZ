"""Edges of `utils.portable_names`: exact limits, exact wording of refusals, what each function returns for empty input."""
import pytest

from utils import portable_names as pn

OE = "\u00f8"
AA = "\u00e5"
VIET = "\u1ebf"       # 3 bytes in UTF-8, 1 UTF-16 unit
CAT = "\U0001F431"    # 4 bytes in UTF-8, 2 UTF-16 units


def test_the_constants():
    assert pn.MAX_NAME_BYTES == 255 and pn.MAX_NAME_UTF16 == 255
    assert pn.WINDOWS_RESERVED == frozenset({"CON", "PRN", "AUX", "NUL", *[f"COM{n}" for n in range(1, 10)], *[f"LPT{n}" for n in range(1, 10)]})


@pytest.mark.parametrize("name", ["COM0", "COM10", "LPT0", "CONX", "XCON", "COM", "NULL"])
def test_names_next_to_the_reserved_ones_are_not_reserved(name):
    assert pn.id_problem(name) is None


@pytest.mark.parametrize("name", ["CON", "con", "Prn", "AUX", "nul", "COM1", "com9", "LPT1", "lpt9"])
def test_reserved_names_in_any_capitals_are_refused_with_the_device_sentence(name):
    assert pn.id_problem(name) == f"the id {name!r} is a name that Windows reserves for a device (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9)"


def test_id_problem_empty_and_not_text():
    for bad in ("", None, 5, ["a"], b"a"):
        assert pn.id_problem(bad) == "the id is empty or is not text"
    assert pn.id_problem("", kind="plot id") == "the plot id is empty or is not text"


def test_id_problem_single_characters_at_the_set_edges():
    for ok in ("a", "Z", "0", "9", "_", "a-", "a_", "a-1"):
        assert pn.id_problem(ok) is None, ok
    for bad in (" ", ".", "a b", "a.b", "a/b", "@", CAT, "\u03b1", "\u0430", "a\u030a" + "\u0301" + "!"):
        assert pn.id_problem(bad) is not None, bad


def test_id_problem_lists_each_odd_character_once_and_at_most_four():
    msg = pn.id_problem("a b.c b.d@e#f")
    assert msg.count("(U+0020)") == 1
    assert "' ' (U+0020), '.' (U+002E), '@' (U+0040), '#' (U+0023)" in msg
    assert "U+0021" not in msg
    assert msg.startswith("the id 'a b.c b.d@e#f' holds a character that is not portable: ")


def test_a_leading_hyphen_is_refused_and_an_inner_or_trailing_hyphen_is_not():
    msg = pn.id_problem("-x")
    assert msg is not None and msg.startswith("the id '-x' starts with a hyphen")
    assert pn.id_problem("-").startswith("the id '-' starts with a hyphen")
    assert pn.id_problem("x-") is None and pn.id_problem("x-y") is None
    assert pn.id_problem("1x") is None


def test_the_leading_hyphen_rule_is_not_applied_to_free_text():
    assert pn.id_problem("-x", free_text=True) is None


def test_name_length_edges_by_bytes():
    assert pn.name_length_problem("") is None
    assert pn.name_length_problem("a" * 255) is None
    assert pn.name_length_problem("a" * 256) == ("the name is 256 bytes long in UTF-8 (256 characters), and a Linux file name stops at 255 bytes "
                                                 "(a letter such as the Nordic ones takes 2 bytes)")
    assert pn.name_length_problem(OE * 127 + "a") is None
    assert pn.name_length_problem(OE * 127 + "aa").startswith("the name is 256 bytes long in UTF-8 (129 characters)")
    assert pn.name_length_problem(VIET * 85) is None
    assert pn.name_length_problem(VIET * 85 + "a") .startswith("the name is 256 bytes")


def test_name_length_edge_by_utf16_units_is_reachable_with_the_byte_limit_ok():
    # a cat is 4 bytes and 2 units: bytes (4n) always exceed units (2n) first, so the units sentence needs units > 255 with bytes <= 255: impossible; pin that the bytes sentence wins
    msg = pn.name_length_problem(CAT * 64)
    assert msg is not None and msg.startswith("the name is 256 bytes long")
    assert pn.name_length_problem(CAT * 63 + "a") is None


def test_utf16_length_counts_outside_the_bmp_twice():
    assert pn.utf16_length("") == 0
    assert pn.utf16_length("ab") == 2
    assert pn.utf16_length(CAT) == 2
    assert pn.utf16_length(VIET) == 1


def test_id_problem_adds_the_length_sentence_after_the_id():
    msg = pn.id_problem("a" * 256, kind="recipe id")
    assert msg.startswith("the recipe id '" + "a" * 256 + "': the name is 256 bytes long in UTF-8")
    assert pn.id_problem("a" * 255) is None


def test_free_text_group_ids_allow_what_ids_refuse_and_refuse_the_forbidden():
    for ok in ("Quality Control", "Cat " + CAT, "gruppe " + OE, "a.b", ".a", " a", "a,b"):
        assert pn.id_problem(ok, free_text=True) is None, ok
    for bad in ("a<b", "a>b", "a:b", 'a"b', "a/b", "a\\b", "a|b", "a?b", "a*b", "a\tb", "a\nb", "a\x00b", "a ", "a.", " ", "."):
        assert pn.id_problem(bad, free_text=True) is not None, repr(bad)
    assert pn.id_problem("CON", free_text=True).endswith("COM1 to COM9, LPT1 to LPT9)")
    assert pn.id_problem("a" * 256, free_text=True) is not None
    assert pn.id_problem("a" * 255, free_text=True) is None


def test_free_text_sentence_names_the_character_and_ends_the_rule_text():
    msg = pn.id_problem("a|b", kind="group id", free_text=True)
    assert msg == ("the group id 'a|b' holds a character that a file name cannot hold on every system: '|' (U+007C); "
                   "a control character, one of < > : \" / \\ | ? * and a space or dot at the end are refused")
    assert pn.id_problem("ab ", kind="group id", free_text=True).count("' ' (U+0020)") == 1


def test_is_portable_letter_and_char_for_edges():
    assert pn.is_portable_letter("a") and pn.is_portable_letter(OE) and pn.is_portable_letter("\u00c5")
    assert not pn.is_portable_letter("") and not pn.is_portable_letter("ab") and not pn.is_portable_letter("1")
    assert not pn.is_portable_letter("\u03b1") and not pn.is_portable_letter("\u030a") and not pn.is_portable_letter("_")
    assert pn.is_portable_char("_") and pn.is_portable_char("-") and pn.is_portable_char("0") and pn.is_portable_char("9")
    assert not pn.is_portable_char(" ") and not pn.is_portable_char(".") and not pn.is_portable_char("\u0660")


def test_is_snake_edges():
    assert pn.is_snake("a") and pn.is_snake("a-1_b")
    for bad in ("A", "aB", "a B", "-a", "1a", "_a", "", None, 3):
        assert not pn.is_snake(bad), bad


def test_idform_edges():
    form = pn.IdForm()
    assert form.match("a") and form.match("A") and form.match("0") and form.match("9x")
    assert not form.match("_a") and not form.match("-a") and not form.match("") and not form.match(None) and not form.match("COM1")
    assert not form.match("a" * 256) and form.match("a" * 255)


def test_nfc_and_fold_key_of_empty_and_mixed():
    assert pn.nfc("") == "" and pn.fold_key("") == ""
    assert pn.fold_key("A\u030aSE") == AA + "se"
    assert pn.fold_key("I") == "i"


def test_collision_groups_order_spellings_and_exact_repeats():
    assert pn.collision_groups([]) == []
    assert pn.collision_groups(["a"]) == []
    assert pn.collision_groups(["a", "a"]) == []
    assert pn.collision_groups(["B", "a", "A", "b", "A", "c"]) == [("B", "b"), ("a", "A")]
    assert pn.collision_groups(["a", "A", "a"]) == [("a", "A")]
    assert pn.collision_groups([AA, "a\u030a"]) == [(AA, "a\u030a")]


def test_file_stem_edges():
    assert pn.file_stem("") == ""
    assert pn.file_stem("abc", 0) == ""
    assert pn.file_stem("abc", 3) == "abc" and pn.file_stem("abc", 2) == "ab"
    assert pn.file_stem("a b-c_d") == "a_b-c_d"
    assert pn.file_stem("a.b") == "a_b"
    for reserved in ("CON", "con", "Com1", "lpt9", "NUL"):
        assert pn.file_stem(reserved) == reserved + "_"
    assert pn.file_stem("COM0") == "COM0"
    assert pn.file_stem("console") == "console"
    assert pn.file_stem("con.") == "con_"          # the dot becomes `_` first, so the stem is `con_`, not reserved again
    assert pn.file_stem("conx", 3) == "con_"       # reserved after the cut


def test_unique_name_edges():
    taken: set[str] = set()
    assert pn.unique_name("a", taken) == "a" and taken == {"a"}
    assert pn.unique_name("A", taken) == "A_2" and taken == {"a", "a_2"}
    assert pn.unique_name("a_2", taken) == "a_2_2"
    assert pn.unique_name("b", {"x"}) == "b"
    assert pn.unique_name("", set()) == ""


def test_ascii_token_edges():
    assert pn.ascii_token("") == "XX" and pn.from_ascii_token("XX") == ""
    assert pn.ascii_token("X") == "x"
    assert pn.ascii_token(" ") == "X20X" and pn.ascii_token("-") == "X2DX" and pn.ascii_token(AA) == "XE5X"
    assert pn.ascii_token(CAT) == "X1F431X"
    assert pn.ascii_token("Ab_9") == "ab_9"


def test_ascii_token_keep_case_keeps_capitals_except_x():
    assert pn.ascii_token("QA_Table", keep_case=True) == "QA_Table"
    assert pn.ascii_token("X", keep_case=True) == "X58X"
    assert pn.ascii_token("x", keep_case=True) == "x"
    assert pn.ascii_token("Y", keep_case=True) == "Y" and pn.ascii_token("Z", keep_case=True) == "Z" and pn.ascii_token("W", keep_case=True) == "W"
    assert pn.ascii_token("\u00c5", keep_case=True) == "XC5X"
    assert pn.ascii_token("", keep_case=True) == "XX"
    assert pn.ascii_token("QA_Table") == "qa_table"


def test_from_ascii_token_reads_the_escape_and_plain_parts():
    assert pn.from_ascii_token("") == ""
    assert pn.from_ascii_token("aXE5Xb") == "a" + AA + "b"
    assert pn.from_ascii_token("X1F431X") == CAT
    assert pn.from_ascii_token("X2DXa") == "-a"


def test_slug_problem_kinds_and_empty_text():
    for kind in ("recipe", "plot", "group", "table", "join"):
        for empty in ("", "  ", None, 4):
            msg = pn.slug_problem(empty, kind)
            assert msg is not None and msg.endswith(": it is empty."), (kind, empty)
    assert pn.slug_problem("", "plot").startswith("The plot ID is snake_case (hyphens allowed)")
    assert pn.slug_problem("", "table").startswith("The ID may hold Latin letters")


def test_slug_problem_accepts_and_refuses_per_kind():
    assert pn.slug_problem("my-recipe", "recipe") is None and pn.slug_problem("1abc", "recipe") is None
    assert pn.slug_problem("_abc", "recipe").endswith("it starts with a letter or a digit: it does not start with a letter or a digit")
    assert pn.slug_problem("a b", "recipe") is not None
    assert pn.slug_problem("plot_a", "plot") is None and pn.slug_problem("plot-a", "plot") is None
    assert pn.slug_problem("Plot", "plot").endswith("a plot id starts with a letter and has small letters only (no space, no capitals).")
    assert pn.slug_problem("1plot", "plot") is not None
    assert pn.slug_problem("CON".lower(), "plot").endswith("COM1 to COM9, LPT1 to LPT9)")
    assert pn.slug_problem("Table_A", "table") is None and pn.slug_problem("Table_A", "join") is None
    assert pn.slug_problem("a b", "table").startswith("The ID may hold Latin letters")
    assert pn.slug_problem("Quality Control", "group") is None
    assert pn.slug_problem("a/b", "group").startswith("A group ID is free text")
    assert pn.slug_problem("a" * 256, "table").startswith("The ID may hold Latin letters (the Nordic ones too), digits, underscores and hyphens, and nothing else: the table id 'aaa")


@pytest.mark.xfail(strict=True, reason="is_portable_char('') is True: the empty text is `in` the string '_-' (portable_names.py line 54); an empty text is not a character")
def test_the_empty_text_is_not_a_portable_character():
    assert pn.is_portable_char("") is False


def test_a_fifth_different_odd_character_is_not_listed():
    """The sentence of `id_problem` shows at most four of the characters that are not portable (the id is shown whole beside them)."""
    msg = pn.id_problem("a b.c@d#e!f")
    assert "' ' (U+0020), '.' (U+002E), '@' (U+0040), '#' (U+0023); an id may hold" in msg
    assert "U+0021" not in msg.split("; an id may hold")[0].split("not portable: ")[1]


def test_fold_key_puts_the_lower_case_text_in_nfc_again():
    """D-1286 (module docstring): ids that differ only in capitals or in the Unicode form are one id. Lower-casing a capital J with a combining caron
    gives a j with the caron, which has a one-piece form: the key must be that one-piece letter, as for the id written as one piece."""
    assert pn.fold_key("J\u030c") == "\u01f0"
    assert pn.collision_groups(["J\u030c", "\u01f0"]) == [("J\u030c", "\u01f0")]


def test_a_letter_of_a_script_whose_name_starts_with_l_is_not_a_latin_letter():
    """Docstring of `is_portable_letter`: Latin letters only. Lao and Lisu letters are letters, and their Unicode names start with L, but not with LATIN."""
    assert not pn.is_portable_letter("\u0e81") and not pn.is_portable_letter("\ua4d0")
    assert pn.id_problem("a\u0e81") is not None


def test_a_symbol_with_latin_in_its_name_is_not_a_letter():
    """Docstring of `is_portable_letter`: a symbol is not a letter. The Latin cross has LATIN in its Unicode name and is not a letter."""
    assert not pn.is_portable_letter("\u271d")
    assert pn.id_problem("a\u271d") is not None
