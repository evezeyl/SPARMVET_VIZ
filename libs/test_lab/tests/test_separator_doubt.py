"""Dummy data and Anonymise when the separator is in doubt: nothing is made, the message names the user's file and a way out that works (TL-READ-DELIM-1, D-0050).

# @deps
# consumes: libs/test_lab/src/test_lab/anonymiser.py, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/change_tables.py
# @end_deps
"""
from pathlib import Path

import pytest

from test_lab import dummy, reading
from test_lab.anonymiser import Anonymiser, MissingId, column_names
from test_lab.change_tables import header_text, tsv_bytes
from utils.read_note import SeparatorMisread, require_columns

ROOT = Path(__file__).resolve().parents[3]


def _file(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


# a comma is used (the name ends in .csv) and the file is separated by semicolons, or the file is separated by a bar or a space
DOUBT = [("a.csv", "lab, no;id\n1,5;ID77\n"), ("a.csv", "id;name;weight, kg\nID77;Jane Doe;1,5\n"), ("a.tsv", "id|name\nID77|x\n"),
         ("a.tsv", "id name\nID77 x\n")]


@pytest.mark.parametrize("name, text", DOUBT)
def test_nothing_is_written_when_the_separator_is_in_doubt(tmp_path, name, text):
    f = _file(tmp_path, name, text)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(SeparatorMisread):
        column_names(f, name)
    first = list(reading.read_text(f, "utf-8", "," if name.endswith(".csv") else "\t").headers)[0]
    with pytest.raises(SeparatorMisread):
        Anonymiser().anonymise(f, id_column=first, personal_columns=[], out_dir=out)
    with pytest.raises(dummy.DummyRefused, match="columns"):
        dummy.read_table(f)
    assert list(out.iterdir()) == []


@pytest.mark.parametrize("text, said", [("", "it is empty"), ('id,name\n"x"y,1\n', "after a closing quote")])
def test_reading_refusals_name_the_users_file(tmp_path, text, said):
    upload = _file(tmp_path, "0.csv", text)
    for call in (lambda: column_names(upload, "mine.csv"), lambda: Anonymiser().anonymise(upload, "id", shown_as="mine.csv")):
        with pytest.raises((reading.ReadRefused, SeparatorMisread)) as refused:
            call()
        assert "mine.csv" in str(refused.value) and "0.csv" not in str(refused.value)
    with pytest.raises(dummy.DummyRefused) as refused:
        dummy.read_table(upload, name="mine.csv")
    assert said in str(refused.value) and "mine.csv" in str(refused.value) and "0.csv" not in str(refused.value)


def test_a_missing_id_and_a_wrong_width_name_the_users_file(tmp_path):
    with pytest.raises(MissingId, match="mine.csv, line 2"):
        Anonymiser().anonymise(_file(tmp_path, "0.csv", "id,name\n,x\n"), "id", shown_as="mine.csv")
    ragged = _file(tmp_path, "1.csv", "id,name\ns1\n")
    with pytest.raises(ValueError, match="mine.csv, line 2"):
        Anonymiser().anonymise(ragged, "id", shown_as="mine.csv")
    with pytest.raises(dummy.DummyRefused, match="^mine.csv: line 2"):
        dummy.read_table(ragged, name="mine.csv")


def test_a_one_column_name_with_a_comma_is_refused_with_the_way_out_and_quotes_open_it(tmp_path):
    bad = _file(tmp_path, "a.tsv", "Sample, name\ns1\n")
    for call in (lambda: column_names(bad, bad.name), lambda: dummy.read_table(bad)):
        with pytest.raises((SeparatorMisread, dummy.DummyRefused), match="put the column name in double quotes"):
            call()
    good = _file(tmp_path, "b.tsv", '"Sample, name"\ns1\n')
    assert column_names(good, good.name) == ["Sample, name"]
    assert dummy.read_table(good).headers == ("Sample, name",)
    anon, _ = Anonymiser().anonymise(good, id_column="Sample, name")
    assert anon.height == 1


def test_the_command_line_names_its_option_and_writes_nothing(tmp_path, capsys):
    f = _file(tmp_path, "a.csv", "lab, no;id\n1,5;ID77\n")
    out = tmp_path / "out"
    assert dummy.main([str(f), "--out-dir", str(out)]) == 2
    said = capsys.readouterr().err
    assert "--separator" in said and "Prepare and check files" not in said and "a.csv" in said
    assert not out.exists()
    ragged = _file(tmp_path, "r.csv", "id;a,b,c\ns1\n")
    assert dummy.main([str(ragged), "--out-dir", str(out)]) == 2
    assert "--separator" in capsys.readouterr().err


def test_the_command_line_way_out_works(tmp_path, capsys):
    f = _file(tmp_path, "a.csv", "id;name\nID77;Jane Doe\n")
    assert dummy.main([str(f), "--out-dir", str(tmp_path / "one"), "--separator", "semicolon", "--id-column", "a.csv", "id"]) == 0
    # a right file that stays in doubt with its separator named: the quoted name opens it
    g = _file(tmp_path, "g.csv", "id;name;weight, kg\nID77;Jane Doe;1,5\n")
    assert dummy.main([str(g), "--out-dir", str(tmp_path / "no"), "--separator", "semicolon"]) == 2
    assert "put every column name that holds a comma in double quotes" in capsys.readouterr().err
    g.write_text('id;name;"weight, kg"\nID77;Jane Doe;1,5\n', encoding="utf-8")
    assert dummy.main([str(g), "--out-dir", str(tmp_path / "yes"), "--separator", "semicolon"]) == 0
    q = _file(tmp_path, "q.tsv", '"Sample, name"\ns1\n')
    assert dummy.main([str(q), "--out-dir", str(tmp_path / "two"), "--id-column", "q.tsv", "Sample, name"]) == 0


def test_a_restore_is_not_refused_for_a_sign_in_a_column_name(tmp_path):
    f = _file(tmp_path, "a.tsv", 'id\t"city, country"\ns1\tOslo, Norway\ns2\tBergen, Norway\n')
    out = tmp_path / "out"
    Anonymiser().anonymise(f, id_column="id", out_dir=out)
    restored = Anonymiser().restore_ids([out / "anonymised_a.tsv"], out / "mapping_id.tsv")
    assert restored.frames["restored_a.tsv"]["id"].to_list() == ["s1", "s2"]


@pytest.mark.parametrize("names, first_line", [
    (["Sample, name"], '"Sample, name"'), (["full name"], '"full name"'), (["a|b"], '"a|b"'), (["a;b"], '"a;b"'), (["id"], "id"),
    (["id", "city, country"], "id\tcity, country"),      # more columns: written as they are
    (['5" x, y'], '"5"" x, y"'),
])
def test_the_header_of_a_copy(names, first_line):
    assert header_text(names) == first_line
    assert tsv_bytes(names, [["v"] * len(names)]).decode().split("\n")[0] == first_line


def test_no_file_of_testing_or_the_gallery_is_refused():
    files = sorted(p for d in ("testing", "assets/gallery_data") for p in (ROOT / d).rglob("*") if p.suffix.lower() in (".tsv", ".csv", ".txt"))
    assert len(files) > 50
    refused = []
    for p in files:
        sep = "," if p.suffix.lower() == ".csv" else "\t"
        columns = len(reading.first_lines(p, "utf-8", sep, 0)[0])
        try:
            require_columns(p, columns, separator=sep)
        except SeparatorMisread as why:
            refused.append((str(p.relative_to(ROOT)), str(why)))
    assert refused == []


@pytest.mark.parametrize("option", [[], ["--separator", "tab"]], ids=["by name", "named"])
def test_following_the_first_advice_of_a_right_file_of_two_columns_opens_it(tmp_path, capsys, option):
    text = "id\tcity, country\nID77\tOslo, Norway\n"
    f = _file(tmp_path, "a.tsv", text)
    assert dummy.main([str(f), "--out-dir", str(tmp_path / "no"), *option]) == 2
    said = capsys.readouterr().err
    assert said.index("put every column name that holds a comma in double quotes") < said.index("--separator (tab")
    f.write_text(text.replace("city, country", '"city, country"'), encoding="utf-8")
    assert dummy.main([str(f), "--out-dir", str(tmp_path / "yes"), "--id-column", "a.tsv", "id", *option]) == 0


@pytest.mark.parametrize("option, id_column", [([], None), ([], "id")])
def test_the_command_line_says_at_the_end_that_a_real_id_elsewhere_stays(tmp_path, capsys, option, id_column):
    f = _file(tmp_path, "a.tsv", "id\tnote\tID88\nID77\tsee ID77\tx\nID88\ty\tz\n")
    chosen = ["--id-column", "a.tsv", id_column] if id_column else []
    assert dummy.main([str(f), "--out-dir", str(tmp_path / "out"), "--keep-id-map", *chosen, *option]) == 0
    assert capsys.readouterr().out.rstrip("\n").endswith(dummy.REAL_IDS_ELSEWHERE)
    written = (tmp_path / "out" / "a_dummy.tsv").read_text(encoding="utf-8")
    assert "see ID77" in written and "ID88" in written.splitlines()[0]       # what the sentence says is true


def test_a_dry_run_and_a_refused_run_do_not_say_it(tmp_path, capsys):
    f = _file(tmp_path, "a.tsv", "id\nID77\n")
    assert dummy.main([str(f), "--out-dir", str(tmp_path / "out"), "--dry-run"]) == 0
    assert dummy.main([str(tmp_path / "none.tsv"), "--out-dir", str(tmp_path / "out")]) == 2
    assert dummy.REAL_IDS_ELSEWHERE not in capsys.readouterr().out
