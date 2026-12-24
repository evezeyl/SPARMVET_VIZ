"""TEST_LAB "Prepare and check files": what one decision settles besides its own item is told, and the numbers agree everywhere (round 4 of task testlab-screen-fix).

The library re-checks the files after every decision, so a decision can settle other items (here: the guesses of a similar spelling against an id that is now in every file) or make a
new one appear. What is asserted: the user is told after the decision which items went and why, the right panel holds the same list under that decision, Undo brings the same items back,
the record written with the files holds it, the top line, the item card and the right panel give the same counts (one source), the decisions are numbered 1, 2, 3 without a gap,
and a decision reads "`s008` becomes `S008`". Every file is invented (`app/tests/testlab_samples.py`).

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py, app/tests/testlab_samples.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.4)
# @end_deps
"""
from app.testlab import words
from app.testlab.model import NO_ID, PrepareModel
from app.tests.testlab_samples import write_example

CLOCK = lambda: "2026-01-01T00:00:00"


def _example(tmp_path) -> PrepareModel:
    files = write_example(tmp_path / "mine")
    m = PrepareModel(tmp_path / "s", clock=CLOCK)
    for p in files.values():
        m.add_path(p)
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    for name, column in {"metadata.tsv": "sample_id", "amr.csv": "sample_id", "lookup.tsv": NO_ID}.items():
        m.set_id(name, column)
    m.set_metadata("metadata.tsv")
    m.check()
    m.accept_fixes([l.key for l in m.inside_lines() if l.ticked])
    return m


def _capitals_item(m) -> str:
    return next(i.id for i in m.run.open_items() if m.item_view(i.id).title.startswith("Only capitals differ"))


def _open(m) -> set:
    return {i.id for i in m.run.open_items()}


def test_a_decision_tells_which_other_items_it_settled_and_why_and_undo_brings_them_back(tmp_path):
    m = _example(tmp_path)
    before = _open(m)
    assert len(before) == 16
    target = _capitals_item(m)
    said = m.press(target, "use:0")
    after = _open(m)
    gone = before - after - {target}
    new = after - before
    assert len(gone) == 6 and len(new) == 1 and len(after) == 10                                      # 16 - 1 - 6 + 1
    d = m.decisions()[0]
    assert d.settled is not None and len(d.settled.gone) == 6 and len(d.settled.new) == 1             # MUTATION C1 fails here
    assert all(why for _what, why in d.settled.gone), "every settled item has its reason"
    assert "6" in said and "settled" in said and "new" in said.lower(), said                          # the message after the decision says it
    assert "s008" in d.text and "becomes" in d.text and "S008" in d.text, d.text
    assert "Use `S008` for" not in d.text
    # the record holds it
    record = m.record_bytes().decode()
    assert "settled 6 other items" in record and "1 new items appeared" in record
    # Undo brings the same items back
    m.undo(d.number)
    assert _open(m) == before and not m.decisions()


def test_the_counts_come_from_one_source_and_the_decisions_are_numbered_without_a_gap(tmp_path):
    m = _example(tmp_path)
    c = m.counts()
    assert (c.open_items, c.decisions) == (16, 0)
    m.press(_capitals_item(m), "use:0")
    c = m.counts()
    line = words.counts_line(c.open_items, c.decisions)
    assert line == "10 items to decide. Decisions made: 1."                                           # MUTATION C2 fails here
    assert line in m.summary()
    view = m.item_view()
    assert (view.open_total, view.decisions) == (c.open_items, c.decisions)
    assert words.counts_line(view.open_total, view.decisions) == line
    assert view.position == 1 and "Item 1:" not in words.item_heading(view.position, view.open_total, view.title)
    # a second and a third decision, then the first undone: the ones in force are 1 and 2
    m.press(m.item_view().item_id, m.item_view().buttons[0].key, typed="S901")
    m.press(m.item_view().item_id, m.item_view().buttons[0].key, typed="S902")
    assert [d.ordinal for d in m.decisions()] == [1, 2, 3]
    m.undo(m.decisions()[0].number)
    assert [d.ordinal for d in m.decisions()] == list(range(1, len(m.decisions()) + 1))
    assert m.counts().decisions == len(m.decisions())


def test_the_decision_sentence_names_the_value_that_changes_and_what_it_becomes():
    assert words.decision_use("S008", ["s008"]) == "`s008` becomes `S008`"
    assert words.decision_use("S008", ["s008", "S-008"]) == "`s008`, `S-008` become `S008`"
    assert "kept" in words.decision_use("S008", [])
