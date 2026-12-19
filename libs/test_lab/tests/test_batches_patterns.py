"""Stack batches, TB1b: the files of a batch are chosen by a name pattern (`*`, `?`) instead of an exact name. `test_lab.batches`.

Design: .claude/design/spaces/TEST_LAB.md section 10 ("Design for TB1b"). Decisions: D-1549 (a pattern selects the files), D-1554 (two files in one batch: the user picks ONE,
nothing is chosen for the user), D-1555 (files directly in the batch folder, no subfolders), D-1253 (the log), D-1248 (same inputs, same bytes). Everything not in those
decisions is PROVISIONAL (see the design page).

Each test can fail: the mutation tried by hand for each rule is listed in tmpAI/reports/tb1b_batch_patterns.md.
"""
import hashlib
from pathlib import Path

import pytest

from test_lab import batches
from test_lab.batches import Batch, StackRefused, log_text, match_pattern, propose_types, read_stack_record, stack, write_stacked

S1 = "sample_id\tgene\nS001\tblaTEM\nS002\tmecA\n"
S2 = "sample_id\tgene\nS003\tblaTEM\nS004\tmecA\nS005\tmecA\n"
OLD = "sample_id\tgene\nS900\told\n"


def put(root, batch, name, text="x\n"):
    folder = Path(root) / batch
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    p.write_bytes(text.encode() if isinstance(text, str) else text)
    return p


def folders(tmp_path, spec):
    """spec: {batch: {file: text}} -> Batch objects made from the folders (the code lists the folder)."""
    for b, files in spec.items():
        (tmp_path / b).mkdir(parents=True, exist_ok=True)
        for n, t in files.items():
            put(tmp_path, b, n, t)
    return [Batch.from_folder(b, tmp_path / b) for b in spec]


def refused(bs, types, **kw):
    with pytest.raises(StackRefused) as exc:
        stack(bs, types, "sample_id", **kw)
    return exc.value


def kinds(e):
    return [p.kind for p in e.problems]


# ---- the pattern itself ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("pattern,name,expected", [
    ("*_summary.tsv", "B1_summary.tsv", True),
    ("*_summary.tsv", "_summary.tsv", True),                  # * is any characters, also none
    ("*_summary.tsv", "B1_summary.tsv.bak", False),           # the whole name must match
    ("B?_summary.tsv", "B1_summary.tsv", True),
    ("B?_summary.tsv", "B12_summary.tsv", False),             # ? is exactly one character
    ("B?_summary.tsv", "B_summary.tsv", False),
    ("*_summary.tsv", "B1_Summary.tsv", False),               # capitals count on every system
    ("*_summary.tsv", "B1_SUMMARY.TSV", False),
    ("amr.tsv", "amr.tsv", True),                              # an exact name is a pattern without wildcards
    ("amr.tsv", "xamr.tsv", False),
    ("amr.tsv", "amrxtsv", False),                             # the dot is a dot, not any character
    ("a[1]*", "a[1]_x.tsv", True),                             # [ is a letter of the name, not a character class
    ("a[1]*", "a1_x.tsv", False),
    ("[ab]*", "a_x.tsv", False),
    ("[ab]*", "[ab]_x.tsv", True),
    ("a(1)+*", "a(1)+z", True),                                # no other character is special
])
def test_pattern_rules(pattern, name, expected):
    assert match_pattern(pattern, name) is expected


@pytest.mark.parametrize("pattern", ["", "sub/*_summary.tsv", "*/x.tsv", "..\\x.tsv", "a\\b.tsv", "x\0y", "a\tb"])
def test_a_pattern_with_a_path_separator_or_no_name_is_refused(tmp_path, pattern):
    bs = folders(tmp_path, {"r1": {"a.tsv": S1}})
    e = refused(bs, {"out.tsv": pattern})
    assert kinds(e) == ["pattern"]
    assert "Nothing was written" in e.problems[0].message


def test_a_wildcard_in_a_plain_list_asks_for_a_name_of_the_type_instead_of_choosing_one(tmp_path):
    bs = folders(tmp_path, {"r1": {"a_summary.tsv": S1}})
    e = refused(bs, ["*_summary.tsv"])
    assert kinds(e) == ["type_name"]
    assert "name" in e.problems[0].message and "*_summary.tsv" in e.problems[0].message


@pytest.mark.parametrize("name", ["", "sub/out.tsv", "a\\b.tsv", "..", batches.LOG_FILE])
def test_the_name_of_a_combined_file_must_be_a_file_name(tmp_path, name):
    bs = folders(tmp_path, {"r1": {"a_summary.tsv": S1}})
    if name == batches.LOG_FILE:
        # the log name is refused at write time (as before), not by the pattern
        s = stack(bs, {name: "*_summary.tsv"}, "sample_id")
        with pytest.raises(ValueError, match="name of the log"):
            write_stacked(s, tmp_path / "o")
        return
    assert kinds(refused(bs, {name: "*_summary.tsv"})) == ["type_name"]


# ---- one match per batch: the pattern selects ------------------------------------------------------------------------------------

def test_a_pattern_takes_the_file_of_each_batch_and_the_part_that_differs_is_free(tmp_path):
    bs = folders(tmp_path, {"r1": {"R1_summary.tsv": S1, "R1_other.tsv": "x\n1\n"}, "r2": {"RUN2_summary.tsv": S2}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id")
    assert [r[-1] for r in s.types[0].rows] == ["r1", "r1", "r2", "r2", "r2"]
    sel = {b.batch: b for b in s.selection[0].batches}
    assert sel["r1"].taken.file == "R1_summary.tsv" and sel["r2"].taken.file == "RUN2_summary.tsv"
    assert s.selection[0].pattern == "*_summary.tsv" and s.selection[0].name == "summary.tsv"
    assert all(b.left_out == () for b in s.selection[0].batches)
    assert [(u.batch, u.file) for u in s.unmatched] == [("r1", "R1_other.tsv")]       # a file no pattern took is listed


def test_two_patterns_make_two_combined_files(tmp_path):
    bs = folders(tmp_path, {"r1": {"a_summary.tsv": S1, "a_cgMLST.tsv": "sample_id\tst\nS001\t1\n"}, "r2": {"b_summary.tsv": S2, "b_cgMLST.tsv": "sample_id\tst\nS003\t2\n"}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv", "cgmlst.tsv": "*_cgMLST.tsv"}, "sample_id")
    assert [t.name for t in s.types] == ["summary.tsv", "cgmlst.tsv"]
    assert s.unmatched == ()


# ---- an exact name keeps working --------------------------------------------------------------------------------------------------

def test_an_exact_name_works_as_a_list_and_as_a_pattern_without_wildcards(tmp_path):
    bs = folders(tmp_path, {"r1": {"amr.tsv": S1, "amr.tsv.bak": OLD}, "r2": {"amr.tsv": S2}})
    a = stack(bs, ["amr.tsv"], "sample_id")
    b = stack(bs, {"amr.tsv": "amr.tsv"}, "sample_id")
    assert a.types[0].to_bytes() == b.types[0].to_bytes()
    assert len(a.types[0].rows) == 5
    assert [(u.batch, u.file) for u in a.unmatched] == [("r1", "amr.tsv.bak")]


# ---- two matches in one batch: the user picks (D-1554) ----------------------------------------------------------------------------

def test_two_matches_without_a_pick_are_refused_and_nothing_is_chosen(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    e = refused(bs, {"summary.tsv": "*_summary.tsv"})
    assert kinds(e) == ["pick_needed"]
    m = e.problems[0].message
    assert e.problems[0].batch == "B2"
    assert "B2" in m and "`*_summary.tsv`" in m
    assert "B2_summary.tsv (3 rows)" in m and "old_B2_summary.tsv (1 row)" in m            # every file with its number of rows
    assert "Nothing is chosen for you" in m and "nothing is stacked until you do" in m


def test_with_a_pick_that_file_is_stacked_and_the_other_is_logged_as_left_out(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B2", "summary.tsv"): "B2_summary.tsv"})
    assert [r[0] for r in s.types[0].rows] == ["S001", "S002", "S003", "S004", "S005"]
    cell = s.selection[0].batches[1]
    assert cell.taken.file == "B2_summary.tsv" and [f.file for f in cell.left_out] == ["old_B2_summary.tsv"]
    other = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B2", "summary.tsv"): "old_B2_summary.tsv"})
    assert [r[0] for r in other.types[0].rows] == ["S001", "S002", "S900"]                  # the pick decides, not the order or the name
    text = log_text(s)
    assert "left out" in text and "old_B2_summary.tsv" in text


def test_a_pick_that_matches_no_file_is_refused(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1, "x_summary.tsv": S2, "notes.txt": "n\n"}})
    e = refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B1", "summary.tsv"): "notes.txt"})
    assert kinds(e) == ["pick_invalid"]
    e = refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B1", "summary.tsv"): "missing_summary.tsv"})
    assert kinds(e) == ["pick_invalid"]


def test_a_pick_where_one_file_matches_is_refused_as_not_needed(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}})
    e = refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B1", "summary.tsv"): "B1_summary.tsv"})
    assert kinds(e) == ["pick_not_needed"]


def test_a_pick_for_an_unknown_batch_or_type_is_refused(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}})
    assert kinds(refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B9", "summary.tsv"): "x"})) == ["pick_unknown"]
    assert kinds(refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B1", "nope.tsv"): "x"})) == ["pick_unknown"]


def test_the_pick_is_a_file_name_and_capitals_count(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1, "b1_summary.tsv": S2}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B1", "summary.tsv"): "b1_summary.tsv"})
    assert [r[0] for r in s.types[0].rows] == ["S003", "S004", "S005"]
    assert kinds(refused(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B1", "summary.tsv"): "B1_SUMMARY.tsv"})) == ["pick_invalid"]


def test_a_leading_old_underscore_is_taken_by_a_leading_star_and_not_by_a_narrower_pattern(tmp_path):
    bs = folders(tmp_path, {"B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    assert kinds(refused(bs, {"s.tsv": "*_summary.tsv"})) == ["pick_needed"]
    s = stack(bs, {"s.tsv": "B?_summary.tsv"}, "sample_id")                      # the user narrows the pattern: no pick needed
    assert len(s.types[0].rows) == 3
    assert [f.file for f in s.selection[0].batches[0].left_out] == []
    assert [(u.batch, u.file) for u in s.unmatched] == [("B2", "old_B2_summary.tsv")]


# ---- no match ---------------------------------------------------------------------------------------------------------------------

def test_no_match_in_a_batch_stops_unless_ticked_and_the_files_are_listed(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}, "B2": {"B2_other.tsv": "x\n1\n"}})
    e = refused(bs, {"summary.tsv": "*_summary.tsv"})
    assert kinds(e) == ["missing_file"] and e.problems[0].batch == "B2"
    assert "`*_summary.tsv`" in e.problems[0].message and "B2" in e.problems[0].message
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", missing_ok=[("summary.tsv", "B2")])
    assert [r[-1] for r in s.types[0].rows] == ["B1", "B1"]
    assert s.selection[0].batches[1].taken is None
    assert [(u.batch, u.file) for u in s.unmatched] == [("B2", "B2_other.tsv")]


def test_an_empty_batch_folder_is_a_missing_file_not_a_crash(tmp_path):
    (tmp_path / "B2").mkdir()
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}}) + [Batch.from_folder("B2", tmp_path / "B2")]
    assert kinds(refused(bs, {"summary.tsv": "*_summary.tsv"})) == ["missing_file"]
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", missing_ok=[("summary.tsv", "B2")])
    assert len(s.types[0].rows) == 2 and s.unmatched == ()


# ---- a file taken by two patterns -------------------------------------------------------------------------------------------------

def test_a_file_taken_by_two_patterns_is_refused_and_both_patterns_are_named(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_cgMLST_summary.tsv": S1}, "B2": {"B2_summary.tsv": S2, "B2_cgMLST_summary.tsv": S1}})
    e = refused(bs, {"summary.tsv": "*_summary.tsv", "cg.tsv": "*_cgMLST_summary.tsv"})
    assert "two_patterns" in kinds(e)
    m = [p for p in e.problems if p.kind == "two_patterns"][0].message
    assert "`*_summary.tsv`" in m and "`*_cgMLST_summary.tsv`" in m and "B1_cgMLST_summary.tsv" in m


def test_a_file_taken_by_two_patterns_is_refused_even_when_a_pick_would_leave_it_out(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1, "b_summary.tsv": S2}})
    e = refused(bs, {"x.tsv": "a_*", "y.tsv": "*_summary.tsv"}, picks={("B1", "y.tsv"): "b_summary.tsv"})
    assert "two_patterns" in kinds(e)


def test_the_same_pattern_for_two_types_is_refused(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    assert "two_patterns" in kinds(refused(bs, {"x.tsv": "*_summary.tsv", "y.tsv": "*_summary.tsv"}))


# ---- hidden files, folders, subfolders ---------------------------------------------------------------------------------------------

def test_a_hidden_file_is_never_taken_and_is_listed(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1, "._B1_summary.tsv": b"\x00\x05\x16\x07binary resource fork", ".hidden_summary.tsv": OLD}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id")                      # no pick needed: the hidden files are not candidates
    assert len(s.types[0].rows) == 2
    reasons = {u.file: u.reason for u in s.unmatched}
    assert reasons == {"._B1_summary.tsv": "hidden file", ".hidden_summary.tsv": "hidden file"}


def test_a_folder_that_matches_the_pattern_is_not_a_file(tmp_path):
    folders(tmp_path, {"B1": {"B1_summary.tsv": S1}})
    (tmp_path / "B1" / "zz_summary.tsv").mkdir()
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id")
    assert len(s.types[0].rows) == 2
    assert [(u.file, u.reason) for u in s.unmatched] == [("zz_summary.tsv", "folder, not searched")]


def test_a_folder_that_is_the_only_match_is_a_missing_file(tmp_path):
    folders(tmp_path, {"B1": {"other.tsv": "x\n1\n"}})
    (tmp_path / "B1" / "B1_summary.tsv").mkdir()
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    assert kinds(refused(bs, {"summary.tsv": "*_summary.tsv"})) == ["missing_file"]


def test_subfolders_are_not_searched(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}})
    put(tmp_path / "B1", "sub", "deep_summary.tsv", S2)                           # a file one level down
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id")
    assert len(s.types[0].rows) == 2                                               # the deeper file is neither a second match nor taken
    assert all(f.file != "deep_summary.tsv" for f in s.selection[0].batches[0].left_out)


# ---- order does not depend on the file system -------------------------------------------------------------------------------------

def test_the_result_does_not_depend_on_the_order_the_files_are_listed(tmp_path):
    spec = {"B1": {"B1_summary.tsv": S1, "z_other.tsv": "x\n1\n", "a_other.tsv": "x\n2\n"}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}}
    bs = folders(tmp_path, spec)
    rev = [Batch(b.name, list(reversed(b.files))) for b in bs]
    shuf = [Batch(b.name, sorted(b.files, key=lambda p: hashlib.md5(p.name.encode()).hexdigest())) for b in bs]
    pick = {("B2", "summary.tsv"): "B2_summary.tsv"}
    outs = [stack(x, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks=pick) for x in (bs, rev, shuf)]
    assert len({o.types[0].to_bytes() for o in outs}) == 1 and len({log_text(o) for o in outs}) == 1
    assert [u.file for u in outs[0].unmatched] == ["a_other.tsv", "z_other.tsv"]      # sorted by name, not by the file system
    for x in (bs, rev, shuf):                                                         # the candidates and the message list the files in name order
        cells = {c.batch: c for c in propose_types(x, {"summary.tsv": "*_summary.tsv"}).matching.types[0].cells}
        assert cells["B2"].candidates == ("B2_summary.tsv", "old_B2_summary.tsv")
        assert refused(x, {"summary.tsv": "*_summary.tsv"}).problems[0].message.index("B2_summary.tsv (") < refused(x, {"summary.tsv": "*_summary.tsv"}).problems[0].message.index("old_B2")


def test_from_folder_lists_in_name_order_whatever_the_creation_order(tmp_path):
    for n in ["m.tsv", "b.tsv", "z.tsv", "a.tsv"]:
        put(tmp_path, "B1", n)
    assert [f.name for f in Batch.from_folder("B1", tmp_path / "B1").files] == ["a.tsv", "b.tsv", "m.tsv", "z.tsv"]


def test_the_batches_stay_in_the_order_given(tmp_path):
    bs = folders(tmp_path, {"b": {"x_s.tsv": S1}, "a": {"y_s.tsv": S2}})
    assert [r[-1] for r in stack(bs, {"s.tsv": "*_s.tsv"}, "sample_id").types[0].rows] == ["b", "b", "a", "a", "a"]


# ---- the log (D-1253) --------------------------------------------------------------------------------------------------------------

def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_the_log_holds_pattern_file_size_sha_left_out_and_not_matched(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1, "B1_notes.txt": "n\n"}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B2", "summary.tsv"): "B2_summary.tsv"})
    text = log_text(s)
    p = tmp_path / "B1" / "B1_summary.tsv"
    q = tmp_path / "B2" / "old_B2_summary.tsv"
    assert "*_summary.tsv" in text
    assert f"B1_summary.tsv, {p.stat().st_size} bytes, sha256 {_sha(p)}" in text
    assert f"old_B2_summary.tsv, {q.stat().st_size} bytes, sha256 {_sha(q)}" in text
    assert "Files left out" in text and "Files no pattern took" in text and "B1_notes.txt" in text
    assert str(tmp_path) not in text                                             # no machine path in the log


def test_the_log_says_so_when_no_file_was_left_out_or_unmatched(tmp_path):
    s = stack(folders(tmp_path, {"B1": {"B1_summary.tsv": S1}}), {"summary.tsv": "*_summary.tsv"}, "sample_id")
    text = log_text(s)
    assert "Files left out: none" in text and "Files no pattern took: none" in text


def test_the_log_rebuilds_the_same_combined_file(tmp_path):
    spec = {"B1": {"B1_summary.tsv": S1, "B1_notes.txt": "n\n"}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}, "B3": {"B3_summary.tsv": S1}}
    bs = folders(tmp_path, spec)
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B2", "summary.tsv"): "old_B2_summary.tsv"}, missing_ok=[])
    out = write_stacked(s, tmp_path / "out")
    record = read_stack_record((tmp_path / "out" / batches.LOG_FILE).read_text(encoding="utf-8"))
    # the record alone (no pattern guessing, no pick asked again) gives the same bytes, and the originals are the ones it saw
    types = {t["name"]: t["pattern"] for t in record["types"]}
    picks = {(p["batch"], p["type"]): p["file"] for p in record["picks"]}
    again = stack([Batch.from_folder(b, tmp_path / b) for b in record["batches"]], types, record["id_column"], picks=picks,
                  missing_ok=[tuple(m) for m in record["missing"]], encoding=record["encoding"], separator=record["separator"])
    assert again.types[0].to_bytes() == (tmp_path / "out" / "summary.tsv").read_bytes()
    assert hashlib.sha256(again.types[0].to_bytes()).hexdigest() == record["outputs"][0]["sha256"]
    for t in record["taken"]:
        assert _sha(tmp_path / t["batch"] / t["file"]) == t["sha256"] and (tmp_path / t["batch"] / t["file"]).stat().st_size == t["size"]
    assert [x["file"] for x in record["left_out"]] == ["B2_summary.tsv"]
    assert {u["file"] for u in record["unmatched"]} == {"B1_notes.txt"}
    assert out.files["summary.tsv"].read_bytes() == again.types[0].to_bytes()


def test_a_changed_original_no_longer_matches_the_record(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}})
    s = stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id")
    write_stacked(s, tmp_path / "out")
    record = read_stack_record((tmp_path / "out" / batches.LOG_FILE).read_text(encoding="utf-8"))
    put(tmp_path, "B1", "B1_summary.tsv", S1 + "S777\tx\n")
    t = record["taken"][0]
    assert _sha(tmp_path / "B1" / "B1_summary.tsv") != t["sha256"]


def test_read_stack_record_refuses_text_that_is_not_a_log_of_step_a():
    with pytest.raises(ValueError, match="cannot be read"):
        read_stack_record("hello\n")
    with pytest.raises(ValueError, match="cannot be read"):
        read_stack_record("@format 1\n@unknown {}\n")


def test_the_same_folders_patterns_and_picks_give_the_same_bytes(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    kw = dict(picks={("B2", "summary.tsv"): "B2_summary.tsv"})
    a = write_stacked(stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", **kw), tmp_path / "o1")
    b = write_stacked(stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", **kw), tmp_path / "o2")
    for n in a.files:
        assert a.files[n].read_bytes() == b.files[n].read_bytes()


def test_the_originals_are_not_changed(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1, ".h": "h\n"}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}})
    before = {str(p): _sha(p) for p in tmp_path.rglob("*") if p.is_file()}
    stack(bs, {"summary.tsv": "*_summary.tsv"}, "sample_id", picks={("B2", "summary.tsv"): "B2_summary.tsv"})
    assert {str(p): _sha(p) for p in tmp_path.rglob("*") if p.is_file()} == before


# ---- propose_types with patterns (the grid of the screen) --------------------------------------------------------------------------

def test_propose_types_with_patterns_shows_each_cell_and_stacks_nothing(tmp_path):
    bs = folders(tmp_path, {"B1": {"B1_summary.tsv": S1}, "B2": {"B2_summary.tsv": S2, "old_B2_summary.tsv": OLD}, "B3": {"x.tsv": "x\n"}})
    p = propose_types(bs, {"summary.tsv": "*_summary.tsv"})
    cells = {c.batch: c for c in p.matching.types[0].cells}
    assert cells["B1"].candidates == ("B1_summary.tsv",) and cells["B1"].taken == "B1_summary.tsv"
    assert cells["B2"].candidates == ("B2_summary.tsv", "old_B2_summary.tsv") and cells["B2"].taken is None       # two: waits for the pick
    assert cells["B3"].candidates == () and cells["B3"].taken is None
    assert [u.file for u in p.matching.unmatched] == ["x.tsv"]
    p2 = propose_types(bs, {"summary.tsv": "*_summary.tsv"}, picks={("B2", "summary.tsv"): "old_B2_summary.tsv"})
    assert {c.batch: c.taken for c in p2.matching.types[0].cells}["B2"] == "old_B2_summary.tsv"


def test_propose_types_without_patterns_is_unchanged(tmp_path):
    bs = folders(tmp_path, {"r1": {"amr.tsv": S1}, "r2": {"amr.tsv": S2}})
    p = propose_types(bs)
    assert p.proposed == ("amr.tsv",) and p.matching is None


def test_a_batch_made_from_a_list_of_files_works_as_before(tmp_path):
    p1, p2 = put(tmp_path, "r1", "amr.tsv", S1), put(tmp_path, "r1", "other.tsv", "x\n")
    s = stack([Batch("r1", [p1, p2])], ["amr.tsv"], "sample_id")
    assert len(s.types[0].rows) == 2 and [u.file for u in s.unmatched] == ["other.tsv"]


# ---- review fixes (TB1b): the hash of the bytes parsed, symbolic links, names that look alike -----------------------------------

def test_the_logged_hash_is_of_the_bytes_that_were_parsed_not_of_a_second_read(tmp_path, monkeypatch):
    """A file rewritten between the read and the log must not give a hash of the new bytes. Fails when the log reads the file a second time."""
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}, "B2": {"a_summary.tsv": S2}})
    target = tmp_path / "B1" / "a_summary.tsv"
    original = hashlib.sha256(target.read_bytes()).hexdigest()
    real = batches._read_file

    def read_then_rewrite(batch, path, *a, **kw):
        out = real(batch, path, *a, **kw)
        if path == target:
            path.write_bytes(b"sample_id\tgene\nEVIL\tx\n")      # the file changes after it was parsed
        return out

    monkeypatch.setattr(batches, "_read_file", read_then_rewrite)
    st = stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id")
    taken = st.selection[0].batches[0].taken
    assert taken.sha256 == original
    assert taken.size == len(S1.encode())
    assert [r[0] for r in st.types[0].rows][:2] == ["S001", "S002"]        # what was stacked is the original
    assert original in log_text(st)


def test_a_file_that_matches_through_a_symbolic_link_is_taken_and_marked(tmp_path):
    real = put(tmp_path / "work", "x", "r.tsv", S1)
    bs = folders(tmp_path, {"B1": {}, "B2": {"a_summary.tsv": S2}})
    (tmp_path / "B1" / "a_summary.tsv").symlink_to(real)
    bs = [Batch.from_folder(n, tmp_path / n) for n in ("B1", "B2")]
    st = stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id")
    assert [r[0] for r in st.types[0].rows] == ["S001", "S002", "S003", "S004", "S005"]
    ref = st.selection[0].batches[0].taken
    assert ref.link is True and st.selection[0].batches[1].taken.link is False
    assert ref.sha256 == hashlib.sha256(S1.encode()).hexdigest()
    log = log_text(st)
    assert "a_summary.tsv, symbolic link, " in log
    assert str(tmp_path) not in log and "r.tsv" not in log                  # no machine path, no target
    rec = read_stack_record(log)
    assert [t["link"] for t in rec["taken"]] == [True, False]


def test_the_grid_marks_a_symbolic_link_and_a_pick_message_names_it(tmp_path):
    real = put(tmp_path / "work", "x", "r.tsv", S1)
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S2}})
    (tmp_path / "B1" / "b_summary.tsv").symlink_to(real)
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    prop = propose_types(bs, {"all.tsv": "*_summary.tsv"})
    cell = prop.matching.types[0].cells[0]
    assert cell.linked == ("b_summary.tsv",)
    e = refused(bs, {"all.tsv": "*_summary.tsv"})
    assert "b_summary.tsv (2 rows, symbolic link)" in e.problems[0].message


def test_a_symbolic_link_no_pattern_takes_is_listed_as_one(tmp_path):
    real = put(tmp_path / "work", "x", "r.tsv", S1)
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    (tmp_path / "B1" / "other.tsv").symlink_to(real)
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    st = stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id")
    assert [(u.file, u.reason) for u in st.unmatched] == [("other.tsv", "no pattern, symbolic link")]


def test_a_broken_symbolic_link_that_matches_is_a_plain_line_naming_the_file(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}, "B2": {}})
    (tmp_path / "B2" / "b_summary.tsv").symlink_to(tmp_path / "nowhere.tsv")
    bs = [Batch.from_folder(n, tmp_path / n) for n in ("B1", "B2")]
    e = refused(bs, {"all.tsv": "*_summary.tsv"})
    assert "broken_link" in kinds(e)
    msg = next(p.message for p in e.problems if p.kind == "broken_link")
    assert "b_summary.tsv" in msg and "points to no file" in msg and str(tmp_path) not in msg


def test_a_broken_symbolic_link_that_matches_nothing_is_listed_not_taken(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    (tmp_path / "B1" / "zzz.tsv").symlink_to(tmp_path / "nowhere.tsv")
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    st = stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id")
    assert [(u.file, u.reason) for u in st.unmatched] == [("zzz.tsv", "broken symbolic link, not taken")]


def test_names_that_look_alike_are_written_out_so_that_the_user_can_choose(tmp_path):
    import unicodedata
    nfc = unicodedata.normalize("NFC", "caf\u00e9_summary.tsv")
    nfd = unicodedata.normalize("NFD", "caf\u00e9_summary.tsv")
    bs = folders(tmp_path, {"B1": {nfc: S1, nfd: S2, "tr_summary.tsv ": S1, "tr_summary.tsv": S2}})
    e = refused(bs, {"all.tsv": "*_summary.tsv*"})
    msg = e.problems[0].message
    assert "caf\u00e9_summary.tsv" in msg and "cafe<U+0301>_summary.tsv" in msg          # the two forms differ on screen
    assert "tr_summary.tsv<U+0020>" in msg                                             # the trailing space is visible
    st = stack(bs, {"all.tsv": "*_summary.tsv*"}, "sample_id", picks={("B1", "all.tsv"): nfd})
    log = log_text(st)
    assert "cafe<U+0301>_summary.tsv, " in log and "caf\u00e9_summary.tsv, " in log     # taken and left out are told apart
    assert "tr_summary.tsv<U+0020>, " in log


def test_a_broken_hidden_link_is_listed_as_hidden_and_does_not_stop_the_run(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    (tmp_path / "B1" / ".b_summary.tsv").symlink_to(tmp_path / "nowhere.tsv")
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    st = stack(bs, {"all.tsv": "*summary.tsv"}, "sample_id")
    assert [(u.file, u.reason) for u in st.unmatched] == [(".b_summary.tsv", "hidden file")]


def test_a_link_loop_that_matches_is_a_broken_link_naming_the_file(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}, "B2": {}})
    (tmp_path / "B2" / "loop_summary.tsv").symlink_to(tmp_path / "B2" / "loop_summary.tsv")
    bs = [Batch.from_folder(n, tmp_path / n) for n in ("B1", "B2")]
    e = refused(bs, {"all.tsv": "*_summary.tsv"})
    msg = next(p.message for p in e.problems if p.kind == "broken_link")
    assert "loop_summary.tsv" in msg and str(tmp_path) not in msg


def test_a_link_to_a_folder_is_a_folder_not_searched(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    (tmp_path / "dir").mkdir()
    (tmp_path / "B1" / "d_summary.tsv").symlink_to(tmp_path / "dir", target_is_directory=True)
    bs = [Batch.from_folder("B1", tmp_path / "B1")]
    st = stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id")
    assert [(u.file, u.reason) for u in st.unmatched] == [("d_summary.tsv", "folder, not searched")]


def test_an_old_log_without_the_link_field_still_reads_back(tmp_path):
    bs = folders(tmp_path, {"B1": {"a_summary.tsv": S1}})
    log = log_text(stack(bs, {"all.tsv": "*_summary.tsv"}, "sample_id"))
    old = log.replace(', "link": false', "")
    assert old != log and '"link"' not in old
    assert read_stack_record(old)["taken"][0]["file"] == "a_summary.tsv"
