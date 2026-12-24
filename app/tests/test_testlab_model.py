"""The headless model of the new TEST_LAB screen (slice TL9a): the path of "Prepare and check files" over an invented set of files, no Shiny.

What is asserted: the model decides nothing and holds no rule of its own about ids or characters (the libraries do); a file the user gave is never written; Write is impossible while
anything is open; Undo takes a decision back; the copy that was written, read again by a plain reader, holds what was decided; the same decisions give the same bytes.
Every file here is invented in this test or in `app/tests/testlab_samples.py`.

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py, app/tests/testlab_samples.py, libs/test_lab (through the model)
# doc: .claude/design/spaces/TEST_LAB.md (sections 4, 5, 16)
# @end_deps
"""
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

import pytest

from app.testlab import words
from app.testlab.model import NO_ID, FileRefused, PrepareModel, ReadFailed
from app.tests.testlab_samples import write_example, write_nothing_to_decide

CLOCK = lambda: "2026-01-01T00:00:00"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _model(tmp_path) -> PrepareModel:
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    return m


def _read_set(m: PrepareModel, files: dict, ids: dict, metadata: str = "") -> None:
    for path in files.values():
        m.add_path(path)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for label, choice in ids.items():
        m.set_id(label, choice)
    if metadata:
        m.set_metadata(metadata)


def _example(tmp_path) -> tuple[PrepareModel, dict]:
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    _read_set(m, files, {"metadata.tsv": "sample_id", "amr.csv": "sample_id", "lookup.tsv": NO_ID}, "metadata.tsv")
    return m, files


def _decide_all(m: PrepareModel) -> int:
    """Press the first button of every open item (a person would read each one); returns the number of presses."""
    if any(l.state == "pending" for l in m.inside_lines()):
        m.accept_fixes([l.key for l in m.inside_lines() if l.ticked])
    pressed = 0
    while True:
        view = m.item_view()
        if view is None:
            return pressed
        button = view.buttons[0]
        m.press(view.item_id, button.key, typed="X")
        pressed += 1
        assert pressed < 100, "the items do not end"


def _tsv(zf: zipfile.ZipFile, name: str, delimiter: str = "\t") -> list:
    return list(csv.reader(io.StringIO(zf.read(name).decode("utf-8")), delimiter=delimiter))


# ---------------------------------------------------------------------------------------------------- the files
def test_proposals_are_made_but_nothing_is_applied(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    for p in files.values():
        m.add_path(p)
    by_name = {f.name: f for f in m.files}
    assert by_name["amr.csv"].proposed_encoding == "windows-1252" and by_name["amr.csv"].proposed_separator == ";"
    assert by_name["metadata.tsv"].proposed_separator == "\t"
    assert all(f.encoding == "" and f.separator == "" for f in m.files), "nothing is applied before the user chooses (D-1164)"
    assert m.ready_to_read() is not None


def test_nothing_is_read_until_every_file_has_its_format(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    for p in files.values():
        m.add_path(p)
    m.use_proposal("metadata.tsv")
    assert "amr.csv" in m.ready_to_read()
    with pytest.raises(FileRefused):
        m.read_files()
    assert m.tables() == ()


def test_an_unknown_format_is_refused_and_two_names_that_differ_only_in_capitals_too(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    m.add_path(files["amr.csv"])
    with pytest.raises(FileRefused, match="not a format"):
        m.add("notes.pdf", b"%PDF")
    with pytest.raises(FileRefused):
        m.add("AMR.csv", b"x;y\n1;2\n")
    assert [f.name for f in m.files] == ["amr.csv"]


def test_a_wrong_encoding_reads_nothing_and_says_which_file_and_why(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    for p in files.values():
        m.add_path(p)
    m.set_format("metadata.tsv", "utf-8", "\t")
    m.set_format("lookup.tsv", "utf-8", "\t")
    m.set_format("amr.csv", "utf-8", ";")                 # the file is Windows-1252: its bytes are not UTF-8
    with pytest.raises(ReadFailed) as caught:
        m.read_files()
    assert list(caught.value.errors) == ["amr.csv"]
    assert "amr.csv" in caught.value.errors["amr.csv"]
    assert m.tables() == (), "all or nothing: a file that could be read is not kept when another cannot"
    m.set_format("amr.csv", "windows-1252", ";")                # naming again works
    m.read_files()
    assert {t.label for t in m.tables()} == {"metadata.tsv", "amr.csv", "lookup.tsv"}


def test_several_files_are_each_their_own_table_and_are_written_each_under_its_own_name(tmp_path):
    """The successor of the removed folder conversion (D-1187): a comma file, a tab file and a text file give three tables and three copies; none is merged with another."""
    m = _model(tmp_path)
    m.add("plate.csv", b"id,v\nS1,1\n")
    m.add("site.tsv", b"id\tw\nS1\t2\nS2\t3\n")
    m.add("run.txt", b"id;x\nS1;4\nS2;5\nS3;6\n")
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    assert {t.label: (t.read.name, len(t.read.rows)) for t in m.tables()} == {"plate.csv": ("plate", 1), "site.tsv": ("site", 2), "run.txt": ("run", 3)}
    for t in m.tables():
        m.set_id(t.label, "id")
    m.check()
    for item in list(m.run.open_items()):
        m.press(item.id, "leave")
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        assert {"plate.tsv", "site.tsv", "run.tsv"} <= set(zf.namelist())
        assert [len(_tsv(zf, n)) for n in ("plate.tsv", "site.tsv", "run.tsv")] == [2, 3, 4]


def test_an_excel_file_is_read_by_sheet(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    one = book.active
    one.title = "isolates"
    one.append(["sample_id", "mic"])
    one.append(["Saab", 0.5])
    one.append(["Saac ", 1.0])
    two = book.create_sheet("notes")
    two.append(["text"])
    two.append(["nothing here"])
    path = tmp_path / "mine" / "book.xlsx"
    path.parent.mkdir()
    book.save(path)
    m = _model(tmp_path)
    entry = m.add_path(path)
    assert entry.kind == "excel" and set(entry.ticked) == {"isolates", "notes"}
    with pytest.raises(FileRefused, match="no sheet"):
        m.set_sheets("book.xlsx", ["gone"])
    m.set_sheets("book.xlsx", ["isolates"])
    m.read_files()
    assert [t.label for t in m.tables()] == ["book.xlsx (isolates)"]
    m.set_id("book.xlsx (isolates)", "sample_id")
    m.check()
    assert m.run is not None and any(a.key == "end_spaces" and a.count == 1 for a in m.automatic()), "the Excel cell with a space at its end is cleaned like a text cell"


def test_a_file_without_an_id_column_needs_the_user_to_say_so(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    for p in files.values():
        m.add_path(p)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("metadata.tsv", "sample_id")
    m.set_id("amr.csv", "sample_id")
    assert "lookup.tsv" in m.ready_to_check(), "nothing is assumed about the id column (D-1181)"
    with pytest.raises(FileRefused, match="no column"):
        m.set_id("lookup.tsv", "sample_id")
    m.set_id("lookup.tsv", NO_ID)
    assert m.ready_to_check() is None
    with pytest.raises(FileRefused, match="id column"):
        m.set_metadata("lookup.tsv")                      # the metadata has an id


def test_two_files_that_would_be_written_under_one_name_are_refused_when_added(tmp_path):
    a = tmp_path / "mine" / "data.tsv"
    a.parent.mkdir()
    a.write_bytes(b"sample_id\tx\nS1\t1\n")
    b = tmp_path / "mine" / "data.csv"
    b.write_bytes(b"sample_id;x\nS1;1\n")
    m = _model(tmp_path)
    m.add_path(a)
    with pytest.raises(FileRefused, match="under one name"):
        m.add_path(b)
    assert [f.name for f in m.files] == ["data.tsv"]


# ---------------------------------------------------------------------------------------------------- the check
def test_the_automatic_cleaning_and_the_inside_kinds_are_reported_without_a_rule_of_the_model(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    keys = {a.key: a.count for a in m.automatic()}
    assert keys["end_spaces"] == 2 and keys["bom"] == 1 and keys["empty"] == 1
    kinds = {l.key for l in m.inside_lines()}
    assert len(kinds) == 2 and all(l.ticked and l.state == "pending" for l in m.inside_lines())
    assert m.refusal() is not None, "kinds not yet accepted keep Write closed"
    assert m.open_numbers(), "look-alike ids are items to decide"


def test_files_are_locked_after_the_check_and_unlock_drops_the_decisions(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    with pytest.raises(FileRefused, match="Change the files"):
        m.set_format("amr.csv", "windows-1252", ";")
    with pytest.raises(FileRefused):
        m.add("another.tsv", b"a\tb\n")
    _decide_all(m)
    assert m.decisions()
    m.unlock()
    assert m.run is None
    m.set_format("amr.csv", "windows-1252", ";")                # the choices of the files stay, the files can change again
    m.read_files()
    m.set_id("metadata.tsv", "sample_id")
    m.set_id("amr.csv", "sample_id")
    m.set_id("lookup.tsv", NO_ID)
    m.set_metadata("metadata.tsv")
    m.check()
    assert m.decisions() == (), "the decisions were dropped with the check"


def test_a_set_with_nothing_to_decide_can_be_written_at_once(tmp_path):
    files = write_nothing_to_decide(tmp_path / "mine")
    m = _model(tmp_path)
    _read_set(m, files, {"meta.tsv": "sample_id", "data.tsv": "sample_id"}, "meta.tsv")
    m.check()
    assert m.item_view() is None and m.open_numbers() == [] and m.refusal() is None
    assert all(a.count == 0 for a in m.automatic())
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        assert _tsv(zf, "data.tsv") == [["sample_id", "value"], ["Saab", "1"], ["Saac", "2"], ["Saad", "3"]]


# ---------------------------------------------------------------------------------------------------- write, undo, the copy
def test_write_is_impossible_with_an_open_item_and_the_refusal_names_what_is_open(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    numbers = m.open_numbers()
    assert numbers and m.refusal() == words.refusal(numbers, 2)
    with pytest.raises(FileRefused) as caught:
        m.write()
    assert str(caught.value) == m.refusal()
    assert m.written() is None
    assert not list((m.scratch).glob("out_*")), "nothing is written while something is open"
    m.accept_fixes([l.key for l in m.inside_lines()])
    assert m.refusal() == words.refusal(m.open_numbers(), 0), "the kinds are accepted, the items remain"
    with pytest.raises(FileRefused):
        m.write()


def test_undo_takes_a_decision_back_and_the_item_is_open_again(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    _decide_all(m)
    assert m.refusal() is None
    decisions = m.decisions()
    assert decisions
    first = decisions[0]
    m.undo(first.number)
    assert m.refusal() is not None, "an undone decision is open again"
    assert first.number not in [d.number for d in m.decisions()]
    assert m.open_numbers()
    with pytest.raises(FileRefused):
        m.write()
    _decide_all(m)
    assert m.refusal() is None


def test_the_written_copy_read_again_holds_what_was_decided(tmp_path):
    m, files = _example(tmp_path)
    before = {n: _sha(p) for n, p in files.items()}
    m.check()
    m.accept_fixes([l.key for l in m.inside_lines() if l.ticked])
    chosen: dict = {}
    while True:
        view = m.item_view()
        if view is None:
            break
        by_key = {b.key: b for b in view.buttons}
        if view.title.startswith("Only capitals"):
            key = next(k for k, b in by_key.items() if b.label.startswith("Use Saai"))
        elif view.title.startswith("A whole column"):
            key = "convert"
        elif view.title.startswith("A repeated id"):
            key = "line:8"
        else:
            key = view.buttons[0].key
        chosen[view.title] = key
        m.press(view.item_id, key)
    assert m.refusal() is None
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        assert set(zf.namelist()) >= {"metadata.tsv", "amr.tsv", "lookup.tsv", "changes.tsv", "id_changes.tsv", "decisions.yaml"}
        meta = _tsv(zf, "metadata.tsv")
        amr = _tsv(zf, "amr.tsv")
        raw_meta = zf.read("metadata.tsv")
    assert not raw_meta.startswith(b"\xef\xbb\xbf"), "the byte-order mark is gone"
    ids = [row[0] for row in meta[1:]]
    assert all(i == i.strip() for i in ids), "the spaces at the ends are gone"
    assert ids.count("Saah") == 1, "the repeated id was kept once, by the decision"
    assert "Saai" in ids and "saai" not in [row[0] for row in amr[1:]], "the look-alike ids were joined as decided"
    assert [row[0] for row in amr[1:]].count("Saai") == 1
    mic = [row[2] for row in amr[1:]]
    assert "0.5" in mic and all("," not in v for v in mic), "the decimal commas became dots, as decided"
    assert any(row[1] == "SE" for row in meta[1:]), "the invisible marker inside a value was removed"
    assert {n: _sha(p) for n, p in files.items()} == before, "her files are byte-identical afterwards"


def test_what_was_decided_is_in_the_record_and_the_change_table(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    _decide_all(m)
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        changes = _tsv(zf, "changes.tsv")
        id_changes = _tsv(zf, "id_changes.tsv")
        record = zf.read("decisions.yaml").decode("utf-8")
    assert len(changes) > 1 and len(id_changes) > 1
    _text, count_changes, count_ids, _names = m.written()
    assert count_changes == len(changes) - 1 and count_ids == len(id_changes) - 1
    assert "decide" in record


def test_the_same_decisions_give_the_same_zip(tmp_path):
    out = []
    for n in (1, 2):
        m, _files = _example(tmp_path / str(n))
        m.check()
        _decide_all(m)
        m.write()
        out.append(m.zip_bytes())
    assert out[0] == out[1]


def test_the_plan_counts_equal_the_written_counts(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    _decide_all(m)
    plan = m.write_plan()
    m.write()
    _text, changes, ids, _files_written = m.written()
    assert f"{words._n(changes, 'change')}" in plan and f"{words._n(ids, 'id')}" in plan


def test_a_change_after_the_write_makes_the_written_copy_stale(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    _decide_all(m)
    m.write()
    assert m.written() is not None
    m.undo(m.decisions()[0].number)
    assert m.written() is None, "a copy written before a change is not offered for download"


def test_the_record_so_far_can_be_saved_before_the_end(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    first = m.item_view()
    m.press(first.item_id, first.buttons[0].key)
    assert b"decide" in m.record_bytes()


def test_the_model_removes_only_its_own_folder_on_close(tmp_path):
    m, files = _example(tmp_path)
    m.close()
    assert not m.scratch.exists()
    assert all(p.exists() for p in files.values()), "the user's files are never touched"


def test_the_detected_encoding_and_separator_are_known_before_anything_is_chosen(tmp_path):
    files = write_example(tmp_path / "mine")
    m = _model(tmp_path)
    for path in files.values():
        m.add_path(path)
    by_name = {f.name: f for f in m.files}
    amr = by_name["amr.csv"]
    assert amr.encoding == "" and amr.separator == "", "nothing is applied before the user chooses"
    assert (amr.proposed_encoding, amr.proposed_separator) == ("windows-1252", ";")
    assert "semicolon" in amr.separator_why
    assert "Windows-1252" in words.detected_line(amr.proposed_encoding, amr.proposed_separator) and "semicolon" in words.detected_line(amr.proposed_encoding, amr.proposed_separator)
    m.use_proposal("amr.csv")
    assert (amr.encoding, amr.separator) == ("windows-1252", ";")


def test_the_record_has_a_blank_line_between_decisions_and_each_has_its_log_number(tmp_path):
    m, _files = _example(tmp_path)
    m.check()
    _decide_all(m)
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        record = zf.read("decisions.yaml").decode("utf-8")
        report = zf.read("report.txt").decode("utf-8")
    log = record.split("\nlog:\n", 1)[1].split("\nactive:", 1)[0]
    entries = [e for e in log.split("\n\n") if e.strip()]
    assert len(entries) >= 2 and all(e.lstrip().startswith("- number:") for e in entries), "one block per decision, a blank line between"
    decisions = [l for l in report.splitlines() if l.startswith("  Decision ")]
    assert decisions, "the report gives each decision its log number"
    lines = report.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("  Decision "):
            assert lines[i - 1] == "" or lines[i - 1].startswith("Your decisions"), "a blank line before each decision"


# --- how alike two spellings must be (items 413 and 414) ---------------------------------------------------------------------------
NEAR_IDS = ("ALPHA-abcde", "ALPHA-abjjj")          # 0.73 alike: suggested from 0.7, not from 0.75


def _near(tmp_path) -> PrepareModel:
    folder = tmp_path / "near"
    folder.mkdir()
    (folder / "meta.tsv").write_text(f"sample_id\tfarm\n{NEAR_IDS[0]}\ta\nzz\tb\n", encoding="utf-8")
    (folder / "data.tsv").write_text(f"sample_id\tvalue\n{NEAR_IDS[1]}\t1\nzz\t2\n", encoding="utf-8")
    m = _model(tmp_path)
    for name in ("meta.tsv", "data.tsv"):
        m.add_path(folder / name)
        m.use_proposal(name)
    m.read_files()
    m.set_id("meta.tsv", "sample_id")
    m.set_id("data.tsv", "sample_id")
    m.set_metadata("meta.tsv")
    return m


def test_the_value_starts_at_0_7_and_is_kept_from_before_the_check(tmp_path):
    m = _near(tmp_path)
    assert m.similar_threshold == 0.7
    assert m.set_similar_threshold("0.75") == ""                    # the slider sends text; before the check nothing is checked
    m.check()
    assert m.similar_threshold == 0.75 and m.item_view() is None
    said = m.set_similar_threshold("0.7")
    assert "suggested from 0.70" in said and "1 new, 0 no longer suggested" in said
    assert m.item_view().title == words.TITLE_SIMILAR


def test_a_decision_stays_in_the_list_and_in_the_copy_when_its_pair_is_no_longer_suggested(tmp_path):
    m = _near(tmp_path)
    m.check()
    view = m.item_view()
    use = next(b for b in view.buttons if b.key.startswith("use"))
    m.press(view.item_id, use.key)
    said = m.set_similar_threshold(0.75)
    assert "1 decision about something not asked at this value stays" in said
    (decision,) = m.decisions()
    assert decision.text.endswith(words.similar_kept_note())
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        meta, data = _tsv(zf, "meta.tsv"), _tsv(zf, "data.tsv")
    assert meta[1][0] == data[1][0] and meta[1][0] in NEAR_IDS                  # the copies still hold the decision


def test_a_leave_it_is_kept_and_listed_when_its_question_goes_with_the_value(tmp_path):
    folder = tmp_path / "three"
    folder.mkdir()
    (folder / "meta.tsv").write_text(f"sample_id\n{NEAR_IDS[0]}\nzz\n", encoding="utf-8")
    (folder / "data.tsv").write_text(f"sample_id\n{NEAR_IDS[1]}\nQLPHAX-abcde\nzz\n", encoding="utf-8")
    m = _model(tmp_path)
    for name in ("meta.tsv", "data.tsv"):
        m.add_path(folder / name)
        m.use_proposal(name)
    m.read_files()
    m.set_id("meta.tsv", "sample_id")
    m.set_id("data.tsv", "sample_id")
    m.set_metadata("meta.tsv")
    m.check()
    view = m.item_view()                                             # the closer pair comes first: take the data spelling
    assert "QLPHAX-abcde" in str(view)
    m.press(view.item_id, next(b for b in view.buttons if b.label.startswith("Use QLPHAX-abcde for")).key)
    lost = m.item_view()
    assert lost.title == words.TITLE_LOST
    m.press(lost.item_id, lost.buttons[0].key)
    said = m.set_similar_threshold(0.75)
    assert "1 decision about something not asked at this value stays" in said
    first, second = m.decisions()
    assert second.text.endswith(words.similar_kept_note()) and m.refusal() is None


def test_the_examples_in_the_help_of_the_slider_are_what_the_measure_gives():
    from test_lab import cleaning
    said = re.findall(r'"([^"]+)" and "([^"]+)" are (\d\.\d\d) alike', words.SIMILAR_HELP)
    assert len(said) == 2
    for one, other, alike in said:
        assert f"{cleaning.pair_ratio(one, other):.2f}" == alike, (one, other)


def test_a_difference_of_capitals_and_separators_is_suggested_at_every_value_as_the_help_says(tmp_path):
    for name, text in (("a.tsv", "sample_id\nOla_Vet\n"), ("b.tsv", "sample_id\nola-vet\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    m = _model(tmp_path)
    _read_set(m, {n: tmp_path / n for n in ("a.tsv", "b.tsv")}, {"a.tsv": "sample_id", "b.tsv": "sample_id"})
    m.set_similar_threshold(1.0)
    m.check()
    assert m.item_view() is not None


def test_a_reason_can_be_written_for_a_repeated_id_and_is_listed(tmp_path):
    (tmp_path / "meta.tsv").write_text("sample_id\tfarm\nA\ta\nA\tb\n", encoding="utf-8")
    m = _model(tmp_path)
    _read_set(m, {"meta.tsv": tmp_path / "meta.tsv"}, {"meta.tsv": "sample_id"}, "meta.tsv")
    m.check()
    view = m.item_view()
    assert view.reason_label == words.REASON_LABEL
    m.press(view.item_id, "keep_all", reason="two visits")
    assert words.decision_reason("two visits") in m.decisions()[0].text


def test_the_share_line_of_each_pair_of_files_and_the_match_item(tmp_path):
    for name, text in (("a.tsv", "sample_id\nVET101\nzz\n"), ("b.tsv", "sample_id\n101\nzz\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    m = _model(tmp_path)
    _read_set(m, {n: tmp_path / n for n in ("a.tsv", "b.tsv")}, {"a.tsv": "sample_id", "b.tsv": "sample_id"})
    m.check()
    assert m.id_shares() == ("1 of 2 ids of a.tsv are in b.tsv.", "1 of 2 ids of b.tsv are in a.tsv.")
    view = m.item_view()
    assert view.title == words.TITLE_MISMATCH and view.reason_label == ""
    assert "`101` with `VET` in front" in view.lines[0]


def test_the_line_at_the_top_says_how_many_pairs_were_left_out_for_their_numbers(tmp_path):
    m = _model(tmp_path)
    for name, text in (("meta.tsv", "sample_id\nVET-2023-001\nzz\n"), ("data.tsv", "sample_id\nVET-2023-052\nzz\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    _read_set(m, {n: tmp_path / n for n in ("meta.tsv", "data.tsv")}, {"meta.tsv": "sample_id", "data.tsv": "sample_id"}, "meta.tsv")
    m.check()
    assert "2 ids without a match differ only in the numbers from other ids" in m.summary()


def test_no_line_about_numbers_at_the_top_when_nothing_is_counted_and_the_check_is_off(tmp_path):
    m = _model(tmp_path)
    m.set_numbers_check(False)
    for name, text in (("meta.tsv", "sample_id\nzz\n"), ("data.tsv", "sample_id\nzz\nqq\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    _read_set(m, {n: tmp_path / n for n in ("meta.tsv", "data.tsv")}, {"meta.tsv": "sample_id", "data.tsv": "sample_id"}, "meta.tsv")
    m.check()
    assert "in the numbers" not in m.summary()


def test_a_decision_kept_after_the_tick_is_removed_says_the_check_is_off(tmp_path):
    m = _model(tmp_path)
    for name, text in (("meta.tsv", "sample_id\nS001\nzz\n"), ("data.tsv", "sample_id\nS011\nzz\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    _read_set(m, {n: tmp_path / n for n in ("meta.tsv", "data.tsv")}, {"meta.tsv": "sample_id", "data.tsv": "sample_id"}, "meta.tsv")
    m.check()
    view = m.item_view()
    m.press(view.item_id, next(b for b in view.buttons if b.label.startswith("Use S001 for")).key)
    m.set_numbers_check(False)
    (decision,) = m.decisions()
    assert decision.text.endswith(words.similar_kept_note(check_off=True)) and "value set now" not in decision.text
    assert "check for a typing error in the numbers is off" in decision.text
    assert "not asked at this value" not in m.set_similar_threshold(0.9)


def test_the_tick_for_typing_errors_in_the_numbers_is_on_at_the_start_and_turning_it_off_is_said(tmp_path):
    m = _model(tmp_path)
    assert m.numbers_check
    assert m.set_numbers_check(False) == "" and not m.numbers_check                     # before the check it is only kept
    for name, text in (("meta.tsv", "sample_id\nS001\nzz\n"), ("data.tsv", "sample_id\nS011\nzz\n")):
        (tmp_path / name).write_text(text, encoding="utf-8")
    _read_set(m, {n: tmp_path / n for n in ("meta.tsv", "data.tsv")}, {"meta.tsv": "sample_id", "data.tsv": "sample_id"}, "meta.tsv")
    m.check()
    assert "The check for a typing error in the numbers is off" in m.summary()
    m.write()
    line = m.set_numbers_check(True)
    assert line.startswith("The check for a typing error in the numbers is now on: 1 new, 0 no longer suggested.")
    assert m.written() is None and "is off" not in m.summary()
