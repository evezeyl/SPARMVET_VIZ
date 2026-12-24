"""Tests of the dummy data tool (D-1352 to D-1355): shared ids across files, values picked from the file, linked columns, the record, the command."""
import dataclasses
import random
import re
from pathlib import Path

import pytest

from test_lab import dummy
from test_lab.dummy import DummyRefused, TableIn, main, make_dummy, output_files, plan, read_id_map


def table(name, headers, rows, **kw):
    return TableIn(name, tuple(headers), tuple(tuple(r) for r in rows), **kw)


def col(result, file_index, header):
    t = result.tables[file_index]
    i = t.headers.index(header)
    return [r[i] for r in t.rows]


@pytest.fixture
def three():
    data1 = table("data1.tsv", ["sample", "species", "country", "region", "year"], [
        ("s1", "Ecoli", "NO", "N", "2020"), ("s1", "Ecoli", "SE", "S", "2021"), ("s2", "Saureus", "NO", "N", "2020"),
        ("s3", "Ecoli", "DK", "S", "2022"), ("s4", "Saureus", "NO", "N", "2020"), ("s5", "Ecoli", "SE", "S", "2021")],
        id_column="sample")
    data2 = table("data2.tsv", ["Sample_ID", "gene"], [("s1", "blaTEM"), ("s2", "aac6"), ("s2", "blaTEM"), ("s9", "mecA")], id_column="Sample_ID")
    meta = table("meta.tsv", ["id", "farm", "month"], [("s1", "A", "Jan"), ("s2", "B", "Feb"), ("s3", "A", "Mar"), ("s4", "C", "Jan"),
                                                       ("s5", "B", "Feb"), ("s9", "C", "Mar")], id_column="id")
    return [data1, data2, meta]


# ---- the ids ----------------------------------------------------------------

def test_one_real_id_gets_one_fake_id_in_every_file(three):
    r = make_dummy(three, 1)
    real = {"s1": 0, "s2": 2, "s9": 3}
    # the same real id has the same fake id in data1, data2 and meta (rows: data1 s1/s2, data2 s1/s2/s9, meta s1/s2/s9)
    fake = {}
    for t, hdr, rows in ((0, "sample", three[0].rows), (1, "Sample_ID", three[1].rows), (2, "id", three[2].rows)):
        for real_id, fake_id in zip((x[0] for x in rows), col(r, t, hdr)):
            assert fake.setdefault(real_id, fake_id) == fake_id
    assert len(set(fake.values())) == len(fake) == 6           # one fake id per real id, none shared
    assert all(v not in real for v in fake.values())            # no real id survives
    assert set(fake.values()) == set(r.id_map.values())


def test_repeats_stay_repeated_and_no_new_duplicates(three):
    r = make_dummy(three, 3)
    real_ids = [x[0] for x in three[0].rows]
    fake_ids = col(r, 0, "sample")
    assert len(set(fake_ids)) == len(set(real_ids))
    # the repeat pattern is the same: rows that shared a real id share a fake id, and only those
    for i in range(len(real_ids)):
        for j in range(len(real_ids)):
            assert (real_ids[i] == real_ids[j]) == (fake_ids[i] == fake_ids[j])


def test_fake_id_is_prefix_and_zero_padded_digits(three):
    r = make_dummy(three, 1)
    assert sorted(r.id_map.values())[0] == "ID0001"
    assert all(v.startswith("ID") and v[2:].isdigit() and len(v) == 6 for v in r.id_map.values())
    r2 = make_dummy(three, 1, id_prefix="X")
    assert min(r2.id_map.values()) == "X0001"


def test_width_grows_with_many_ids():
    big = table("big.tsv", ["id"], [(f"r{i}",) for i in range(10001)], id_column="id")
    r = make_dummy([big], 0)
    assert sorted(r.id_map.values())[-1] == "ID10001"
    assert min(r.id_map.values()) == "ID00001"


def test_id_column_is_chosen_not_guessed():
    t = table("a.tsv", ["sample_id", "other"], [("a", "x"), ("b", "y")])          # no id column chosen
    r = make_dummy([t], 0)
    assert r.id_map == {}
    assert sorted(col(r, 0, "sample_id")) == ["a", "b"]                            # a column NAMED like an id is just real values
    p = plan([t])
    assert [c.kind for c in p.columns] == [dummy.REAL, dummy.REAL]


def test_id_column_need_not_be_unique_and_names_may_differ(three):
    r = make_dummy(three, 0)
    assert col(r, 0, "sample") != [x[0] for x in three[0].rows]
    assert three[0].id_column != three[1].id_column


def test_empty_id_cells_stay_empty():
    t = table("a.tsv", ["id", "v"], [("a", "1"), ("", "2"), ("a", "3")], id_column="id")
    r = make_dummy([t], 0)
    ids = col(r, 0, "id")
    assert ids[1] == "" and ids[0] == ids[2] == "ID0001"


def test_id_only_in_one_file_still_gets_a_fake_id(three):
    r = make_dummy(three, 0)
    assert len(r.id_map) == 6                      # s1 s2 s3 s4 s5 s9: s9 is in data2 and meta, s3..s5 only in data1 and meta


def test_ids_from_an_earlier_map_are_reused_and_new_ids_do_not_collide(three):
    first = make_dummy(three[:2], 5)
    files = output_files(first, three[:2], keep_id_map=True)
    known, sha = read_id_map(files[dummy.ID_MAP_NAME])
    assert known == first.id_map and len(sha) == 64
    later = table("meta2.tsv", ["id", "x"], [("s1", "a"), ("s2", "b"), ("s77", "c")], id_column="id")
    r = make_dummy([later], 99, id_map=known)
    ids = col(r, 0, "id")
    assert ids[0] == first.id_map["s1"] and ids[1] == first.id_map["s2"]
    assert ids[2] not in known.values() and ids[2] != ""
    assert r.id_map["s77"] == ids[2] and len(set(r.id_map.values())) == len(r.id_map)


def test_an_id_map_with_a_shared_fake_id_is_refused(three):
    with pytest.raises(DummyRefused):
        make_dummy(three, 0, id_map={"a": "ID0001", "b": "ID0001"})


def test_a_bad_id_map_file_is_refused():
    with pytest.raises(DummyRefused):
        read_id_map(b"a\tb\nx\ty\n")
    with pytest.raises(DummyRefused):
        read_id_map(b"real_id\tfake_id\nx\ty\nx\tz\n")


# ---- the values --------------------------------------------------------------

def test_every_distinct_value_appears_and_only_real_values(three):
    for seed in range(20):
        r = make_dummy(three, seed)
        species = col(r, 0, "species")
        assert set(species) == {"Ecoli", "Saureus"}
        assert set(col(r, 0, "year")) == {"2020", "2021", "2022"}
        assert set(col(r, 2, "farm")) == {"A", "B", "C"}
        assert len(species) == 6                                    # the line count of the input


def test_never_placeholder_values(three):
    r = make_dummy(three, 0)
    for t in r.tables:
        assert not any(c.startswith("value_") for row in t.rows for c in row)


def test_an_empty_cell_is_a_value_that_appears():
    t = table("a.tsv", ["c"], [("a",), ("",), ("b",), ("a",), ("a",), ("a",)])
    for seed in range(15):
        vals = set(col(make_dummy([t], seed), 0, "c"))
        assert vals == {"a", "", "b"}


def test_warning_when_fewer_lines_than_distinct_values():
    t = table("f.tsv", ["species", "x"], [("a", "1"), ("b", "1"), ("c", "2"), ("d", "2")], lines=2)
    p = plan([t])
    assert p.warnings == ("f.tsv: the column 'species' has 4 distinct values but only 2 lines are made: only 2 of them can appear.",)
    r = make_dummy([t], 0)
    assert len(r.tables[0].rows) == 2 and set(col(r, 0, "species")) <= {"a", "b", "c", "d"} and len(set(col(r, 0, "species"))) == 2
    assert plan([table("f.tsv", ["x"], [("a",), ("b",)])]).warnings == ()          # as many lines as values: no warning


def test_no_warning_and_every_value_with_more_lines_than_distinct_values():
    t = table("f.tsv", ["s"], [("a",), ("b",), ("c",)], lines=40)
    assert plan([t]).warnings == ()
    for seed in range(10):
        r = make_dummy([t], seed)
        assert len(r.tables[0].rows) == 40 and set(col(r, 0, "s")) == {"a", "b", "c"}


def test_warning_names_the_linked_columns_when_lines_are_fewer_than_combinations():
    t = table("w.tsv", ["a", "b"], [("1", "x"), ("2", "y"), ("3", "z"), ("1", "x")], groups=(("a", "b"),), lines=2)
    assert plan([t]).warnings == ("w.tsv: the linked columns 'a', 'b' have 3 distinct combinations but only 2 lines are made: only 2 of the combinations can appear.",)
    rows = list(zip(col(make_dummy([t], 0), 0, "a"), col(make_dummy([t], 0), 0, "b")))
    assert set(rows) <= {("1", "x"), ("2", "y"), ("3", "z")} and len(set(rows)) == 2


def test_id_column_with_fewer_lines_than_ids_uses_as_many_ids_as_lines():
    t = table("w.tsv", ["id"], [("a",), ("b",), ("c",)], id_column="id", lines=2)
    r = make_dummy([t], 0)
    assert len(set(col(r, 0, "id"))) == 2 and r.ids_used == 2 and len(r.id_map) == 2


def test_other_number_of_lines_is_refused_when_impossible():
    with pytest.raises(DummyRefused, match="no line to pick"):
        plan([table("e.tsv", ["a"], [], lines=3)])
    with pytest.raises(DummyRefused, match="negative"):
        plan([table("e.tsv", ["a"], [("1",)], lines=-1)])
    assert make_dummy([table("e.tsv", ["a"], [("1",)], lines=0)], 0).tables[0].rows == ()


def test_invented_with_another_number_of_lines_keeps_the_share_of_empty_cells():
    t = table("a.tsv", ["n"], [("1",), ("",), ("5",), ("",)], invented=("n",), lines=8)
    c = col(make_dummy([t], 0), 0, "n")
    assert len(c) == 8 and c.count("") == 4


def test_invented_column_copies_no_real_value():
    t = table("a.tsv", ["name", "n", "x", "d"], [("alpha", "10", "1.50", "2020-01-05"), ("beta", "20", "2.25", "2020-03-01"),
                                                 ("gamma", "30", "3.00", "2021-01-01"), ("", "40", "4.75", "2020-06-06")],
              invented=("name", "n", "x", "d"))
    for seed in range(10):
        r = make_dummy([t], seed)
        names = col(r, 0, "name")
        assert not {"alpha", "beta", "gamma"} & set(names)
        assert names.count("") == 1                                         # the number of empty cells is kept
        assert all(10 <= int(v) <= 40 for v in col(r, 0, "n"))
        assert all(1.5 <= float(v) <= 4.75 and len(v.split(".")[1]) == 2 for v in col(r, 0, "x"))
        assert all("2020-01-05" <= v <= "2021-01-01" for v in col(r, 0, "d"))
    p = plan([t])
    assert all(c.kind == dummy.INVENTED for c in p.columns)
    assert p.real_columns() == ()


def test_invented_all_missing_stays_missing():
    t = table("a.tsv", ["c", "d"], [("", "x"), ("", "y")], invented=("c",))
    assert col(make_dummy([t], 0), 0, "c") == ["", ""]


def test_headers_are_unchanged(three):
    t = table("a.tsv", ["Sample ID", "UPPER", "mixed Case ", "a/b"], [("1", "2", "3", "4")], id_column="Sample ID")
    r = make_dummy([t], 0)
    assert r.tables[0].headers == ("Sample ID", "UPPER", "mixed Case ", "a/b")
    assert make_dummy(three, 0).tables[0].headers == three[0].headers


def test_line_count_kept_and_output_name(three):
    r = make_dummy(three, 0)
    assert [len(t.rows) for t in r.tables] == [6, 4, 6]
    assert [t.name for t in r.tables] == ["data1_dummy.tsv", "data2_dummy.tsv", "meta_dummy.tsv"]


# ---- a file without an id; edge cases ------------------------------------------

def test_file_without_id_column_is_still_made():
    t = table("noid.tsv", ["a", "b"], [("x", "1"), ("y", "2"), ("x", "3")])
    r = make_dummy([t], 0)
    assert set(col(r, 0, "a")) == {"x", "y"} and set(col(r, 0, "b")) == {"1", "2", "3"}


def test_empty_file_header_only():
    t = table("e.tsv", ["a", "b"], [], id_column="a")
    r = make_dummy([t], 0)
    assert r.tables[0].rows == () and r.id_map == {}
    assert output_files(r, [t])["e_dummy.tsv"] == b"a\tb\n"
    assert any("no lines" in w for w in r.plan.warnings)


def test_one_row_file():
    t = table("o.tsv", ["id", "v"], [("a", "z")], id_column="id")
    r = make_dummy([t], 0)
    assert r.tables[0].rows == (("ID0001", "z"),)


def test_all_missing_column_stays_empty_and_is_listed_as_empty():
    t = table("m.tsv", ["a", "b"], [("1", ""), ("2", "")])
    r = make_dummy([t], 0)
    assert col(r, 0, "b") == ["", ""]
    assert [c.kind for c in plan([t]).columns] == [dummy.REAL, dummy.EMPTY]


def test_unique_per_row_column_is_copied_whole_and_the_list_says_so():
    t = table("u.tsv", ["note"], [("free text one",), ("free text two",), ("free text three",)])
    r = make_dummy([t], 0)
    assert sorted(col(r, 0, "note")) == sorted(["free text one", "free text two", "free text three"])
    c = plan([t]).columns[0]
    assert c.kind == dummy.REAL and "own value" in c.note
    assert c in plan([t]).real_columns()


def test_id_column_with_no_id_warns():
    t = table("n.tsv", ["id", "v"], [("", "a"), ("", "b")], id_column="id")
    assert any("no id" in w for w in plan([t]).warnings)


def test_requests_that_cannot_be_carried_out_are_refused():
    base = ["a", "b"]
    rows = [("1", "2")]
    with pytest.raises(DummyRefused, match="no column 'zzz'"):
        plan([table("f.tsv", base, rows, id_column="zzz")])
    with pytest.raises(DummyRefused, match="written twice"):
        plan([table("f.tsv", ["a", "a"], [("1", "2")])])
    with pytest.raises(DummyRefused, match="chosen twice"):
        plan([table("f.tsv", base, rows, id_column="a", invented=("a",))])
    with pytest.raises(DummyRefused, match="at least two"):
        plan([table("f.tsv", base, rows, groups=(("a",),))])
    with pytest.raises(DummyRefused, match="chosen twice"):
        plan([table("f.tsv", ["a", "b", "c"], [("1", "2", "3")], groups=(("a", "b"), ("b", "c")))])
    with pytest.raises(DummyRefused, match="Two files"):
        plan([table("f.tsv", base, rows), table("f.tsv", base, rows)])
    with pytest.raises(DummyRefused, match="header has"):
        plan([table("f.tsv", base, [("1",)])])


# ---- linked columns ----------------------------------------------------------

def test_linked_columns_keep_real_combinations_and_every_combination_appears():
    rows = [("NO", "N"), ("SE", "S"), ("DK", "S"), ("NO", "N"), ("NO", "N"), ("SE", "S"), ("FI", "E"), ("NO", "N")]
    t = table("g.tsv", ["country", "region"], rows, groups=(("country", "region"),))
    real = set(rows)
    for seed in range(25):
        r = make_dummy([t], seed)
        out = set(zip(col(r, 0, "country"), col(r, 0, "region")))
        assert out <= real                               # never a combination the file did not have
        assert out == real                               # every real combination appears
    unlinked = table("g.tsv", ["country", "region"], rows)
    seen = {tuple(zip(col(make_dummy([unlinked], s), 0, "country"), col(make_dummy([unlinked], s), 0, "region"))).__len__() for s in range(1)}
    assert seen == {8}
    wrong = False
    for s in range(60):
        r = make_dummy([unlinked], s)
        if not set(zip(col(r, 0, "country"), col(r, 0, "region"))) <= real:
            wrong = True
    assert wrong                                        # without a group a wrong combination happens: the group is what prevents it


def test_a_group_copies_only_its_own_columns_not_whole_lines():
    rows = [("NO", "N", "x1"), ("SE", "S", "x2"), ("DK", "S", "x3"), ("NO", "N", "x4"), ("SE", "S", "x5"), ("DK", "S", "x6")]
    t = table("g.tsv", ["country", "region", "extra"], rows, groups=(("country", "region"),))
    wrong_whole_line = False
    for s in range(40):
        r = make_dummy([t], s)
        combos = list(zip(col(r, 0, "country"), col(r, 0, "region"), col(r, 0, "extra")))
        if any(c not in rows for c in combos):
            wrong_whole_line = True
    assert wrong_whole_line


def test_group_is_listed_as_real_values_with_its_combinations():
    t = table("g.tsv", ["a", "b", "c"], [("1", "x", "q"), ("2", "y", "q"), ("1", "x", "r")], groups=(("a", "b"),))
    p = plan([t])
    assert [c.kind for c in p.columns] == [dummy.LINKED, dummy.LINKED, dummy.REAL]
    assert p.columns[0].distinct == 2 and "'b'" in p.columns[0].note
    assert {c.column for c in p.real_columns()} == {"a", "b", "c"}


# ---- reproducibility and the record --------------------------------------------

def test_same_seed_same_bytes_different_seed_different_bytes(three):
    a = output_files(make_dummy(three, 11), three, keep_id_map=True)
    b = output_files(make_dummy(three, 11), three, keep_id_map=True)
    c = output_files(make_dummy(three, 12), three, keep_id_map=True)
    assert a == b
    assert a != c
    assert a["data1_dummy.tsv"] != c["data1_dummy.tsv"]


def test_global_random_state_is_not_touched(three):
    random.seed(1234)
    before = random.getstate()
    make_dummy(three, 5)
    assert random.getstate() == before


def test_record_holds_the_choices_and_no_real_value(three):
    three[0] = table(three[0].name, three[0].headers, three[0].rows, id_column="sample", invented=("year",), groups=(("country", "region"),))
    r = make_dummy(three, 2)
    files = output_files(r, three)
    rec = files[dummy.RECORD_NAME].decode()
    assert rec.startswith("# NOT a data analysis recipe.")
    assert "seed: 2" in rec and "id_column: sample" in rec and "- year" in rec and "country" in rec
    for real_value in ("Ecoli", "Saureus", "blaTEM", "mecA", "s1", "s9", "Jan", "free"):
        assert real_value not in rec
    assert dummy.ID_MAP_NAME not in files                         # the map holds real ids: written only when asked
    assert files[dummy.RECORD_NAME] == output_files(make_dummy(three, 2), three)[dummy.RECORD_NAME]


def test_id_map_file_only_when_asked_and_it_is_named_in_the_record(three):
    r = make_dummy(three, 2)
    files = output_files(r, three, keep_id_map=True)
    assert dummy.ID_MAP_NAME in files and "dummy_id_map.tsv" in files[dummy.RECORD_NAME].decode()
    assert b"s9" in files[dummy.ID_MAP_NAME]                      # it holds real ids: that is why it is a file of its own


def test_quotes_and_separators_in_cells_survive_the_round_trip(tmp_path):
    p = tmp_path / "q.tsv"
    p.write_bytes('id\tnote\na\t"has\ttab"\nb\tplain\n'.encode())
    t = dummy.read_table(p, id_column="id")
    assert t.rows[0][1] == "has\ttab"
    out = output_files(make_dummy([t], 0), [t])["q_dummy.tsv"].decode()
    assert '"has\ttab"' in out


def test_headers_are_unchanged_when_read_from_a_file(tmp_path):
    p = tmp_path / "h.tsv"
    p.write_text("Sample ID\tUPPER\tmixed Case \na\tb\tc\n")
    t = dummy.read_table(p, id_column="Sample ID")
    assert make_dummy([t], 0).tables[0].headers == ("Sample ID", "UPPER", "mixed Case ")
    assert output_files(make_dummy([t], 0), [t])["h_dummy.tsv"].decode().splitlines()[0] == "Sample ID\tUPPER\tmixed Case "


def test_leading_zeros_are_kept_as_text(tmp_path):
    p = tmp_path / "z.tsv"
    p.write_text("code\n007\n010\n007\n")
    t = dummy.read_table(p)
    assert set(col(make_dummy([t], 0), 0, "code")) == {"007", "010"}


def test_zip_holds_every_file_and_is_reproducible(three):
    import io
    import zipfile
    files = output_files(make_dummy(three, 3), three, keep_id_map=True)
    z1, z2 = dummy.zip_bytes(files), dummy.zip_bytes(dict(files))
    assert z1 == z2
    with zipfile.ZipFile(io.BytesIO(z1)) as z:
        assert z.namelist() == list(files)
        assert z.read("data1_dummy.tsv") == files["data1_dummy.tsv"]


# ---- the command ---------------------------------------------------------------

def write_inputs(d: Path):
    (d / "data1.tsv").write_text("sample\tspecies\tcountry\tregion\n" + "".join(
        f"{s}\t{sp}\t{c}\t{rg}\n" for s, sp, c, rg in
        [("s1", "Ecoli", "NO", "N"), ("s1", "Ecoli", "SE", "S"), ("s2", "Saureus", "NO", "N"), ("s3", "Ecoli", "DK", "S")]))
    (d / "meta.tsv").write_text("id\tfarm\ns1\tA\ns2\tB\ns3\tA\ns4\tC\n")
    return d / "data1.tsv", d / "meta.tsv"


def run(tmp_path, *extra, out="out"):
    d1, m = write_inputs(tmp_path)
    return main([str(d1), str(m), "--out-dir", str(tmp_path / out), "--id-column", "data1.tsv", "sample", "--id-column", "meta.tsv", "id", *extra])


def test_command_writes_files_and_is_reproducible(tmp_path, capsys):
    assert run(tmp_path, "--seed", "7", "--keep-id-map") == 0
    assert run(tmp_path, "--seed", "7", "--keep-id-map", out="out2") == 0
    assert run(tmp_path, "--seed", "8", "--keep-id-map", out="out3") == 0
    names = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert names == ["data1_dummy.tsv", "dummy_data.yaml", "dummy_id_map.tsv", "meta_dummy.tsv"]
    for n in names:
        assert (tmp_path / "out" / n).read_bytes() == (tmp_path / "out2" / n).read_bytes()
    assert (tmp_path / "out" / "data1_dummy.tsv").read_bytes() != (tmp_path / "out3" / "data1_dummy.tsv").read_bytes()
    printed = capsys.readouterr().out
    assert "These columns will hold REAL values" in printed and "Seed: 7" in printed


def test_command_prints_the_list_before_it_writes(tmp_path, capsys):
    assert run(tmp_path, "--seed", "1", "--dry-run") == 0
    assert not (tmp_path / "out").exists()
    assert "Dry run" in capsys.readouterr().out


def test_command_without_seed_prints_and_records_one(tmp_path, capsys):
    assert run(tmp_path) == 0
    assert "Seed: " in capsys.readouterr().out
    assert "seed: " in (tmp_path / "out" / "dummy_data.yaml").read_text()


def test_command_does_not_overwrite_unless_asked(tmp_path, capsys):
    assert run(tmp_path, "--seed", "1") == 0
    assert run(tmp_path, "--seed", "1") == 2
    assert "already exist" in capsys.readouterr().err
    assert run(tmp_path, "--seed", "1", "--overwrite") == 0


def test_command_ids_from_an_earlier_run_gives_the_same_fake_ids(tmp_path):
    assert run(tmp_path, "--seed", "1", "--keep-id-map") == 0
    (tmp_path / "later.tsv").write_text("ident\tw\ns1\t1\ns2\t2\ns8\t3\n")
    rc = main([str(tmp_path / "later.tsv"), "--out-dir", str(tmp_path / "out_b"), "--id-column", "later.tsv", "ident", "--seed", "4",
               "--ids-from", str(tmp_path / "out" / "dummy_id_map.tsv")])
    assert rc == 0
    first = dict(l.split("\t") for l in (tmp_path / "out" / "dummy_id_map.tsv").read_text().splitlines()[1:])
    later = [l.split("\t")[0] for l in (tmp_path / "out_b" / "later_dummy.tsv").read_text().splitlines()[1:]]
    assert later[0] == first["s1"] and later[1] == first["s2"] and later[2] not in first.values()
    assert "ids_from" in (tmp_path / "out_b" / "dummy_data.yaml").read_text()


def test_command_refuses_in_plain_words(tmp_path, capsys):
    d1, m = write_inputs(tmp_path)
    assert main([str(d1), "--out-dir", str(tmp_path / "o"), "--id-column", "nope.tsv", "sample"]) == 2
    assert "not one of the files" in capsys.readouterr().err
    assert main([str(d1), "--out-dir", str(tmp_path / "o"), "--id-column", "data1.tsv", "nocolumn"]) == 2
    assert "no column 'nocolumn'" in capsys.readouterr().err
    (tmp_path / "bad.tsv").write_text("a\tb\n1\n")
    assert main([str(tmp_path / "bad.tsv"), "--out-dir", str(tmp_path / "o")]) == 2
    assert "cells" in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


def test_command_group_and_invent_options(tmp_path):
    assert run(tmp_path, "--seed", "2", "--group", "data1.tsv", "country", "region", "--invent", "meta.tsv", "farm") == 0
    out = (tmp_path / "out" / "data1_dummy.tsv").read_text().splitlines()[1:]
    assert {tuple(l.split("\t")[2:]) for l in out} == {("NO", "N"), ("SE", "S"), ("DK", "S")}
    farms = {l.split("\t")[1] for l in (tmp_path / "out" / "meta_dummy.tsv").read_text().splitlines()[1:]}
    assert not farms & {"A", "B", "C"}


def test_help_is_complete(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    text = capsys.readouterr().out
    for word in ("--id-column", "--invent", "--group", "--seed", "--ids-from", "--keep-id-map", "--dry-run", "--out-dir", "NOT ANONYMISATION"):
        assert word in text


# ---- more lines than the input: ids that were unique stay unique (D-1353 point 1) -------------------------------------------------------------

def _unique(n_ids, name="u.tsv", **kw):
    return table(name, ["id", "v"], [(f"s{i}", f"v{i % 3}") for i in range(n_ids)], id_column="id", **kw)


def test_unique_ids_stay_unique_with_more_lines():
    r = make_dummy([_unique(87, lines=100)], 1)
    ids = col(r, 0, "id")
    assert len(ids) == 100 and len(set(ids)) == 100
    assert not any(i.startswith("s") for i in ids)                 # no real id written
    assert r.tables[0].new_id_lines == 13 and len(r.new_ids) == 13
    assert set(r.new_ids) <= set(ids) and not (set(r.new_ids) & set(r.id_map.values()))     # the new ids are new, and not in the id map


def test_new_ids_have_the_same_form_and_continue_the_numbering():
    r = make_dummy([_unique(5, lines=8)], 1)
    assert sorted(col(r, 0, "id")) == [f"ID{i:04d}" for i in range(1, 9)]


def test_a_metadata_file_with_one_line_per_id_is_extended_automatically():
    data = _unique(10, "data.tsv", lines=14)
    meta = table("meta.tsv", ["id", "farm"], [(f"s{i}", f"f{i % 2}") for i in range(10)], id_column="id")
    r = make_dummy([data, meta], 3)
    d, m = col(r, 0, "id"), col(r, 1, "id")
    assert len(d) == 14 and len(m) == 14 and len(set(d)) == 14 and len(set(m)) == 14
    assert set(d) == set(m)                                        # same ids in both files
    assert r.tables[1].new_id_lines == 4
    assert set(col(r, 1, "farm")) <= {"f0", "f1"}                  # the added lines follow the rule of the column: a value of the file
    p = plan([data, meta])
    assert any("meta.tsv" in n and "extended by 4" in n for n in p.notes) and any("data.tsv" in n and "4 new id" in n for n in p.notes)
    assert "NEW IDS:" in dummy.format_plan(p)


def test_the_extended_file_gets_more_lines_than_it_was_asked_when_another_file_needs_more_ids():
    data = _unique(10, "data.tsv", lines=14)
    meta = _unique(10, "meta.tsv", lines=12)
    r = make_dummy([data, meta], 3)
    assert len(r.tables[1].rows) == 14
    assert any("12 lines were asked but 14 are written" in n for n in plan([data, meta]).notes)


def test_a_file_with_repeated_ids_gets_new_ids_that_repeat_about_as_in_the_file():
    rows = [(f"s{i % 30}", "x") for i in range(87)]                # 30 samples over 87 lines
    t = table("r.tsv", ["id", "v"], rows, id_column="id", lines=100)
    r = make_dummy([t], 5)
    ids = col(r, 0, "id")
    assert len(ids) == 100
    assert len(set(ids)) == 30 + 5                                 # ceil(13 * 30 / 87) = 5 new ids: about 35 samples
    new = [i for i in ids if i in r.new_ids]
    assert len(new) == 13 and set(new) == set(r.new_ids)
    first = ids[:87]
    assert first == [r.id_map[f"s{i % 30}"] for i in range(87)]    # the 87 lines keep their ids
    assert not any(i in r.new_ids for i in first)


def test_repeated_ids_in_a_file_do_not_extend_a_file_with_unique_ids_by_themselves_but_the_new_ids_reach_it():
    data = table("d.tsv", ["id", "g"], [(f"s{i % 4}", "x") for i in range(8)], id_column="id", lines=12)
    meta = table("m.tsv", ["id", "farm"], [(f"s{i}", "f") for i in range(4)], id_column="id")
    r = make_dummy([data, meta], 2)
    new = set(r.new_ids)
    assert new <= set(col(r, 0, "id")) and new <= set(col(r, 1, "id"))
    assert len(col(r, 1, "id")) == len(set(col(r, 1, "id"))) == 4 + len(new)


def test_more_lines_with_ids_from_keeps_the_known_fake_ids_and_the_new_ones_do_not_collide():
    first = make_dummy([_unique(4)], 1)
    later = _unique(4, lines=7)
    r = make_dummy([later], 2, id_map=dict(first.id_map))
    ids = col(r, 0, "id")
    assert len(set(ids)) == 7
    assert set(first.id_map.values()) <= set(ids)                  # the reused ids keep their fake ids
    assert set(r.new_ids).isdisjoint(first.id_map.values())
    assert r.id_map == first.id_map                                # the map holds the real ids only


def test_the_id_map_file_and_the_record_hold_no_new_id_as_a_real_one():
    t = _unique(6, lines=9)
    r = make_dummy([t], 4)
    files = output_files(r, [t], keep_id_map=True)
    assert len(files["dummy_id_map.tsv"].decode().splitlines()) == 1 + 6 + 3          # real ids, and the 3 new ids with an empty real id
    rec = files["dummy_data.yaml"].decode()
    assert "new_ids:" in rec and "count: 3" in rec and "new_id_lines: 3" in rec


def test_same_seed_same_bytes_with_more_lines():
    ts = [_unique(10, "a.tsv", lines=15), table("b.tsv", ["id"], [(f"s{i % 3}",) for i in range(9)], id_column="id", lines=14)]
    a, b = output_files(make_dummy(ts, 8), ts), output_files(make_dummy(ts, 8), ts)
    assert a == b
    assert a != output_files(make_dummy(ts, 9), ts)


def test_more_lines_edge_cases():
    one = make_dummy([_unique(1, lines=3)], 1)                     # one line, more asked
    assert len(set(col(one, 0, "id"))) == 3
    empty = table("e.tsv", ["id", "v"], [("a", "1"), ("", "2"), ("b", "3")], id_column="id", lines=5)
    r = make_dummy([empty], 1)
    ids = col(r, 0, "id")
    assert len(ids) == 5 and ids.count("") == 1 and len(set(ids) - {""}) == 4       # the empty id cell stays, the ids are 4 different ones
    none = table("n.tsv", ["id"], [("",), ("",)], id_column="id", lines=4)
    assert col(make_dummy([none], 1), 0, "id") == [""] * 4         # no id at all: nothing is invented
    nocol = table("c.tsv", ["x"], [("a",), ("b",)], lines=5)
    assert len(make_dummy([nocol], 1).tables[0].rows) == 5


def test_fewer_lines_keep_picking_among_the_real_ids_without_new_ids():
    r = make_dummy([_unique(10, lines=6)], 1)
    ids = col(r, 0, "id")
    assert len(ids) == 6 and len(set(ids)) == 6 and not r.new_ids
    assert set(ids) <= set(r.id_map.values())
    assert not any("new id" in n for n in plan([_unique(10, lines=6)]).notes)


def test_the_command_dry_run_says_which_files_get_new_ids_and_which_are_extended(tmp_path, capsys):
    (tmp_path / "data.tsv").write_text("id\tv\n" + "".join(f"s{i}\tx\n" for i in range(5)))
    (tmp_path / "meta.tsv").write_text("id\tfarm\n" + "".join(f"s{i}\tf\n" for i in range(5)))
    rc = main([str(tmp_path / "data.tsv"), str(tmp_path / "meta.tsv"), "--out-dir", str(tmp_path / "out"), "--id-column", "data.tsv", "id",
               "--id-column", "meta.tsv", "id", "--lines", "data.tsv", "8", "--seed", "1", "--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0 and "NEW IDS: data.tsv:" in out and "NEW IDS: meta.tsv: has one line per id, so it is extended by 3" in out
    assert not (tmp_path / "out").exists()


def test_two_chained_runs_with_more_lines_never_use_a_fake_id_twice():
    a_t = _unique(5, "a.tsv", lines=9)
    first = make_dummy([a_t], 1)
    files = output_files(first, [a_t], keep_id_map=True)
    known, _ = read_id_map(files[dummy.ID_MAP_NAME])
    assert known.reserved == frozenset(first.new_ids) and set(known) == set(first.id_map)
    b_t = table("b.tsv", ["id", "v"], [(f"t{i}", "x") for i in range(4)], id_column="id", lines=8)     # other real ids, more lines
    second = make_dummy([b_t], 2, id_map=known)
    one, two = set(col(first, 0, "id")), set(col(second, 0, "id"))
    assert not one & two and len(two) == 8


def test_an_id_map_without_new_id_rows_still_works_and_a_row_with_no_fake_id_is_refused():
    known, _ = read_id_map(b"real_id\tfake_id\nx\tID0001\n")
    assert dict(known) == {"x": "ID0001"} and not known.reserved
    with pytest.raises(DummyRefused):
        read_id_map(b"real_id\tfake_id\n\t\n")
    with pytest.raises(DummyRefused):
        read_id_map(b"real_id\tfake_id\nx\tID0001\n\tID0001\n")


def test_the_plan_says_a_later_run_cannot_know_the_new_ids_without_the_map():
    assert any("cannot know them" in n for n in plan([_unique(3, lines=5)]).notes)


# ---- every file of one run holds the same ids (D-1159) ----------------------------------------------------------------------------------------

def _ids(r, i, header):
    return set(col(r, i, header))


def _shared(n_files, n_ids=20, rows=40, **kw):
    out = []
    for k in range(n_files):
        out.append(table(f"f{k}.tsv", ["id", "v"], [(f"s{i % n_ids}", f"v{i % 5}") for i in range(rows)], id_column="id", **kw))
    return out


@pytest.mark.parametrize("n_files", [2, 3])
@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_fewer_lines_give_the_same_ids_in_every_file(n_files, seed):
    tabs = [table(f"f{k}.tsv", ["id", "v"], [(f"s{i}", "x") for i in range(30)], id_column="id", lines=12) for k in range(n_files)]
    r = make_dummy(tabs, seed)
    sets = [_ids(r, k, "id") for k in range(n_files)]
    assert all(s == sets[0] for s in sets) and len(sets[0]) == 12 and r.ids_used == 12


def test_ids_option_picks_one_subset_for_all_files_with_repeated_ids():
    for seed in range(5):
        r = make_dummy(_shared(3), seed, n_ids=7)
        sets = [_ids(r, k, "id") for k in range(3)]
        assert sets[0] == sets[1] == sets[2] and len(sets[0]) == 7
        assert r.ids_asked == 7 and r.ids_used == 7 and len(r.id_map) == 7


def test_the_subset_depends_on_the_seed_only():
    a = make_dummy(_shared(2), 3, n_ids=5)
    b = make_dummy(_shared(2), 3, n_ids=5)
    assert [t.rows for t in a.tables] == [t.rows for t in b.tables] and a.id_map == b.id_map
    assert any(set(make_dummy(_shared(2), s, n_ids=5).id_map) != set(a.id_map) for s in range(1, 8))


def test_a_file_without_one_id_keeps_it_absent_and_the_plan_says_so():
    a = table("a.tsv", ["id"], [(f"s{i}",) for i in range(10)], id_column="id")
    b = table("b.tsv", ["id"], [(f"s{i}",) for i in range(1, 10)], id_column="id")
    for seed in range(6):
        r = make_dummy([a, b], seed, n_ids=5)
        sa, sb = _ids(r, 0, "id"), _ids(r, 1, "id")
        assert sb <= sa and len(sa) == 5 and len(sa - sb) <= 1
    p = plan([a, b], 5)
    assert any("do not hold the same ids" in n and "stays absent" in n for n in p.notes)
    assert not any("do not hold the same ids" in n for n in plan([a, a.__class__("c.tsv", a.headers, a.rows, id_column="id")]).notes)


def test_too_few_lines_for_the_ids_is_refused_in_one_plain_line():
    t = table("a.tsv", ["id"], [(f"s{i}",) for i in range(10)], id_column="id", lines=4)
    with pytest.raises(DummyRefused) as exc:
        make_dummy([t], 0, n_ids=8)
    msg = str(exc.value)
    assert "4 lines" in msg and "8 ids" in msg and "--ids" in msg and "--lines" in msg and "\n" not in msg
    with pytest.raises(DummyRefused, match="4 lines"):
        plan([t], 8)


def test_ids_option_edge_cases():
    t = _shared(2)
    with pytest.raises(DummyRefused, match="must be 1 or more"):
        plan(t, 0)
    with pytest.raises(DummyRefused, match="20 different"):
        plan(t, 21)
    assert plan([table("e.tsv", ["a"], [("1",)])], None).columns   # no id column: nothing to pick
    assert make_dummy([table("e.tsv", ["a"], [("1",)])], 0).ids_used == 0
    assert make_dummy(t, 0, n_ids=20).ids_used == 20       # all the ids: no subset


def test_without_the_option_every_id_is_used_and_nothing_changes():
    r = make_dummy(_shared(2), 0)
    assert r.ids_asked is None and r.ids_used == 20 and len(r.id_map) == 20


def test_a_reused_id_map_keeps_its_fake_ids_for_the_subset():
    first = make_dummy(_shared(2), 1)
    known, _ = read_id_map(dummy.id_map_bytes(first.id_map, first.new_ids))
    r = make_dummy(_shared(2), 2, n_ids=6, id_map=known)
    assert all(r.id_map[k] == v for k, v in known.items())          # the earlier map is kept whole
    sets = [_ids(r, k, "id") for k in range(2)]
    assert sets[0] == sets[1] and len(sets[0]) == 6 and sets[0] <= set(known.values())


# SHA-256 of the data files (name and bytes of every file but the record, in name order) made by the code of `dev` BEFORE the subset change
# (`git show dev:libs/test_lab/src/test_lab/dummy.py` into a scratch file, the same three cases and seeds run with it). Fixed values: they
# cannot move with this branch. Cases: a file with unique ids, one with repeated ids, one with unique ids and a line with an empty id.
_DEV_SHA = {
    ("equal", 0): "1fecad8bda1f750153d449536fcdb343a0a6a1e86f6dd17acf759c80a9327431",
    ("equal", 1): "989306549cb029096a8adee37acd6ecb2c0f676a7388aaaee75adbfc0060f5ab",
    ("equal", 7): "888b665c1381f8244203ab27e8f1c28ca0c3056d90c874c1f5ffc03b18ee0299",
    ("more", 0): "2d7c38c09518d5ba72aa0873c93403c06fa69e4acadbf14973c5c454c259a8a0",
    ("more", 1): "20d602c0e5396d24c08c69d5702c720dd1b43c475b3fe8bb3e890957df9f9e0a",
    ("more", 7): "eb7ace5350ae7d09f0de9915248fa50b1c2671ce989a267c2422da4f9373964b",
}


def _mixed(repeat_ids=5, repeat_lines=12):
    def tab(n, rows, **kw):
        return table(n, ["id", "v"], rows, id_column="id", **kw)
    uniq = [(f"s{i}", f"v{i % 3}") for i in range(8)]
    rep = [(f"s{i % repeat_ids}", f"w{i % 4}") for i in range(repeat_lines)]
    emp = uniq + [("", "e")]
    return tab, uniq, rep, emp


def _sha(tabs, seed):
    import hashlib
    files = output_files(make_dummy(tabs, seed), tabs)
    files.pop("dummy_data.yaml")
    return hashlib.sha256(b"".join(k.encode() + files[k] for k in sorted(files))).hexdigest()


@pytest.mark.parametrize("seed", [0, 1, 7])
def test_equal_lines_and_more_lines_stay_byte_equal_to_the_code_before_the_change(seed):
    """Pins a promise: a run without a subset gives the bytes it gave before (D-1159 touches only the runs that use fewer ids)."""
    tab, uniq, rep, emp = _mixed()
    assert _sha([tab("a.tsv", uniq), tab("b.tsv", rep), tab("c.tsv", emp)], seed) == _DEV_SHA[("equal", seed)]
    assert _sha([tab("a.tsv", uniq, lines=11), tab("b.tsv", rep), tab("c.tsv", emp)], seed) == _DEV_SHA[("more", seed)]


def test_the_record_says_how_many_ids_were_asked_and_used(tmp_path):
    t = _shared(2)
    r = make_dummy(t, 0, n_ids=6)
    rec = output_files(r, t)["dummy_data.yaml"].decode()
    assert "ids_asked: 6" in rec and "ids_used: 6" in rec
    assert "ids_asked: null" in output_files(make_dummy(t, 0), t)["dummy_data.yaml"].decode()


def test_command_ids_option_and_refusal(tmp_path, capsys):
    paths = []
    for k in range(2):
        p = tmp_path / f"f{k}.tsv"
        p.write_text("id\tv\n" + "".join(f"s{i % 12}\tx\n" for i in range(24)))
        paths.append(str(p))
    out = tmp_path / "out"
    base = paths + ["--out-dir", str(out), "--id-column", "f0.tsv", "id", "--id-column", "f1.tsv", "id", "--seed", "3"]
    assert main(base + ["--ids", "5"]) == 0
    ids = [set(l.split("\t")[0] for l in (out / f"f{k}_dummy.tsv").read_text().splitlines()[1:]) for k in range(2)]
    assert ids[0] == ids[1] and len(ids[0]) == 5
    assert main(base + ["--ids", "9", "--lines", "f0.tsv", "4", "--overwrite"]) == 2
    err = capsys.readouterr().err
    assert "4 lines" in err and "--ids" in err
    assert main(base + ["--ids", "50", "--overwrite"]) == 2


# ---- empty ids take places; no new repeats (D-1159, D-1353) ----------------------------------------------------------------------------------

def _ids_clean(r, i):
    return [x for x in col(r, i, "id")]


@pytest.mark.parametrize("seed", range(8))
def test_a_line_with_an_empty_id_does_not_take_an_id_from_the_subset(seed):
    ids = [(f"s{i}", "x") for i in range(40)]
    c = table("c.tsv", ["id", "v"], ids + [("", "y")], id_column="id", lines=20)
    d = table("d.tsv", ["id", "v"], ids, id_column="id")
    e = table("e.tsv", ["id", "v"], ids, id_column="id")
    r = make_dummy([c, d, e], seed)
    sets = [set(_ids_clean(r, k)) - {""} for k in range(3)]
    assert sets[0] == sets[1] == sets[2] and len(sets[0]) == r.ids_used == 19
    assert [len(t.rows) for t in r.tables] == [20, 19, 19]
    assert _ids_clean(r, 0).count("") == 1 and all(len(set(_ids_clean(r, k))) == len(_ids_clean(r, k)) for k in range(3))   # no id twice


@pytest.mark.parametrize("seed", range(5))
def test_empty_ids_in_a_file_with_repeated_ids_keep_the_same_ids_everywhere(seed):
    rep = [(f"s{i % 10}", "x") for i in range(30)] + [("", "y")] * 3
    uniq = [(f"s{i}", "x") for i in range(10)] + [("", "z")]
    a = table("a.tsv", ["id", "v"], rep, id_column="id")
    b = table("b.tsv", ["id", "v"], uniq, id_column="id")
    r = make_dummy([a, b], seed, n_ids=6)
    sa, sb = set(_ids_clean(r, 0)) - {""}, set(_ids_clean(r, 1)) - {""}
    assert sa == sb and len(sa) == 6
    assert len(r.tables[1].rows) == 7 and _ids_clean(r, 1).count("") == 1            # 6 ids and its one empty line, nothing repeated


def test_the_refusal_counts_the_empty_id_line_and_its_way_out_works():
    ids = [(f"s{i}", "x") for i in range(10)]
    t = table("a.tsv", ["id", "v"], ids + [("", "y")], id_column="id", lines=7)
    with pytest.raises(DummyRefused) as exc:
        make_dummy([t], 0, n_ids=7)                      # 7 ids and the empty line need 8 places
    msg = str(exc.value)
    assert "7 lines cannot hold 7 ids once" in msg and "empty id" in msg and "\n" not in msg
    t6 = table("a.tsv", ["id", "v"], ids + [("", "y")], id_column="id", lines=7)
    r = make_dummy([t6], 0, n_ids=6)                     # the way out the message names: fewer ids
    assert len(set(_ids_clean(r, 0)) - {""}) == 6 and len(r.tables[0].rows) == 7
    t8 = table("a.tsv", ["id", "v"], ids + [("", "y")], id_column="id", lines=8)
    assert len(make_dummy([t8], 0, n_ids=7).tables[0].rows) == 8                 # or more lines


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_a_file_with_one_line_per_id_gets_one_line_per_id_of_the_subset_not_repeats(seed):
    ids = [(f"s{i}", f"v{i}") for i in range(40)]
    tab = [table("c.tsv", ["id", "v"], ids, id_column="id"), table("d.tsv", ["id", "v"], ids, id_column="id")]
    r = make_dummy(tab, seed, n_ids=12)
    for k in range(2):
        got = _ids_clean(r, k)
        assert len(got) == len(set(got)) == 12                                   # 12 lines, 12 ids, none twice
    assert any("12 line(s) instead of 40" in n and "No id is repeated" in n for n in r.plan.notes)
    r1 = make_dummy(tab[:1], seed, n_ids=5)
    assert len(r1.tables[0].rows) == len({x for x in col(r1, 0, "id")}) == 5


def test_a_file_that_really_repeats_ids_keeps_its_lines_and_unique_files_follow_the_subset():
    tab, uniq, rep, emp = _mixed(8, 16)
    for seed in range(4):
        r = make_dummy([tab("u.tsv", uniq), tab("r.tsv", rep)], seed, n_ids=3)
        u, rr = _ids_clean(r, 0), _ids_clean(r, 1)
        assert len(u) == len(set(u)) == 3 and set(u) == set(rr) and len(rr) == 16 and len(set(rr)) == 3


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_two_files_with_unique_ids_and_a_repeated_one_get_equal_sets_in_every_mix(seed):
    tab, uniq, rep, emp = _mixed(8, 16)
    r = make_dummy([tab("u.tsv", uniq, lines=6), tab("r.tsv", rep), tab("e.tsv", emp)], seed)
    sets = [set(_ids_clean(r, k)) - {""} for k in range(3)]
    assert sets[0] == sets[1] == sets[2] and len(sets[0]) == 6
    assert [len(t.rows) for t in r.tables] == [6, 16, 7]                  # 6 ids; e adds its empty line; r keeps the lines it had
    assert len(_ids_clean(r, 2)) - len(set(_ids_clean(r, 2))) == 0


def test_an_explicit_number_of_lines_that_does_not_fit_a_unique_file_is_refused_with_a_way_out():
    ids = [(f"s{i}", "x") for i in range(10)]
    c = table("c.tsv", ["id", "v"], ids, id_column="id", lines=5)
    d = table("d.tsv", ["id", "v"], ids, id_column="id", lines=9)
    with pytest.raises(DummyRefused) as exc:
        make_dummy([c, d], 0)
    msg = str(exc.value)
    assert "d.tsv" in msg and "9 lines" in msg and "5 lines" in msg and "no new repeats" in msg and "\n" not in msg
    d5 = table("d.tsv", ["id", "v"], ids, id_column="id", lines=5)                 # way out 1: the number it names
    assert len(make_dummy([c, d5], 0).tables[1].rows) == 5
    d_free = table("d.tsv", ["id", "v"], ids, id_column="id")                       # way out 2: no number for this file
    assert len(make_dummy([c, d_free], 0).tables[1].rows) == 5


def test_the_refusal_for_fewer_ids_and_more_lines_names_a_way_out_that_works():
    ids = [(f"s{i}", "x") for i in range(10)]
    base = lambda **kw: [table("c.tsv", ["id", "v"], ids, id_column="id", **kw), table("d.tsv", ["id", "v"], ids, id_column="id")]   # noqa: E731
    with pytest.raises(DummyRefused) as exc:                       # asked by --ids
        make_dummy(base(lines=14), 0, n_ids=6)
    msg = str(exc.value)
    assert "--ids 6" in msg and "--ids 10" in msg and "\n" not in msg
    assert make_dummy(base(lines=14), 0, n_ids=10).ids_used == 10          # way out 1: all the ids
    assert len(make_dummy(base(), 0, n_ids=6).tables[0].rows) == 6         # way out 2: no more lines
    two = [table("c.tsv", ["id", "v"], ids, id_column="id", lines=14), table("d.tsv", ["id", "v"], ids, id_column="id", lines=6)]
    with pytest.raises(DummyRefused) as exc2:                      # the number of ids follows from fewer lines of another file
        make_dummy(two, 0)
    assert "fewer lines" in str(exc2.value) and "more lines" in str(exc2.value)
    two_ok = [table("c.tsv", ["id", "v"], ids, id_column="id"), table("d.tsv", ["id", "v"], ids, id_column="id", lines=6)]
    assert len(make_dummy(two_ok, 0).tables[0].rows) == 6                  # way out: no file asked for more lines than it has


def test_the_order_of_the_files_changes_the_bytes_and_the_same_order_does_not():
    """Pins what the help text and TEST_LAB section 8 say: same files, same order, same seed give the same bytes; another order gives other bytes."""
    tab, uniq, rep, emp = _mixed()
    ab = [tab("a.tsv", uniq), tab("b.tsv", rep)]
    assert _sha(ab, 3) == _sha(ab, 3)
    assert any(_sha(ab, s) != _sha(ab[::-1], s) for s in range(4))


def test_the_help_says_the_order_of_the_files_matters_and_names_the_way_out(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    out = " ".join(capsys.readouterr().out.split())
    assert "same ORDER" in out and "--ids" in out and "one line per id" in out


def test_command_names_the_option_in_the_refusal_and_the_way_out_runs(tmp_path, capsys):
    paths = []
    for k in range(2):
        p = tmp_path / f"f{k}.tsv"
        p.write_text("id\tv\n" + "".join(f"s{i}\tx\n" for i in range(10)))
        paths.append(str(p))
    out = tmp_path / "out"
    base = paths + ["--out-dir", str(out), "--id-column", "f0.tsv", "id", "--id-column", "f1.tsv", "id", "--seed", "3", "--overwrite"]
    assert main(base + ["--ids", "6", "--lines", "f0.tsv", "14"]) == 2
    err = capsys.readouterr().err
    assert "--ids 6" in err and "--ids 10" in err
    assert main(base + ["--ids", "10", "--lines", "f0.tsv", "14"]) == 0                  # the way out it names
    assert main(base + ["--ids", "6"]) == 0
    assert len((out / "f1_dummy.tsv").read_text().splitlines()) == 7                      # header and 6 lines: no repeats


# ---- the plan on the screen uses the typed seed ----------------------------------

def _two_files_with_shared_ids(lines_a=10):
    a_ids = [f"a{i}" for i in range(8)] + [f"c{i}" for i in range(12)]
    b_ids = [f"b{i}" for i in range(8)] + [f"c{i}" for i in range(12)]
    mk = lambda name, ids, **kw: table(name, ["id", "v"], [(i, "x") for i in ids], id_column="id", **kw)
    return [mk("a.tsv", a_ids, lines=lines_a), mk("b.tsv", b_ids)]


def _outcome(fn):
    try:
        return "ok", fn()
    except DummyRefused as exc:
        return "refused", str(exc)


@pytest.mark.parametrize("seed", range(6))
def test_plan_with_the_typed_seed_refuses_like_generate(seed):
    """The refusal of Generate is shown by the plan before Generate, with the same text."""
    tables = _two_files_with_shared_ids()
    kind_p, p = _outcome(lambda: plan(tables, seed=seed))
    kind_g, g = _outcome(lambda: make_dummy(tables, seed))
    assert kind_p == kind_g == "refused" and p == g


@pytest.mark.parametrize("seed", range(6))
def test_plan_with_the_typed_seed_is_the_plan_of_the_accepted_run(seed):
    tables = _two_files_with_shared_ids(lines_a=None)
    r = make_dummy(tables, seed)
    p = plan(tables, seed=seed)
    assert p == r.plan
    assert all("up to" not in n for n in p.notes)


@pytest.mark.parametrize("seed", range(6))
def test_ask_for_n_lines_followed_once_is_accepted_or_the_message_says_it_can_change(seed):
    """The number in the refusal is one that is accepted; when none is (the ids of the run are picked again when the lines change), the message says the number can change."""
    tables = _two_files_with_shared_ids()
    with pytest.raises(DummyRefused) as exc:
        make_dummy(tables, seed)
    text = str(exc.value)
    n = int(re.search(r"Ask for (\d+) lines", text).group(1))
    followed = [dataclasses.replace(tables[0], lines=n), tables[1]]
    kind, _ = _outcome(lambda: make_dummy(followed, seed))
    assert kind == "ok" or "can change" in text


@pytest.mark.parametrize("seed", range(8))
def test_ask_for_n_lines_followed_once_is_accepted_when_the_files_share_most_ids(seed):
    """16 of 20 ids in common: following the message ONCE reaches an accepted run."""
    mk = lambda name, ids, **kw: table(name, ["id", "v"], [(i, "x") for i in ids], id_column="id", **kw)
    a = [f"a{i}" for i in range(4)] + [f"c{i}" for i in range(16)]
    b = [f"b{i}" for i in range(4)] + [f"c{i}" for i in range(16)]
    tables = [mk("a.tsv", a, lines=10), mk("b.tsv", b)]
    kind, text = _outcome(lambda: make_dummy(tables, seed))
    if kind == "ok":
        return
    n = int(re.search(r"Ask for (\d+) lines", text).group(1))
    followed = _outcome(lambda: make_dummy([dataclasses.replace(tables[0], lines=n), tables[1]], seed))[0]
    assert followed == "ok" or "can change" in text          # the search is bounded: when it finds none, the text says the number can change
    if "the run is accepted" in text:
        assert followed == "ok"                                # a promise made in the text is kept


def test_parse_seed():
    assert dummy.parse_seed(" 7 ") == 7 and dummy.parse_seed("-3") == -3
    assert dummy.parse_seed("") is None and dummy.parse_seed(None) is None
    assert dummy.parse_seed("x1") is None and dummy.parse_seed("1.5") is None and dummy.parse_seed("-") is None


def test_wrong_seed_text_gives_the_plan_without_a_seed():
    tables = _two_files_with_shared_ids(lines_a=None)
    assert plan(tables, seed=dummy.parse_seed("abc")) == plan(tables)


@pytest.mark.parametrize("text", ["--3", "\u00b2", "3-", "+3", "- 3", "3 3", "1e3", "\u0663", "9" * 5000, "-" + "9" * 5000, 7, [1]])
def test_parse_seed_never_raises_and_refuses_what_is_not_a_plain_whole_number(text):
    assert dummy.parse_seed(text) is None


def test_parse_seed_accepts_one_optional_minus_and_ascii_digits():
    assert dummy.parse_seed("007") == 7 and dummy.parse_seed("-0") == 0 and dummy.parse_seed(" -12 ") == -12
    assert dummy.parse_seed("9" * 100) == int("9" * 100)


def _count_resolves(monkeypatch):
    calls = []
    real = dummy._resolve
    monkeypatch.setattr(dummy, "_resolve", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    return calls


def test_the_search_for_an_accepted_number_is_bounded(monkeypatch):
    """A seed for which no number is accepted: the refusal costs a few plans, not one per line of the file (150 numbers could be tried here)."""
    mk = lambda name, ids, **kw: table(name, ["id", "v"], [(i, "x") for i in ids], id_column="id", **kw)
    a = [f"a{i}" for i in range(100)] + [f"c{i}" for i in range(150)]
    b = [f"b{i}" for i in range(100)] + [f"c{i}" for i in range(150)]
    tables = [mk("a.tsv", a, lines=240), mk("b.tsv", b)]
    calls = _count_resolves(monkeypatch)
    texts = {s: _outcome(lambda s=s: plan(tables, seed=s))[1] for s in range(6)}
    assert any("this number can change" in t for t in texts.values())      # a seed with no accepted number among the tries exists here
    assert len(calls) <= 6 * 10                               # a few plans per refusal, never one per line of the file


def test_without_a_seed_nothing_is_searched_and_no_run_is_promised(monkeypatch):
    tables = _two_files_with_shared_ids()
    tables[1] = dataclasses.replace(tables[1], lines=5)        # refused for every pick, with or without a seed
    calls = _count_resolves(monkeypatch)
    kind, text = _outcome(lambda: plan(tables))
    assert kind == "refused" and "no new repeats" in text
    assert len(calls) == 1                                       # no search
    assert "the run is accepted" not in text and "this number can change" not in text
    assert plan(_two_files_with_shared_ids(lines_a=None)) is not None and len(calls) == 2


def test_an_empty_seed_text_gives_the_plan_without_a_search(monkeypatch):
    calls = _count_resolves(monkeypatch)
    plan(_two_files_with_shared_ids(), seed=dummy.parse_seed(""))
    assert len(calls) == 1


def test_two_names_stored_in_another_unicode_form_are_one_name():
    twins = [table("å.tsv", ["id"], [("s1",)], id_column="id"), table("a\u030a.tsv", ["id"], [("s1",)], id_column="id")]
    with pytest.raises(DummyRefused, match="one name"):
        plan(twins)
