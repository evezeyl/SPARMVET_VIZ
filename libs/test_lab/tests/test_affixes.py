"""A shared ending or beginning of the ids (item 340): the detection (`test_lab.affixes.find`) and the one decision that removes it (`Run.remove_affix`).

Every file is invented here. What is asserted: the file-name case (`S1.fasta` against `S1`) is found with its count and three examples; nothing is proposed without a
table to compare with, when the other tables have the ending too, when it would not help, or when two ids would become one; the decision is ONE log entry that names the
text, the copy shows every id it changed (`id_changes.tsv`, applied by the independent applier byte for byte), the original file is not changed, and Undo gives the ids back.

# @deps
# consumes: libs/test_lab/src/test_lab/affixes.py, libs/test_lab/src/test_lab/assistant.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.5)
# @end_deps
"""
from pathlib import Path

import pytest

import independent_applier
from test_lab import affixes
from test_lab.assistant import AssistantError, Run, Source
from test_lab.cleaning import Table
from test_lab.reading import automatic, read_text

TICK = lambda: "2026-12-11T10:00:00+01:00"   # noqa: E731


def _src(folder: Path, name: str, rows: list, header=("id", "v")) -> Source:
    path = folder / name
    path.write_bytes(("\n".join("\t".join(r) for r in [header, *rows]) + "\n").encode())
    return Source(path, Table(automatic(read_text(path, "utf-8", "\t")), id_column="id"))


def _files(folder: Path, n: int = 6, ext: str = ".fasta"):
    ids = [f"S{i:03d}" for i in range(1, n + 1)]
    return [_src(folder, "files.tsv", [(f"{i}{ext}", "x") for i in ids]), _src(folder, "meta.tsv", [(i, "y") for i in ids])]


# ------------------------------------------------------------------------------------------------------------------------ detection
def test_the_file_name_ending_is_found_with_count_and_three_examples():
    ids = [f"S{i:03d}" for i in range(1, 7)]
    found = affixes.find({"files.tsv": [f"{i}.fasta" for i in ids], "meta.tsv": ids})
    assert len(found) == 1
    p = found[0]
    assert (p.table, p.side, p.text, p.count, p.total) == ("files.tsv", "suffix", ".fasta", 6, 6)
    assert p.examples == (("S001.fasta", "S001"), ("S002.fasta", "S002"), ("S003.fasta", "S003"))
    assert p.gain == 6


def test_a_shared_beginning_is_found_too():
    ids = [f"S{i:03d}" for i in range(1, 5)]
    found = affixes.find({"a": [f"run1_{i}" for i in ids], "b": ids})
    assert [(p.side, p.text) for p in found] == [("prefix", "run1_")]


def test_nothing_without_another_table_to_compare_with():
    assert affixes.find({"only": [f"S{i}.fasta" for i in range(5)]}) == ()


def test_nothing_when_the_other_table_has_the_ending_too():
    ids = [f"S{i}" for i in range(6)]
    assert affixes.find({"a": [i + ".fasta" for i in ids], "b": [i + ".fasta" for i in ids]}) == ()


def test_nothing_when_removing_it_would_not_make_ids_meet():
    assert affixes.find({"a": [f"X{i}.fasta" for i in range(6)], "b": [f"Y{i}" for i in range(6)]}) == ()


def test_nothing_when_only_a_few_ids_have_the_ending():
    ids = [f"S{i}" for i in range(10)]
    assert affixes.find({"a": [ids[0] + ".fasta", ids[1] + ".fasta"] + ids[2:], "b": ids}) == ()


def test_nothing_when_two_ids_would_become_one():
    ids = ["S1.fasta", "S1.fa.fasta", "S2.fasta", "S2.fa.fasta"]
    for p in affixes.find({"a": ids, "b": ["S1", "S2"]}):
        assert len({affixes.strip(v, p.side, p.text) for v in ids}) == 4


def test_the_longer_ending_is_chosen_only_when_it_helps_more():
    ids = [f"S{i}" for i in range(6)]
    found = affixes.find({"a": [i + ".final.fasta" for i in ids], "b": ids})
    assert [p.text for p in found] == [".final.fasta"]


# ------------------------------------------------------------------------------------------------------------------------ the decision
def test_the_decision_is_one_entry_that_names_the_text_and_never_changes_the_file(tmp_path):
    sources = _files(tmp_path)
    before = (tmp_path / "files.tsv").read_bytes()
    run = Run(sources, clock=TICK)
    entry = run.remove_affix("files.tsv", "suffix", ".fasta")
    assert (entry.action, entry.number, entry.value, entry.scope, entry.item) == ("affix", 1, ".fasta", "suffix", "files.tsv")
    assert len(entry.names) == 6
    assert (tmp_path / "files.tsv").read_bytes() == before
    assert [e.number for e in run.active_decisions()] == [1]
    text = run.record_text()
    assert "remove_affix" in text and ".fasta" in text
    assert "removed `.fasta` from the end of 6 ids of files.tsv" in run._report(run._state(), [], [])


def test_the_copy_holds_the_new_ids_and_every_id_is_in_the_change_tables(tmp_path):
    run = Run(_files(tmp_path), clock=TICK)
    run.remove_affix("files.tsv", "suffix", ".fasta")
    out = tmp_path / "out"
    written = run.write(out)
    assert written.id_changes == 6
    assert (out / "files.tsv").read_text().splitlines()[1].startswith("S001\t")
    assert (out / "meta.tsv").read_text() == (tmp_path / "meta.tsv").read_text()
    assert "S001.fasta" in (out / "id_changes.tsv").read_text()
    copies = independent_applier.apply(out, {"files.tsv": tmp_path / "files.tsv", "meta.tsv": tmp_path / "meta.tsv"})
    assert copies["files.tsv"] == (out / "files.tsv").read_bytes()
    assert copies["meta.tsv"] == (out / "meta.tsv").read_bytes()


def test_undo_gives_the_ids_back(tmp_path):
    run = Run(_files(tmp_path), clock=TICK)
    run.remove_affix("files.tsv", "suffix", ".fasta")
    run.undo(1)
    assert run.active_decisions() == ()
    ids = [row[0] for tab in run._state().tabs if tab.label == "files.tsv" for row in tab.rows]
    assert ids == [f"S{i:03d}.fasta" for i in range(1, 7)]


def test_the_decision_makes_the_ids_meet_so_the_missing_ids_items_go(tmp_path):
    sources = _files(tmp_path)
    cats = lambda r: sorted(i.category for i in r.items)   # noqa: E731
    before = cats(Run(sources, clock=TICK))
    run = Run(sources, clock=TICK)
    run.remove_affix("files.tsv", "suffix", ".fasta")
    assert len(cats(run)) < len(before)


def test_refused_when_no_id_has_the_text_or_two_ids_would_meet(tmp_path):
    run = Run(_files(tmp_path), clock=TICK)
    with pytest.raises(AssistantError):
        run.remove_affix("files.tsv", "suffix", ".bam")
    two = Run([_src(tmp_path, "a.tsv", [("S1.fasta", "x"), ("S1", "y")]), _src(tmp_path, "b.tsv", [("S1", "z")])], clock=TICK)
    with pytest.raises(AssistantError):
        two.remove_affix("a.tsv", "suffix", ".fasta")
    with pytest.raises(AssistantError):
        two.remove_affix("nope.tsv", "suffix", ".fasta")


def test_a_second_entry_with_the_same_text_is_refused_after_the_first(tmp_path):
    run = Run(_files(tmp_path), clock=TICK)
    run.remove_affix("files.tsv", "suffix", ".fasta")
    with pytest.raises(AssistantError):
        run.remove_affix("files.tsv", "suffix", ".fasta")


# ------------------------------------------------------------------------------------------- an ending that cannot be removed is said (item 340)
def test_two_ids_that_would_become_equal_are_named_and_not_proposed():
    ids = [f"S{i}" for i in range(1, 7)]
    found = affixes.find({"a": [i + ".fasta" for i in ids] + ["S1"], "b": ids})
    assert len(found) == 1
    p = found[0]
    assert (p.table, p.side, p.text) == ("a", "suffix", ".fasta")
    assert p.blocked and p.clashes == (("S1.fasta", "S1"),) and p.empty == ()


def test_an_id_that_would_be_left_empty_is_named_too():
    ids = [f"S{i}" for i in range(1, 7)]
    found = affixes.find({"a": [i + ".fasta" for i in ids] + [".fasta"], "b": ids})
    assert [p.empty for p in found] == [(".fasta",)] and found[0].blocked


def test_an_ending_that_can_be_removed_is_not_blocked():
    ids = [f"S{i}" for i in range(1, 7)]
    p = affixes.find({"a": [i + ".fasta" for i in ids], "b": ids})[0]
    assert not p.blocked and p.clashes == () and p.empty == ()


def test_an_ending_that_would_help_more_but_clashes_is_said_beside_the_one_that_is_proposed():
    ids = [f"S{i}" for i in range(1, 9)]
    a = ["S1.x.fasta", "S2.x.fasta", "S3.x.fasta", "S4.x.fasta", "S5.x.fasta", "S1", "S6.fasta", "S7.fasta"]
    found = affixes.find({"a": a, "b": ids})
    assert [(p.text, p.blocked) for p in found] == [(".fasta", False), (".x.fasta", True)]
