"""The foldable boxes of the right panel of Audit mode (`app/modules/audit_sections.py`; items 495, 578, 581 to 584, 637): which event opens a box, what a redraw and another recipe do, and the
warnings the titles carry (`incomplete_removal.note_of`).

Mutations seen failing: M1 `follow` counts a step drawn before as changed; M2 another recipe keeps the folds; M3 a removed row step does not ask for the samples box; M4 `section` does not write
`open`; M5 `_title_warnings` counts a figure that still holds rows among those that only may count them.

# @deps
# consumes: app/modules/audit_sections.py, app/modules/incomplete_removal.py
# doc: .claude/design/spaces/HOME.md section 13
# @end_deps
"""
import re

from utils.entity_words import EntityWords
from app.modules import incomplete_removal as removal
from app.modules.audit_sections import ORPHANS, SAMPLES, AuditFolds, audit_part, section, step_marks, warning
from app.modules.metadata_update import SET_ASIDE


def _node(node_id="d1", place="T1:S", kind="filter_row", **more):
    return {"id": node_id, "place": place, "node_type": kind, **more}


def _draw(folds, nodes, note=""):
    """What the panel does at one draw: every card, then the samples box."""
    for node in nodes:
        folds.draw_card(node, "tier", audit_part("tier"))
    folds.draw_samples(note)


def _opened(folds):
    return {k for k in ("tier", audit_part("tier"), SAMPLES, ORPHANS) if folds.is_open(k)}


def _started(nodes=(), scope=("s1", "demo", "h1")):
    folds = AuditFolds()
    folds.follow(scope, list(nodes))
    _draw(folds, nodes)
    return folds


def test_every_box_is_folded_at_the_start_also_when_the_view_already_holds_steps():
    assert _opened(_started([_node()])) == set()


def test_a_step_added_opens_its_tier_its_audit_steps_and_the_samples_note_once():
    folds = _started()
    folds.follow(("s1", "demo", "h1"), [_node()])
    _draw(folds, [_node()], note="Removed samples still in 1 figure")
    assert _opened(folds) == {"tier", audit_part("tier"), SAMPLES}
    for key in ("tier", audit_part("tier"), SAMPLES):
        folds.set(key, False)                              # the user folds them
    folds.follow(("s1", "demo", "h1"), [_node()])                    # a redraw, a change of table or of mode: nothing changed
    _draw(folds, [_node()], note="Removed samples still in 1 figure")
    assert _opened(folds) == set()


def test_a_step_added_that_leaves_no_note_keeps_the_samples_folded():
    folds = _started()
    folds.follow(("s1", "demo", "h1"), [_node()])
    _draw(folds, [_node()])
    assert SAMPLES not in _opened(folds)


def test_a_removed_step_opens_the_samples_only_when_the_note_is_another_one():
    nodes = [_node("d1"), _node("d2")]
    for note_after, expected in (("note a", False), ("note b", True)):
        folds = _started(nodes)
        folds.draw_samples("note a")
        folds.set(SAMPLES, False)
        folds.follow(("s1", "demo", "h1"), nodes[:1])
        _draw(folds, nodes[:1], note=note_after)
        assert folds.is_open(SAMPLES) is expected, note_after
        assert not folds.is_open("tier")                   # the step that stays did not change


def test_a_step_that_is_set_aside_by_a_metadata_update_opens_its_box_again():
    folds = _started([_node()])
    aside = _node(**{SET_ASIDE: {"reason": "the column is gone"}})
    folds.follow(("s1", "demo", "h1"), [aside])
    _draw(folds, [aside])
    assert audit_part("tier") in _opened(folds)


def test_another_recipe_or_other_data_starts_folded_and_a_session_record_is_not_another_view():
    folds = _started(scope=("", "recipe_a", "h1"))
    folds.follow(("", "recipe_a", "h1"), [_node()])
    _draw(folds, [_node()])
    folds.set(ORPHANS, True)
    folds.follow(("s1", "recipe_a", "h1"), [_node()])                # the same view got its session record
    assert {"tier", ORPHANS} <= _opened(folds)
    folds.follow(("s2", "demo", "h1"), [_node("other")])
    _draw(folds, [_node("other")], note="n")
    assert _opened(folds) == set()


def test_coming_back_to_a_recipe_with_steps_opens_nothing():
    """The way back passes through a view with no session and no steps; the session that then appears is an opening, not an event of the user."""
    for first in (("", "demo", ""), ("", "demo", "h1")):
        folds = _started(scope=("s2", "other", "h2"))
        folds.follow(first, [])
        folds.follow(("s1", "demo", "h1"), [_node()])
        _draw(folds, [_node()], note="Removed sample still in 1 figure")
        assert _opened(folds) == set(), first


def test_folds_made_without_a_session_are_dropped_when_other_data_gets_its_session():
    for scope in (("s1", "demo", "h2"), ("s1", "other", "h1")):
        folds = _started(scope=("", "demo", "h1"))
        folds.set(SAMPLES, True)
        folds.follow(scope, [])
        assert _opened(folds) == set(), scope
    folds = _started(scope=("", "demo", "h1"))
    folds.set(SAMPLES, True)
    folds.follow(("", "demo", "h2"), [])                              # other data, still no session
    assert _opened(folds) == set()


def test_a_restore_opens_the_boxes_that_hold_the_restored_steps():
    folds = _started(scope=("", "recipe_a", "h1"))
    folds.restored()
    folds.follow(("s9", "recipe_a", "h1"), [_node()])
    _draw(folds, [_node()], note="n")
    assert _opened(folds) == {"tier", audit_part("tier"), SAMPLES}


def test_the_marks_tell_a_row_step_from_a_column_step():
    marks = step_marks([_node("a"), _node("b", kind="drop_column")])
    assert marks[("a", "T1:S")][2] and not marks[("b", "T1:S")][2]


def test_a_box_is_written_open_only_when_the_folds_say_so_and_carries_its_warnings_in_its_title():
    folds = AuditFolds()
    closed = str(section(folds, "k", "Tier 1", "body", sub="20 recipe", warnings=[warning("Acts on the primary key")], count=3))
    assert 'data-fold="k"' in closed and "open=" not in closed
    head = closed.split("</summary>")[0]
    assert "! Acts on the primary key" in head and "Tier 1" in head and "20 recipe" in head and ">3<" in head.replace("\n", "").replace(" ", "")
    folds.set("k", True)
    assert 'open=""' in str(section(folds, "k", "Tier 1", "body"))


SAMPLE = EntityWords("sample", "samples")      # these recipes count samples; the app takes the word from the recipe (`utils.entity_words`)


def _condition(holds=(), counted=(), **more):
    return removal.Condition("d1", "w", "sample_id", holds=tuple(removal.FigureRows(p, "sample_id", 1, 1) for p in holds), counted=tuple(counted), on_id=True, short="w", **more)


def test_the_title_of_the_samples_gives_both_numbers_and_never_counts_a_figure_twice():
    note = removal.note_of([_condition(holds=("P1", "P2"), counted=("P2", "P3"), one=True)], None, str, str, entity=SAMPLE)
    assert note.warnings == ("Removed sample still in 2 figures; may still be counted in 1 other",)
    assert removal.note_of([_condition(counted=("P3",))], None, str, str, entity=SAMPLE).warnings == ("What was removed may still be counted in 1 figure",)      # how many samples were removed is not known
    assert removal.note_of([_condition(counted=("P3",), one=True)], None, str, str, entity=SAMPLE).warnings == ("The removed sample may still be counted in 1 figure",)
    assert removal.note_of([_condition(clean=2)], None, str, str, entity=SAMPLE).warnings == ()
    assert removal.note_of([_condition(holds=("P1",), not_checked=(removal.NotChecked("P4", removal.NOT_READ),))], None, str, str, entity=SAMPLE).warnings == (
        "Removed sample still in 1 figure", "Not every figure could be checked")


def test_the_title_of_a_box_reads_with_spaces_between_its_words_and_its_number():
    html = str(section(AuditFolds(), "k", "Tier 1", "body", sub="20 recipe", count=3))
    head = html.split("<summary")[1].split(">", 1)[1].split("</summary>")[0]
    assert " ".join(re.sub(r"<[^>]*>", "", head).split()) == "Tier 1 20 recipe 3"
    plain = str(section(AuditFolds(), "s", "Samples", "body", count="42 before"))
    assert "Samples 42 before" in " ".join(re.sub(r"<[^>]*>", "", plain.split("</summary>")[0].split(">", 2)[2]).split())


def test_the_title_says_one_sample_only_when_one_condition_is_behind_the_whole_line():
    a, b = _condition(counted=("p1",), one=True), _condition(counted=("p2",), one=True)
    assert removal.note_of([a, b], None, str, str, entity=SAMPLE).warnings == ("What was removed may still be counted in 2 figures",)
    held, elsewhere = _condition(holds=("P1",), one=True), _condition(counted=("P2",), one=True)
    assert removal.note_of([held, elsewhere], None, str, str, entity=SAMPLE).warnings == ("What was removed is still in 1 figure; may still be counted in 1 other",)
    alone = _condition(holds=("P1",), counted=("P2",), one=True)
    assert removal.note_of([alone, _condition(clean=1)], None, str, str, entity=SAMPLE).warnings == ("Removed sample still in 1 figure; may still be counted in 1 other",)
    several = _condition(holds=("P1",), counted=("P2",))      # one id is still seen, the number removed is not known
    assert removal.note_of([several], None, str, str, entity=SAMPLE).warnings == ("What was removed is still in 1 figure; may still be counted in 1 other",)


def test_the_removal_sentences_carry_the_hover_text_they_are_given():
    from app.modules.removal_facts import Line
    from app.modules.audit_sections import removal_rows
    said = [Line("Figure: 2 farms\u2026 fewer", "", ())]
    assert 'title="farm / full word"' in str(removal_rows(said, "farm / full word")[0])
    assert "title=" not in str(removal_rows(said, None)[0]) and removal_rows([], "x") == []
