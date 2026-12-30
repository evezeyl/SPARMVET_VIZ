"""The pure rules of ADDING a tried audit step, one place at a time (`app/modules/audit_add.py`; ledger D-0778 to D-0783, D-0790, D-0815, D-0677), and the records the export draws from the added nodes.

What it proves, in words a person can check:
- "Confirm and add" is enabled only with a reason that is not empty or only spaces, and when it is not, one plain line says why (never a silent grey);
- the nodes written at a place carry `user_verified` (always True: the mark and the write are ONE act), the moment of the click, the initials ("" = not recorded), every place the decision was tried at,
  and the rows and columns the user saw there; nothing else of a node changes and nothing reaches what decides the data (`nodes_signature`: the keys of the audit copy do not move);
- the pending places of a decision are derived from the applied list (intended minus written), the counter names them, the question when leaving counts them;
- the coverage of a decision (written, not written, rows before and after, partial) is what the card, the README and the report say; a decision of the old way is never called partial;
- a removal is per place and says which other places keep the step.

Mutation index (each seen failing): MUTATION A1 `stamp_added` forgets `decision_places` (the partial flag never shows); MUTATION A2 `can_add` accepts only spaces; MUTATION A3 `pending_places` ignores
what is written (a written place stays pending).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_add.py -q

# @deps
# consumes: app/modules/audit_add.py, app/modules/audit_places.py (nodes_signature, place_step_records), utils.recipe_graph
# doc: .claude/knowledge/decision_ledger.md (D-0778 to D-0783, D-0790, D-0815)
# @end_deps
"""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.modules.audit_add import (ADD_ADVICE, ADD_LABEL, NOT_MARKED, REASON_NEEDED_LINE, added_notice, can_add, counter_line, coverage_sentences, decision_ids, decisions, leave_question, pending_places, reason_tags,
                                   removal_notice, several_places_line, stamp_added, verified_card_line, written_places)
from app.modules.audit_places import nodes_signature, place_namer, place_step_records, steps_by_place_yaml
from app.modules.session_manager import make_audit_step
from utils.recipe_graph import build_graph


def node(place, node_id="d1", value=90):
    return make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": value, "na": "remove"}, reason="why", place=place, node_id=node_id)


PLACES = ["T1:ResFinder", "T2:hits_by_gene_count", "T3:hits_no_hit_labelled"]
EFFECT = SimpleNamespace(rows_before=100, rows_after=60, columns_before=5, columns_after=5)


def test_the_label_is_the_decided_word():
    assert ADD_LABEL == "Confirm and add"


@pytest.mark.parametrize("reason", ["", "   ", "\n\t ", None])
def test_add_is_disabled_without_a_reason_and_a_line_says_why(reason):
    ok, why = can_add(reason)
    assert ok is False and why == REASON_NEEDED_LINE and "reason" in why


@pytest.mark.parametrize("reason", ["x", "  poor quality  ", "é"])
def test_add_is_enabled_with_any_text_that_is_not_only_spaces(reason):
    assert can_add(reason) == (True, "")


def test_the_notice_after_add_says_the_place_and_how_many_are_written():
    assert added_notice("ResFinder: Table, T1", 1, 3) == "Step added to the audit pipeline at ResFinder: Table, T1. Written at 1 of 3 places."
    assert added_notice("X", 1, 1) == "Step added to the audit pipeline at X. Written at 1 of 1 place."


def test_the_written_node_is_marked_by_the_click_itself_and_carries_what_the_user_saw():
    nodes = [node("T1:ResFinder")]
    before = copy.deepcopy(nodes)
    [added] = stamp_added(nodes, "2026-12-01T09:00:00", " AB ", PLACES, {"T1:ResFinder": EFFECT})
    assert nodes == before, "the argument is not changed"
    assert added["user_verified"] is True and added["verified_at"] == "2026-12-01T09:00:00" and added["verified_by"] == "AB"
    assert added["decision_places"] == PLACES and (added["rows_before"], added["rows_after"], added["columns_before"], added["columns_after"]) == (100, 60, 5, 5)
    assert {k: v for k, v in added.items() if k not in ("user_verified", "verified_at", "verified_by", "decision_places", "rows_before", "rows_after", "columns_before", "columns_after")} == before[0], \
        "nothing else of a node changed"


def test_initials_not_typed_are_recorded_as_not_recorded_and_no_effect_gives_no_counts():
    [added] = stamp_added([node("T1:ResFinder")], "t", "", (), None)
    assert added["verified_by"] == "" and added["decision_places"] == ["T1:ResFinder"] and "rows_before" not in added


def test_a_stamp_never_moves_what_decides_the_data():
    nodes = [node(p) for p in PLACES]
    assert nodes_signature(stamp_added(nodes, "t", "AB", PLACES, {})) == nodes_signature(nodes), "the keys of the audit copy do not read the mark, the initials or the counts"


def test_a_stale_mark_in_a_node_is_replaced_not_kept():
    stale = {**node("T1:ResFinder"), "user_verified": False, "verified_at": "old", "verified_by": "ZZ"}
    [added] = stamp_added([stale], "new", "AB", (), None)
    assert added["user_verified"] is True and added["verified_at"] == "new" and added["verified_by"] == "AB"


def test_nothing_to_add_is_the_empty_case():
    assert stamp_added([], "t") == []


def test_the_card_line_says_the_mark_with_its_time_and_initials_and_is_silent_for_the_old_way():
    [added] = stamp_added([node("T1:ResFinder")], "2026-12-01T09:03:11", "AB", (), None)
    assert verified_card_line(added) == "User verified (2026-12-01 09:03, AB)"
    [anon] = stamp_added([node("T1:ResFinder")], "2026-12-01T09:03:11", "", (), None)
    assert verified_card_line(anon) == "User verified (2026-12-01 09:03)"
    assert verified_card_line({**node("T1:ResFinder"), "user_verified": False}) == NOT_MARKED == "not marked as verified"
    assert verified_card_line(node("T1:ResFinder")) is None, "a step of the old way says nothing about it"


# -- pending places, derived from the applied list -------------------------------------------------------------------------------------------------
def test_pending_places_are_intended_minus_written_and_are_never_stored():
    applied = [node("T1:ResFinder", "d1"), node("T3:hits_no_hit_labelled", "other")]
    assert written_places(applied, ["d1"]) == ("T1:ResFinder",)
    assert pending_places(PLACES, applied, ["d1"]) == ("T2:hits_by_gene_count", "T3:hits_no_hit_labelled"), "another decision's node at a place does not write this decision there"
    assert pending_places(PLACES, [], ["d1"]) == tuple(PLACES)
    assert pending_places(PLACES, [node(p, "d1") for p in PLACES], ["d1"]) == ()
    assert pending_places([], applied, ["d1"]) == ()


def test_two_staged_rows_are_two_decisions_and_a_place_is_written_when_either_is():
    assert decision_ids([node("T1:ResFinder", "d1"), node("T2:hits_by_gene_count", "d1"), node("T1:ResFinder", "d2")]) == ("d1", "d2")


def test_the_counter_names_the_pending_places_and_says_nothing_is_written_there():
    line = counter_line("identity < 90", 2, 4, ["Table X (T2)", "Plot Y"])
    assert line == "Step 'identity < 90': written at 2 of 4 places. Still pending: Table X (T2), Plot Y. Nothing is written at a pending place."
    assert counter_line("s", 1, 1, []) == "Step 's': written at 1 of 1 place."
    assert counter_line("s", 0, 1, ["Table X"]) == "Step 's' is not added yet. It would be written at Table X."
    assert "written at 0 of 2 places" in counter_line("s", 0, 2, ["Table X", "Table Y"])


def test_the_leaving_question_counts_the_pending_places():
    assert leave_question(2) == "2 places have no step. Leave them out?"
    assert leave_question(1) == "1 place has no step. Leave it out?"


# -- the records and the coverage ------------------------------------------------------------------------------------------------------------------
def _raw():
    from pathlib import Path
    from utils.table_keys import load_data_analysis_recipe
    return load_data_analysis_recipe(Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml").raw


@pytest.fixture(scope="module")
def graph():
    return build_graph(_raw())


def test_the_export_records_carry_the_mark_the_places_and_the_counts_only_for_a_step_that_has_them(graph):
    added = stamp_added([node("T1:ResFinder", "d1")], "2026-12-01T09:00:00", "AB", PLACES, {"T1:ResFinder": EFFECT})
    old = node("T1:ResFinder", "old1")
    records = place_step_records(graph, added + [old], _raw())
    assert records[0]["user_verified"] is True and records[0]["verified_at"] == "2026-12-01T09:00:00" and records[0]["verified_by"] == "AB"
    assert records[0]["decision_places"] == PLACES and records[0]["rows_before"] == 100 and records[0]["rows_after"] == 60
    assert "user_verified" not in records[1] and "decision_places" not in records[1] and "rows_before" not in records[1]
    json.dumps(records)    # plain data: it goes to a YAML file as it is
    flat = steps_by_place_yaml(records)
    assert flat[0]["decision_places"] == PLACES and flat[0]["rows_after"] == 60 and "decision_places" not in flat[1]


def test_a_decision_written_at_some_places_is_partial_and_the_sentence_says_which_are_not_written(graph):
    added = stamp_added([node("T1:ResFinder", "d1")], "t", "AB", PLACES, {"T1:ResFinder": EFFECT}) + stamp_added([node("T2:hits_by_gene_count", "d1")], "t", "AB", PLACES, {})
    records = place_step_records(graph, added, _raw())
    [d] = decisions(records)
    assert d["written"] == ["T1:ResFinder", "T2:hits_by_gene_count"] and d["not_written"] == ["T3:hits_no_hit_labelled"] and d["partial"] is True
    [sentence] = coverage_sentences(records, place_namer(_raw(), graph))
    assert "written at 2 of 3 places" in sentence and "100 rows before, 60 after" in sentence and 'NOT written at: T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap)' in sentence and "Place hits" not in sentence and "(tier" not in sentence and "PARTIAL DECISION" in sentence
    assert "identity" in sentence


def test_a_complete_decision_is_not_partial_and_an_old_step_is_never_called_partial(graph):
    every = stamp_added([node(p, "d1") for p in PLACES], "t", "", PLACES, {})
    [sentence] = coverage_sentences(place_step_records(graph, every, _raw()))
    assert "written at 3 of 3 places" in sentence and "PARTIAL" not in sentence and "NOT written" not in sentence
    [d] = decisions(place_step_records(graph, [node("T1:ResFinder", "old1")], _raw()))
    assert d["partial"] is False and d["intended"] == ["T1:ResFinder"]
    assert coverage_sentences([]) == [] and decisions([]) == []


def test_removing_a_place_of_a_decision_makes_it_partial_without_a_word_from_the_user(graph):
    added = stamp_added([node(p, "d1") for p in PLACES], "t", "", PLACES, {})
    [d] = decisions(place_step_records(graph, added[:2], _raw()))        # the bin removed the T3 place
    assert d["partial"] is True and d["not_written"] == ["T3:hits_no_hit_labelled"]


def test_two_decisions_make_two_sentences_in_the_order_added(graph):
    a = stamp_added([node("T1:ResFinder", "d1", 90)], "t", "", ("T1:ResFinder",), {})
    b = stamp_added([node("T1:ResFinder", "d2", 50)], "t", "", ("T1:ResFinder",), {})
    sentences = coverage_sentences(place_step_records(graph, a + b, _raw()))
    assert len(sentences) == 2 and "value=90" in sentences[0] and "value=50" in sentences[1]


# -- the removal -----------------------------------------------------------------------------------------------------------------------------------
def test_the_removal_notice_says_which_other_places_keep_the_step():
    words = lambda p: f"<{p}>"
    removed = node("T1:ResFinder", "d1")
    remaining = [node("T2:hits_by_gene_count", "d1"), node("T3:hits_no_hit_labelled", "d1"), node("T1:ResFinder", "other")]
    text = removal_notice(removed, remaining, words)
    assert "<T1:ResFinder>" in text and "<T2:hits_by_gene_count>, <T3:hits_no_hit_labelled>" in text and "keep this step" in text and "other" not in text
    assert removal_notice(removed, [], words) == "Step removed at <T1:ResFinder>."
    one = removal_notice(removed, [node("T2:hits_by_gene_count", "d1")], words)
    assert "<T2:hits_by_gene_count> keeps this step until you remove it there" in one, "one place: the verb agrees"


def test_the_optional_note_of_a_place_is_stamped_only_when_it_has_text_and_shown_as_a_card_line():
    """D-0782 point 1 (PROVISIONAL words). MUTATION N5 (`stamp_added` ignores the note) fails here."""
    from app.modules.audit_add import NOTE_FIELD, note_line
    nodes = [{"id": "d1", "place": "T1:t", "reason": "r"}]
    assert NOTE_FIELD not in stamp_added(nodes, "2026-12-01T09:00:00+01:00", "AB", ["T1:t"])[0]
    assert NOTE_FIELD not in stamp_added(nodes, "2026-12-01T09:00:00+01:00", "AB", ["T1:t"], None, "   ")[0], "only spaces is no note"
    [noted] = stamp_added(nodes, "2026-12-01T09:00:00+01:00", "AB", ["T1:t"], None, "  look at plate 2  ")
    assert noted[NOTE_FIELD] == "look at plate 2" and noted["reason"] == "r", "trimmed; the reason is untouched"
    assert note_line(noted) == "Note at this place: look at plate 2" and note_line(nodes[0]) is None
    [again] = stamp_added([noted], "2026-12-01T10:00:00+01:00", "AB", ["T1:t"])
    assert NOTE_FIELD not in again, "a restamp without a note does not carry an old one"


def test_a_step_written_at_several_places_says_so_before_the_bin_is_used_and_a_single_place_says_nothing():
    """Eve 2026-12-01 (item 7 of the questions): before a removal, tell that the step is written at N places (named) and that removing it everywhere needs a removal at each place. MUTATION R1 (returns None) fails."""
    words = lambda p: f"<{p}>"
    said = several_places_line(["T1:a", "T2:a", "T3:p"], words)
    assert said == "This step is written at 3 places: <T1:a>, <T2:a>, <T3:p>. The bin removes it at this place only; to remove it everywhere, remove it at each place."
    assert several_places_line(["T1:a", "T1:a"], words) is None, "the same place twice is one place"
    assert several_places_line(["T1:a"], words) is None and several_places_line([], words) is None
    assert "2 places" in several_places_line(["T1:a", "T2:a"], words)


def test_jump_notice_says_why_the_page_moved_only_when_it_moved():
    """Item 307: a step for one plot moves the page to its place; the line says it once. A step for every plot (nothing moved) and a jump to the same place say nothing more."""
    from app.modules.audit_add import jump_notice
    base = added_notice("T2 one_row_per_sample", 1, 1)
    line = jump_notice(base, "Multi-resistance by country", "T2:one_row_per_sample", "PS:multi")
    assert line.startswith(base) and "Now showing the place of this plot (Multi-resistance by country)." in line
    assert jump_notice(base, None, "T2:a", "PS:b").endswith("Now showing the place of this plot.")
    assert jump_notice(base, "P", "PS:b", "PS:b") is None            # the place shown did not change
    assert jump_notice(base, "P", "T2:a", None) is None              # no place was reached


@pytest.mark.parametrize("reason,tags", [("#qc", ("#qc",)), ("two #qc #qc", ("#qc",)), ("Ørret #lav-dybde, #blåbær.", ("#lav-dybde", "#blåbær")),
                                         ("sample #3 of 4", ()), ("#2nd-run", ("#2nd-run",)), ("C#major a##b x/#anchor", ()), ("", ()), (None, ())])
def test_the_tags_of_a_reason(reason, tags):
    assert reason_tags([{"reason": reason}]) == tags


def test_the_help_of_home_gives_the_same_advice_as_the_audit_panel():
    """D-0094: one text for the advice; the help repeats the line of the panel and must not drift from it. MUTATION (seen failing): the help without the line."""
    help_text = (Path(__file__).resolve().parents[1] / "src" / "help" / "home.md").read_text(encoding="utf-8")
    assert ADD_ADVICE in help_text
