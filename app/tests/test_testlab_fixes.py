"""The corrections after the review of the first TEST_LAB screen (task testlab-screen-fix), at the level of the model, no Shiny.

What is asserted: a second press of an item that is already decided, gone or renumbered is ignored and loses nothing; "Apply to every item of this kind" decides exactly the items of
its kind and Undo takes the whole press back; a similar-spelling check that was not made is said in the items, at Write and in the record; a typed value that is the id of another
sample asks for a second press and is marked in the record; the names of the files are judged when they are added (the rules of `utils.portable_names`, no second rule here).
Every file is invented in this test.

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py, libs/test_lab (through the model), libs/utils (portable_names)
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
from functools import partial

import pytest
from test_lab import assistant
from test_lab.assistant import AssistantError

from app.testlab import words
from app.testlab.model import FileRefused, NeedsConfirm, PrepareModel, StaleItem

CLOCK = lambda: "2026-01-01T00:00:00"


def _two(tmp_path, a: bytes, b: bytes, similar_cap=None, metadata: str = "") -> PrepareModel:
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK, similar_cap=similar_cap)
    m.add("a.tsv", a)
    m.add("b.tsv", b)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("a.tsv", "id")
    m.set_id("b.tsv", "id")
    if metadata:
        m.set_metadata(metadata)
    m.check()
    return m


def _capitals(tmp_path) -> PrepareModel:
    """Three groups that differ only by capitals (a bulk of one kind), plus similar-spelling guesses (other items), plus the id Saac in both files."""
    return _two(tmp_path, b"id\tv\nSaab\t1\nTaab\t2\nUaab\t3\nSaac\t4\n", b"id\tw\nsaab\t1\ntaab\t2\nuaab\t3\nSaac\t4\n")


def _titles(m):
    return {m.run.item_number(i.id): m.item_view(i.id).title for i in m.run.open_items()}


# ---------------------------------------------------------------------------------------------------- after an Undo, the step where a choice is open again (item 385)

def test_an_undo_that_opens_a_choice_again_names_its_step_and_one_that_opens_none_names_none(tmp_path):
    m = _capitals(tmp_path)
    before = m.open_choices()
    assert m.reopened_step(before) == "", "nothing changed: no step"
    item = m.run.open_items()[0].id
    m.press(item, m.item_view(item).buttons[0].key)
    decided = m.open_choices()
    assert m.reopened_step(decided) == "", "nothing changed: no step"
    m.undo(m.run.active_decisions()[0].number)
    assert m.reopened_step(decided) == "items"


def test_taking_back_a_choice_about_the_characters_points_at_the_inside_step(tmp_path):
    m = _two(tmp_path, "id\tv\nS1\tTromsø\u00a0\u00f8y\n".encode(), b"id\tw\nS1\t1\n")
    kind = next(k for k, state in m.run.kind_states().items() if state == "pending")
    m.accept_fixes([kind])
    decided = m.open_choices()
    m.undo_fix(kind)
    assert m.reopened_step(decided) == "inside"


# ---------------------------------------------------------------------------------------------------- 1 a stale or double press
def test_a_second_press_of_the_same_item_is_ignored_and_loses_nothing(tmp_path):
    m = _capitals(tmp_path)
    view = m.item_view()
    m.press(view.item_id, "use:0")
    before = [d.text for d in m.decisions()]
    with pytest.raises(StaleItem):
        m.press(view.item_id, "use:0")
    assert [d.text for d in m.decisions()] == before and len(before) == 1


def test_a_press_of_an_item_that_is_gone_or_never_was_is_stale_too(tmp_path):
    m = _capitals(tmp_path)
    with pytest.raises(StaleItem):
        m.press("no-such-item", "keep")
    assert m.item_view("no-such-item") is None
    assert m.decisions() == ()


def test_a_second_undo_and_a_second_bulk_press_are_stale_not_a_refusal_that_ends_anything(tmp_path):
    m = _capitals(tmp_path)
    view = m.item_view()
    m.press(view.item_id, "keep")
    number = m.decisions()[0].number
    m.undo(number)
    with pytest.raises(StaleItem):
        m.undo(number)
    m.press_bulk("capitals", "ids", True)
    with pytest.raises(StaleItem):
        m.press_bulk("capitals", "ids", True)


def test_a_refusal_of_the_library_is_one_plain_line_not_a_library_error(tmp_path):
    m = _capitals(tmp_path)
    view = m.item_view()
    with pytest.raises(FileRefused) as caught:
        m.press(view.item_id, "type", typed="")
    assert not isinstance(caught.value, StaleItem) and "empty" in str(caught.value)


# ---------------------------------------------------------------------------------------------------- 5 press_bulk
def test_apply_to_every_item_of_a_kind_decides_those_and_only_those_and_undo_takes_the_whole_press_back(tmp_path):
    m = _capitals(tmp_path)
    before = _titles(m)
    capital_ids = {i.id for i in m.run.open_items() if m.item_view(i.id).title == "Only capitals differ"}
    other_ids = {i.id for i in m.run.open_items()} - capital_ids
    assert len(capital_ids) == 3 and other_ids, "the set must hold three of the kind and items of other kinds"
    view = m.item_view()
    assert view.bulk is not None and view.bulk.count == 3
    assert "3" in m.press_bulk(view.bulk.kind, view.bulk.scope, True)
    assert len(m.decisions()) == 1, "one press is one decision"
    assert "use the first suggestion" in m.decisions()[0].text
    entry = m.run.active_decisions()[0]
    named = {item for item, _signature, _value in entry.bulk}
    assert named == capital_ids, "the press names every item of the kind and no other"
    assert "Only capitals differ" not in _titles(m).values()
    m.undo(m.decisions()[0].number)
    assert _titles(m) == before, "Undo takes the whole press back"
    assert m.decisions() == ()


def test_keep_separate_for_every_item_of_a_kind_decides_them_without_a_value(tmp_path):
    m = _capitals(tmp_path)
    view = m.item_view()
    m.press_bulk(view.bulk.kind, view.bulk.scope, False)
    assert all(t != "Only capitals differ" for t in _titles(m).values())
    assert "keep separate" in m.decisions()[0].text


def test_apply_to_every_item_asks_first_when_a_result_meets_the_id_of_another_sample(tmp_path, monkeypatch):
    """The wiring of the bulk press to the merge check (the check itself is `merge_check`, tested below): the press asks, only the question's own control decides, and it is marked in the record."""
    import app.testlab.model as model_module
    m = _capitals(tmp_path)
    monkeypatch.setattr(model_module, "merge_check", lambda existing, own, new: [("Sjaa", ["z.tsv"])])
    view = m.item_view()
    with pytest.raises(NeedsConfirm) as caught:
        m.press_bulk(view.bulk.kind, view.bulk.scope, True)
    assert "`Sjaa`" in str(caught.value) and "z.tsv" in str(caught.value)
    assert m.decisions() == () and m.question() is not None
    m.press_bulk(view.bulk.kind, view.bulk.scope, True)         # the same press again never confirms: it closes the question
    assert m.decisions() == () and m.question() is None
    with pytest.raises(NeedsConfirm):
        m.press_bulk(view.bulk.kind, view.bulk.scope, True)
    m.confirm_question()
    assert len(m.decisions()) == 1 and "confirmed" in m.record_bytes().decode("utf-8")


# ---------------------------------------------------------------------------------------------------- 2 similar spellings: never skipped (item 339)
def _big(tmp_path, cap=1000) -> PrepareModel:
    """Two files whose ids have nothing in common: 40 + 40 ids, 80 candidates against 80 ids = 6,400 pairs; the cap is given small, so no huge file is made."""
    a = "id\tv\n" + "".join(f"A{n:05d}\t1\n" for n in range(40))
    b = "id\tw\n" + "".join(f"B{n:05d}\t1\n" for n in range(40))
    return _two(tmp_path, a.encode(), b.encode(), similar_cap=cap)


def test_above_the_cap_the_tool_stops_with_one_plain_message_and_nothing_can_be_written(tmp_path):
    m = _big(tmp_path)
    stop = m.similar_stop()
    assert stop.startswith("Stopped:") and "a.tsv: 40 ids" in stop and "b.tsv: 40 ids" in stop and "1,000 pairs" in stop
    assert "may not belong together" in stop and "use different ids" in stop and "Check the files" in stop
    assert "you can still write" not in stop.lower() and "not looked for" not in stop
    assert m.summary() == stop, "never '0 items' alone"
    assert m.refusal() == stop
    with pytest.raises(FileRefused):
        m.write()
    with pytest.raises(FileRefused):
        m.accept_fixes([])
    with pytest.raises(FileRefused):
        m.press_bulk("capitals", "ids", True)
    with pytest.raises(AssistantError):
        m.run.write(tmp_path / "out")                    # the library refuses too: one rule, two doors


def test_the_same_files_below_the_cap_are_checked_in_full_and_write_is_not_stopped(tmp_path):
    m = _big(tmp_path, cap=1_000_000)
    assert m.similar_stop() == ""
    assert m.refusal() is None or "Stopped" not in m.refusal()
    assert m.run.findings.similar.skipped is None


def test_adding_other_files_lifts_the_stop(tmp_path):
    m = _big(tmp_path)
    assert m.similar_stop()
    m.unlock()
    m.remove("b.tsv")
    m.add("c.tsv", ("id\tw\n" + "".join(f"A{n:05d}\t1\n" for n in range(40))).encode())
    m.use_proposal("c.tsv")
    m.read_files()
    m.set_id("a.tsv", "id")
    m.set_id("c.tsv", "id")
    m.check()
    assert m.similar_stop() == "", "files whose ids match are compared"


def test_a_small_set_says_nothing_about_a_skipped_check(tmp_path):
    assert _capitals(tmp_path).similar_stop() == ""


# ---------------------------------------------------------------------------------------------------- 3 a typed value that is another sample
def test_a_typed_value_that_is_an_existing_id_asks_before_it_counts_and_is_marked_in_the_record(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()                                    # Saab / saab
    with pytest.raises(NeedsConfirm) as caught:
        m.press(first.item_id, "type", typed="Saac")
    said = str(caught.value)
    assert "`Saac`" in said and "a.tsv" in said and "b.tsv" in said and "ONE" in said
    q = m.question()
    assert q.text == said and q.confirm_label == "Make them one entity" and q.back_label == "Go back"
    assert m.decisions() == (), "nothing was decided by the first press"
    m.confirm_question()
    assert len(m.decisions()) == 1 and m.question() is None
    record = m.record_bytes().decode("utf-8")
    assert "Saac" in record and "confirmed" in record
    m.undo(m.decisions()[0].number)
    assert "confirmed" not in m.record_bytes().decode("utf-8"), "the mark goes with the decision"


@pytest.mark.parametrize("again", [1, 2, 5])
def test_the_same_press_again_never_confirms_however_often(tmp_path, again):
    m = _capitals(tmp_path)
    first = m.item_view()
    with pytest.raises(NeedsConfirm):
        m.press(first.item_id, "type", typed="Saac")
    for _ in range(again):
        m.press(first.item_id, "type", typed="Saac")         # while the question is open the item's buttons only close it (and the next press asks again)
        assert m.decisions() == ()
        with pytest.raises(NeedsConfirm):
            m.press(first.item_id, "type", typed="Saac")
    assert m.decisions() == () and m.question() is not None


def test_any_button_of_the_item_only_closes_an_open_question(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()
    with pytest.raises(NeedsConfirm):
        m.press(first.item_id, "type", typed="Saac")
    m.press(first.item_id, "keep")                           # another button: closes, decides nothing
    assert m.decisions() == () and m.question() is None
    assert m.item_view().item_id == first.item_id, "the item is still open"


def test_go_back_leaves_everything_as_it_was_and_gives_the_text_back(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()
    with pytest.raises(NeedsConfirm):
        m.press(first.item_id, "type", typed="Saac")
    m.cancel_question()
    assert m.question() is None and m.decisions() == ()
    back = m.item_view()
    assert back.item_id == first.item_id and back.typed_value == "Saac" and back.open_total == first.open_total
    with pytest.raises(StaleItem):
        m.confirm_question()                                 # nothing is held any more: a late click on "Make them one entity" does nothing


def test_confirm_question_decides_once(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()
    with pytest.raises(NeedsConfirm):
        m.press(first.item_id, "type", typed="Saac")
    m.confirm_question()
    with pytest.raises(StaleItem):
        m.confirm_question()
    assert len(m.decisions()) == 1


def test_what_else_the_user_does_ends_an_open_question(tmp_path):
    def asked():
        m = _capitals(tmp_path)
        item = m.item_view()
        with pytest.raises(NeedsConfirm):
            m.press(item.item_id, "type", typed="Saac")
        return m, item
    m, item = asked()
    m.go(1)
    assert m.question() is None                              # another item
    m, item = asked()
    m.press(item.item_id, "type", typed="Sjaa")               # another typed value: it only closes the question
    assert m.question() is None and m.decisions() == ()
    m, item = asked()
    with pytest.raises(StaleItem):
        m.press("no-such-item", "keep")                      # a stale press
    assert m.question() is None
    m, item = asked()
    with pytest.raises(StaleItem):
        m.undo(99)                                           # an Undo of something that is not in force
    assert m.question() is None
    m, item = asked()
    m.unlock()                                               # changed files
    assert m.question() is None


def test_a_typed_value_that_is_a_new_id_needs_no_confirmation(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()
    m.press(first.item_id, "type", typed="Sjaa")
    assert len(m.decisions()) == 1 and "confirmed" not in m.record_bytes().decode("utf-8")


def test_a_typed_value_equal_to_one_of_the_items_own_ids_is_not_a_merge_with_another_sample(tmp_path):
    m = _capitals(tmp_path)
    first = m.item_view()
    m.press(first.item_id, "type", typed="Saab")
    assert len(m.decisions()) == 1


def test_merge_check_is_pure(tmp_path):
    from app.testlab.model import merge_check
    assert merge_check({"a.tsv": {"A"}, "b.tsv": {"A", "B"}}, own=set(), new=["A", "C"]) == [("A", ["a.tsv", "b.tsv"])]


def test_the_merge_check_names_the_files_and_covers_a_value_that_meets_an_id_outside_the_item():
    from app.testlab.model import merge_problem
    assert merge_problem({"a.tsv": {"Saab", "Saac"}, "b.tsv": {"Saac"}, "c.tsv": {"X"}}, own={"Saab"}, new=["Saac"]).startswith("`Saac` is already an id in a.tsv and b.tsv")
    assert merge_problem({"a.tsv": {"Saab"}}, own={"Saab"}, new=["Saab"]) == ""
    assert merge_problem({"a.tsv": {"Saab"}}, own={"Saaj"}, new=["Saba"]) == ""


# ---------------------------------------------------------------------------------------------------- 4 file names, judged when the file is added
@pytest.mark.parametrize("name", ["CON.tsv", "nul.csv", "a:b.tsv", "a*?.tsv", 'q"x.tsv', "trailing .tsv"])
def test_a_name_that_cannot_exist_on_windows_is_refused_when_added(tmp_path, name):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    with pytest.raises(FileRefused):
        m.add(name, b"id\tv\nS1\t1\n")
    assert m.files == ()


@pytest.mark.parametrize("name", ["changes.tsv", "id_changes.tsv", "CHANGES.TSV", "changes.csv"])
def test_the_apps_own_names_are_refused_when_added_not_at_write(tmp_path, name):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    with pytest.raises(FileRefused, match="record"):
        m.add(name, b"id\tv\nS1\t1\n")
    assert m.files == ()


def test_two_names_that_differ_only_by_capitals_or_by_the_unicode_form_are_refused_when_added(tmp_path):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("a.tsv", b"id\tv\nS1\t1\n")
    with pytest.raises(FileRefused, match="one name"):
        m.add("A.tsv", b"id\tv\nS1\t1\n")
    m.add("caf\u00e9.tsv", b"id\tv\nS1\t1\n")
    with pytest.raises(FileRefused, match="one name"):
        m.add("cafe\u0301.tsv", b"id\tv\nS1\t1\n")
    with pytest.raises(FileRefused, match="one name"):
        m.add("a.csv", b"id,v\nS1,1\n")
    assert [f.name for f in m.files] == ["a.tsv", "caf\u00e9.tsv"]


def test_an_ordinary_name_with_a_space_or_a_nordic_letter_is_accepted(tmp_path):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("my file.tsv", b"id\tv\nS1\t1\n")
    m.add("pr\u00f8ve.tsv", b"id\tv\nS1\t1\n")
    assert len(m.files) == 2


def test_no_sentence_is_typed_in_the_model_or_the_screen():
    """The sentences of a refusal, a button and a result line are in words.py (one place to read and to correct)."""
    import ast
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "testlab"
    bad = []
    for name in ("model.py", "screen.py"):
        tree = ast.parse((root / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func.id if isinstance(node.func, ast.Name) else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
                if func in ("FileRefused", "StaleItem", "NeedsConfirm", "Button", "say", "ReadFailed"):
                    for arg in node.args[:2]:
                        for part in ast.walk(arg):
                            if isinstance(part, ast.Constant) and isinstance(part.value, str) and part.value.count(" ") >= 2:
                                bad.append(f"{name}:{part.lineno}: {part.value[:50]}")
    assert not bad, "\n".join(bad)


# ---------------------------------------------------------------------------------------------------- 5 the question tells whether the rows of the two entities are equal (item 341)
def _typed_id_question(m: PrepareModel) -> object:
    first = m.item_view()                                    # Saab / saab
    with pytest.raises(NeedsConfirm):
        m.press(first.item_id, "type", typed="Saac")
    return m.question()


def test_the_question_says_when_the_rows_of_the_two_samples_are_identical_in_every_file(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaab\t1\nSaac\t1\nTaab\t5\n", b"id\tw\nsaab\t7\nSaac\t7\nTaab\t5\n")
    q = _typed_id_question(m)
    assert "a.tsv: the rows of the two entities are identical." in q.details
    assert "b.tsv: the rows of the two entities are identical." in q.details
    assert not any("differ in" in d for d in q.details)
    assert any("two rows for one id with values that disagree" in d for d in q.details), "the risk is always said"


def test_the_question_says_in_which_columns_the_rows_differ_and_warns_of_two_rows_for_one_id(tmp_path):
    m = _two(tmp_path, b"id\tv\tx\nSaab\t1\tp\nSaac\t4\tp\nTaab\t5\tq\n", b"id\tw\nsaab\t7\nSaac\t7\nTaab\t5\n")
    q = _typed_id_question(m)
    assert "a.tsv: the rows of the two entities differ in v." in q.details, "only the column that differs is named, not x"
    assert "b.tsv: the rows of the two entities are identical." in q.details
    assert "values that disagree" in " ".join(q.details)


def test_a_file_that_has_only_one_of_the_samples_is_said_not_to_double_a_row(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaab\t1\nSaac\t1\nTaab\t5\n", b"id\tw\nsaab\t7\nTaab\t5\nUaab\t2\n")
    q = _typed_id_question(m)
    assert "a.tsv: only one of the entities has rows in this file, so no row is doubled there." in q.details or any("b.tsv: only one" in d for d in q.details)


def test_the_question_says_what_a_repeated_id_means_in_the_metadata_and_in_a_data_table(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaab\t1\nSaac\t1\nTaab\t5\n", b"id\tw\nsaab\t7\nSaac\t7\nTaab\t5\n", metadata="a.tsv")
    q = _typed_id_question(m)
    text = " ".join(q.details)
    assert "In the metadata file a repeated id is refused by HOME" in text and "In a data table several rows with one id are allowed" in text
    # and it is true: after the merge the metadata asks which line to keep, the data table does not
    m.confirm_question()
    titles = {m.item_view(i.id).title for i in m.run.open_items()}
    repeats = [m.item_view(i.id) for i in m.run.open_items() if m.item_view(i.id).title == "A repeated id"]
    assert len(repeats) == 1 and "a.tsv" in repeats[0].lines[0] and "b.tsv" not in repeats[0].lines[0], titles


def test_the_record_carries_what_the_user_was_told_about_the_rows(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaab\t1\nSaac\t4\nTaab\t5\n", b"id\tw\nsaab\t7\nSaac\t7\nTaab\t5\n")
    _typed_id_question(m)
    m.confirm_question()
    record = m.record_bytes().decode("utf-8")
    assert "confirmed that the entities become one" in record and "a.tsv: the rows of the two entities differ in v." in record


# ---------------------------------------------------------------------------------------------------- item 340: a shared ending of the ids
def _fasta(tmp_path, n: int = 6) -> PrepareModel:
    """Two invented files: the ids of `files.tsv` end with `.fasta`, the ids of `meta.tsv` do not. Read and named, not checked."""
    ids = [f"S{i:03d}" for i in range(1, n + 1)]
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("files.tsv", ("id\tv\n" + "".join(f"{i}.fasta\tx\n" for i in ids)).encode())
    m.add("meta.tsv", ("id\tw\n" + "".join(f"{i}\ty\n" for i in ids)).encode())
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("files.tsv", "id")
    m.set_id("meta.tsv", "id")
    return m


def test_the_ending_is_proposed_before_the_check_with_count_and_examples_and_nothing_is_applied(tmp_path):
    m = _fasta(tmp_path)
    (v,) = m.affix_proposals()
    assert (v.proposal.table, v.proposal.text, v.proposal.count, v.taken) == ("files.tsv", ".fasta", 6, False)
    line = words.affix_line(v.proposal.table, v.proposal.side, v.proposal.text, v.proposal.count, v.proposal.total, v.proposal.examples, v.proposal.gain)
    assert "6 of 6 ids end with `.fasta`" in line and "`S001.fasta` becomes `S001`" in line
    m.check()
    assert m.run.log == ()                                   # no click: no decision
    assert m.affix_proposals() == ()                         # after the check there is nothing to take any more


def test_one_click_makes_one_decision_that_names_the_text_and_undo_gives_the_ids_back(tmp_path):
    m = _fasta(tmp_path)
    said = m.take_affix("files.tsv", "suffix", ".fasta")
    assert ".fasta" in said and "Your file is not changed" in said
    assert m.affix_proposals()[0].taken
    m.check()
    (d,) = m.decisions()
    assert d.text == words.decision_affix("files.tsv", "suffix", ".fasta", 6)
    assert ".fasta" in m.record_bytes().decode() and "remove_affix" in m.record_bytes().decode()
    ids = [row[0] for tab in m.run._state().tabs if tab.label == "files.tsv" for row in tab.rows]
    assert ids[0] == "S001"
    m.undo(d.number)
    ids = [row[0] for tab in m.run._state().tabs if tab.label == "files.tsv" for row in tab.rows]
    assert ids[0] == "S001.fasta"


def test_a_dropped_proposal_is_not_applied(tmp_path):
    m = _fasta(tmp_path)
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.take_affix("files.tsv", "suffix", ".fasta", taken=False)
    m.check()
    assert m.run.log == ()


def test_the_ending_is_removed_before_the_cap_so_the_stop_does_not_come(tmp_path):
    big = [f"S{i:04d}" for i in range(1, 41)]
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK, similar_cap=50)
    m.add("files.tsv", ("id\tv\n" + "".join(f"{i}.fasta\tx\n" for i in big)).encode())
    m.add("meta.tsv", ("id\tw\n" + "".join(f"{i}\ty\n" for i in big)).encode())
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("files.tsv", "id")
    m.set_id("meta.tsv", "id")
    m.check()
    assert m.similar_stop()                                  # as they are, the ids do not meet and the check is too big
    m.unlock()
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.check()
    assert not m.similar_stop()


def test_a_changed_id_column_drops_the_taken_proposal(tmp_path):
    m = _fasta(tmp_path)
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.set_id("files.tsv", "v")
    m.set_id("files.tsv", "id")
    assert not m.affix_proposals()[0].taken


def test_a_proposal_that_is_not_there_is_refused(tmp_path):
    m = _fasta(tmp_path)
    with pytest.raises(FileRefused):
        m.take_affix("files.tsv", "suffix", ".bam")


# ---------------------------------------------------------------------------------------------------- item 338: the scope, and the check after every decision
def _lost(tmp_path) -> PrepareModel:
    """`files.tsv` has `X.fasta` and `meta.tsv` has `X.fasta` too: removing `.fasta` from the first file makes `X` lose its partner (the other 12 ids gain theirs)."""
    ids = [f"S{i:03d}" for i in range(1, 13)]
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("files.tsv", ("id\tv\n" + "".join(f"{i}.fasta\tx\n" for i in ids) + "X.fasta\tx\n").encode())
    m.add("meta.tsv", ("id\tw\n" + "".join(f"{i}\ty\n" for i in ids) + "X.fasta\ty\n").encode())
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("files.tsv", "id")
    m.set_id("meta.tsv", "id")
    return m


def test_an_id_that_lost_its_partner_becomes_an_item_and_undo_takes_it_back(tmp_path):
    m = _lost(tmp_path)
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.check()
    items = [i for i in m.run.open_items() if i.category == "lost_partner"]
    assert sorted(i.table for i in items) == ["files.tsv", "meta.tsv"]               # both sides lost the partner: one item each
    view = m.item_view(next(i.id for i in items if i.table == "files.tsv"))
    assert view.title == words.TITLE_LOST and "`X` (files.tsv" in view.lines[0] and "`X.fasta` was also in meta.tsv" in view.lines[0]
    assert view.scope == words.SCOPE_NOTHING
    (d,) = m.decisions()
    m.undo(d.number)
    assert not [i for i in m.run.open_items() if i.category == "lost_partner"]       # the earlier state is back


def test_an_id_left_without_its_partner_is_decided_and_the_copy_can_be_written_with_it_recorded(tmp_path):
    m = _lost(tmp_path)
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.check()
    for item in [i for i in m.run.open_items() if i.category == "lost_partner"]:
        m.press(item.id, "leave")
    assert not [i for i in m.run.open_items() if i.category == "lost_partner"]
    assert any(i.category == "lost_partner" for i in m.run.items)
    assert len(m.decisions()) == 3                                                    # the ending, and the two ids left as they are


def test_nothing_is_lost_without_a_decision(tmp_path):
    m = _lost(tmp_path)
    m.check()
    assert not [i for i in m.run.items if i.category == "lost_partner"]


def test_the_scope_is_said_before_the_decision(tmp_path):
    m = _capitals(tmp_path)
    ids_item = next(i for i in m.run.open_items() if i.category.startswith("group"))
    view = m.item_view(ids_item.id)
    assert view.scope == "Scope: the id column of every file." and any("in 1 file" in e or "in 2 files" in e for e in view.effects)


# ---------------------------------------------------------------------------------------------------- item 342 (part): the total size
def test_the_total_size_is_told_and_a_warning_comes_above_the_limit_but_nothing_is_refused(tmp_path, monkeypatch):
    from app.testlab import model as model_module
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    assert m.size_notes() == ()
    m.add("a.tsv", b"id\tv\n" + b"Saab\t1\n" * 100)
    notes = m.size_notes()
    assert len(notes) == 1 and notes[0].startswith("Total size of the files added: ")
    monkeypatch.setattr(model_module, "TOTAL_SIZE_WARNING", 100)
    m.add("b.tsv", b"id\tw\nSaab\t1\n")                                   # still accepted: nothing is refused
    notes = m.size_notes()
    assert len(notes) == 2 and "slow" in notes[1] and "memory" in notes[1] and "Nothing is refused" in notes[1]
    assert {f.name for f in m.files} == {"a.tsv", "b.tsv"}


# ---------------------------------------------------------------------------------------------------- item 347 (3): the tabs of one Excel workbook
def _workbook_bytes(tmp_path) -> bytes:
    from openpyxl import Workbook
    wb = Workbook()
    samples = wb.active
    samples.title = "samples"
    samples.append(["id", "site"])
    for i in range(1, 4):
        samples.append([f"S{i:03d}", f"farm {i}"])
    genes = wb.create_sheet("genes")
    genes.append(["id", "gene"])
    for i in range(1, 4):
        genes.append([f"S{i:03d}", f"blaCTX-{i}"])
    notes = wb.create_sheet("notes")                       # a tab the user does not use
    notes.append(["comment"])
    notes.append(["do not use"])
    path = tmp_path / "book.xlsx"
    wb.save(path)
    return path.read_bytes()


def test_every_ticked_tab_becomes_its_own_table_book_sheet_tsv_and_the_others_are_left_out(tmp_path):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    entry = m.add("book.xlsx", _workbook_bytes(tmp_path))
    assert set(entry.ticked) == {"samples", "genes", "notes"}            # every tab with cells is ticked at first
    m.set_sheets("book.xlsx", ["samples", "genes"])                     # the user leaves "notes" out
    m.read_files()
    assert {t.label for t in m.tables()} == {"book.xlsx (genes)", "book.xlsx (samples)"}
    m.set_id("book.xlsx (samples)", "id")
    m.set_id("book.xlsx (genes)", "id")
    m.check()
    for item in list(m.run.open_items()):
        m.press(item.id, m.item_view(item.id).buttons[-1].key)
    m.write()
    names = {n for n, _size in m.written()[3] if n.endswith(".tsv") and n not in ("changes.tsv", "id_changes.tsv")}
    assert names == {"book_samples.tsv", "book_genes.tsv"}


def test_the_screen_says_which_tabs_are_taken_and_which_are_left_out(tmp_path):
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("book.xlsx", _workbook_bytes(tmp_path))
    m.set_sheets("book.xlsx", ["samples", "genes"])
    text = words.tabs_taken("book.xlsx", ["samples", "genes"], ["notes"])
    assert "samples" in text and "genes" in text and "left out" in text and "notes" in text
    assert m.sheet_summary("book.xlsx") == text


# ---------------------------------------------------------------------------------------------------- round 2, step 1: after EVERY decision, an id that is left alone is said
def _three(tmp_path, meta: bytes, data: bytes, other: bytes) -> PrepareModel:
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    for name, body in (("meta.tsv", meta), ("data.tsv", data), ("other.tsv", other)):
        m.add(name, body)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for name in ("meta.tsv", "data.tsv", "other.tsv"):
        m.set_id(name, "id")
    m.check()
    return m


def _open(m, category):
    return [i for i in m.run.open_items() if i.category == category]


def _press_label(m, label: str, category: str):
    """Press the button with this label on the open item of this category."""
    for item in _open(m, category):
        for b in m.item_view(item.id).buttons:
            if b.label == label:
                return m.press(item.id, b.key)
    raise AssertionError(f"no button {label!r}")


def _eve(tmp_path) -> PrepareModel:
    """Her own case: the metadata has SAMPLE_aai, a data file has sample_aai, another file has SAMPLE_aad."""
    return _three(tmp_path, b"id\tv\nSAMPLE_aai\t1\n", b"id\tw\nsample_aai\t2\n", b"id\tx\nSAMPLE_aad\t3\n")


def test_an_id_that_was_asked_with_a_partner_and_is_left_alone_by_a_decision_becomes_an_item_that_names_the_decision(tmp_path):
    m = _eve(tmp_path)
    before = sorted(i.category for i in m.run.open_items())
    assert before == ["group_strong", "similar"] or len(before) == 2
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    lost = _open(m, "lost_partner")
    assert [(i.table, i.payload.value) for i in lost] == [("data.tsv", "sample_aai")]
    line = m.item_view(lost[0].id).lines[0]
    assert "`sample_aai`" in line and "data.tsv" in line and "`SAMPLE_aai`" in line and "meta.tsv" in line and "decision 1" in line
    assert m.refusal() is not None, "the copy is not written while that id is not looked at"
    settled = m.decisions()[0].settled
    assert any("sample_aai" in n for n in settled.new), "shown as new, under the decision that made it"
    m.undo(m.decisions()[0].number)
    assert sorted(i.category for i in m.run.open_items()) == before and not _open(m, "lost_partner")


def test_a_typed_value_on_one_member_leaves_the_others_alone_and_says_it(tmp_path):
    m = _eve(tmp_path)
    group = next(i for i in m.run.open_items() if i.category.startswith("group"))
    m.run.decide(group.id, "type", values={"SAMPLE_aai": "SAMPLE_jaa"})          # the library's route: one member only
    assert sorted((i.table, i.payload.value) for i in _open(m, "lost_partner")) == [("data.tsv", "sample_aai"), ("meta.tsv", "SAMPLE_jaa")]


@pytest.mark.parametrize("answer", ["Keep separate", "Not the same"])
def test_what_the_user_herself_says_is_not_the_same_makes_no_lost_item(tmp_path, answer):
    m = _eve(tmp_path)
    _press_label(m, answer, "group_strong" if answer == "Keep separate" else "similar")
    assert not _open(m, "lost_partner")
    if answer == "Keep separate":
        _press_label(m, "Not the same", "similar")
    else:
        _press_label(m, "Keep separate", "group_strong")
    assert not _open(m, "lost_partner"), [(i.category, i.payload) for i in m.run.open_items()]


def test_a_guess_that_is_asked_again_with_the_new_spelling_makes_no_lost_item_and_a_guess_that_is_gone_does(tmp_path):
    """`sample_aba` is only in the metadata; `sample-abb` (data) is like it (a guess) and like `sample_abb` (another separator)."""
    files = (b"id\tv\nsample_aba\t1\nsample_abb\t2\n", b"id\tw\nsample-abb\t2\n", b"id\tx\nsample_abb\t3\n")
    m = _three(tmp_path / "same", *files)
    _press_label(m, "Use sample_abb for all", "group_strong" if _open(m, "group_strong") else "group_medium")
    assert not _open(m, "lost_partner"), "the guess is asked again with the new spelling"
    assert any(i.category == "similar" and "sample_aba" in (i.payload.first.value, i.payload.second.value) for i in m.run.open_items())
    m2 = _three(tmp_path / "gone", *files)
    group = next(i for i in m2.run.open_items() if i.category.startswith("group"))
    m2.press(group.id, "type", typed="ZZZ")
    lost = [i for i in _open(m2, "lost_partner") if i.payload.value == "sample_aba"]
    assert len(lost) == 1
    line = m2.item_view(lost[0].id).lines[0]
    assert "`sample-abb`" in line and "decision 1" in line and "guess" in line


def test_apply_to_every_item_of_a_kind_also_says_who_is_left_alone(tmp_path):
    m = _three(tmp_path, b"id\tv\nSAMPLE_aai\t1\nTaab\t1\nUaab\t1\n", b"id\tw\nsample_aai\t2\ntaab\t1\nuaab\t1\n", b"id\tx\nSAMPLE_aad\t3\n")
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    assert [i.payload.value for i in _open(m, "lost_partner")] == ["sample_aai"]


def test_a_leave_decision_whose_cause_is_undone_is_undone_with_it_and_said(tmp_path):
    m = _eve(tmp_path)
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    lost = _open(m, "lost_partner")[0]
    m.press(lost.id, "leave")
    assert len(m.decisions()) == 2
    said = m.undo(m.decisions()[0].number)
    assert m.decisions() == () and "Also undone" in said


# ---------------------------------------------------------------------------------------------------- the fix round after Undo: the rule looks at the first check and at now
def _chain(tmp_path) -> PrepareModel:
    """Her case, then two decisions: one spelling for all (decision 1), then the other file's id for it (decision 2)."""
    m = _eve(tmp_path)
    _press_label(m, "Use SAMPLE_aai for all", "group_strong")
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    assert not _open(m, "lost_partner") and m.refusal() is None          # all three files hold SAMPLE_aad
    return m


def test_undoing_an_earlier_decision_never_leaves_an_id_alone_silently_and_nothing_is_written(tmp_path):
    m = _chain(tmp_path)
    m.undo(m.decisions()[0].number)
    assert [(i.table, i.payload.value) for i in _open(m, "lost_partner")] == [("data.tsv", "sample_aai")]
    line = m.item_view(_open(m, "lost_partner")[0].id).lines[0]
    assert "`SAMPLE_aai` of meta.tsv" in line and "`SAMPLE_aai` of meta.tsv is now written `SAMPLE_aad`" in line
    assert m.refusal() is not None
    with pytest.raises(FileRefused):
        m.write()


def test_the_report_numbers_a_decision_as_the_screen_does_and_names_the_log_number_beside_it(tmp_path):
    m = _chain(tmp_path)
    m.undo(m.decisions()[0].number)
    m.press(_open(m, "lost_partner")[0].id, "leave")
    for item in list(m.run.open_items()):
        m.press(item.id, m.item_view(item.id).buttons[-1].key)
    assert [d.ordinal for d in m.decisions()][:2] == [1, 2]
    m.write()
    report = (m._written[1].folder / "report.txt").read_text(encoding="utf-8")
    assert "Decision 1 (number 2 in changes.tsv and decisions.yaml):" in report and "log number" not in report


# ---------------------------------------------------------------------------------------------------- round 2, step 2: the scope sentence says what the button really does
def _cells(m):
    """What the copies would hold now: {table: (headers, the live rows)}. Read apart from the sentence under test."""
    return {t.label: (list(t.headers), [list(r) if t.alive[n] else None for n, r in enumerate(t.rows)]) for t in m.run._state().tabs}


def _really_changed(before, after) -> dict:
    """{table: places changed (a header or a cell) and rows removed}."""
    out = {}
    for label, (heads, rows) in before.items():
        n = sum(1 for a, b in zip(heads, after[label][0]) if a != b)
        for a, b in zip(rows, after[label][1]):
            if a is None:
                continue
            n += 1 if b is None else sum(1 for x, y in zip(a, b) if x != y)
        if n:
            out[label] = n
    return out


def _mixed(tmp_path) -> PrepareModel:
    """A group across three files (two places of one spelling, one of another), a similar pair, a single value (letter plus mark) and a repeated id in the metadata."""
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("meta.tsv", "id\tplace\nS008\tBode\nS008\tOslo\nT001\tA\u030a\nQ001\tx\n".encode())
    m.add("data.tsv", b"id\tv\ns008\t1\ns008\t2\nT001\t3\nQ002\t4\n")
    m.add("other.tsv", b"id\tw\nS008\t9\nT001\t9\nQ002\t9\n")
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for name in ("meta.tsv", "data.tsv", "other.tsv"):
        m.set_id(name, "id")
    m.set_metadata("meta.tsv")
    m.check()
    return m


def test_the_sentence_under_every_button_says_the_change_that_the_button_makes(tmp_path):
    m0 = _mixed(tmp_path / "look")
    items = [(i.category, i.id) for i in m0.run.open_items()]
    kinds = {c.split("_")[0] for c, _ in items}
    assert {"group", "single", "similar", "repeat"} <= kinds, items
    checked = 0
    for n, (category, item_id) in enumerate(items):
        view = m0.item_view(item_id)
        assert len(view.effects) == len(view.buttons), (category, view.effects)
        for k, button in enumerate(view.buttons):
            if button.kind == "typed":
                assert "up to" in view.effects[k], view.effects[k]
                continue
            m = _mixed(tmp_path / f"press{n}_{k}")
            before = _cells(m)
            try:
                m.press(item_id, button.key)
            except NeedsConfirm:
                m.confirm_question()
            made = _really_changed(before, _cells(m))
            line = view.effects[k]
            assert line == words.change_line(button.label, made, removes=button.kind == "line"), (category, line, made)
            checked += 1
    assert checked >= 8


def test_the_sentences_read_as_said_keep_separate_changes_nothing_and_a_similar_pair_counts_only_what_it_changes(tmp_path):
    m = _three(tmp_path, b"id\tv\nSaai\t1\n", b"id\tw\nsaai\t2\n", b"id\tx\nSaai\t3\n")
    group = next(i for i in m.run.open_items() if i.category.startswith("group"))
    view = m.item_view(group.id)
    assert view.scope == "Scope: the id column of every file."
    said = dict(zip([b.label for b in view.buttons], view.effects))
    assert said["Keep separate"] == "Keep separate: changes 0 places."
    assert said["Use Saai for all"] == "Use Saai for all: changes 1 place in 1 file: data.tsv 1."
    assert said["Use saai for all"] == "Use saai for all: changes 2 places in 2 files: meta.tsv 1, other.tsv 1."


def test_the_bulk_buttons_say_their_change_too(tmp_path):
    m = _capitals(tmp_path)
    view = m.item_view(next(i.id for i in m.run.open_items() if i.category.startswith("group")))
    assert view.bulk is not None
    assert view.bulk.keep_effect == words.change_line(view.bulk.keep_label, {})
    before = _cells(m)
    m.press_bulk(view.bulk.kind, view.bulk.scope, True)
    assert view.bulk.use_effect == words.change_line(view.bulk.use_label, _really_changed(before, _cells(m)))


# ---------------------------------------------------------------------------------------------------- round 2, step 3: a fix of characters does not silently undo a removal
NBSP, SOFT = "\u00a0", "\u00ad"


def _affixed(tmp_path, odd: str, other_odd: str) -> PrepareModel:
    """Six ids ending `.fasta`; one more id written as `odd` in files.tsv and `other_odd` in meta.tsv. The ending is taken, then the files are checked."""
    ids = [f"S{i:03d}" for i in range(1, 7)]
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("files.tsv", ("id\tv\n" + "".join(f"{i}.fasta\tx\n" for i in ids) + f"{odd}\tx\n").encode())
    m.add("meta.tsv", ("id\tw\n" + "".join(f"{i}\ty\n" for i in ids) + f"{other_odd}\ty\n").encode())
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("files.tsv", "id")
    m.set_id("meta.tsv", "id")
    m.take_affix("files.tsv", "suffix", ".fasta")
    m.check()
    return m


def _files_ids(m):
    return [r[0] for t in m.run._state().tabs if t.label == "files.tsv" for r in t.rows]


def test_unticking_the_fix_keeps_both_the_removed_ending_and_the_kept_character(tmp_path):
    m = _affixed(tmp_path, f"A{NBSP}1.fasta", "A 1")
    assert "A 1" in _files_ids(m), "with the fix in view the ending is gone"
    m.accept_fixes([])                                          # keep the no-break space as written
    assert [d.text for d in m.decisions()] == [words.decision_affix("files.tsv", "suffix", ".fasta", 7)], "the removal holds"
    ids = _files_ids(m)
    assert f"A{NBSP}1" in ids and not any(i.endswith(".fasta") for i in ids)
    assert m.run.kind_states()["no_break_space"] == "kept"


def test_a_fix_choice_that_takes_an_id_out_of_the_removal_asks_first_and_names_it(tmp_path):
    m = _affixed(tmp_path, f"A1.fas{SOFT}ta", "A1")
    assert "A1" in _files_ids(m)
    key = next(l.key for l in m.inside_lines())
    with pytest.raises(NeedsConfirm):
        m.accept_fixes([])
    q = m.question()
    said = " ".join(q.details)
    assert "A1.fas" in said and ".fasta" in said and "files.tsv line 8" in said and q.item_id == ""
    assert m.run.kind_states()[key] == "pending" and len(m.decisions()) == 1, "nothing changed yet"
    assert [l.ticked for l in m.inside_lines()] == [False], "her unticked box is still unticked while the question is open"
    m.cancel_question()
    assert m.run.kind_states()[key] == "pending" and len(m.decisions()) == 1
    with pytest.raises(NeedsConfirm):
        m.accept_fixes([])
    m.confirm_question()
    assert m.run.kind_states()[key] == "kept" and len(m.decisions()) == 1
    assert m.decisions()[0].text == words.decision_affix("files.tsv", "suffix", ".fasta", 6), "the count says what it does now"


def test_a_decision_that_would_be_undone_by_a_fix_choice_is_named_before_it_happens(tmp_path):
    m = _two(tmp_path, f"id\tv\nA{NBSP}B\t1\nC\t2\n".encode(), b"id\tw\na B\t1\nC\t2\n")
    group = next(i for i in m.run.open_items() if i.category.startswith("group"))
    m.press(group.id, next(b.key for b in m.item_view(group.id).buttons if b.label == "Use a B for all"))
    with pytest.raises(NeedsConfirm):
        m.accept_fixes([])
    q = m.question()
    assert any("decision 1" in d.lower() and "undone" in d for d in q.details), q.details
    assert len(m.decisions()) == 1
    said = m.confirm_question()
    assert m.decisions() == () and "decision 1" in said.lower()


# ---- round 2, step 4: the rows of the samples are compared as rows, not column by column -----------------------------------------

LONG = b"id\tgene\tcov\nSaab\tblaTEM\t99\nSaab\tsul1\t80\nsaab\tsul1\t80\nsaab\tblaTEM\t99\nTaab\ttetA\t5\n"


def test_a_long_table_where_both_samples_have_the_same_several_rows_is_identical(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaac\t1\nTaab\t5\n", LONG.replace(b"saab", b"z001"))
    lines = m._merge_rows(m.run, {"z001"}, "Saab")
    assert "b.tsv: the rows of the two entities are identical." in lines, lines


def test_a_long_table_that_differs_says_how_many_rows_are_only_in_one_sample(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaac\t1\nTaab\t5\n", b"id\tgene\nSaab\ta\nSaab\tb\nz001\ta\nz001\tc\nTaab\ta\n")
    assert "b.tsv: the rows of the two entities differ: 2 rows are only in one of them." in m._merge_rows(m.run, {"z001"}, "Saab")


def test_a_row_that_one_sample_holds_twice_and_the_other_once_is_not_called_identical(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaac\t1\nTaab\t5\n", b"id\tgene\nSaab\ta\nSaab\ta\nz001\ta\nTaab\ta\n")
    assert "b.tsv: the rows of the two entities differ: 1 row is only in one of them." in m._merge_rows(m.run, {"z001"}, "Saab")


def test_three_samples_that_meet_are_counted_and_compared_together(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaac\t1\nTaab\t5\n", b"id\tgene\nSaab\ta\ny001\ta\nz001\ta\nTaab\tb\n")
    assert "b.tsv: the rows of the 3 entities are identical." in m._merge_rows(m.run, {"y001", "z001"}, "Saab")
    m2 = _two(tmp_path, b"id\tv\nSaac\t1\nTaab\t5\n", b"id\tgene\ny001\ta\nz001\tb\n")
    assert "b.tsv: the rows of the two entities differ in gene." in m2._merge_rows(m2.run, {"y001", "z001"}, "Saab"), "the sample with no row in this file is not counted"


# ---- round 2, step 5: an ending that cannot be removed is said, with the ids -------------------------------------------------------
def test_an_ending_that_would_make_two_ids_equal_is_said_with_the_ids_and_cannot_be_taken(tmp_path):
    ids = [f"S{i:03d}" for i in range(1, 7)]
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    m.add("files.tsv", ("id\tv\n" + "".join(f"{i}.fasta\tx\n" for i in ids) + "S001\tx\n").encode())
    m.add("meta.tsv", ("id\tw\n" + "".join(f"{i}\ty\n" for i in ids)).encode())
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("files.tsv", "id")
    m.set_id("meta.tsv", "id")
    view = m.affix_proposals()
    assert len(view) == 1 and view[0].proposal.blocked
    said = words.affix_blocked(view[0].proposal)
    assert "`S001.fasta` and `S001`" in said and "files.tsv" in said and ".fasta" in said
    with pytest.raises(FileRefused):
        m.take_affix("files.tsv", "suffix", ".fasta")


# ---- round 2, step 6: a repeated id made by a merge names the merge ----------------------------------------------------------------
def test_a_repeated_id_made_by_a_merge_names_the_decision_as_its_cause(tmp_path):
    m = _two(tmp_path, b"id\tv\nSaab\t1\nsaab\t2\nTaab\t5\n", b"id\tw\nSaab\t7\nTaab\t5\n", metadata="a.tsv")
    first = m.item_view()
    m.press(first.item_id, next(b.key for b in m.item_view(first.item_id).buttons if b.label == "Use Saab for all"))
    repeat = next(i for i in m.run.open_items() if i.category == "repeat")
    text = " ".join(m.item_view(repeat.id).lines)
    assert text.startswith("After decision 1, `Saab` appears twice in a.tsv"), text
    assert "end spaces" not in text


# ---------------------------------------------------------------------------------------------------- an id had a partner: also when it was matched only after a
# shared ending or beginning was taken out, before the check
def _three_affixed(tmp_path, side: str, meta: bytes, data: bytes, other: bytes) -> PrepareModel:
    """Three files; the one shared ending (or beginning) proposed for `data.tsv` is taken before the files are checked."""
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    for name, body in (("meta.tsv", meta), ("data.tsv", data), ("other.tsv", other)):
        m.add(name, body)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for name in ("meta.tsv", "data.tsv", "other.tsv"):
        m.set_id(name, "id")
    (p,) = [v.proposal for v in m.affix_proposals() if v.proposal.table == "data.tsv" and v.proposal.side == side and not v.proposal.blocked]
    m.take_affix(p.table, p.side, p.text)
    m.check()
    return m


def test_a_partner_matched_after_an_ending_was_taken_out_is_not_forgotten(tmp_path):
    m = _three_affixed(tmp_path, "suffix", b"id\tv\nSAMPLE_aai\t1\n", b"id\tw\nSAMPLE_aad_assembly_contigs_final\t2\nSAMPLE_aai_assembly_contigs_final\t2\n",
                 b"id\tx\nSAMPLE_aad_R1_trimmed\t3\n")
    assert not _open(m, "lost_partner")
    _press_label(m, "Use SAMPLE_aai for SAMPLE_aad", "similar")
    lost = _open(m, "lost_partner")
    assert [(i.table, i.payload.value) for i in lost] == [("other.tsv", "SAMPLE_aad_R1_trimmed")]
    assert "asked together with `SAMPLE_aad` of data.tsv" in m.item_view(lost[0].id).lines[0]
    assert m.refusal() is not None


def test_a_partner_matched_after_a_beginning_was_taken_out_is_not_forgotten_after_an_undo(tmp_path):
    m = _three_affixed(tmp_path, "prefix", b"id\tv\nSAMPLE_aai\t1\nSAMPLE_abb\t1\n", b"id\tw\nbatch2024run_sample_aai\t2\nbatch2024run_SAMPLE_abb\t2\n",
                 b"id\tx\nSAMPLE_aad\t3\nSAMPLE_abb\t3\n")
    _press_label(m, "Use SAMPLE_aai for all", "group_strong")
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    assert not _open(m, "lost_partner") and m.refusal() is None
    first_pressed = [d for d in m.decisions() if "SAMPLE_aai" in d.text and "sample_aai" in d.text][0]
    m.undo(first_pressed.number)
    assert [(i.table, i.payload.value) for i in _open(m, "lost_partner")] == [("data.tsv", "sample_aai")]
    assert m.refusal() is not None


def test_ids_the_screens_proposal_made_equal_stay_partners_when_the_character_is_kept_as_written(tmp_path):
    m = _three(tmp_path, "id\tv\nA\u00a0001\t1\nB002\t1\n".encode(), b"id\tw\nA 001\t2\nB002\t1\n", b"id\tx\nA 001\t3\nB002\t1\n")
    assert not _open(m, "lost_partner")
    m.accept_fixes([])                                          # kept as written: the screen's proposal would have made them one
    assert [i.payload.value for i in _open(m, "lost_partner")] == ["A\u00a0001"]


# ---------------------------------------------------------------------------------------------------- the work of a press grows with the files, not with their square
def test_a_press_and_an_undo_do_not_repeat_the_work_for_every_item_or_every_pair_of_steps(tmp_path, monkeypatch):
    """These ids look alike, so there are many items (here more than 100). Counted: how often the files are checked, the decisions are matched with the items
    and the members of an item are read."""
    ids = ["SAMPLE_" + "".join("abcdefghij"[int(d)] for d in f"{n:03d}") for n in range(1, 31)]      # letters: ids that differ only in numbers are never guesses (item 473)
    low = [i.lower() if n < 6 else i for n, i in enumerate(ids)]
    body = lambda values: ("id\tv\n" + "".join(f"{v}\t1\n" for v in values)).encode()
    m = _three(tmp_path, body(ids), body(low), body(ids))
    items = len(m.run.open_items())
    assert items > 100
    made = {}

    def counted(owner, name):
        real = getattr(owner, name)

        def call(*a, **k):
            made[name] = made.get(name, 0) + 1
            return real(*a, **k)
        monkeypatch.setattr(owner, name, call)

    counted(assistant.Run, "_evaluate")
    counted(assistant, "_answered")
    counted(assistant, "_asks_ids")

    def work(press) -> tuple:
        made.clear()
        press()
        m.decisions()
        return made.get("_evaluate", 0), made.get("_answered", 0), made.get("_asks_ids", 0)

    decided = 0
    for _ in range(5):
        item = next(i for i in m.run.open_items() if i.category.startswith("group"))
        button = next(b for b in m.item_view(item.id).buttons if b.key.startswith("use:"))
        checks, matched, members = work(partial(m.press, item.id, button.key))
        decided += 1
        assert checks <= 1, f"press {decided} checked the files {checks} times"
        assert matched <= 2 and members <= 2 * items, f"press {decided}: {matched} matchings, {members} items read for {items} items"
    checks, matched, members = work(partial(m.undo, m.decisions()[-1].number))
    decided -= 1
    assert checks == 0, f"the Undo of the last decision checked the files {checks} times"
    checks, matched, members = work(partial(m.undo, m.decisions()[0].number))
    assert checks <= decided + 1, f"the Undo checked the files {checks} times"
    assert matched <= 2 * checks and members <= 2 * items * checks, f"the Undo: {matched} matchings, {members} items read"


def test_an_undo_of_the_last_decision_gives_the_state_from_before_it(tmp_path):
    m = _eve(tmp_path)

    def state():
        return [(i.id, i.category, i.payload) for i in m.run.open_items()], _cells(m)

    _press_label(m, "Use SAMPLE_aai for all", "group_strong")
    before = state()
    _press_label(m, "Use SAMPLE_aad for SAMPLE_aai", "similar")
    m.undo(m.decisions()[-1].number)
    assert state() == before


def test_only_an_undo_with_later_decisions_says_that_it_checks_them():
    from app.testlab import screen
    assert "spv-tl-checking-on" in screen._undo_click(3, "tl-undo", True) and "tl-undo" in screen._undo_click(3, "tl-undo", True)
    assert "spv-tl-checking-on" not in screen._undo_click(3, "tl-undo", False)
