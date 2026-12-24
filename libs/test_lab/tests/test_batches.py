"""Stack batches, step A (TB1): `test_lab.batches`. Design: .claude/design/spaces/TEST_LAB.md section 10. Decisions: D-1211, D-1213, D-1216 to D-1220, D-1223, D-1230 to D-1237, D-1248, D-1254.

Each test can fail: the mutations tried by hand are listed in tmpAI/reports/tb1_builder.md.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/test_lab/tests/test_batches.py -q   (with every lib's src folder on PYTHONPATH)
"""
import ast
import hashlib
from pathlib import Path

import pytest
from openpyxl import Workbook

from test_lab import batches
from test_lab.batches import Batch, StackRefused, log_text, propose_types, stack, write_stacked

SRC = Path(batches.__file__)


def put(tmp_path, batch, name, text, encoding="utf-8"):
    folder = tmp_path / batch
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(text.encode(encoding) if isinstance(text, str) else text)
    return path


def make(tmp_path, spec):
    """spec: {batch: {file name: text}} -> list of Batch, in the order of the dict."""
    return [Batch(b, [put(tmp_path, b, n, t) for n, t in files.items()]) for b, files in spec.items()]


AMR1 = "sample_id\tgene\tidentity\nS001\tblaTEM\t99.5\nS002\tmecA\t98\n"
AMR2 = "sample_id\tgene\tidentity\nS003\tblaTEM\t97.25\nS004\tmecA\t100\n"


def refused(batches_, types, **kw):
    with pytest.raises(StackRefused) as exc:
        stack(batches_, types, "sample_id", **kw)
    return exc.value


# ---- the stack ------------------------------------------------------------------------------------------------------------------

def test_two_batches_are_stacked_with_the_batch_column_last(tmp_path):
    bs = make(tmp_path, {"run1": {"amr.tsv": AMR1}, "run2": {"amr.tsv": AMR2}})
    s = stack(bs, ["amr.tsv"], "sample_id")
    t = s.types[0]
    assert t.headers == ("sample_id", "gene", "identity", "batch")
    assert t.rows == (("S001", "blaTEM", "99.5", "run1"), ("S002", "mecA", "98", "run1"), ("S003", "blaTEM", "97.25", "run2"), ("S004", "mecA", "100", "run2"))
    assert t.to_bytes().decode().splitlines()[0] == "sample_id\tgene\tidentity\tbatch"


def test_one_batch_is_stacked_and_gets_its_batch_column(tmp_path):
    bs = make(tmp_path, {"only": {"amr.tsv": AMR1}})
    s = stack(bs, ["amr.tsv"], "sample_id")
    assert [r[-1] for r in s.types[0].rows] == ["only", "only"]
    assert propose_types(bs).proposed == ("amr.tsv",)


def test_the_batches_keep_the_order_given_and_cells_are_not_changed(tmp_path):
    odd = "sample_id\tnote\n S001 \t001\nS002\t\"a\tb\"\n"
    bs = make(tmp_path, {"b": {"x.tsv": odd}, "a": {"x.tsv": odd}})
    s = stack(bs, ["x.tsv"], "sample_id")
    assert [r[-1] for r in s.types[0].rows] == ["b", "b", "a", "a"]
    assert s.types[0].rows[0][:2] == (" S001 ", "001")             # nothing trimmed, nothing converted (D-1247)
    assert s.types[0].rows[1][1] == "a\tb"


def test_a_repeated_id_and_two_look_alikes_pass_through_untouched(tmp_path):
    """Step A never merges and never drops: the repeats and the look-alikes are step B's (TB2), after the cleaning tool (D-1254)."""
    b1 = "sample_id\tv\nS060\t1\nS010\t2\n"
    b2 = "sample_id\tv\nS60\t3\nS010\t4\nS010\t5\n"
    s = stack(make(tmp_path, {"r1": {"a.tsv": b1}, "r2": {"a.tsv": b2}}), ["a.tsv"], "sample_id")
    assert [r[0] for r in s.types[0].rows] == ["S060", "S010", "S60", "S010", "S010"]


def test_several_types_are_stacked_apart(tmp_path):
    bs = make(tmp_path, {"r1": {"amr.tsv": AMR1, "vir.tsv": "sample_id\tx\nS001\t1\n"}, "r2": {"amr.tsv": AMR2, "vir.tsv": "sample_id\tx\nS003\t2\n"}})
    s = stack(bs, ["amr.tsv", "vir.tsv"], "sample_id")
    assert [t.name for t in s.types] == ["amr.tsv", "vir.tsv"]
    assert [len(t.rows) for t in s.types] == [4, 2]


def test_a_file_that_is_not_a_confirmed_type_is_not_used(tmp_path):
    bs = make(tmp_path, {"r1": {"amr.tsv": AMR1, "other.tsv": "x\n1\n"}, "r2": {"amr.tsv": AMR2}})
    s = stack(bs, ["amr.tsv"], "sample_id")
    assert [t.name for t in s.types] == ["amr.tsv"]
    assert [(u.batch, u.file) for u in s.unmatched] == [("r1", "other.tsv")]         # TB1b: a file no pattern took is listed (and in the log), not a warning


# ---- columns and order ----------------------------------------------------------------------------------------------------------

def test_another_column_set_stops_and_names_the_column_and_the_batch(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tgene\tcoverage\nS1\tg\t5\n"}, "r2": {"a.tsv": "sample_id\tgene\nS2\tg\n"}, "r3": {"a.tsv": "sample_id\tgene\tcoverage\nS3\tg\t6\n"}})
    e = refused(bs, ["a.tsv"])
    [p] = e.problems
    assert p.kind == "columns" and p.batch == "r2" and p.line == 1
    assert "lacks the column `coverage`" in p.message and "Nothing was filled in. Nothing was written." in p.message


def test_an_extra_column_stops_too(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tgene\nS1\tg\n"}, "r2": {"a.tsv": "sample_id\tgene\textra\nS2\tg\t1\n"}})
    [p] = refused(bs, ["a.tsv"]).problems
    assert p.kind == "columns" and "extra" in p.message


def test_another_order_stops_and_nothing_is_reordered(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tgene\tidentity\nS1\tg\t1\n"}, "r2": {"a.tsv": "sample_id\tidentity\tgene\nS2\t1\tg\n"}})
    [p] = refused(bs, ["a.tsv"]).problems
    assert p.kind == "order" and "another order" in p.message


def test_every_problem_is_listed_at_once(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tgene\nS1\tg\n", "b.tsv": "sample_id\tx\nS1\t1\n"},
                         "r2": {"a.tsv": "sample_id\tgene\textra\nS2\tg\t1\n", "b.tsv": "sample_id\tx\nS1\t1\nS9\t1\t2\n"}})
    kinds = sorted(p.kind for p in refused(bs, ["a.tsv", "b.tsv"]).problems)
    assert kinds == ["columns", "width"]


# ---- kinds of values ------------------------------------------------------------------------------------------------------------

def test_another_kind_in_one_batch_stops_with_batches_and_an_example(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tlength\nS1\t100\nS2\t200\n"}, "r2": {"a.tsv": "sample_id\tlength\nS3\tlong\nS4\t300\n"}})
    [p] = refused(bs, ["a.tsv"]).problems
    assert p.kind == "kinds"
    assert "numbers in batch r1" in p.message and "text in batch r2" in p.message and "`long`" in p.message and "line 2" in p.message
    assert "Nothing was converted." in p.message


def test_whole_numbers_and_decimals_with_a_point_do_not_stop(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\nS2\t2\n"}, "r2": {"a.tsv": "sample_id\tx\nS3\t1.5\nS4\t-0.25\n"}})
    s = stack(bs, ["a.tsv"], "sample_id")
    assert [r[1] for r in s.types[0].rows] == ["1", "2", "1.5", "-0.25"]      # nothing converted


def test_a_decimal_comma_is_text_and_stops_against_numbers(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1.5\n"}, "r2": {"a.tsv": "sample_id\tx\nS2\t1,5\n"}})
    assert refused(bs, ["a.tsv"]).problems[0].kind == "kinds"


def test_dates_and_text_are_different_kinds(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\td\nS1\t2026-01-05\n"}, "r2": {"a.tsv": "sample_id\td\nS2\t05/01/2026\n"}})
    assert refused(bs, ["a.tsv"]).problems[0].kind == "kinds"


def test_empty_cells_and_missing_words_have_no_kind(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\ty\nS1\t1\t\nS2\tNA\t\n"}, "r2": {"a.tsv": "sample_id\tx\ty\nS3\t\tabc\nS4\t2.5\t\n"}})
    stack(bs, ["a.tsv"], "sample_id")                                         # no stop


def test_a_column_of_mixed_values_is_text(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\nS2\tabc\n"}, "r2": {"a.tsv": "sample_id\tx\nS3\t5\n"}})
    [p] = refused(bs, ["a.tsv"]).problems
    assert "text in batch r1" in p.message and "`abc`" in p.message


def test_the_id_column_is_not_compared_for_kinds(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\n001\t1\n"}, "r2": {"a.tsv": "sample_id\tx\nS002\t2\n"}})
    stack(bs, ["a.tsv"], "sample_id")


def test_a_type_ticked_missing_in_every_batch_is_skipped_with_the_notes_only(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"a.tsv": AMR2}})
    s = stack(bs, ["a.tsv", "gone.tsv"], "sample_id", missing_ok=[("gone.tsv", "r1"), ("gone.tsv", "r2")])
    assert [t.name for t in s.types] == ["a.tsv"]
    assert sorted(n.batch for n in s.notes if n.kind == "missing_file") == ["r1", "r2"]


# ---- file names, Excel, missing files -------------------------------------------------------------------------------------------

def test_the_same_file_name_gives_the_type_and_a_different_name_gives_none(tmp_path):
    bs = make(tmp_path, {"r1": {"amr.tsv": AMR1}, "r2": {"run2_amr.tsv": AMR2}})
    p = propose_types(bs)
    assert p.proposed == ()                                                   # no part of a name is dropped (D-1230)
    assert {t.name for t in p.types} == {"amr.tsv", "run2_amr.tsv"}
    assert [n.kind for n in p.notes] == ["one_batch_only", "one_batch_only"]
    assert all("no part of a name is dropped" in n.message for n in p.notes)
    q = propose_types(make(tmp_path / "x", {"r1": {"amr.tsv": AMR1}, "r2": {"amr.tsv": AMR2}}))
    assert q.proposed == ("amr.tsv",) and q.notes == ()


def test_a_name_in_some_batches_is_a_type_with_a_gap(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"a.tsv": AMR2}, "r3": {"b.tsv": AMR1}})
    rows = {t.name: t for t in propose_types(bs).types}
    assert rows["a.tsv"].proposed and rows["a.tsv"].missing_in == ("r3",)
    assert not rows["b.tsv"].proposed


@pytest.mark.parametrize("name", ["book.xlsx", "book.xlsm", "old.xls"])
def test_an_excel_file_is_refused_with_the_words(tmp_path, name):
    wb = Workbook()
    wb.save(tmp_path / "w.xlsx")
    bs = [Batch("r1", [put(tmp_path, "r1", "a.tsv", AMR1), put(tmp_path, "r1", name, (tmp_path / "w.xlsx").read_bytes())]), Batch("r2", [put(tmp_path, "r2", "a.tsv", AMR2)])]
    assert propose_types(bs).problems[0].kind == "excel"
    e = refused(bs, ["a.tsv"])
    assert [p.kind for p in e.problems] == ["excel"]
    assert "Convert them to tab-separated text first. Nothing was changed." in e.problems[0].message


def test_a_missing_file_stops_without_the_tick_and_warns_with_it(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"other.tsv": "x\n1\n"}, "r3": {"a.tsv": AMR2}})
    [p] = refused(bs, ["a.tsv"]).problems
    assert p.kind == "missing_file" and p.batch == "r2"
    s = stack(bs, ["a.tsv"], "sample_id", missing_ok=[("a.tsv", "r2")])
    assert [r[-1] for r in s.types[0].rows] == ["r1", "r1", "r3", "r3"]
    assert [n.kind for n in s.notes if n.kind == "missing_file"] == ["missing_file"]
    assert s.missing_ticked == (("a.tsv", "r2"),)


# ---- empty rows, empty batch, header and width refusals -------------------------------------------------------------------------

def test_empty_rows_inside_a_file_are_removed_with_a_warning(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\n\t\n   \t \nS2\t2\n"}})
    s = stack(bs, ["a.tsv"], "sample_id")
    assert [r[0] for r in s.types[0].rows] == ["S1", "S2"]
    [n] = [n for n in s.notes if n.kind == "empty_rows"]
    assert n.lines == (3, 4) and "2 empty row(s) removed" in n.message and n.batch == "r1"


def test_empty_rows_at_the_end_of_a_file_are_removed_without_a_warning(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\nS2\t2\n\n\t\n"}})
    s = stack(bs, ["a.tsv"], "sample_id")
    assert len(s.types[0].rows) == 2
    assert [n for n in s.notes if n.kind == "empty_rows"] == []
    assert s.types[0].counts[0].empty_rows_removed == 2                       # still counted in the log


def test_empty_lines_before_the_header_warn(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "\n\nsample_id\tx\nS1\t1\n"}})
    s = stack(bs, ["a.tsv"], "sample_id")
    assert [n.lines for n in s.notes if n.kind == "empty_rows"] == [(1, 2)]


def test_a_batch_with_a_header_only_does_not_stop_and_is_not_a_missing_file(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"a.tsv": "sample_id\tgene\tidentity\n"}})
    s = stack(bs, ["a.tsv"], "sample_id")
    assert len(s.types[0].rows) == 2
    assert [n.kind for n in s.notes] == ["no_rows"]
    bs2 = make(tmp_path / "y", {"r1": {"a.tsv": AMR1}, "r2": {}})
    assert refused(bs2, ["a.tsv"]).problems[0].kind == "missing_file"         # an empty file and a missing file are not the same


def test_a_header_name_twice_a_short_row_and_an_empty_file_are_refused_with_file_and_line(tmp_path):
    bs = make(tmp_path, {"r1": {"dup.tsv": "sample_id\tx\tx\nS1\t1\t2\n", "short.tsv": "sample_id\tx\nS1\t1\nS2\n", "empty.tsv": ""}})
    e = refused(bs, ["dup.tsv", "short.tsv", "empty.tsv"])
    by = {p.file: p for p in e.problems}
    assert by["dup.tsv"].kind == "header_twice" and by["dup.tsv"].line == 1
    assert by["short.tsv"].kind == "width" and by["short.tsv"].line == 3
    assert by["empty.tsv"].kind == "read" and "empty" in by["empty.tsv"].message


def test_a_long_row_is_refused_not_cut(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\t2\n"}})
    assert refused(bs, ["a.tsv"]).problems[0].kind == "width"


def test_a_byte_that_does_not_decode_stops_with_its_line(tmp_path):
    bs = [Batch("r1", [put(tmp_path, "r1", "a.tsv", b"sample_id\tx\nS1\t\xe5\n")])]
    [p] = refused(bs, ["a.tsv"]).problems
    assert p.kind == "read" and p.line == 2


def test_the_named_encoding_is_used(tmp_path):
    bs = [Batch("r1", [put(tmp_path, "r1", "a.tsv", "sample_id\tx\nS1\tå\n", encoding="cp1252")])]
    s = stack(bs, ["a.tsv"], "sample_id", encoding="cp1252")
    assert s.types[0].rows[0][1] == "å"
    assert s.types[0].to_bytes().decode("utf-8").splitlines()[1] == "S1\tå\tr1"


# ---- the batch column -----------------------------------------------------------------------------------------------------------

def test_an_existing_batch_column_stops_and_is_not_overwritten(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tbatch\nS1\tx\n"}, "r2": {"a.tsv": AMR2}})
    e = refused(bs, ["a.tsv"])
    assert e.problems[0].kind == "batch_column" and "already has a column called `batch`" in e.problems[0].message


@pytest.mark.parametrize("name", ["", "x" * 41, "a\tb", "a\nb"])
def test_a_bad_batch_name_stops(tmp_path, name):
    bs = [Batch(name, [put(tmp_path, "r1", "a.tsv", AMR1)])]
    assert refused(bs, ["a.tsv"]).problems[0].kind == "batch_name"


def test_a_batch_name_of_40_characters_is_accepted_and_two_equal_names_stop(tmp_path):
    f = put(tmp_path, "r1", "a.tsv", AMR1)
    stack([Batch("x" * 40, [f])], ["a.tsv"], "sample_id")
    assert refused([Batch("same", [f]), Batch("same", [f])], ["a.tsv"]).problems[0].kind == "batch_name"


def test_no_batch_and_no_type_stop(tmp_path):
    assert refused([], ["a.tsv"]).problems[0].kind == "no_batch"
    assert refused(make(tmp_path, {"r1": {"a.tsv": AMR1}}), []).problems[0].kind == "no_type"


# ---- the id column --------------------------------------------------------------------------------------------------------------

def test_a_file_with_no_id_column_is_named_and_not_stacked(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1, "lookup.tsv": "gene\tclass\nblaTEM\tbeta\n"}, "r2": {"a.tsv": AMR2, "lookup.tsv": "gene\tclass\nblaTEM\tbeta\n"}})
    s = stack(bs, ["a.tsv", "lookup.tsv"], "sample_id")
    assert [t.name for t in s.types] == ["a.tsv"]
    [n] = s.not_processed
    assert n.name == "lookup.tsv" and "not processed automatically" in n.message and "sample_id" in n.message
    assert "not processed automatically" in log_text(s)


def test_an_id_column_in_one_batch_only_is_a_columns_problem(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"a.tsv": "gene\tidentity\nmecA\t1\n"}})
    assert refused(bs, ["a.tsv"]).problems[0].kind == "columns"


# ---- originals, determinism, the log, the files ---------------------------------------------------------------------------------

def digests(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def test_the_originals_are_unchanged_and_the_same_files_give_the_same_bytes(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1 + "\n\n"}, "r2": {"a.tsv": AMR2}})
    before = digests(tmp_path)
    s1 = stack(bs, ["a.tsv"], "sample_id")
    s2 = stack(bs, ["a.tsv"], "sample_id")
    assert digests(tmp_path) == before
    assert s1.types[0].to_bytes() == s2.types[0].to_bytes() and log_text(s1) == log_text(s2)
    w1, w2 = write_stacked(s1, tmp_path / "o1"), write_stacked(s2, tmp_path / "o2")
    assert digests(tmp_path / "o1") == digests(tmp_path / "o2")
    assert set(w1.files) == {"a.tsv", batches.LOG_FILE}


def test_the_log_says_what_was_done_and_holds_no_date(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": "sample_id\tx\nS1\t1\n\t\nS2\t2\n"}, "r2": {"a.tsv": "sample_id\tx\nS3\t3\n"}})
    text = log_text(stack(bs, ["a.tsv"], "sample_id"))
    assert "Batches, in the order of the stack: r1, r2" in text
    assert "Combined file a.tsv: 3 row(s)" in text
    assert "batch r1: 3 row(s) read, 2 kept, 1 empty row(s) removed" in text
    assert "Warnings:" in text and "1 empty row(s) removed" in text
    assert "2026" not in text and "T1" not in text                          # no clock (D-1248)


def test_write_refuses_a_folder_that_is_not_empty_and_an_output_called_like_the_log(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}})
    s = stack(bs, ["a.tsv"], "sample_id")
    full = tmp_path / "full"
    full.mkdir()
    (full / "x").write_text("x")
    with pytest.raises(ValueError, match="not empty"):
        write_stacked(s, full)
    bs2 = make(tmp_path / "z", {"r1": {batches.LOG_FILE: AMR1}})
    with pytest.raises(ValueError, match="name of the log"):
        write_stacked(stack(bs2, [batches.LOG_FILE], "sample_id"), tmp_path / "o")


def test_a_refused_run_writes_nothing(tmp_path):
    bs = make(tmp_path, {"r1": {"a.tsv": AMR1}, "r2": {"a.tsv": "sample_id\n"}})
    before = digests(tmp_path)
    refused(bs, ["a.tsv"])
    assert digests(tmp_path) == before


# ---- the boundary ---------------------------------------------------------------------------------------------------------------

def test_batches_imports_no_shiny_no_ingestion():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    assert not roots & {"shiny", "htmltools", "faicons", "ingestion", "transformer", "blueprint_arch", "viz_factory", "connector", "app", "sys"}


def test_two_types_that_would_write_one_file_by_capitals_stop(tmp_path):
    batches_ = make(tmp_path, {"b1": {"amr.tsv": AMR1, "x.tsv": AMR2}})
    error = refused(batches_, {"AMR.tsv": "amr.tsv", "amr.tsv": "x.tsv"})
    assert any("would both write the file" in p.message for p in error.problems)
