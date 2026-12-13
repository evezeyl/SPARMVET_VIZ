"""D-1279, D-1283, D-1286: the portable-name rules are wired into the places that make a name from an id.

Each test names the place it holds: the stored name of a table (NFC), the recipe discovery of the Bootloader (NFC, two files that are one id), the copy of an export (letters kept), the node id of a
lineage diagram and the browser id of HOME (one to one, ASCII, an ASCII id unchanged), and the encoding that the browser gets for a download name (the framework's RFC 5987 header).

What this file cannot show on Linux: a Windows file system (NTFS, `MAX_PATH`, the old zip tools) and a macOS file system (which stores the other Unicode form): they are listed in the report of the task.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_portable_names_wiring.py -q
MUTATION index (break the code once, see the named test fail): W1 `stored_stem` without `nfc` -> the stored-name test; W2 the Bootloader without the collision guard -> the discovery test;
W3 `write_export_copy` replaces the letters with `_` -> the copy test; W4 `_bid` returns the id unchanged -> the one-to-one test; W5 `_mmd_id` as before (letters dropped) -> the diagram test.
"""
from __future__ import annotations

import types
import unicodedata

import pytest

from app.modules import export_copy
from app.shared.build import stored_stem

AE, OE, AA = "æ", "ø", "å"


def test_the_stored_name_of_a_table_is_written_in_nfc_so_the_two_unicode_forms_are_one_file():
    nfd = unicodedata.normalize("NFD", AA)
    assert stored_stem("r" + nfd, "t" + nfd) == stored_stem("r" + AA, "t" + AA) == "r" + AA + "@t" + AA
    assert unicodedata.is_normalized("NFC", stored_stem("r" + nfd, "t" + nfd))
    assert stored_stem("r", "tab") == "r@tab", "an ASCII name is stored as before"


def _bootloader_with(tmp_path, names, listed=None):
    from app.src.bootloader import Bootloader
    folder = tmp_path / "recipes"
    folder.mkdir()
    for name in names:
        (folder / f"{name}.yaml").write_text("id: x\n", encoding="utf-8")
    fake = types.SimpleNamespace(data_analysis_recipes_dir=str(folder), deployment_config={} if listed is None else {"listed_data_analysis_recipes": listed}, deployment_path="d.yaml")
    return Bootloader._discover_data_analysis_recipes(fake)


def test_discovery_finds_the_recipe_under_its_nfc_name_whatever_form_the_file_name_has(tmp_path):
    nfd = unicodedata.normalize("NFD", "r" + AA)
    found = _bootloader_with(tmp_path, [nfd])
    assert list(found) == ["r" + AA], "the recipe id is the file name in NFC"
    (tmp_path / "again").mkdir()
    found = _bootloader_with(tmp_path / "again", [nfd], listed=["r" + AA])
    assert list(found) == ["r" + AA], "a listed name in the one-piece form finds the file written in the two-piece form"


def test_discovery_refuses_two_files_that_are_one_id(tmp_path):
    nfd = unicodedata.normalize("NFD", "r" + AA)
    for pair in (["Rec", "rec"], ["r" + AA, nfd]):
        folder = tmp_path / ("_".join(str(len(n)) for n in pair) + pair[0])
        folder.mkdir()
        with pytest.raises(SystemExit):
            _bootloader_with(folder, pair)


def test_discovery_keeps_two_files_with_two_different_letters(tmp_path):
    found = _bootloader_with(tmp_path, ["r" + AE, "r" + OE, "r" + AA])
    assert sorted(found) == sorted(["r" + AE, "r" + OE, "r" + AA])


def test_the_copy_of_an_export_keeps_the_letters_and_writes_them_in_nfc(tmp_path):
    nfd = unicodedata.normalize("NFD", AA)
    path, problem = export_copy.write_export_copy(tmp_path, "20261208_Pr" + OE + "ve_" + nfd + ".zip", b"x")
    assert problem is None and path.name == "20261208_Pr" + OE + "ve_" + AA + ".zip"
    path, _ = export_copy.write_export_copy(tmp_path, "a b?" + AE + ".zip", b"x")
    assert path.name == "a_b_" + AE + ".zip", "a character that is not portable is still replaced, the letter stays"


def test_two_ids_that_differ_only_in_a_letter_are_two_browser_ids_and_an_ascii_id_is_unchanged():
    from app.handlers.home_theater import _bid
    ids = ["gr" + AE, "gr" + OE, "gr" + AA, "gr", "gr_a", "gr" + unicodedata.normalize("NFD", AA)]
    browser = [_bid(i) for i in ids]
    assert len(set(browser[:5])) == 5
    assert browser[2] == browser[5], "the two Unicode forms of one letter are one id"
    assert all(b.isascii() and "-" not in b and " " not in b for b in browser)
    assert _bid("amr_heatmap") == "amr_heatmap" and _bid("Quality Control") == _bid("quality control"), "capitals only: one id (the recipe check refuses two such ids, N02)"


def test_two_table_ids_that_differ_only_in_a_letter_are_two_nodes_of_the_diagram():
    from app.modules.lineage_diagrams import _mmd_id
    ids = ["t" + AE, "t" + OE, "t" + AA, "t"]
    nodes = [_mmd_id(i) for i in ids]
    assert len(set(nodes)) == 4 and all(n.isascii() for n in nodes)


def test_the_download_header_of_the_framework_carries_the_letters_as_rfc_5987():
    """The browser gets `filename*=utf-8''<percent-encoded>` for a non-ASCII download name: the framework (py-shiny) does it, and this holds it to it (the source is read, as a test of the
    behaviour would need a browser)."""
    import inspect
    from shiny.session import _session
    source = inspect.getsource(_session)
    assert "filename*=utf-8''" in source and "quote(" in source


def test_d1310_the_page_element_id_of_a_free_text_group_id_is_ascii_x_hex_x_and_one_to_one():
    """A group id is free text (D-1305); the id of its page elements stays `X<HEX>X` (D-1310), so a space, an emoji or CJK never reaches a browser id."""
    from app.handlers.home_theater import _bid
    ids = ["Quality Control", "Cat \U0001f431", "QA Canaries", "AMR Integration", "\u8d28\u91cf", "a b", "a_b", "a-b", "gr" + AE]
    tokens = [_bid(i) for i in ids]
    assert len(set(tokens)) == len(ids), "one to one"
    for ident, token in zip(ids, tokens):
        assert token.isascii() and token.replace("_", "").isalnum(), (ident, token)
    assert _bid("Cat \U0001f431") == "catX20XX1F431X" and _bid("a b") == "aX20Xb"


def test_d1305_the_create_group_form_says_free_text_and_names_the_refused_characters():
    """The modal is built inside a reactive effect, so the check reads the handler's source: the label no longer says snake_case, and the hint names the characters."""
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "handlers" / "blueprint_handlers.py").read_text(encoding="utf-8")
    assert "Group ID (snake_case)" not in source
    assert 'ui.input_text("bp_new_group_id", "Group ID"' in source
    assert 'Free text. Not allowed: / \\\\ : * ? " < > | and a space or dot at the end.' in source
