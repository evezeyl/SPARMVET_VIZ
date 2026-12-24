"""Ids that are one sample written three other ways, found by the earlier id tool (D-1187: nothing of it is dropped): the same parts in another order, a beginning or
an ending with no separator, and one with a separator that only few ids have. Suggestions only, between two files, for ids the other file lacks."""
from __future__ import annotations

from test_lab import assistant, cleaning, mismatches
from test_lab.assistant import Run, Source
from test_lab.cleaning import Table
from test_lab.reading import automatic, read_text


def make_run(folder, **tables) -> Run:
    sources = []
    for label, text in tables.items():
        path = folder / f"{label}.tsv"
        path.write_text(text, encoding="utf-8")
        sources.append(Source(path, Table(automatic(read_text(path, "utf-8", "\t")), id_column="id")))
    return Run(sources, clock=lambda: "2026-12-24T10:00:00+01:00")


def found(first: list, second: list) -> dict:
    """{(a, b): why} of the pairs the run suggests for two files of ids."""
    found_in = {}
    for label, ids in (("t", first), ("u", second)):
        for v in ids:
            found_in.setdefault(v, set()).add(label)
    return {(p.first, p.second): p.why for p in mismatches.find({k: frozenset(v) for k, v in found_in.items()}, {}, set())}


def test_the_same_parts_in_another_order():
    for one, other in (("ABCD_001", "001_ABCD"), ("ABCD-001", "001_ABCD"), ("A.B.C", "C/B/A"), ("oslo 12", "12-oslo")):
        assert "another order" in found([one], [other])[tuple(sorted((one, other)))], (one, other)


def test_a_beginning_or_an_ending_with_no_separator():
    assert found(["VET101"], ["101"]) == {("101", "VET101"): "`101` with `VET` in front"}
    assert found(["101"], ["101VET"]) == {("101", "101VET"): "`101` with `VET` behind"}
    assert found(["101ABC"], ["ABC"]) == {("101ABC", "ABC"): "`ABC` with `101` in front"}
    assert found(["vet101"], ["101"]) == {("101", "vet101"): "`101` with `vet` in front"}


def test_a_beginning_or_an_ending_with_a_separator_on_few_ids():
    others = ["101", "102", "K-7", "K-8", "K-9", "K-10", "K-11", "K-12"]
    mine = ["LAB_101", "102.run2", "K-7", "K-8", "K-9", "K-10", "K-11", "K-12"]
    got = found(others, mine)
    assert got[("101", "LAB_101")] == "`101` with `LAB_` in front"
    assert got[("102", "102.run2")] == "`102` with `.run2` behind"


def test_nothing_is_suggested_where_nothing_may_be():
    # a number inside another number, letters beside letters, the same id in both files, ids only of one file, different parts
    nothing = (["A1101", "S11", "1101", "joanna", "12", "A_1101", "SAME", "AB_12"], ["101", "S1", "112", "anna", "1", "101", "SAME", "AB_13"])
    assert found(*nothing) == {}
    assert found(["VET101", "101"], []) == {}
    assert found(["VET101", "101"], ["101", "VET101"]) == {}


def test_an_id_that_fits_two_is_said_with_both_and_none_is_chosen(tmp_path):
    run = make_run(tmp_path, a="id\n101\n", b="id\nVET101\nLAB101\n")
    pairs = [i.payload for i in run.open_items() if i.category == "similar"]
    assert sorted((p.first.value, p.second.value) for p in pairs) == [("101", "LAB101"), ("101", "VET101")]
    assert all(p.several == (("101", ("LAB101", "VET101")),) for p in pairs)
    text = cleaning.similar_sentence(pairs[0])
    assert "`101` fits several: `LAB101`, `VET101`" in text and "none" in text
    assert not run.active_decisions()


def test_the_user_answers_each_one_and_a_slider_does_not_change_them(tmp_path):
    run = make_run(tmp_path, a="id\nVET101\nVET102\n", b="id\n101\n102\n")
    items = [i for i in run.open_items() if i.category == "similar"]
    assert len(items) == 2
    run.decide(items[0].id, assistant.NOT_SAME)
    assert [i.id for i in run.open_items() if i.category == "similar"] == [items[1].id]
    run.set_similar_threshold(1.0)
    assert [i.id for i in run.open_items() if i.category == "similar"] == [items[1].id]
    assert run.not_suggested() == frozenset()
    assert "with `VET` in front" in run.record_text()


def test_using_one_writes_it_into_the_copy(tmp_path):
    run = make_run(tmp_path, a="id\nABCD_001\n", b="id\n001_ABCD\n")
    item = next(i for i in run.open_items() if i.category == "similar")
    run.decide(item.id, assistant.USE, value="ABCD_001")
    out = tmp_path / "out"
    run.write(out)
    assert (out / "b.tsv").read_text(encoding="utf-8").split() == ["id", "ABCD_001"]


def test_what_an_offered_ending_removes_is_not_asked_again_one_by_one(tmp_path):
    run = make_run(tmp_path, a="id\nS1.fasta\nS2.fasta\n", b="id\nS1\nS2\n")
    assert not [i for i in run.open_items() if i.category == "similar" and i.payload.why]
    found_in = {"S1_x": frozenset({"a"}), "S1": frozenset({"b"})}
    assert mismatches.find(found_in, {}, set())                                    # alone it is asked
    assert not mismatches.find(found_in, {}, {("a", "suffix", "_x")})              # offered for the whole file: not asked one by one


def test_a_reason_for_a_repeated_id_is_recorded_and_reused(tmp_path):
    def run_of():
        path = tmp_path / "m.tsv"
        path.write_text("id\tx\nA\t1\nA\t2\n", encoding="utf-8")
        return Run([Source(path, Table(automatic(read_text(path, "utf-8", "\t")), id_column="id", is_metadata=True))], clock=lambda: "2026-12-24T10:00:00+01:00")
    run = run_of()
    item = next(i for i in run.open_items() if i.category == "repeat")
    run.decide(item.id, assistant.KEEP_ALL, reason="  two visits  ")
    assert run.active_decisions()[0].reason == "two visits"
    assert "two visits" in run.record_text()
    run.write(tmp_path / "out")
    assert "Your reason: two visits" in (tmp_path / "out" / "report.txt").read_text(encoding="utf-8")
    again = run_of()
    again.reuse(again.reuse_plan(run.record_text()))
    assert again.active_decisions()[0].reason == "two visits"


def test_the_share_of_the_ids_that_meet_per_pair_of_files(tmp_path):
    run = make_run(tmp_path, a="id\n1\n2\n2\n3\n", b="id\n1\n2\n9\n8\n", c="id\n1\n")
    assert dict(((one, other), (met, total)) for one, other, met, total in run.set_check().shares()) == {
        ("a.tsv", "b.tsv"): (2, 3), ("a.tsv", "c.tsv"): (1, 3), ("b.tsv", "a.tsv"): (2, 4), ("b.tsv", "c.tsv"): (1, 4), ("c.tsv", "a.tsv"): (1, 1),
        ("c.tsv", "b.tsv"): (1, 1)}


def test_the_same_parts_in_another_order_is_not_asked_when_only_numbers_differ():
    left_out: set = set()
    assert mismatches.find({"1_2": frozenset("t"), "2_1": frozenset("u")}, {}, (), left_out) == ()
    assert left_out == {("1_2", "2_1")}
