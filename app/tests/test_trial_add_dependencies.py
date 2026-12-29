"""Confirm and add, ONE PLACE AT A TIME, on the real reactive graph without a browser (ui_implementation_contract.md, The audit gatekeeper, and section 14, R1 to R4; ledger D-0778 to D-0783, D-0790, D-0815, D-0677).

What the design expects:
- the reason, the initials and the buttons are inputs whose ids carry the number of the Try: a reason or a click of an OLDER trial is never read for a new one;
- typing a reason neither ends the trial nor draws the entry again (the buttons' state is an output of its own);
- "Confirm and add" at a place is refused without a reason (one plain line; nothing is applied); with one it applies THAT place only through the engine's `apply_trial(..., only=...)`, records
  "User verified" with the moment of the click and the initials, appends the node to the committed list, saves the session once, says so in ONE notice, and RECOMPUTES the trial of the places still pending
  on the new state; the staged condition stays until the last place is written;
- the reason is locked once the first place is written (the same reason at every place);
- a failure of the engine leaves the committed list, the count and the session as they were, ends the trial cleanly and says so in one plain line;
- a second click on a written place adds nothing; a change of the world after the Try ends the trial instead of adding;
- Discard asks ONE question when some places are written and some are pending, and ends at once otherwise; any other end names the pending places.

Mutation index (each seen failing): MUTATION B1 `_add_at` writes every place at once; MUTATION B2 `_add_at` ignores the reason; MUTATION B3 `_add_at` writes the state BEFORE `apply_trial` returns; MUTATION B4
the entry reads the reason it mounts; MUTATION B5 the recompute is skipped (the pending places keep the old trial).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_add_dependencies.py -q

# @deps
# consumes: app/handlers/trial_handlers.py, app/modules/audit_add.py, app/modules/audit_try.py, app/tests/test_trial_panel_dependencies.py (the harness)
# doc: .claude/rules/ui_implementation_contract.md#14, .claude/knowledge/decision_ledger.md (D-0778 to D-0783, D-0790, D-0815)
# @end_deps
"""
import pytest
from shiny import reactive, ui

from app.tests.live_session import live_session
from app.modules.audit_places import nodes_signature
from app.modules.audit_trial import TrialRefused
from app.modules.steps_effect import PlaceEffect, TrialResult
from app.modules.trial_guard import COPY_REASON, TRIAL_REASON
from app.modules.audit_try import TrialRecord, condition_lines, world_of
from app.modules.session_manager import make_audit_step
from app.tests.test_trial_panel_dependencies import ROW, _flush, _peek, _set, _world

PLACES = ("T1:ResFinder", "T2:hits_by_gene_count", "T3:hits_no_hit_labelled")


def _tried(places=PLACES):
    return tuple(make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": 99.0, "na": "remove", "dtype": "Float64"}, reason="", place=p, node_id="dec1") for p in places)


class FakeTrial:
    """What `PlaceTrial` gives the handler: `apply_trial` returns applied + the written nodes with the reason and `applied_at` (or raises); `try_step` answers for the nodes given."""

    def __init__(self, raises=None):
        self.discards, self.calls, self.tries, self.raises = 0, [], [], raises

    def discard(self):
        self.discards += 1

    def removed_ids(self, place, id_columns):
        self.asked = getattr(self, "asked", []) + [(place, list(id_columns))]
        return {"column": "sample_id", "ids": ["S1", "S7"], "distinct": 2, "why": ""}

    def try_step(self, recipe_id, applied, tried, plans=None):
        self.tries.append((list(applied), list(tried)))
        return TrialResult(("sig", len(self.tries)), tuple(PlaceEffect(n["place"], n["place"], 10, 4, "table changed") for n in tried))

    def check_apply(self, recipe_id, applied, tried, reason, only=None):
        return list(tried if only is None else only)

    def apply_trial(self, recipe_id, applied, tried, reason, plans=None, when=None, only=None):
        self.calls.append((list(applied), list(tried), reason, list(only) if only is not None else None))
        if self.raises:
            raise self.raises
        written = tried if only is None else only
        return list(applied) + [{**n, "reason": reason, "applied_at": when or "2026-12-01T10:00:00"} for n in written]


def _record(w, serial=0, committed=()):
    rows = _peek(w.pending)
    world = world_of("audit", "r", ("a", "b"), rows, [], nodes_signature(list(committed)))
    effects = tuple(PlaceEffect(p, p, 10, 4, "table changed") for p in PLACES)
    return TrialRecord(world, PLACES, _tried(), TrialResult(("sig",), effects), condition_lines(rows), serial, "filter", PLACES)


def _setup(monkeypatch, raises=None, steps=None, user_data=None, save_answer=None, **world_kwargs):
    saved, modals = [], []
    trial = FakeTrial(raises)
    holder = {}
    committed = lambda: list((_peek(holder["w"].home_state) or {}).get("audit_pipeline") or [])   # noqa: E731 - what HOME gives: the committed list of the state
    monkeypatch.setattr(ui, "modal_show", lambda m: modals.append(m))
    monkeypatch.setattr(ui, "modal_remove", lambda: modals.append("removed"))
    extra = {} if user_data is None else {"user_data": lambda: user_data, "recipe_raw": lambda: {"data_schemas": {"ResFinder": {"input_fields": {"sample_id": {"is_entity_id": True}}}}}}
    w = _world(monkeypatch, trial=trial, save_session=lambda state: saved.append(state) or save_answer, committed=committed, **extra, **world_kwargs)
    holder["w"] = w
    w.saved, w.fake, w.modals = saved, trial, modals
    with reactive.isolate():
        w.home_state.set({"audit_pipeline": list(steps or []), "audit_saves_count": 0, "t3_ghost_file": ""})
    _flush()
    _set(w, _record(w, committed=steps or ()))
    _flush()
    return w


def _out(w, name):
    with reactive.isolate():
        return str(w.found[name]())


def _nodes(w):
    return _peek(w.home_state)["audit_pipeline"]


def _click(w, serial, index):
    seen = _peek(w.live._value(f"place_add_{serial}_{index}"))
    w.live.set(f"place_add_{serial}_{index}", 1 if seen is w.live.MISSING or seen is None else seen + 1)
    _flush()


def test_typing_a_reason_neither_ends_the_trial_nor_draws_the_entry_again(monkeypatch):
    w = _setup(monkeypatch)
    runs = {"entry": 0, "places": 0}

    @reactive.Effect
    def _watch_entry():
        runs["entry"] += 1
        w.found["trial_entry_ui"]()

    @reactive.Effect
    def _watch_places():
        runs["places"] += 1
        w.found["trial_places_ui"]()
    _flush()
    assert runs == {"entry": 1, "places": 1}
    w.live.set("trial_reason_0", "poor quality")
    _flush()
    assert _peek(w.trial_state) is not None and w.notes == []
    assert runs["entry"] == 1, "the entry (it mounts the reason box) is not drawn again by a letter (R4; MUTATION B4)"
    assert runs["places"] == 2, "the buttons follow 'the reason is not empty' (it changed once)"
    w.live.set("trial_reason_0", "poor quality, again")
    _flush()
    assert runs == {"entry": 1, "places": 2}, "typing more redraws nothing: the buttons' state did not change"


def test_the_buttons_are_disabled_until_a_reason_is_typed_and_a_line_says_why(monkeypatch):
    w = _setup(monkeypatch)
    off = _out(w, "trial_places_ui")
    assert off.count("disabled") >= 3 and "Write a reason to add this step" in off and off.count('id="place_add_0_') == 3
    w.live.set("trial_reason_0", "   ")
    _flush()
    assert "disabled" in _out(w, "trial_places_ui"), "only spaces is no reason"
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    on = _out(w, "trial_places_ui")
    assert "disabled" not in on and "Write a reason" not in on and 'id="place_add_0_0"' in on and 'id="place_add_0_2"' in on


def test_the_entry_shows_the_counter_the_reason_box_the_initials_and_the_list_of_places(monkeypatch):
    w = _setup(monkeypatch)
    html = _out(w, "trial_entry_ui")
    assert "written at 0 of 3 places" in html and "Still pending: name of T1:ResFinder, name of T2:hits_by_gene_count, name of T3:hits_no_hit_labelled" in html and "Nothing is written at a pending place" in html
    assert 'id="trial_reason_0"' in html and 'id="trial_initials_0"' in html and 'id="trial_places_ui"' in html
    assert "trial_verified" not in html, "D-0782 point 2: the separate tick goes away"


def test_add_without_a_reason_applies_nothing_and_keeps_the_trial(monkeypatch):
    w = _setup(monkeypatch)
    _click(w, 0, 0)
    assert w.fake.calls == [] and _nodes(w) == [] and w.saved == [] and _peek(w.trial_state) is not None
    assert w.notes and "reason" in w.notes[-1]


def test_confirm_and_add_writes_only_that_place_marks_it_and_recomputes_the_trial_of_the_others(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_initials_0", " AB ")
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    _click(w, 0, 1)                                                      # the SECOND place: any place can be confirmed first
    nodes = _nodes(w)
    assert [n["place"] for n in nodes] == ["T2:hits_by_gene_count"], "D-0780: one place at a time (MUTATION B1: every place is written)"
    [n] = nodes
    assert n["id"] == "dec1" and n["reason"] == "poor sequencing quality" and n["applied_at"] == n["verified_at"]
    assert n["user_verified"] is True and n["verified_at"] and n["verified_by"] == "AB", "D-0782 point 2, D-0815, D-0677: one act records the mark with its moment and the initials"
    assert n["decision_places"] == list(PLACES) and n["rows_before"] == 10 and n["rows_after"] == 4
    applied_arg, tried_arg, reason_arg, only_arg = w.fake.calls[0]
    assert applied_arg == [] and len(tried_arg) == 3 and reason_arg == "poor sequencing quality" and [x["place"] for x in only_arg] == ["T2:hits_by_gene_count"]
    state = _peek(w.home_state)
    assert state["audit_saves_count"] == 1 and len(w.saved) == 1 and w.saved[0]["audit_pipeline"] == nodes, "the session is saved once, with the step"
    record = _peek(w.trial_state)
    assert record is not None, "the decision is not complete: the trial goes on"
    assert record.places == ("T1:ResFinder", "T3:hits_no_hit_labelled") and [x["place"] for x in record.nodes] == ["T1:ResFinder", "T3:hits_no_hit_labelled"] and record.intended == PLACES
    applied_in_recompute, tried_in_recompute = w.fake.tries[-1]
    assert [x["place"] for x in applied_in_recompute] == ["T2:hits_by_gene_count"] and [x["place"] for x in tried_in_recompute] == ["T1:ResFinder", "T3:hits_no_hit_labelled"], \
        "MUTATION B5: the trial of the pending places is computed on the new state (the first place is audited now)"
    # one click, ONE result line (section 14 of the contract, result lines): the counter and the recomputed trial are the two lines of one notice, never two notices that replace each other
    assert len(w.notes) == 1 and "Step added to the audit pipeline at name of T2:hits_by_gene_count. Written at 1 of 3 places." in w.notes[0] and "recomputed on the new state" in w.notes[0]
    assert w.notes[0].index("Written at 1 of 3 places.") < w.notes[0].index("recomputed on the new state")
    assert _peek(w.pending) == [dict(ROW)], "the staged condition stays until the last place is written"
    html = _out(w, "trial_entry_ui")
    assert "written at 1 of 3 places" in html and "Still pending: name of T1:ResFinder, name of T3:hits_no_hit_labelled" in html and "name of T2:hits_by_gene_count" in html


def test_the_reason_is_locked_after_the_first_place_and_the_last_place_ends_the_decision(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "first and only reason")
    _flush()
    _click(w, 0, 0)
    html = _out(w, "trial_entry_ui")
    assert "first and only reason" in html and 'id="trial_reason_1"' not in html, "the box is replaced by the locked text"
    assert "disabled" not in _out(w, "trial_places_ui"), "the buttons need no new reason"
    _click(w, 1, 0)                                                      # the first of the two places still pending
    _click(w, 2, 0)                                                      # the last one
    nodes = _nodes(w)
    assert [n["place"] for n in nodes] == ["T1:ResFinder", "T2:hits_by_gene_count", "T3:hits_no_hit_labelled"] and {n["reason"] for n in nodes} == {"first and only reason"}
    assert _peek(w.trial_state) is None and _peek(w.pending) == [], "the decision is complete: the trial ends and the staged rows go"
    assert len(w.fake.calls) == 3 and len(w.saved) == 3 and _peek(w.home_state)["audit_saves_count"] == 3
    assert w.fake.calls[2][3] and [x["place"] for x in w.fake.calls[2][3]] == ["T3:hits_no_hit_labelled"]


def test_a_click_on_a_place_already_written_or_a_second_click_adds_nothing(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)
    assert len(_nodes(w)) == 1
    _flush()
    assert len(_nodes(w)) == 1 and len(w.fake.calls) == 1, "the old buttons of trial 1 are gone: nothing is written twice"
    _click(w, 0, 0)                                                      # a stale click of the older trial's id
    assert len(_nodes(w)) == 1 and len(w.fake.calls) == 1, "an id of an older trial is not read for the new one"


def test_the_added_step_is_appended_to_the_steps_already_applied_and_none_is_lost(monkeypatch):
    earlier = make_audit_step("filter_row", {"column": "x", "op": "eq", "value": 1, "na": "keep"}, reason="first", place="T1:ResFinder", node_id="old")
    inactive = {**make_audit_step("filter_row", {"column": "x", "op": "eq", "value": 2, "na": "keep"}, reason="gone", place="T1:ResFinder", node_id="off"), "active": False}
    w = _setup(monkeypatch, steps=[earlier, inactive])
    w.live.set("trial_reason_0", "second")
    _flush()
    _click(w, 0, 2)
    assert [n["id"] for n in _nodes(w)] == ["old", "off", "dec1"], "the earlier steps stay in their order, an inactive one is not dropped, the new one comes last"


@pytest.mark.parametrize("failure", [TrialRefused("Something changed since you tried this step. Nothing was applied. Try the step again."), RuntimeError("disk full")])
def test_a_failed_apply_leaves_nothing_applied_ends_the_trial_and_says_so(monkeypatch, failure):
    w = _setup(monkeypatch, raises=failure)
    before = _peek(w.home_state)
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)
    assert _peek(w.home_state) == before, "the committed list and the count are as they were (MUTATION B3)"
    assert w.saved == [], "the session file is not written"
    assert _peek(w.trial_state) is None and w.fake.discards >= 1
    assert len(w.notes) == 1 and "Nothing was applied" in w.notes[0]


def test_a_change_of_the_world_after_the_try_ends_the_trial_instead_of_adding(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "r")
    _flush()
    with reactive.isolate():
        w.pending.set([{**ROW, "value": 50.0}])
    _click(w, 0, 0)
    assert _nodes(w) == [] and w.fake.calls == [] and _peek(w.trial_state) is None and w.saved == []


def test_the_reason_typed_is_a_draft_kept_for_the_next_trial(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "draft text")
    _flush()
    _set(w, None)
    _flush()
    _set(w, _record(w, serial=2))
    assert "draft text" in _out(w, "trial_entry_ui"), "a trial that ends or is tried again does not lose what was typed"


def test_adding_a_drop_leaves_the_staged_rows_of_the_filters_panel_alone(monkeypatch):
    """FLOW-3: a drop and a condition are two steps; the end of the drop must not clear the condition the user is building."""
    from app.modules.audit_try import KIND_DROP, drop_condition_lines
    w = _setup(monkeypatch)
    places = PLACES[:1]
    drop_nodes = tuple(make_audit_step("drop_column", {"column": "identity"}, reason="", place=p, node_id="drop1") for p in places)
    rows = _peek(w.pending)
    record = TrialRecord(world_of("audit", "r", ("a", "b"), [], [], ()), places, drop_nodes, TrialResult(("sig",), tuple(PlaceEffect(p, p, 10, 10, "table changed", 8, 7) for p in places)),
                         drop_condition_lines(["identity"]), 0, KIND_DROP, places)
    _set(w, record)
    _flush()
    w.live.set("trial_reason_0", "not needed for the heatmap")
    _flush()
    _click(w, 0, 0)
    [n] = _nodes(w)
    assert n["node_type"] == "drop_column" and n["id"] == "drop1" and n["columns_before"] == 8 and n["columns_after"] == 7
    assert _peek(w.pending) == rows, "MUTATION: the end of a drop clears the staged rows too"
    assert len(w.saved) == 1 and _peek(w.trial_state) is None


def test_a_reason_typed_survives_a_trip_to_another_user_space(monkeypatch):
    """D-0050: leaving HOME removes the box of the reason from the page and Shiny then reports it as empty text, which stays there when the user comes back. The text typed is a draft that must
    not be dropped by that report. MUTATION: `_track_reason` takes every report as the user's."""
    w = _setup(monkeypatch)
    w.live.set("sidebar_nav", "Home")
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    assert "disabled" not in _out(w, "trial_places_ui")
    w.live.set("sidebar_nav", "Gallery")
    w.live.set("trial_reason_0", "")                                  # the box left the page: Shiny reports it empty
    _flush()
    w.live.set("sidebar_nav", "Home")                                  # back: the stale empty value is still what the server holds
    _flush()
    assert "disabled" not in _out(w, "trial_places_ui"), "the draft was dropped by the report of the box that left the page"
    assert "poor sequencing quality" in _out(w, "trial_entry_ui"), "the box is drawn again with the draft"
    w2 = _setup(monkeypatch)
    w2.live.set("trial_reason_0", "typed on the page, then emptied by the user")
    _flush()
    w2.live.set("trial_reason_0", "")                                   # the user empties the box on the page: that IS the user's
    _flush()
    assert "disabled" in _out(w2, "trial_places_ui"), "an empty box on the page is an empty reason"


# -- Discard with places pending: one question (D-0782 point 4) ------------------------------------------------------------------------------------
def _written_one(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)
    return w


def test_discard_with_nothing_written_ends_at_once_and_asks_nothing(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_discard", 1)
    _flush()
    assert _peek(w.trial_state) is None and w.modals == [] and w.notes == []


def test_discard_with_places_pending_asks_once_and_the_answer_decides(monkeypatch):
    w = _written_one(monkeypatch)
    w.live.set("trial_discard", 1)
    _flush()
    assert _peek(w.trial_state) is not None, "asked, not ended"
    assert len(w.modals) == 1 and "2 places have no step. Leave them out?" in str(w.modals[0]) and "name of T2:hits_by_gene_count" in str(w.modals[0])
    w.live.set("leave_pending_no", 1)
    _flush()
    assert _peek(w.trial_state) is not None, "'Keep going' leaves the trial as it was"
    w.live.set("leave_pending_yes", 1)
    _flush()
    assert _peek(w.trial_state) is None and len(_nodes(w)) == 1, "the places left out stay without the step; the written one stays"


def test_another_end_of_the_trial_names_the_pending_places(monkeypatch):
    w = _written_one(monkeypatch)
    w.notes.clear()
    with reactive.isolate():
        w.mode.set(False)
    _flush()
    assert len(w.notes) == 1 and "You left Audit mode" in w.notes[0] and "written at 1 of 3 places. It was NOT written at: name of T2:hits_by_gene_count, name of T3:hits_no_hit_labelled" in w.notes[0]


def test_a_new_try_with_places_pending_asks_the_same_question_before_it_replaces_the_trial(monkeypatch):
    """D-0782 point 4: a new Try would drop the pending places without a word. The user's click can be asked, so it is: 'Keep going' leaves the trial, 'Leave them out' ends it and runs the Try.
    MUTATION P1 (the question is not asked at Try) fails here."""
    w = _written_one(monkeypatch)
    w.notes.clear()
    w.modals.clear()
    w.live.set("step_try", 1)
    _flush()
    assert _peek(w.trial_state) is not None and w.fake.tries[-1][1] != [] and len(w.modals) == 1 and "2 places have no step. Leave them out?" in str(w.modals[0]), "asked, nothing replaced"
    tries = len(w.fake.tries)
    w.live.set("leave_pending_no", 1)
    _flush()
    assert _peek(w.trial_state) is not None and len(w.fake.tries) == tries and w.notes == [], "'Keep going' leaves the trial, runs nothing"
    w.live.set("step_try", 2)
    _flush()
    w.live.set("leave_pending_yes", 1)
    _flush()
    assert _peek(w.trial_state) is None, "the old trial ended; the new Try then ran (here the path of the data cannot be drawn, so no new trial: the notice says so)"
    assert any("path of the data cannot be drawn" in n for n in w.notes), w.notes
    assert len(_nodes(w)) == 1, "the place written stays written"


def test_a_new_try_with_nothing_written_asks_nothing(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("step_try", 1)
    _flush()
    assert w.modals == [], "nothing is written yet: no question (the Try just runs)"


def test_every_other_end_names_the_places_not_written_in_one_notice(monkeypatch):
    """The ends Shiny cannot ask about (condition, places, recipe, restore) all go through `_end` and its one notice."""
    w = _written_one(monkeypatch)
    w.notes.clear()
    w.pending.set([])                                                   # the staged condition changed
    _flush()
    assert len(w.notes) == 1 and "NOT written at: name of T2:hits_by_gene_count, name of T3:hits_no_hit_labelled" in w.notes[0] and _peek(w.trial_state) is None


# -- the optional note of a place (D-0782 point 1) --------------------------------------------------------------------------------------------------
def test_a_note_typed_for_a_pending_place_survives_the_recompute_and_lands_on_that_place_only(monkeypatch):
    """The reason is the one comment of the decision; a place may get an extra note. Typed for place 1 before place 0 is confirmed, it is still in the box after the recompute and is written on place 1's step
    only. MUTATION N1 (`_add_at` passes no note) and MUTATION N2 (the drafts are cleared at the recompute) fail here."""
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "r")
    w.live.set("trial_note_1_0", "check the join key here")
    _flush()
    _click(w, 0, 0)
    first = _nodes(w)
    assert len(first) == 1 and "place_note" not in first[0], "the note belongs to place 1: place 0 carries none"
    assert "check the join key here" in _out(w, "trial_places_ui"), "the pending place's box shows the note again after the recompute (D-0050: never dropped silently)"
    _click(w, 1, 0)
    nodes = _nodes(w)
    assert [(n["place"], n.get("place_note")) for n in nodes] == [("T1:ResFinder", None), ("T2:hits_by_gene_count", "check the join key here")]
    assert all(n["reason"] == "r" for n in nodes), "the reason is still the one reason of the decision"


def test_an_empty_or_cleared_note_writes_no_field(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_reason_0", "r")
    w.live.set("trial_note_0_0", "   ")
    _flush()
    _click(w, 0, 0)
    assert "place_note" not in _nodes(w)[0]
    w2 = _setup(monkeypatch)
    w2.live.set("trial_reason_0", "r")
    w2.live.set("trial_note_0_0", "typed")
    _flush()
    w2.live.set("trial_note_0_0", "")                                   # the user clears it on the page
    _flush()
    _click(w2, 0, 0)
    assert "place_note" not in _nodes(w2)[0], "a note the user deleted is not written"


def test_a_discarded_trial_does_not_leave_its_notes_for_the_next_one(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_note_1_0", "old note")
    _flush()
    _end = trial_handlers_end(w)
    assert "old note" not in _end


def trial_handlers_end(w):
    """Discard the trial (nothing written: it ends at once), then show what a trial of the same shape would offer: the draft of the old decision is gone."""
    w.live.set("trial_discard", 1)
    _flush()
    _set(w, _record(w, serial=3))
    _flush()
    return _out(w, "trial_places_ui")


# -- the audit log (D-0679, D-0688, D-0748): one record for each place written, short and complete; a log that cannot be written never stops the step ---------------
def test_each_place_written_is_a_record_of_the_log_with_the_ids_the_initials_and_the_mark(monkeypatch, tmp_path):
    from app.modules import audit_log as L
    from app.modules.app_root import app_folder
    live_session(tmp_path, "s_20261201T090000_abcdef")
    w = _setup(monkeypatch, user_data=tmp_path)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": "s_20261201T090000_abcdef", "data_analysis_recipe_sha256": "rs", "data_batch_hash": "db"})
    w.live.set("trial_initials_0", "AB")
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    _click(w, 0, 1)
    log = L.AuditLog(L.log_path(app_folder(tmp_path, "audit_logs"), "s_20261201T090000_abcdef"))
    records = log.read()
    assert [r["event"] for r in records] == [L.EVENT_OPENED, L.EVENT_ADDED] and records[0]["recipe_sha256"] == "rs" and records[0]["data_batch_hash"] == "db"
    added = records[1]
    assert added["place"] == "T2:hits_by_gene_count" and added["who"] == "AB" and added["marked"] == "user verified - marked" and added["reason"] == "poor sequencing quality"
    assert added["removed_ids"] == {"column": "sample_id", "ids": ["S1", "S7"], "distinct": 2, "why": ""} and w.fake.asked == [("T2:hits_by_gene_count", ["sample_id"])]
    assert (added["rows_before"], added["rows_after"]) == (10, 4) and added["place_number"] == [1, 3] and added["decision_places"] == list(PLACES)
    assert "Step added to the audit pipeline at" in w.notes[0], "the log's own notice appears only when it could not be written"
    assert not any("audit log could not" in n for n in w.notes)
    _click(w, 1, 0)
    assert [r["place_number"] for r in log.read() if r["event"] == L.EVENT_ADDED] == [[1, 3], [2, 3]], "one record for each place, in the order written"


@pytest.mark.parametrize("logged", [True, False], ids=["with a log", "no user folder"])
@pytest.mark.parametrize("typed", [TRIAL_REASON, f"  {COPY_REASON.upper()} "], ids=["tried words", "counted words"])
def test_a_reason_that_is_a_kept_wording_is_refused_at_confirm_and_add_and_no_step_is_made(monkeypatch, tmp_path, typed, logged):
    from app.modules import audit_log as L
    from app.modules.app_root import app_folder
    if logged:
        live_session(tmp_path, "s_20261201T090000_abcdef")
    w = _setup(monkeypatch, user_data=tmp_path if logged else None)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": "s_20261201T090000_abcdef", "data_analysis_recipe_sha256": "rs", "data_batch_hash": "db"})
    w.live.set("trial_initials_0", "AB")
    w.live.set("trial_reason_0", typed)
    _flush()
    _click(w, 0, 1)
    assert any("words the app keeps for its own trial and counting copies" in n and "Type another reason, or discard the trial" in n for n in w.notes), w.notes
    assert _nodes(w) == [] and w.saved == [] and w.fake.calls == [], "no step, no save, nothing applied"
    assert w.modals == [], "the log is writable: no question about it"
    if logged:
        path = L.log_path(app_folder(tmp_path, "audit_logs"), "s_20261201T090000_abcdef")
        assert not path.exists() or L.EVENT_ADDED not in [r["event"] for r in L.AuditLog(path).read()]


def test_a_log_that_cannot_be_written_is_told_and_no_step_is_added(monkeypatch, tmp_path):
    from app.modules.app_root import app_folder
    live_session(tmp_path, "s_x")
    blocker = app_folder(tmp_path, "audit_logs")
    blocker.parent.mkdir(parents=True, exist_ok=True)
    blocker.write_text("x")                                                  # a file where the folder of the audit logs would be
    w = _setup(monkeypatch, user_data=tmp_path)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": "s_x"})
    w.live.set("trial_reason_0", "r")
    _flush()
    _click(w, 0, 0)
    assert _nodes(w) == [] and w.saved == [] and w.modals, "item 577: no line, no step; the app asks"
    assert any("The audit log could not be written" in n for n in w.notes)


# -- the initials of a step: what stood in the box at the click, then what the person typed last (D-0677, D-0815) --------------------------------------------
def test_the_step_gets_the_initials_that_stood_in_the_box_when_the_app_hears_them_together_with_the_click(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_initials_0", "AB")
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    w.live.set("trial_initials_0", "JD")      # no round in between: the add runs before the tracker of the box
    _click(w, 0, 0)
    assert [n["verified_by"] for n in _nodes(w)] == ["JD"]


def test_the_first_report_of_a_box_drawn_again_does_not_put_back_the_older_initials(monkeypatch):
    w = _setup(monkeypatch)
    w.live.set("trial_initials_0", "AB")
    w.live.set("trial_reason_0", "poor sequencing quality")
    _flush()
    _click(w, 0, 0)
    assert 'value="AB"' in _out(w, "trial_entry_ui"), "the new box is drawn before the app has heard what was typed during the add"
    w.live.set("place_add_initials", "JD")      # sent by the page at the answer
    _flush()
    w.live.set("trial_initials_1", "AB")      # the new box reports the value it was drawn with
    _flush()
    _click(w, 1, 0)
    assert [n["verified_by"] for n in _nodes(w)] == ["AB", "JD"]
    assert 'value="JD"' in _out(w, "trial_entry_ui")
    w.live.set("trial_initials_2", "JD")      # the next box, as drawn
    _flush()
    w.live.set("trial_initials_2", "")      # a change in that box afterwards is the person's
    _flush()
    _click(w, 2, 0)
    assert [n["verified_by"] for n in _nodes(w)][-1] == ""
