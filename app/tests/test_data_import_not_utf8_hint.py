"""Data Import and a file that is not UTF-8 (TL3, D-1190; every word PROVISIONAL, Eve reads them in TL-W).

HOME keeps refusing a file that is not UTF-8 and names the encoding, the byte, the line and how the line reads in Windows-1252 (the words of the ingestion). Where the
deployment offers TEST_LAB (the flag `test_lab_enabled`, which the handler reads and passes), the way out of that refusal says "Test Lab converts it to UTF-8"; where it
does not, the words are exactly the ingestion's own. The hint is added to this refusal only, found by the TYPE of the error and never by its words, and nothing else changes
with the flag: a file that is accepted, or refused for another reason, reads the same with it on and off.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_data_import_not_utf8_hint.py -q
"""
import contextlib
import io
import re
from pathlib import Path

import pytest

from app.modules.data_import_check import apply_import, check_candidates
from app.shared.file_check import SEPARATOR, TEST_LAB_WAY_OUT, UTF8_GUIDE_POINTER
from app.tests.test_data_import_check import T_OWN, World

ROOT = Path(__file__).resolve().parents[2]
CP1252 = "Sample ID\tCountry\tYear\ns1\tNorge\t2020\ns2\tTromsø\t2021\n".encode("cp1252")


def check(world, candidate, offered):
    with contextlib.redirect_stdout(io.StringIO()):
        return check_candidates(world.orch, "tiny", [candidate], offered)[0]


def test_without_test_lab_the_words_are_the_ingestions_own_and_name_the_line(tmp_path):
    w = World(tmp_path)
    v = check(w, w.upload("T.tsv", CP1252, "T"), False)
    message, _, way_out = v.error.partition(SEPARATOR)
    assert not v.ok and "not UTF-8 text" in message and "Windows-1252" in message
    assert "line 3" in message and "Tromsø" in message                            # the line of the first bad byte and how it reads
    assert way_out == "Save the file as UTF-8 text (tab-separated) and upload it again; the app does not convert files." + UTF8_GUIDE_POINTER
    assert "Saving a File as UTF-8 on Windows" in way_out                        # the pointer to the user guide (D-1297)
    assert "Test Lab" not in v.error


def test_with_test_lab_the_way_out_says_that_it_converts_the_file(tmp_path):
    w = World(tmp_path)
    off, on = check(w, w.upload("T.tsv", CP1252, "T"), False), check(w, w.upload("T2.tsv", CP1252, "T"), True)
    assert on.error.partition(SEPARATOR)[0].replace("T2.tsv", "T.tsv") == off.error.partition(SEPARATOR)[0]      # the reason is the same
    assert on.error.partition(SEPARATOR)[2] == TEST_LAB_WAY_OUT + UTF8_GUIDE_POINTER and "Test Lab converts it to UTF-8" in on.error


@pytest.mark.parametrize("raw", [T_OWN.encode("utf-16"), T_OWN.encode("utf-32")], ids=["utf16", "utf32"])
def test_utf16_and_utf32_get_the_hint_too(tmp_path, raw):
    w = World(tmp_path)
    assert "Test Lab converts it to UTF-8" in check(w, w.upload("T.tsv", raw, "T"), True).error
    assert "Test Lab" not in check(w, w.upload("U.tsv", raw, "T"), False).error


def test_the_flag_changes_nothing_for_an_accepted_file_or_another_refusal(tmp_path):
    w = World(tmp_path)
    for offered in (False, True):
        assert check(w, w.upload("T.tsv", T_OWN, "T"), offered).ok
        slugs = check(w, w.upload("S.tsv", "sample_id\tcountry\tyear\ns1\tNO\t2020\n", "T"), offered)
        assert not slugs.ok and "Test Lab" not in slugs.error
        # a refusal whose tip also says "UTF-8" but is not a file that is not UTF-8: no hint, by type and not by words
        short = check(w, w.upload("W.tsv", b"id\nw1\nw2\textra\n", "W"), offered)
        assert not short.ok and "UTF-8" in short.error and "Test Lab" not in short.error


def test_apply_import_passes_the_flag_to_its_own_check_and_keeps_nothing(tmp_path):
    w = World(tmp_path)
    for offered in (False, True):
        with contextlib.redirect_stdout(io.StringIO()):
            out = apply_import(w.orch, "tiny", [w.upload("T.tsv", CP1252, "T")], w.store, test_lab_offered=offered)
        assert not out.ok and out.written == [] and w.stored() == []
        assert ("Test Lab converts it to UTF-8" in out.verdicts[0].error) == offered


def test_the_handler_reads_the_flag_of_the_deployment_for_both_of_its_checks():
    text = (ROOT / "app" / "handlers" / "data_import_handlers.py").read_text(encoding="utf-8")
    calls = re.findall(r"(?:check_candidates|apply_import)\((?:[^()]|\([^()]*\))*\)", text)
    assert len(calls) == 2 and all('bootloader.is_enabled("test_lab_enabled")' in c for c in calls), calls
