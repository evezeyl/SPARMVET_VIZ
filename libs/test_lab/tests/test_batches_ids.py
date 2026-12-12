"""Stack batches, step B (TB2): the repeated ids, the look-alikes, the choices, apply, write, the one log, reuse; and order E end to end with the cleaning tool.

Design: .claude/design/spaces/TEST_LAB.md section 10. Decisions: D-1214, D-1215, D-1220, D-1228, D-1238 to D-1246, D-1248, D-1253, D-1254.
Each test can fail: the mutations tried by hand are listed in tmpAI/reports/tb2_builder.md. Invisible characters are written as code points, never as the literal character.

# @deps
# consumes: libs/test_lab/src/test_lab/batches.py, libs/test_lab/src/test_lab/assistant.py, libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/src/test_lab/reading.py
# doc: .claude/design/spaces/TEST_LAB.md#10
# @end_deps
"""
import csv
import hashlib
import io
import json
from pathlib import Path

import pytest

from test_lab import assistant, batches
from test_lab.assistant import Run, Source
from test_lab.batches import (Batch, Choices, ChoicesOpen, ChoicesRefused, analyse, choices_log_text, read_combined, read_record, stack, write_choices, write_stacked)
from test_lab.cleaning import GroupItem, Table
from test_lab.reading import automatic, read_text

ZW = chr(0x200B)
TICK = lambda: "2026-12-12T10:00:00+01:00"   # noqa: E731


def tsv(header, *rows):
    return "\n".join(["\t".join(header)] + ["\t".join(r) for r in rows]) + "\n"


def put(folder: Path, name: str, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(text.encode("utf-8"))
    return path


def combined_of(tmp_path, files: dict, **kw):
    """files: {type: text}; the texts are cleaned combined files (id column sample_id, the batch column last)."""
    paths = {n: put(tmp_path / "comb", n, t) for n, t in files.items()}
    return read_combined(paths, kw.pop("id_column", "sample_id"), **kw)


H = ("sample_id", "gene", "batch")


def amr(*rows):
    return tsv(H, *rows)


def refused_combined(tmp_path, files, **kw):
    with pytest.raises(ChoicesRefused) as exc:
        combined_of(tmp_path, files, **kw)
    return exc.value


def kinds(exc):
    return sorted(p.kind for p in exc.problems)


def digests(folder: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).rglob("*")) if p.is_file()}


# ---- repeated ids -------------------------------------------------------------------------------------------------------------------

def test_an_id_in_two_batches_is_a_repeat_and_an_id_repeated_inside_one_batch_is_not(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("S1", "b", "r1"), ("S2", "a", "r1"), ("S2", "a", "r2"), ("S3", "a", "r2"))})
    a = analyse(c)
    assert [r.id for r in a.repeated] == ["S2"]                       # S1 is a long table (two rows, one batch)
    assert a.repeated[0].batches == ("r1", "r2")


def test_one_id_in_three_batches_shows_every_batch_with_its_rows_and_the_choice_keeps_one(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("S1", "b", "r1"), ("S1", "c", "r2"), ("S1", "d", "r3"), ("S9", "x", "r1"))})
    ch = Choices(c)
    (rep,) = ch.analysis.repeated
    assert rep.batches == ("r1", "r2", "r3")
    assert [(r.batch, len(r.lines)) for r in rep.rows] == [("r1", 2), ("r2", 1), ("r3", 1)]
    assert rep.rows[0].lines == (2, 3)                                  # lines of the combined file
    ch.choose("S1", "r2")
    applied = ch.apply()
    assert [r[1] for r in applied.kept[0].rows] == ["c", "x"]
    assert [r[1] for r in applied.not_kept[0].rows] == ["a", "b", "d"]  # the other two batches go to the file of the rows not kept


def test_no_repeated_id_nothing_is_open_and_the_files_come_out_equal(tmp_path):
    text = amr(("S1", "a", "r1"), ("S2", "b", "r2"))
    c = combined_of(tmp_path, {"amr.tsv": text})
    ch = Choices(c)
    assert ch.analysis.repeated == () and ch.open_ids() == ()
    applied = ch.apply()
    assert applied.kept[0].to_bytes() == text.encode()
    assert applied.not_kept[0].rows == () and applied.summary.types[0].dropped == 0


def test_every_row_is_repeated_all_but_the_kept_batch_goes_to_the_other_file(tmp_path):
    rows = [(i, "g", b) for i in ("S1", "S2") for b in ("r1", "r2")]
    c = combined_of(tmp_path, {"amr.tsv": amr(*rows)})
    ch = Choices(c)
    assert ch.keep_batch_for_all("r2").chosen == ("S1", "S2")
    applied = ch.apply()
    assert [r[2] for r in applied.kept[0].rows] == ["r2", "r2"]
    assert [r[2] for r in applied.not_kept[0].rows] == ["r1", "r1"]
    assert applied.summary.types[0].kept == 2 and applied.summary.types[0].dropped == 2


def test_an_empty_batch_does_not_stop_the_run_and_a_batch_name_unknown_to_step_a_does(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"))}, batch_names=["r1", "r2"])
    assert c.batches == ("r1", "r2") and analyse(c).repeated == ()      # r2 holds no row: no problem
    e = refused_combined(tmp_path / "x", {"amr.tsv": amr(("S1", "a", "r1"), ("S1", "a", "run2"))}, batch_names=["r1", "r2"])
    assert kinds(e) == ["batch_name"] and e.problems[0].batch == "run2"


def test_the_batches_keep_the_order_of_step_a_not_the_order_of_the_rows(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r2"), ("S1", "a", "r1"))}, batch_names=["r1", "r2"])
    assert analyse(c).repeated[0].batches == ("r1", "r2")


# ---- look-alikes --------------------------------------------------------------------------------------------------------------------

def test_look_alikes_are_listed_strong_as_same_and_weak_as_possible_check_and_never_merged(tmp_path):
    rows = [("S010", "a", "r1"), ("s010", "a", "r2"), ("S060", "b", "r1"), ("S60", "b", "r2")]
    c = combined_of(tmp_path, {"amr.tsv": amr(*rows)})
    a = analyse(c)
    by_kind = {g.kind: g for g in a.lookalikes}
    assert by_kind["capitals"].label == "same" and by_kind["capitals"].strength == "strong"
    assert by_kind["leading_zeros"].label == "possible, check" and by_kind["leading_zeros"].strength == "weak"
    assert {m.value for m in by_kind["leading_zeros"].members} == {"S060", "S60"}
    assert [m.batches for m in by_kind["capitals"].members] == [("r1",), ("r2",)]
    assert "check before you choose" in by_kind["leading_zeros"].sentence      # the shared sentence of utils.value_variants
    assert a.repeated == ()                                                     # nothing merged: no id is a repeat


def test_a_weak_match_only_is_listed_and_does_not_make_a_repeat_or_change_a_row(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S060", "a", "r1"), ("S60", "b", "r2"))})
    ch = Choices(c)
    assert [g.label for g in ch.analysis.lookalikes] == ["possible, check"]
    out = ch.apply()
    assert [r[0] for r in out.kept[0].rows] == ["S060", "S60"] and out.not_kept[0].rows == ()


def test_a_choice_for_one_look_alike_never_reaches_the_other(tmp_path):
    rows = [("S060", "a", "r1"), ("S060", "a", "r2"), ("S60", "b", "r1"), ("S60", "b", "r2")]
    ch = Choices(combined_of(tmp_path, {"amr.tsv": amr(*rows)}))
    ch.choose("S060", "r1")
    assert ch.open_ids() == ("S60",)                                            # S60 stays open: the click did not name it
    ch.choose("S60", "r2")
    out = ch.apply()
    assert [(r[0], r[2]) for r in out.kept[0].rows] == [("S060", "r1"), ("S60", "r2")]


# ---- the choice ---------------------------------------------------------------------------------------------------------------------

REP = amr(("S1", "a", "r1"), ("S1", "a", "r2"), ("S2", "b", "r1"), ("S2", "b", "r2"), ("S3", "c", "r2"), ("S3", "c", "r3"), ("S4", "d", "r1"))


def test_nothing_is_preselected_there_is_no_keep_all_and_no_write_while_an_id_is_open(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": REP}))
    assert ch.choices == {} and ch.open_ids() == ("S1", "S2", "S3")
    with pytest.raises(ChoicesOpen, match="3 repeated id"):
        ch.apply()
    with pytest.raises(ValueError, match="no rows in batch r3"):            # a batch the id is not in is refused, not guessed
        ch.choose("S1", "r3")
    with pytest.raises(ValueError, match="not a repeated id"):
        ch.choose("S4", "r1")
    ch.choose("S1", "r1")
    with pytest.raises(ChoicesOpen):
        ch.apply()


def test_a_tie_gets_no_suggestion_equal_rows_in_two_batches_stay_open(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("S1", "a", "r2"))}))
    assert ch.open_ids() == ("S1",) and ch.choices == {}


def test_keep_batch_x_fills_only_the_ids_that_are_in_it_and_the_others_stay_open_and_are_shown(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": REP}))
    filled = ch.keep_batch_for_all("r1")
    assert filled.chosen == ("S1", "S2") and filled.no_rows_in_batch == ("S3",)
    assert ch.open_ids() == ("S3",)
    with pytest.raises(ValueError, match="not one of the batches"):
        ch.keep_batch_for_all("zzz")


def test_keep_batch_x_does_not_overwrite_a_choice_unless_asked(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": REP}))
    ch.choose("S1", "r2")
    f = ch.keep_batch_for_all("r1")
    assert f.already_chosen == ("S1",) and ch.choices["S1"] == "r2"
    ch.keep_batch_for_all("r1", overwrite=True)
    assert ch.choices["S1"] == "r1"


def test_a_choice_can_be_changed_and_cleared_before_writing(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": REP}))
    ch.keep_batch_for_all("r1")
    ch.choose("S1", "r2")
    assert ch.choices["S1"] == "r2"
    ch.clear("S1")
    assert "S1" in ch.open_ids()


def test_one_choice_holds_for_every_output_type_and_an_id_left_with_no_rows_is_told(tmp_path):
    v = tsv(("sample_id", "vf", "batch"), ("S1", "x", "r1"), ("S2", "y", "r1"), ("S2", "y", "r2"))
    a = amr(("S1", "a", "r1"), ("S1", "a", "r2"), ("S2", "b", "r1"))
    c = combined_of(tmp_path, {"amr.tsv": a, "virulence.tsv": v})
    ch = Choices(c)
    assert [r.id for r in ch.analysis.repeated] == ["S1", "S2"]         # S2: batch r1 in amr, r1 and r2 in virulence
    ch.choose("S1", "r2")
    ch.choose("S2", "r2")
    out = ch.apply()
    s = {t.type: t for t in out.summary.types}
    assert s["amr.tsv"].ids_left_without_rows == ("S2",) and s["virulence.tsv"].ids_left_without_rows == ("S1",)
    assert s["amr.tsv"].dropped == 2 and s["virulence.tsv"].dropped == 2
    text = out.summary.text()
    assert "missing in original table" in text and "a table that does not take part" in text
    assert [r[0] for r in out.kept[1].rows] == ["S2"] and [r[0] for r in out.not_kept[1].rows] == ["S1", "S2"]


def test_ids_that_are_in_some_output_types_and_not_in_all_are_listed(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("S2", "a", "r1")), "virulence.tsv": tsv(("sample_id", "vf", "batch"), ("S1", "x", "r1"))})
    (one,) = analyse(c).one_type_only
    assert one.id == "S2" and one.types == ("amr.tsv",)


def test_rows_with_no_id_are_kept_counted_listed_with_their_line_and_in_no_choice(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("", "z", "r1"), ("S1", "a", "r2"), ("", "z", "r2"))})
    ch = Choices(c)
    assert ch.analysis.no_id[0].lines == (3, 5)
    ch.choose("S1", "r1")
    out = ch.apply()
    assert [r[1] for r in out.kept[0].rows] == ["a", "z", "z"] and out.summary.types[0].no_id_rows == 2
    assert "line 3, 5" in choices_log_text(out)


# ---- the files given to step B --------------------------------------------------------------------------------------------------------

def test_the_files_step_b_cannot_use_are_refused_with_file_and_line(tmp_path):
    e = refused_combined(tmp_path / "1", {"amr.tsv": tsv(("sample_id", "gene"), ("S1", "a"))})
    assert kinds(e) == ["no_batch_column"]
    e = refused_combined(tmp_path / "2", {"amr.tsv": tsv(("isolate", "gene", "batch"), ("S1", "a", "r1"))})
    assert kinds(e) == ["no_id_column"]
    e = refused_combined(tmp_path / "3", {"amr.tsv": "sample_id\tgene\tgene\tbatch\nS1\ta\tb\tr1\n"})
    assert kinds(e) == ["header_twice"] and e.problems[0].line == 1
    e = refused_combined(tmp_path / "4", {"amr.tsv": "sample_id\tgene\tbatch\nS1\ta\tr1\nS2\tb\n"})
    assert kinds(e) == ["width"] and e.problems[0].line == 3
    e = refused_combined(tmp_path / "5", {"amr.tsv": amr(("S1", "a", "r1"), ("S2", "a", ""))})
    assert kinds(e) == ["batch_cell"] and e.problems[0].line == 3
    e = refused_combined(tmp_path / "6", {})
    assert kinds(e) == ["no_type"]
    bad = tmp_path / "7"
    bad.mkdir()
    (bad / "amr.tsv").write_bytes(b"sample_id\tgene\tbatch\nS\xe9\ta\tr1\n")
    with pytest.raises(ChoicesRefused) as exc:
        read_combined({"amr.tsv": bad / "amr.tsv"}, "sample_id")
    assert kinds(exc.value) == ["read"]


def test_a_refusal_lists_every_problem_at_once(tmp_path):
    e = refused_combined(tmp_path, {"a.tsv": tsv(("sample_id", "gene"), ("S1", "a")), "b.tsv": tsv(("x", "gene", "batch"), ("S1", "a", "r1"))})
    assert kinds(e) == ["no_batch_column", "no_id_column"]


def test_a_metadata_type_with_an_id_twice_in_one_batch_is_refused_and_a_data_type_is_not(tmp_path):
    files = {"meta.tsv": tsv(("sample_id", "c", "batch"), ("S1", "NO", "r1"), ("S1", "SE", "r1"), ("S1", "NO", "r2"))}
    e = refused_combined(tmp_path / "m", files, metadata=["meta.tsv"])
    assert kinds(e) == ["metadata_repeat"] and (e.problems[0].line, e.problems[0].batch) == (3, "r1")
    c = combined_of(tmp_path / "d", files)                                            # as a data table the same file is a long table
    assert [r.id for r in analyse(c).repeated] == ["S1"]


def test_after_the_choice_a_metadata_id_has_one_row(tmp_path):
    c = combined_of(tmp_path, {"meta.tsv": tsv(("sample_id", "c", "batch"), ("S1", "NO", "r1"), ("S1", "SE", "r2"), ("S2", "NO", "r1"))}, metadata=["meta.tsv"])
    ch = Choices(c)
    ch.choose("S1", "r2")
    ids = [r[0] for r in ch.apply().kept[0].rows]
    assert sorted(ids) == ["S1", "S2"]


# ---- write, log, determinism --------------------------------------------------------------------------------------------------------

def chosen(tmp_path, files=None, **kw):
    ch = Choices(combined_of(tmp_path, files or {"amr.tsv": REP}, **kw))
    ch.keep_batch_for_all("r2")
    ch.choose("S1", "r1")
    return ch


def test_write_gives_the_files_the_rows_not_kept_and_one_log(tmp_path):
    ch = Choices(combined_of(tmp_path, {"amr.tsv": REP}))
    ch.keep_batch_for_all("r1")
    ch.choose("S3", "r3")
    out = ch.apply()
    w = write_choices(out, tmp_path / "out")
    assert sorted(w.files) == ["amr.tsv", "amr_rows_not_kept.tsv", batches.CHOICES_LOG_FILE]
    assert (tmp_path / "out" / "amr_rows_not_kept.tsv").read_text().splitlines()[0] == "sample_id\tgene\tbatch"
    log = (tmp_path / "out" / batches.CHOICES_LOG_FILE).read_text()
    for needle in ("S1: r1", "S3: r3", "3 repeated id(s): 3 decided", "amr_rows_not_kept.tsv"):
        assert needle in log
    assert read_record(log)["choices"][0]["id"] == "S1"
    assert w.sha256["amr.tsv"] == hashlib.sha256((tmp_path / "out" / "amr.tsv").read_bytes()).hexdigest()


def test_write_refuses_a_folder_that_is_not_empty_and_names_that_clash(tmp_path):
    ch = chosen(tmp_path)
    full = tmp_path / "full"
    full.mkdir()
    (full / "x").write_text("x")
    with pytest.raises(ValueError, match="not empty"):
        write_choices(ch.apply(), full)
    clash = Choices(combined_of(tmp_path / "c", {"a.tsv": amr(("S1", "a", "r1")), "a_rows_not_kept.tsv": amr(("S1", "a", "r1"))}))
    with pytest.raises(ValueError, match="two files would be called a_rows_not_kept.tsv"):
        write_choices(clash.apply(), tmp_path / "o2")
    logname = Choices(combined_of(tmp_path / "l", {batches.CHOICES_LOG_FILE: amr(("S1", "a", "r1"))}))
    with pytest.raises(ValueError, match="name of the log"):
        write_choices(logname.apply(), tmp_path / "o3")
    assert not (tmp_path / "o2").exists() and not (tmp_path / "o3").exists()


def test_the_originals_are_unchanged_and_the_same_inputs_give_the_same_bytes(tmp_path):
    ch1 = chosen(tmp_path / "a")
    before = digests(tmp_path / "a")
    w1 = write_choices(ch1.apply(), tmp_path / "o1")
    assert digests(tmp_path / "a") == before
    w2 = write_choices(chosen(tmp_path / "b").apply(), tmp_path / "o2")
    assert digests(tmp_path / "o1") == digests(tmp_path / "o2") == w1.sha256 == w2.sha256


def test_the_order_of_the_given_files_does_not_change_the_bytes(tmp_path):
    a, v = amr(("S1", "a", "r1"), ("S1", "a", "r2")), tsv(("sample_id", "vf", "batch"), ("S1", "x", "r1"), ("S1", "x", "r2"))
    outs = []
    for i, order in enumerate((["amr.tsv", "virulence.tsv"], ["virulence.tsv", "amr.tsv"])):
        files = {n: (a if n == "amr.tsv" else v) for n in order}
        ch = Choices(combined_of(tmp_path / str(i), files))
        ch.keep_batch_for_all("r1")
        outs.append(write_choices(ch.apply(), tmp_path / f"o{i}").sha256)
    assert outs[0] == outs[1]


# ---- the independent applier of the log (written here from the format only) ----------------------------------------------------------

def _line_of(cells):
    return "\t".join('"' + c.replace('"', '""') + '"' if any(x in c for x in ('\t', '"', "\n", "\r")) else c for c in cells) + "\n"


def apply_log(log_text: str, originals: dict) -> dict:
    """Apply the `@choice` lines of a log to the original files (name -> path): drop the rows of an id whose batch is not the one kept. Returns name -> bytes, for the
    combined file and the file of the rows not kept. Uses only the format of the log and the csv module; it never imports `test_lab.batches`."""
    marks = {}
    for line in log_text.splitlines():
        if line.startswith("@"):
            key, _, rest = line[1:].partition(" ")
            marks.setdefault(key, []).append(json.loads(rest))
    id_col, batch_col = marks["id_column"][0], marks["batch_column"][0]
    kept_for = {c["id"]: c["kept"] for c in marks["choice"]}
    out = {}
    for inp in marks["input"]:
        name = inp["type"]
        rows = list(csv.reader(io.StringIO(Path(originals[name]).read_text(encoding="utf-8"), newline=""), delimiter="\t", quotechar='"', strict=True))
        head, body = rows[0], rows[1:]
        ii, bi = head.index(id_col), head.index(batch_col)
        keep = [r for r in body if r[ii] not in kept_for or r[bi] == kept_for[r[ii]]]
        drop = [r for r in body if not (r[ii] not in kept_for or r[bi] == kept_for[r[ii]])]
        out[name] = (_line_of(head) + "".join(_line_of(r) for r in keep)).encode()
        stem = name.rsplit(".", 1)[0]
        out[stem + "_rows_not_kept.tsv"] = (_line_of(head) + "".join(_line_of(r) for r in drop)).encode()
    return out


def test_the_log_applied_to_the_originals_by_an_independent_applier_gives_every_file_byte_for_byte(tmp_path):
    odd = amr(("S1", "a\tb", "r1"), ("S1", 'q"x', "r2"), ("S2", "multi\nline", "r2"), ("S2", "c", "r3"), ("", "n", "r1"))
    v = tsv(("sample_id", "vf", "batch"), ("S1", "x", "r1"), ("S3", "y", "r1"))
    odd = odd.replace("a\tb", '"a\tb"').replace('q"x', '"q""x"').replace("multi\nline", '"multi\nline"')
    files = {"amr.tsv": odd, "virulence.tsv": v}
    c = combined_of(tmp_path, files)
    ch = Choices(c)
    ch.choose("S1", "r2")
    ch.choose("S2", "r3")
    out = ch.apply()
    w = write_choices(out, tmp_path / "out")
    originals = {n: tmp_path / "comb" / n for n in files}
    produced = apply_log((tmp_path / "out" / batches.CHOICES_LOG_FILE).read_text(encoding="utf-8"), originals)
    assert sorted(produced) == sorted(n for n in w.files if n != batches.CHOICES_LOG_FILE)
    for name, data in produced.items():
        assert data == (tmp_path / "out" / name).read_bytes(), name


def test_the_applier_fails_when_the_log_is_wrong(tmp_path):
    c = combined_of(tmp_path, {"amr.tsv": amr(("S1", "a", "r1"), ("S1", "b", "r2"))})
    ch = Choices(c)
    ch.choose("S1", "r2")
    w = write_choices(ch.apply(), tmp_path / "out")
    log = (tmp_path / "out" / batches.CHOICES_LOG_FILE).read_text()
    forged = log.replace('"kept": "r2"', '"kept": "r1"')
    assert forged != log
    produced = apply_log(forged, {"amr.tsv": tmp_path / "comb" / "amr.tsv"})
    assert produced["amr.tsv"] != (tmp_path / "out" / "amr.tsv").read_bytes()
    assert w.files


def test_a_record_that_cannot_be_read_is_refused():
    for bad in ("@format 1\n@choice {oops", "nothing", "@format 2\n@id_column \"x\"", "@format 1\n@id_column \"x\"\n@other 1"):
        with pytest.raises(ValueError, match="cannot be read"):
            read_record(bad)


# ---- reuse of a record --------------------------------------------------------------------------------------------------------------

def record_of(tmp_path, files=None):
    ch = chosen(tmp_path, files)
    ch.choose("S3", "r3")
    w = write_choices(ch.apply(), tmp_path / "rec")
    return (tmp_path / "rec" / batches.CHOICES_LOG_FILE).read_text(), w


def test_a_record_given_back_is_reused_only_after_the_user_says_yes_and_only_for_unchanged_ids(tmp_path):
    record, _ = record_of(tmp_path / "first")
    ch = Choices(combined_of(tmp_path / "second", {"amr.tsv": REP}))
    plan = ch.reuse_plan(record)
    assert plan.applies == 3 and dict(plan.files) == {"amr.tsv": "same"} and ch.choices == {}      # a plan changes nothing
    assert ch.reuse(plan) == ("S1", "S2", "S3") and ch.choices == {"S1": "r1", "S2": "r2", "S3": "r3"}
    assert ch.open_ids() == ()


def test_a_changed_id_reopens_and_a_choice_made_by_the_user_is_kept(tmp_path):
    record, _ = record_of(tmp_path / "first")
    changed = REP.replace("S1\ta\tr2", "S1\ta\tr2\nS1\ta\tr2").replace("S3\tc\tr3", "S3\tc\tr4")           # S1 has a new row; S3 is in another batch now
    ch = Choices(combined_of(tmp_path / "second", {"amr.tsv": changed}))
    plan = ch.reuse_plan(record)
    why = {e.id: e.reason for e in plan.entries if not e.applies}
    assert why["S1"] == "its batches or row counts changed" and why["S3"] == "its batches or row counts changed"
    assert dict(plan.files) == {"amr.tsv": "changed"}
    ch.choose("S2", "r1")
    assert ch.reuse(plan) == () and ch.choices == {"S2": "r1"}
    assert set(ch.open_ids()) == {"S1", "S3"}


def test_an_id_that_is_no_longer_repeated_and_another_id_column_are_told(tmp_path):
    record, _ = record_of(tmp_path / "first")
    ch = Choices(combined_of(tmp_path / "second", {"amr.tsv": amr(("S1", "a", "r1"))}))
    plan = ch.reuse_plan(record)
    assert plan.applies == 0 and all(e.reason == "the id is not a repeated id in these files" for e in plan.entries)
    other = Choices(combined_of(tmp_path / "third", {"amr.tsv": REP.replace("sample_id", "isolate")}, id_column="isolate"))      # the same ids and rows, another id column
    plan = other.reuse_plan(record)
    assert "id column" in plan.note and plan.applies == 0
    assert other.reuse(plan) == () and other.choices == {}


# ---- order E, end to end with the existing cleaning tool ----------------------------------------------------------------------------

def _source(path: Path) -> Source:
    return Source(path, Table(automatic(read_text(path, "utf-8", "\t")), id_column="sample_id"))


def settle(run: Run, want: set):
    """The user answers every item: a group of ids that holds a wanted form is made one written form (USE); everything else is kept as it is."""
    run.accept_fixes()
    guard = 0
    while run.open_items():
        guard += 1
        assert guard < 200
        item = run.open_items()[0]
        p, choices = item.payload, run.choices(item.id)
        if isinstance(p, GroupItem) and p.scope == "ids" and any(s.value in want for s in p.suggestions):
            run.decide(item.id, assistant.USE, value=next(s.value for s in p.suggestions if s.value in want))
            continue
        for c in (assistant.KEEP, assistant.LEAVE, assistant.NOT_SAME, assistant.KEEP_ALL, assistant.AS_STORED):
            if c in choices:
                run.decide(item.id, c)
                break
        else:
            raise AssertionError(f"no neutral choice for {type(p).__name__}: {choices}")


def planted(tmp_path):
    spec = {
        "r1": {"amr.tsv": tsv(("sample_id", "gene"), ("S010", "blaA"), ("S020", "blaB"), ("S030", "blaC"), ("S040", "blaD"), ("S050", "blaE"), ("S060", "blaF")),
               "virulence.tsv": tsv(("sample_id", "vf"), ("S010", "v1"), ("S030", "v2"))},
        "r2": {"amr.tsv": tsv(("sample_id", "gene"), ("s010", "blaA"), (" S020 ", "blaB"), ("S030" + ZW, "blaC"), ("S-040", "blaD"), ("S0050", "blaE")),
               "virulence.tsv": tsv(("sample_id", "vf"), ("s010", "v1"), ("S030" + ZW, "v2"))},
        "r3": {"amr.tsv": tsv(("sample_id", "gene"), ("S010", "blaA"), ("S020_R1", "blaB"), ("S60", "blaF")),
               "virulence.tsv": tsv(("sample_id", "vf"), ("S010", "v1"))},
    }
    return [Batch(b, [put(tmp_path / "in" / b, n, t) for n, t in files.items()]) for b, files in spec.items()]


def test_order_e_every_rerun_is_found_after_the_cleaning_and_an_id_written_two_ways_is_one_repeat(tmp_path):
    stacked = stack(planted(tmp_path), ["amr.tsv", "virulence.tsv"], "sample_id")
    combined_dir = tmp_path / "combined"
    write_stacked(stacked, combined_dir)
    names = ["amr.tsv", "virulence.tsv"]
    # step B on the files as step A wrote them (no cleaning): only the ids written the same way are repeats
    raw = analyse(read_combined({n: combined_dir / n for n in names}, "sample_id", batch_names=stacked.batches))
    assert [r.id for r in raw.repeated] == ["S010"]
    # the cleaning tool on the combined files (D-1228, D-1254): the user answers the items
    run = Run([_source(combined_dir / n) for n in names], clock=TICK)
    settle(run, {"S010", "S020", "S030", "S040", "S050"})
    clean_dir = tmp_path / "clean"
    run.write(clean_dir)
    c = read_combined({n: clean_dir / n for n in names}, "sample_id", batch_names=stacked.batches)
    a = analyse(c)
    assert [r.id for r in a.repeated] == ["S010", "S020", "S030", "S040", "S050"]               # every rerun is found
    by_id = {r.id: r for r in a.repeated}
    assert by_id["S010"].batches == ("r1", "r2", "r3") and by_id["S020"].batches == ("r1", "r2", "r3") and by_id["S030"].batches == ("r1", "r2")
    assert by_id["S010"].count("virulence.tsv", "r2") == 1                                        # the rerun of the other output type is found in the same repeat
    # the one pair the user kept apart is still listed, as "possible, check", and is no repeat
    (weak,) = [g for g in a.lookalikes if {m.value for m in g.members} == {"S060", "S60"}]
    assert weak.label == "possible, check"
    # the user chooses; nothing is chosen for the user; the rest is written with the log
    ch = Choices(c)
    assert ch.choices == {} and len(ch.open_ids()) == 5
    ch.keep_batch_for_all("r2")
    assert ch.open_ids() == ()
    out = ch.apply()
    w = write_choices(out, tmp_path / "final")
    kept_amr = {r[0]: r[2] for r in out.kept[0].rows}
    assert kept_amr["S010"] == kept_amr["S020"] == kept_amr["S040"] == "r2" and kept_amr["S060"] == "r1" and kept_amr["S60"] == "r3"
    assert (tmp_path / "final" / "virulence_rows_not_kept.tsv").exists()
    produced = apply_log((tmp_path / "final" / batches.CHOICES_LOG_FILE).read_text(), {n: clean_dir / n for n in names})
    for name, data in produced.items():
        assert data == (tmp_path / "final" / name).read_bytes(), name
    assert w.files


def test_order_e_the_originals_of_every_stage_are_left_alone(tmp_path):
    bs = planted(tmp_path)
    before = digests(tmp_path / "in")
    stacked = stack(bs, ["amr.tsv", "virulence.tsv"], "sample_id")
    write_stacked(stacked, tmp_path / "combined")
    combined_before = digests(tmp_path / "combined")
    c = read_combined({n: tmp_path / "combined" / n for n in ("amr.tsv", "virulence.tsv")}, "sample_id")
    ch = Choices(c)
    ch.keep_batch_for_all("r1")
    write_choices(ch.apply(), tmp_path / "final")
    assert digests(tmp_path / "in") == before and digests(tmp_path / "combined") == combined_before
