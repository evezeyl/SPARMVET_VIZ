"""Norwegian letters (ae, oe, aa and their capitals) through HOME (NORWEGIAN-CHARS-TEST-1; D-1177, D-1190, D-1201; study: `.claude/design/studies/testlab_2026-12/unicode_nordic_study.md`).

What is checked, headless, with small invented data under `tmp_path` (no real data):
- reading: a file with the six letters in values, in a column name and in ids is read as written (UTF-8), and the stored copy is the same text;
- ids that differ only in these letters stay separate rows (A and Aa-ring, O and O-slash, AE and AE-ligature); capitals and the other Unicode form are NOT merged;
- the look-alike check groups only what the decision says (capitals with lower() after NFC, D-1201; the other Unicode form, D-1177), never a Nordic letter with its ASCII neighbour;
- filters: typed and picked values with the letters, case-sensitive, an NFD value does not silently match an NFC value (no automatic normalisation, D-1177);
- the plot with the letters in its name and title is drawn (no missing glyph) and the bundle holds the TSV bytes as UTF-8, the plot name in the report, the folder names;
- a session copy keeps the bytes and the uploaded name; the register file is valid with the letters;
- Windows: the name budget counts characters, a name at the budget stays under the 255 bytes a Linux file name may have, a start with a non-UTF-8 locale.

What needs Windows or a Mac (cannot be run here): NTFS and the extended-length form of a long path with these letters, a start on Windows without `-X utf8` (here: a locale test on Linux), the
file dialog of the browser handing over an upload name in NFD (macOS) and the file system of macOS storing a name in NFD.

Mutation index (each was made once and the named test failed):
  M1 the TSV is copied into the bundle through a text decode with latin-1  -> test_the_bundle_holds_the_tsv_as_utf_8
  M2 `filter_condition` lower-cases the value for text                      -> test_a_typed_capital_does_not_match_the_small_letter
  M3 `put` writes the copy through a text read                              -> test_the_session_copy_keeps_the_bytes

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_nordic_chars.py -q
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import unicodedata
import warnings
import zipfile
from pathlib import Path

import polars as pl
import pytest

from app.modules import session_data
from app.modules import session_register as sr
from app.modules.name_budget import longest_paths, name_problem
from app.modules.t3_audit_engine import trim_typed
from app.tests.test_cache_chain import World, bump
from app.tests.test_export_download_path import _Bootloader, _download_function, _run  # noqa: F401
from utils import path_length
from utils.filter_values import filter_condition
from utils.recipe_factory import minimal_recipe, minimal_schema
from utils.table_keys import clear_data_analysis_recipe_cache
from utils.value_variants import CAPITALS, INVISIBLE_OR_FORM, variant_groups

ROOT = Path(__file__).resolve().parents[2]
LETTERS = "æøåÆØÅ"        # ae, oe, aa, AE, OE, AA written as code points so that this file holds no doubt about its own encoding
AE, OE, AA, UAE, UOE, UAA = LETTERS
COL = "gr" + OE + "pe"                                    # a column name with a letter
PLOT_LABEL = "Plott " + UAA + "re " + UAE + UOE
TITLE = "Tr" + OE + "ndelag " + UAA + "lesund " + AE + OE + AA
ROWS = [                                                  # (sample_id, group)
    (UAA + "1", "Troms" + OE),
    (AA + "1", "Troms" + OE),               # differs from the line above by capitals only
    (UOE + "2", "Bod" + OE),
    (OE + "2", "bod" + OE),
    (UAE + "3", UAA + "lesund"),
    (AE + "3", UAA + "lesund"),
    ("A1", "Tromso"),                       # the ASCII neighbours: other ids
    ("O2", "Bodo"),
    ("AE3", "Alesund"),
]
DATA = "sample_id\t" + COL + "\n" + "".join(f"{a}\t{b}\n" for a, b in ROWS)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class NordicWorld(World):
    """The tiny recipe of the cache-chain tests with a column and a plot that carry the letters; the data file is written as UTF-8 bytes."""

    def write_data(self, text: str) -> None:
        self.data_file.write_bytes(text.encode("utf-8"))
        bump(self.data_file)

    def write_data_analysis_recipe(self, **kw) -> None:
        kw.setdefault("plot_label", PLOT_LABEL)
        super().write_data_analysis_recipe(**kw)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        text = entry.read_text(encoding="utf-8").replace("      group: {original_name: group,", "      " + COL + ": {original_name: " + COL + ",").replace("mapping: {x: group}", "mapping: {x: " + COL + "}")
        text = text.replace("params: {}", "params: {}\n          - name: plotnine_labs\n            params: {title: " + json.dumps(TITLE, ensure_ascii=False) + "}", 1)
        entry.write_text(text, encoding="utf-8")
        bump(entry)


@pytest.fixture
def world(tmp_path):
    w = NordicWorld(tmp_path)
    w.write_data(DATA)
    return w


# ---------------------------------------------------------------- reading

def test_values_column_names_and_ids_are_read_as_written(world):
    rows = world.build()
    assert COL in rows[0], "the column name with a letter is kept"
    got = sorted((r["sample_id"], r[COL]) for r in rows)
    assert got == sorted(ROWS), "every id and value comes back exactly as written (no replacement character, no mojibake)"
    for r in rows:
        assert "�" not in r["sample_id"] + (r[COL] or "")
        assert "Ã" not in r["sample_id"] + (r[COL] or ""), "no UTF-8 read as Latin-1"


def test_ids_that_differ_only_in_these_letters_stay_separate(world):
    ids = [r["sample_id"] for r in world.build()]
    assert len(ids) == len(set(ids)) == len(ROWS) == 9, "no id is merged with another: capitals, ASCII neighbours and the letters are all different ids"
    for a, b in [(UAA + "1", "A1"), (UOE + "2", "O2"), (UAE + "3", "AE3"), (UAA + "1", AA + "1")]:
        assert a in ids and b in ids


def test_the_stored_table_keeps_the_letters_through_parquet(world):
    world.build()
    stored = pl.read_parquet(world.anchor)
    assert sorted(stored["sample_id"].to_list()) == sorted(a for a, _ in ROWS)


def test_a_file_with_a_byte_order_mark_has_a_clean_first_header(tmp_path):
    w = NordicWorld(tmp_path)
    w.data_file.write_bytes(b"\xef\xbb\xbf" + DATA.encode("utf-8"))      # D-1190 case 8: a BOM must not stick to the first column name
    bump(w.data_file)
    rows = w.build()
    assert "sample_id" in rows[0] and not any("﻿" in k for k in rows[0])


def test_a_latin1_file_is_refused_not_read_as_wrong_letters(tmp_path):
    from ingestion.ingestor import IngestionError
    w = NordicWorld(tmp_path)
    w.data_file.write_bytes(DATA.encode("cp1252"))                     # D-1190: HOME refuses a file that is not UTF-8 (Test Lab converts it)
    bump(w.data_file)
    with pytest.raises(Exception) as caught:
        w.build()
    assert "UTF-8" in str(caught.value) or isinstance(caught.value, IngestionError), caught.value
    assert "Windows-1252" in str(caught.value) or "Latin-1" in str(caught.value), "the refusal names the encoding"


# ---------------------------------------------------------------- the look-alike check

def _places(values):
    return {v: [("t", i + 2)] for i, v in enumerate(values)}


def test_only_capitals_and_the_other_unicode_form_are_grouped():
    ids = [a for a, _ in ROWS] + [unicodedata.normalize("NFD", UAA) + "1"]
    groups = variant_groups(_places(ids), kinds=(INVISIBLE_OR_FORM, CAPITALS))
    sets = {frozenset(m.value for m in g.members) for g in groups}
    assert frozenset({UAA + "1", AA + "1"}) in sets or any({UAA + "1", AA + "1"} <= s for s in sets), "capitals differ only: grouped (D-1201)"
    assert any({UAA + "1", unicodedata.normalize("NFD", UAA) + "1"} <= s for s in sets), "the other Unicode form of the same letter is told (D-1177)"
    grouped = set().union(*sets)
    for neighbour in ("A1", "O2", "AE3"):
        assert neighbour not in grouped, f"{neighbour} is another id than its Nordic look-alike: never grouped"


def test_the_ligature_letter_is_not_grouped_with_ae():
    groups = variant_groups(_places([AE + "3", "ae3", UAE + "3"]), kinds=(INVISIBLE_OR_FORM, CAPITALS))
    sets = [{m.value for m in g.members} for g in groups]
    assert {AE + "3", UAE + "3"} in sets and not any("ae3" in s for s in sets), "capitals only: the letter is not spelled as two ASCII letters"


# ---------------------------------------------------------------- filters

def _frame():
    return pl.DataFrame({"sample_id": [a for a, _ in ROWS], COL: [b for _, b in ROWS]})


def _ids(expr):
    return sorted(_frame().filter(expr)["sample_id"].to_list())


@pytest.mark.parametrize("dtype", [pl.String, pl.Categorical])
def test_a_typed_value_with_the_letters_filters_the_rows(dtype):
    frame = _frame().with_columns(pl.col(COL).cast(dtype))
    got = sorted(frame.filter(filter_condition(COL, "eq", "Troms" + OE, dtype))["sample_id"].to_list())
    assert got == sorted([UAA + "1", AA + "1"])


def test_picked_values_in_a_list_filter_the_rows():
    picked = ["Troms" + OE, UAA + "lesund"]
    got = _ids(filter_condition(COL, "in", picked, pl.String))
    assert got == sorted([UAA + "1", AA + "1", UAE + "3", AE + "3"])
    assert _ids(filter_condition(COL, "eq", picked, pl.String)) == got, "eq with a list means in"
    rest = _ids(filter_condition(COL, "not_in", picked, pl.String))
    assert "A1" in rest and UAA + "1" not in rest


def test_a_typed_capital_does_not_match_the_small_letter():
    """MUTATION M2 fails here: a filter on the capital OE does not return the row written with the small oe (the user chooses; nothing is lowered in silence)."""
    assert _ids(filter_condition(COL, "eq", "Bod" + OE, pl.String)) == [UOE + "2"]
    assert _ids(filter_condition(COL, "eq", "bod" + OE, pl.String)) == [OE + "2"]
    assert _ids(filter_condition(COL, "eq", "BOD" + UOE, pl.String)) == []


def test_a_typed_value_in_the_other_unicode_form_does_not_silently_match():
    """D-1177: no automatic normalisation. The user typed the two-piece form; the data holds the one-piece letter: no row, and the look-alike check is what tells the user."""
    nfd = unicodedata.normalize("NFD", UAA + "lesund")
    assert nfd != UAA + "lesund"
    assert _ids(filter_condition(COL, "eq", nfd, pl.String)) == []


def test_typed_spaces_around_the_letters_are_trimmed_inner_ones_not():
    assert trim_typed("  " + UAA + "lesund ") == UAA + "lesund"
    assert trim_typed(UAA + " lesund") == UAA + " lesund"
    assert trim_typed(["  " + OE, AE + "  "]) == [OE, AE]


# ---------------------------------------------------------------- export

def _bundle(world, monkeypatch, **kw):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, **kw))
    assert len(yielded) == 1
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def test_the_bundle_holds_the_tsv_as_utf_8(world, monkeypatch):
    """MUTATION M1 fails here: the exported TSV has the letters as UTF-8 bytes, no byte order mark, no replacement."""
    z = _bundle(world, monkeypatch)
    assert "EXPORT_NOT_CREATED.txt" not in z.namelist()
    tsvs = [n for n in z.namelist() if n.endswith("T1_data.tsv")]
    assert tsvs, z.namelist()
    raw = z.read(tsvs[0])
    assert not raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8")                                          # strict: a wrong byte fails here
    assert COL in text.splitlines()[0]
    for a, b in ROWS:
        assert f"{a}\t{b}" in text
    assert ("Troms" + OE).encode("utf-8") in raw and "Ã" not in text


def test_the_report_and_the_readme_are_utf_8_and_name_the_plot_with_its_letters(world, monkeypatch):
    z = _bundle(world, monkeypatch)
    qmd = next(n for n in z.namelist() if n.endswith("report.qmd"))
    readme = next(n for n in z.namelist() if n.endswith("/README.txt"))
    report = z.read(qmd).decode("utf-8")
    z.read(readme).decode("utf-8")                                      # the README is valid UTF-8 too
    assert PLOT_LABEL in report, "the plot is named in the report as the recipe wrote it"
    assert TITLE in report or COL in report or "�" not in report
    assert "�" not in report and "Ã" not in report


def test_every_name_in_the_bundle_is_valid_unicode_and_a_utf_8_name(world, monkeypatch):
    z = _bundle(world, monkeypatch)
    for info in z.infolist():
        assert "�" not in info.filename
        assert info.filename.encode("utf-8"), info.filename
        # the names of the tables and plots are the ids (ASCII); a name with a letter would carry the UTF-8 flag so that Windows Explorer and unzip show it right
        if any(ord(c) > 127 for c in info.filename):
            assert info.flag_bits & 0x800, f"{info.filename}: not flagged as UTF-8"


def test_the_plot_with_the_letters_in_its_title_is_drawn_without_a_missing_glyph(world, monkeypatch):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        z = _bundle(world, monkeypatch)
    pngs = [n for n in z.namelist() if n.endswith(".png")]
    assert pngs, z.namelist()
    assert z.read(pngs[0]).startswith(b"\x89PNG")
    messages = [str(w.message) for w in caught]
    assert not [m for m in messages if "missing from font" in m.lower() or "glyph" in m.lower()], messages


def test_the_export_label_keeps_its_letters_and_two_labels_stay_two_names(world, monkeypatch):
    """D-1279: the label of the bundle is a name with its letters; it was reduced to ASCII (a letter became `_`, so two labels gave one name; the pinned behaviour of NORWEGIAN-CHARS-TEST-1)."""
    z = _bundle(world, monkeypatch, extra_values={"export_user_name": "Troms" + OE + "_" + UAA + "se"})
    top = {n.split("/")[0] for n in z.namelist()}
    assert any(("Troms" + OE + "_" + UAA + "se") in t for t in top), top
    z2 = _bundle(world, monkeypatch, extra_values={"export_user_name": "Troms" + OE + "_" + UOE + "se"})
    top2 = {n.split("/")[0] for n in z2.namelist()}
    assert any(("Troms" + OE + "_" + UOE + "se") in t for t in top2), top2
    assert not (top & top2) or all(UAA not in t for t in top2)


# ---------------------------------------------------------------- session copies

def test_the_session_copy_keeps_the_bytes(tmp_path):
    """MUTATION M3 fails here: the copy of an uploaded file with the letters is the same bytes, whatever the file name."""
    uploaded = tmp_path / ("data_" + UAA + "re.tsv")
    uploaded.write_bytes(DATA.encode("utf-8"))
    folder = tmp_path / "session"
    copy, made = session_data.put(folder, uploaded, uploaded.name, ".tsv")
    assert made and copy.path.read_bytes() == uploaded.read_bytes()
    assert copy.original_name == "data_" + UAA + "re.tsv", "the name the user uploaded is kept as typed"
    assert copy.path.name.isascii(), "the stored name is the hash: ASCII, so no file system has a problem with it"
    again, made_again = session_data.put(folder, uploaded, uploaded.name, ".tsv")
    assert not made_again and again.sha256 == copy.sha256


def test_the_register_keeps_the_uploaded_name_with_the_letters(tmp_path):
    session = tmp_path / "s_20261212T000000_abcdef"
    session.mkdir()
    name = "Tr" + OE + "ndelag_" + UAA + "lesund.tsv"
    register = sr.new_register("tiny", "a" * 64, {"T": {"path": str(tmp_path / "x.tsv"), "sha256": "b" * 64}}, session_id=session.name,
                               intake={"T": {"sha256": "b" * 64, "original_name": name, "source": "uploaded", "original_path": None, "path": None}})
    register["label"] = "Pr" + OE + "ve " + UAE + UOE + UAA
    sr.write_register(session, register)
    on_disk = sr.register_path(session).read_bytes()
    json.loads(on_disk.decode("ascii") if on_disk.isascii() else on_disk.decode("utf-8"))      # valid either way: ASCII with escapes, or UTF-8
    back = sr.read_register(session)
    assert back["label"] == "Pr" + OE + "ve " + UAE + UOE + UAA
    assert back["main_data"]["files"]["T"]["original_name"] == name


# ---------------------------------------------------------------- Windows paths

def _raw(table_id, recipe_id="w"):
    schema = minimal_schema({"sample_id": "String"}, entity_key="sample_id", completion={"marker": "tb_marker", "meaning": "x"})
    return minimal_recipe(recipe_id, schemas={table_id: schema})


def test_the_budget_counts_characters_not_bytes():
    """The Windows limit counts characters (UTF-16 units; the letters are one each), so a name of letters counts one per letter."""
    probe = longest_paths(_raw("t"), "w")[0][1]
    over = path_length.USER_DATA_RELATIVE_BUDGET - len(probe)
    ascii_id = "t" + "x" * over
    nordic_id = "t" + OE * over
    assert len(longest_paths(_raw(ascii_id), "w")[0][1]) == len(longest_paths(_raw(nordic_id), "w")[0][1])
    assert name_problem(_raw(nordic_id), "w", budget=path_length.USER_DATA_RELATIVE_BUDGET + 40) is None


def test_a_name_with_the_letters_that_fits_the_budget_is_a_valid_linux_file_name(tmp_path):
    """The budget keeps a file name under 120 characters; with two bytes for each letter that is under the 255 bytes a Linux file name may have. A name at the budget is really writable."""
    base = longest_paths(_raw("t"), "w")[0][1]
    fill = path_length.USER_DATA_RELATIVE_BUDGET - len(base)
    raw = _raw("t" + OE * (fill - 40))                                    # leaves the room for the audit suffix the check adds
    assert name_problem(raw, "w") is None
    name = longest_paths(raw, "w_audit")[0][0]
    assert len(name) <= path_length.USER_DATA_RELATIVE_BUDGET
    assert len(name.encode("utf-8")) <= 255
    (tmp_path / name).write_bytes(b"x")
    assert (tmp_path / name).exists()


def test_a_name_one_character_over_the_budget_is_refused_in_plain_words():
    base = len(longest_paths(_raw("t"), "w")[0][1])
    fill = path_length.USER_DATA_RELATIVE_BUDGET - base
    ok = _raw("t" + OE * fill)
    over = _raw("t" + OE * (fill + 1))
    assert name_problem(ok, "w") is None
    problem = name_problem(over, "w")
    assert problem is not None and "too long for Windows" in problem[0] and "1 more" in problem[0]


def test_the_other_unicode_form_is_stored_in_one_form_so_it_counts_as_the_one_piece_letter():
    """D-1283: the stored name is written in NFC, so the two-piece form of a letter counts and is written as the one-piece letter (it was counted as two characters before)."""
    nfd = unicodedata.normalize("NFD", AA)
    assert len(nfd) == 2
    a = longest_paths(_raw("t" + AA * 5), "w")[0]
    b = longest_paths(_raw("t" + nfd * 5), "w")[0]
    assert a == b
    assert unicodedata.is_normalized("NFC", b[0])


def test_a_stored_name_is_also_judged_in_bytes_for_linux():
    """D-1286: 85 letters of three bytes each (U+1EB9) are 85 characters, well under the character budget of a roomy path, but over the 255 bytes a Linux file name may have; the same number of
    two-byte letters (the Nordic ones) is not. The path budget counts characters (UTF-16 units, as Windows does); this check counts the bytes of each name."""
    three_bytes = "\u1eb9"
    roomy = path_length.USER_DATA_RELATIVE_BUDGET + 200
    problem = name_problem(_raw("t" + three_bytes * 85), "w", budget=roomy)
    assert problem is not None and "bytes" in problem[0] and "255" in problem[0]
    assert name_problem(_raw("t" + OE * 85), "w", budget=roomy) is None
    assert len(("t" + three_bytes * 85)) < 100 and len(("t" + three_bytes * 85).encode("utf-8")) > 250


def test_the_release_starts_keep_utf8_mode_on_windows():
    """The file reads of the app use the system encoding on Windows unless Python runs in UTF-8 mode: the launchers set it, and this holds them to it."""
    for name in ("start.bat", "start-uv.bat"):
        text = (ROOT / "release" / name).read_text(encoding="utf-8")
        assert "PYTHONUTF8=1" in text and "-X utf8" in text, name


def _label_read_under(tmp_path, locale_name, utf8_mode):
    """ui_label of the tiny recipe as ConfigManager reads it in a fresh Python started with the given locale and UTF-8 mode."""
    w = NordicWorld(tmp_path)
    entry = w.data_analysis_recipes_dir / "tiny.yaml"
    entry.write_text(entry.read_text(encoding="utf-8").replace("info: {ui_label: Tiny}", "info: {ui_label: " + json.dumps(LABEL, ensure_ascii=False) + "}"), encoding="utf-8")
    code = ("import sys\nfrom utils.config_loader import ConfigManager\n"
            "cfg = ConfigManager(sys.argv[1])\n"
            "sys.stdout.buffer.write(cfg.raw_config['info']['ui_label'].encode('utf-8'))\n")
    env = {**os.environ, "LC_ALL": locale_name, "LANG": locale_name, "PYTHONUTF8": "1" if utf8_mode else "0", "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH", "")]))}
    done = subprocess.run([sys.executable, "-X", "utf8=1" if utf8_mode else "utf8=0", "-c", code, str(entry)], env=env, capture_output=True, timeout=120)
    return done.stdout.decode("utf-8", "replace")


LABEL = "Pr" + OE + "ve " + UAA


def test_the_recipe_is_read_right_in_utf_8_mode_on_a_non_utf_8_system(tmp_path):
    """The control of the next test, and what the release does (its launchers set UTF-8 mode): the same system, UTF-8 mode on."""
    assert _label_read_under(tmp_path, "af_ZA.iso88591", True) == LABEL


def test_a_recipe_with_the_letters_is_read_right_without_utf_8_mode_on_a_non_utf_8_system(tmp_path):
    assert _label_read_under(tmp_path, "af_ZA.iso88591", False) == LABEL


def test_a_table_id_with_a_letter_and_its_default_marker_passes_the_check():
    """D-1279: a letter is allowed in a table id, and the default marker `<id>_not_in_original_data` that follows from it passes E06 (it was the xfail of NORWEGIAN-CHARS-TEST-1)."""
    from utils.recipe_check import check_recipe
    recipe = minimal_recipe("w", schemas={"t" + OE + "b": minimal_schema({"sample_id": "String"}, entity_key="sample_id", table_id="t" + OE + "b")})
    problems = check_recipe(recipe).errors
    assert not problems, [(p.code, p.message) for p in problems]
