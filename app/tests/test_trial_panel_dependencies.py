"""The trial panel and the effects of `trial_handlers`, on the real reactive graph without a browser (FLOW-1; ui_implementation_contract.md section 14, R1 to R4).

FLOW-3: the old entries (the pop-up of "Send to Audit", the lineage button, the column drop of the old way, the small form) are gone, so a trial is no longer ended by them; a DROP is tried like a condition.

What the design expects: the panel only READS the trial (a render never writes, R1); a trial that cannot run shows its plain error and the button Discard and nothing else; Discard ends the trial and its
folder is emptied with no notice; a change of what the trial was made for ends it with ONE notice; a trial that exists is not drawn again by an unrelated write of `home_state` (the panel is its own output).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_panel_dependencies.py -q

MUTATION (seen failing, then restored): the watcher ignores the staged rows (a changed condition no longer ends the trial); `_try_drop` does not ask the rule of a key drop (K4).
"""
import asyncio
import dataclasses
from types import SimpleNamespace

import pytest
from shiny import reactive, render, ui

import app.handlers.trial_handlers as trial_handlers
from app.modules.steps_effect import PlaceEffect, ReachItem, TrialResult
from app.modules.audit_try import KIND_DROP, TrialRecord, condition_lines, drop_condition_lines, world_of
from app.tests.test_session_clicks_once import LiveInput

ROW = {"column": "identity", "op": "lt", "value": 99.0, "dtype": "Float64", "na": "remove"}


class _Trial:
    def __init__(self):
        self.discards = 0

    def discard(self):
        self.discards += 1



class _NoPlaces:
    """A graph stand-in that has no place: the readers block of the panel is then empty, the test is about what the panel depends on."""
    def has_node(self, node):
        return False


def _world(monkeypatch, trial=None, save_session=None, committed=None, extra_inputs=(), **overrides):
    found, notes = {}, []
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(ui, "notification_show", lambda message, **k: notes.append(str(message)))
    _flush(1)                        # an effect that the world of an earlier test left waiting runs now: its notice ("the trial ended") is not one of this world
    notes.clear()
    live = LiveInput()
    for name in ("step_try", "step_try_drop", "trial_discard", "preview_col_selector", "lineage_chosen", "trial_show", "leave_pending_yes", "leave_pending_no", *extra_inputs):
        live.set(name, None)
    live.set("lineage_chosen", [])
    pending = reactive.Value([dict(ROW)])
    home_state = reactive.Value({"t3_ghost_file": ""})
    trial_state, left = reactive.Value(None), reactive.Value(False)
    mode = reactive.Value(True)
    trial = trial or _Trial()

    def output(fn):
        found[fn.__name__] = fn
        return fn
    kwargs = dict(
        trial_state=trial_state, trial_left_original=left, in_audit=lambda: mode.get(), home_state=home_state,
        pending_filters=pending, safe_input=lambda i, k, d: (lambda v: d if v is LiveInput.MISSING else v)(live._value(k).get()),
        recipe_id=lambda: "r", recipe_keys=lambda: ("a", "b"), open_graph=lambda: None, lineage_calc=lambda: (None, "x"), recipe_plans=lambda: None,
        shown_place=lambda: "T3:p", committed_nodes=(committed if committed is not None else (lambda: [])), columns_at=lambda p: None, place_name=lambda n: f"name of {n}", get_trial=lambda: trial,
        notification_log=reactive.Value([]), save_session=save_session, figure_field=lambda applied, tried, facts=None: None)
    kwargs.update(overrides)
    trial_handlers.define_trial_server(live, output, SimpleNamespace(on_ended=lambda fn: None), **kwargs)
    return SimpleNamespace(found=found, notes=notes, live=live, pending=pending, home_state=home_state, trial_state=trial_state, mode=mode, trial=trial)


def _set(w, value):
    with reactive.isolate():
        w.trial_state.set(value)


def _flush(times=4):
    async def go():
        for _ in range(times):
            await reactive.flush()
    asyncio.run(go())


def _peek(value):
    with reactive.isolate():
        return value.get()


def _record(w, error=None):
    rows = _peek(w.pending)
    world = world_of("audit", "r", ("a", "b"), rows, [], ())
    result = TrialResult(("sig",), error=error) if error else TrialResult(("sig",), (PlaceEffect("T3:p", "Plot p", 10, 4, "table changed"),), (ReachItem("T3:q", "Plot q", "plot", "no row changed"),))
    return TrialRecord(world, ("T3:p",), (), result, condition_lines(rows))


def _html(world):
    with reactive.isolate():
        return str(world.found["trial_panel_ui"]())


def test_the_panel_shows_the_words_the_counts_and_a_discard_button_and_only_reads(monkeypatch):
    w = _world(monkeypatch)
    _flush()
    assert _html(w).count("spv-trial-panel") == 0, "no trial, no panel"
    _set(w, _record(w))
    html = _html(w)
    assert "TRIAL: Nothing applied, saved, nor exported." in html
    assert "name of T3:p: the step removes 6 rows of 10 here (table changed)." in html
    assert "name of T3:q: no row changed" in html and "To apply this step use Send to Audit" not in html, "the line of FLOW-1 is gone: the step is added here now"
    assert 'id="trial_discard"' in html and "Discard" in html
    assert "trial_verified" not in html and "trial_reason" not in html and "place_add_" not in html, "D-0778, D-0782: the reason and Confirm and add are in the right panel, and the separate tick is gone"
    assert "Pipeline Audit panel on the right" in html
    assert w.trial.discards == 0, "rendering never ends a trial"


def test_a_step_that_cannot_run_shows_its_plain_error_the_heading_and_discard_only(monkeypatch):
    w = _world(monkeypatch)
    _set(w, _record(w, error="The audit step 1 (id x) at Plot p (tier 3) cannot run: no such column."))
    html = _html(w)
    assert "This step cannot be tried: The audit step 1" in html and "TRIAL: Nothing applied, saved, nor exported" in html and 'id="trial_discard"' in html
    assert "the step removes" not in html and "What these places reach" not in html


def test_discard_ends_the_trial_empties_its_folder_and_says_nothing(monkeypatch):
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    w.live.set("trial_discard", 1)
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is None
    assert w.trial.discards == 1 and w.notes == []


def test_a_changed_condition_ends_the_trial_with_one_notice_and_an_unrelated_write_does_not(monkeypatch):
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    _flush()
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "active_plot_subtab": "subtab_other", "audit_shown_place": "T1:x"})
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is not None, "showing another item or a tab does not end a trial"
    assert w.notes == []
    with reactive.isolate():
        w.pending.set([])
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is None
    assert len(w.notes) == 1 and "The condition changed. The trial ended" in w.notes[0] and w.trial.discards == 1


def test_leaving_audit_mode_ends_the_trial_with_its_notice(monkeypatch):
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    _flush()
    with reactive.isolate():
        w.mode.set(False)
    _flush()
    assert len(w.notes) == 1 and "You left Audit mode" in w.notes[0]
    with reactive.isolate():
        assert w.trial_state.get() is None


def test_the_trial_of_a_drop_says_columns_and_is_bound_to_the_columns_it_was_made_for(monkeypatch):
    """FLOW-3: a drop is tried like a condition; its panel says "drops N columns" and names the columns; the staged rows of the Filters panel are another step, so changing them does NOT end it."""
    w = _world(monkeypatch)
    _flush()
    drop_world = world_of("audit", "r", ("a", "b"), [], [], ())
    record = TrialRecord(drop_world, ("T3:p",), (), TrialResult(("sig",), (PlaceEffect("T3:p", "Plot p", 10, 10, "table changed", 8, 6),), ()), drop_condition_lines(["identity", "length"]), 0, KIND_DROP)
    _set(w, record)
    html = _html(w)
    assert "name of T3:p: the step drops 2 columns of 8 here (table changed)." in html and "Drop the columns: identity, length. No row is removed." in html
    assert "removes" not in html, "no word of rows in the panel of a drop"
    _flush()
    with reactive.isolate():
        w.pending.set([])                                   # the staged condition changes: a drop trial is not about it
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is not None and w.notes == [], "MUTATION: the world of a drop reads the staged rows"
        w.mode.set(False)
    _flush()
    assert len(w.notes) == 1 and "You left Audit mode" in w.notes[0], "the other causes still end it"


# -- the column drop is tried (FLOW-3) ----------------------------------------------------------------------------------
class _TrialThatCounts(_Trial):
    """Gives the engine's answer without an engine: one effect for each tried place."""

    def __init__(self):
        super().__init__()
        self.tried = []

    def try_step(self, recipe_id, applied, tried, plans=None):
        self.tried.append(list(tried))
        return TrialResult(("sig",), tuple(PlaceEffect(n["place"], n["place"], 10, 10, "table changed", 3, 2) for n in tried[:1]))


def _drop_world(monkeypatch, columns=(("identity", "Float64"), ("length", "Int64")), shown="T3:p", gate=None, places=(("T3:p",), ""), later_use=None, notes=(), formulas=()):
    trial = _TrialThatCounts()
    monkeypatch.setattr(trial_handlers, "trial_places", lambda shown_place, chosen, graph, lineage: places)
    if gate is not None:
        later_use = later_use or (lambda place, columns: None)
        # the handler asks ONE question since the walk of 2026-12-05 (finding 7): `plain_refusal` = the join key / not followed answer first, then the later use (the same order as `problem` and `later_use_problem`)
        monkeypatch.setattr(trial_handlers.key_drop, "DropGate", lambda raw, plans, action_labels, **said: SimpleNamespace(plain_refusal=lambda place, columns: gate(place, columns) or later_use(place, columns),
                                                                                                         notes=lambda place, columns: tuple(notes), formula_steps=formulas if callable(formulas) else lambda place, columns: tuple(formulas)))
    w = _world(monkeypatch, trial=trial, shown_place=lambda: shown, columns_at=lambda p: list(columns), open_graph=lambda: _NoPlaces(), lineage_calc=lambda: (object(), ""),
               recipe_raw=(lambda: {}) if gate is not None else None)
    _flush()
    return w


def _try_drop(w, selected):
    w.live.set("preview_col_selector", selected)
    w.live.set("step_try_drop", (_peek(w.live.values["step_try_drop"]) or 0) + 1 if "step_try_drop" in w.live.values and _peek(w.live.values["step_try_drop"]) else 1)
    _flush()


def test_the_columns_the_chooser_does_not_select_are_tried_at_the_place_shown_as_a_drop_trial(monkeypatch):
    w = _drop_world(monkeypatch)
    _try_drop(w, ["length"])
    record = _peek(w.trial_state)
    assert record is not None and record.kind == KIND_DROP and record.places == ("T3:p",)
    assert [(n["node_type"], n["params"]["column"], n["place"]) for n in record.nodes] == [("drop_column", "identity", "T3:p")], "the deselected column, written at the place shown"
    assert record.condition == ("Drop the column: identity. No row is removed.",)
    assert w.notes and "The drop is tried" in w.notes[-1] and "bar above the table" in w.notes[-1], "the answer is in the bar: the notice says where to look"
    assert "the step drops 1 column of 3 here" in _html(w)


def test_a_drop_that_cannot_be_tried_is_not_said_to_be_tried(monkeypatch):
    w = _drop_world(monkeypatch)
    w.trial.try_step = lambda recipe_id, applied, tried, plans=None: TrialResult(("sig",), (), (), error="no such column")
    _try_drop(w, ["length"])
    assert _peek(w.trial_state).result.error == "no such column" and "This step cannot be tried: no such column" in _html(w)
    assert w.notes == ["The drop cannot be tried: the reason is in the bar above the table."], w.notes
    assert not any("Confirm and add" in n or "is tried" in n for n in w.notes)


def test_nothing_deselected_or_nothing_shown_tries_nothing_and_says_why(monkeypatch):
    w = _drop_world(monkeypatch)
    _try_drop(w, ["identity", "length"])
    assert _peek(w.trial_state) is None and w.trial.tried == [] and "No column is deselected" in w.notes[-1]
    w2 = _drop_world(monkeypatch, shown=None)
    _try_drop(w2, ["length"])
    assert _peek(w2.trial_state) is None and w2.trial.tried == [] and "Show a place (the tier 1 of a table" in w2.notes[-1] and w2.notes[-1].endswith("Nothing was tried.")


def test_a_table_at_t1_or_t2_is_a_place_for_a_drop_as_a_plots_result_data_is(monkeypatch):
    """D-0878: the drop is tried at the table shown (T1 or T2) as at a the table the plot reads; the place of the trial is the place shown."""
    for place in ("T1:ResFinder", "T2:ResFinder"):
        w = _drop_world(monkeypatch, shown=place, places=((place,), ""))
        _try_drop(w, ["length"])
        record = _peek(w.trial_state)
        assert record is not None and record.kind == KIND_DROP and record.places == (place,), place
        assert [(n["node_type"], n["params"]["column"], n["place"]) for n in record.nodes] == [("drop_column", "identity", place)]


def test_a_column_that_is_not_in_the_table_at_a_place_is_named_and_nothing_is_tried(monkeypatch):
    w = _drop_world(monkeypatch, columns=(("identity", "Float64"),))
    _try_drop(w, [])
    assert _peek(w.trial_state) is not None, "the one column of the table is deselected: it is dropped"
    w2 = _drop_world(monkeypatch, columns=(("identity", "Float64"),), places=(("T3:p", "T3:q"), ""))
    w2.live.set("preview_col_selector", [])
    monkeypatch.setattr(trial_handlers, "drop_fit_problem", lambda *a, **k: "The drop does not fit every place. name of T3:q: identity is not in the table there. Nothing was tried.")
    w2.live.set("step_try_drop", 5)
    _flush()
    assert _peek(w2.trial_state) is None and "does not fit every place" in w2.notes[-1]


def test_a_key_that_a_later_join_reads_is_refused_at_try_with_the_sentence_of_the_rule_and_nothing_is_tried(monkeypatch):
    """The rule is `utils.key_drop` (by place, D-0358, D-0371; its own tests are in libs/utils/tests/test_key_drop.py). HOME asks it for every place of the trial and follows its answer."""
    asked = []
    def gate(place, columns):
        asked.append((place, list(columns)))
        return "The column identity is read as a key by the join J later on, so it cannot be dropped here." if "identity" in columns else None
    w = _drop_world(monkeypatch, gate=gate)
    _try_drop(w, ["length"])
    assert asked == [("T3:p", ["identity"])] and _peek(w.trial_state) is None and w.trial.tried == []
    assert "read as a key by the join J" in w.notes[-1] and "Nothing was tried" in w.notes[-1]
    _try_drop(w, ["identity"])                                   # the other column is not a key: tried
    assert _peek(w.trial_state) is not None and asked[-1] == ("T3:p", ["length"])


def test_what_the_gate_knows_about_an_accepted_drop_is_shown_in_the_panel_and_kept_when_a_place_is_added(monkeypatch):
    """D-0477, D-0927. MUTATION N1: `_try_drop` does not hand the notes on: the record has none and the panel says nothing."""
    from utils.key_drop import drop_warning
    w = _drop_world(monkeypatch, gate=lambda place, columns: None, notes=("Without 'x', 'x' holds the values of the table B.",))
    _try_drop(w, ["length"])
    assert _peek(w.trial_state).notes == ("Without 'x', 'x' holds the values of the table B.", drop_warning([])), "the note of the gate, then the one warning"
    assert "holds the values of the table B." in _html(w)


NONE_FOUND = "No later step with a formula was found."


def _the_warning(w):
    assert len(w.trial.tried) == 1 and _peek(w.trial_state) is not None, "the drop is tried"
    return _peek(w.trial_state).notes[-1]


def test_the_warning_says_that_no_step_with_a_formula_was_found_only_when_every_place_was_judged(monkeypatch):
    """The normal case says it. Without the recipe, or at a place the gate could not judge, nothing was checked and the sentence is left out; a step found at another place is named all the same.
    MUTATION: `_try_drop` hands an empty list on when nothing was judged."""
    from utils.key_drop import drop_warning
    accepts = lambda place, columns: None  # noqa: E731 - the gate that refuses nothing
    two = (("T3:p", "T3:q"), "")
    normal = _drop_world(monkeypatch, gate=accepts)
    _try_drop(normal, ["length"])
    assert NONE_FOUND in _the_warning(normal) and _the_warning(normal) == drop_warning([])
    for case in (dict(gate=None), dict(gate=accepts, formulas=lambda place, columns: None), dict(gate=accepts, places=two, formulas=lambda place, columns: () if place == "T3:p" else None)):
        w = _drop_world(monkeypatch, **case)
        _try_drop(w, ["length"])
        assert NONE_FOUND not in _the_warning(w) and _the_warning(w) == drop_warning(None), case
    w = _drop_world(monkeypatch, gate=accepts, places=two, formulas=lambda place, columns: ("'x' (Y)",) if place == "T3:p" else None)
    _try_drop(w, ["length"])
    assert "This later step holds a formula: 'x' (Y)." in _the_warning(w)


def test_the_warning_claims_nothing_about_later_steps_when_no_place_can_take_the_step_for_one_plot(monkeypatch):
    """The step is for one plot and no place can be made for it: the gate is asked nothing. MUTATION: as above."""
    from utils.key_drop import drop_warning
    from utils.step_for_one_plot import NoPlaceError
    asked = []

    def no_place(raw, plot):
        raise NoPlaceError("no place")
    reach = trial_handlers.step_reach
    for name, answer in (("effective_choice", "p"), ("choice_problem", ""), ("plot_of_choice", "p"), ("recipe_after", {}), ("plan_for", SimpleNamespace(problem="", sentence=""))):
        monkeypatch.setattr(reach, name, lambda *a, _answer=answer, **k: _answer)
    monkeypatch.setattr(_NoPlaces, "plot_from", lambda self, plot: "T3:p", raising=False)
    monkeypatch.setattr(trial_handlers, "with_place_for_one_plot", no_place)
    w = _drop_world(monkeypatch, gate=lambda place, columns: asked.append(place))
    _try_drop(w, ["length"])
    assert asked == [] and NONE_FOUND not in _the_warning(w) and _the_warning(w) == drop_warning(None)


def test_the_fold_out_says_which_kind_of_step_the_open_trial_is(monkeypatch):
    """The switch of the step bar may be moved while a trial is open: the trial stays what it was tried as, and its first line says so. MUTATION: the summary is a fixed text: the drop assert fails."""
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    assert "Result of Try: a condition (not applied)" in _html(w)
    record = _record(w)
    _set(w, TrialRecord(record.world, record.places, record.nodes, record.result, record.condition, record.serial, KIND_DROP))
    html = _html(w)
    assert "Result of Try: a column drop (not applied)" in html and "a condition (not applied)" not in html


# -- D-0819: the same-step warning reaches the panel; D-0839 option A: showing another item keeps the trial ------------------------------------
def _applied_same(reason="poor quality"):
    from app.modules.audit_try import tried_nodes
    nodes = tried_nodes([dict(ROW)], ["T3:p"])
    for n in nodes:
        n["reason"], n["applied_at"] = reason, "2026-11-29T10:00"
    return nodes


def test_the_panel_shows_the_same_step_warning_when_the_step_is_already_applied_at_the_place(monkeypatch):
    """MUTATION W1 (seen failing): the panel is built without `applied=already` (or the handler passes an empty list) and no warning is drawn."""
    from app.modules.audit_try import tried_nodes
    w = _world(monkeypatch, committed=lambda: _applied_same())
    _flush()
    record = _record(w)
    _set(w, TrialRecord(record.world, record.places, tuple(tried_nodes([dict(ROW)], ["T3:p"])), record.result, record.condition))
    html = _html(w)
    assert 'role="alert"' in html and "already applied" in html and "poor quality" in html and "2026-11-29" in html and "changes nothing" in html
    assert "place_add_" not in html and 'id="trial_discard"' in html, "the warning blocks nothing: Add is offered in the right panel (`trial_entry_ui`), not here"


def test_no_warning_when_nothing_equal_is_applied(monkeypatch):
    from app.modules.audit_try import tried_nodes
    w = _world(monkeypatch, committed=lambda: [])
    _flush()
    record = _record(w)
    _set(w, TrialRecord(record.world, record.places, tuple(tried_nodes([dict(ROW)], ["T3:p"])), record.result, record.condition))
    assert "already applied" not in _html(w)


def test_showing_another_item_keeps_the_staged_condition_and_the_trial_and_a_change_of_the_places_ends_it(monkeypatch):
    """D-0839 option A, both halves on the real graph. MUTATION S1 (seen failing): the watcher ends the trial when the shown place changes."""
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    _flush()
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "audit_shown_place": "T1:x"})
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is not None and w.pending.get() == [dict(ROW)]
    assert w.notes == []
    w.live.set("lineage_chosen", ["T1:ResFinder"])
    _flush()
    with reactive.isolate():
        assert w.trial_state.get() is None
    assert len(w.notes) == 1 and "The places chosen changed. The trial ended" in w.notes[0]


def test_a_column_that_a_later_step_or_plot_reads_is_refused_at_try_and_a_followed_drop_carries_the_warning(monkeypatch):
    """D-0781, D-0782 point b. MUTATION U2 (the handler does not ask `later_use_problem`) fails the first half; MUTATION U3 (`_try_drop` does not hand `drop_warning` on, or not its steps) the second."""
    from app.modules.audit_try import DROP_COMPARED
    from utils.key_drop import drop_warning
    asked = []

    def later(place, columns):
        asked.append((place, list(columns)))
        return "Cannot drop the column identity at T3:p: the plot 'p' draws 'identity'. Choose another place." if "identity" in columns else None
    w = _drop_world(monkeypatch, gate=lambda place, columns: None, later_use=later)
    _try_drop(w, ["length"])                                            # identity is deselected: it is the column to drop
    assert asked == [("T3:p", ["identity"])] and _peek(w.trial_state) is None and w.trial.tried == []
    assert w.notes[-1] == "Cannot drop the column identity at T3:p: the plot 'p' draws 'identity'. Choose another place. Nothing was tried."
    w2 = _drop_world(monkeypatch, gate=lambda place, columns: None, later_use=later, formulas=("'compute a column' (Two)",))
    _try_drop(w2, ["identity"])                                         # length is the column to drop: nothing reads it
    assert _peek(w2.trial_state) is not None
    record, warning = _peek(w2.trial_state), drop_warning(["'compute a column' (Two)"])
    assert record.notes == (warning,) and "This later step holds a formula: 'compute a column' (Two)." in warning
    assert warning.split(":")[0] in _html(w2) and DROP_COMPARED.split(":")[0] in _html(w2), "the allowed drop shows the warning that it can break what the app does not read"
    w3 = _world(monkeypatch)
    _set(w3, _record(w3))
    assert warning.split(":")[0] not in _html(w3) and DROP_COMPARED.split(":")[0] not in _html(w3), "a condition carries no drop warning"


def test_the_entry_of_a_step_says_that_it_acts_on_the_result_of_the_recipe(monkeypatch):
    """D-1995: said at the moment of adding a step, where the reason and "Confirm and add" are."""
    w = _world(monkeypatch)
    _flush()
    _set(w, _record(w))
    with reactive.isolate():
        html = str(w.found["trial_entry_ui"]())
    assert "This step acts on what the recipe has made at this place, and on everything built from it. The recipe and its criteria stay as written." in html
    _set(w, None)
    with reactive.isolate():
        assert "This step acts on" not in str(w.found["trial_entry_ui"]()), "no step being added, no sentence"


def test_the_entry_says_at_each_of_these_places_for_a_step_at_several_places(monkeypatch):
    w = _world(monkeypatch)
    _flush()
    _set(w, dataclasses.replace(_record(w), places=("T3:p", "T3:r"), intended=("T3:p", "T3:r")))
    with reactive.isolate():
        html = str(w.found["trial_entry_ui"]())
    assert "at each of these places, and on everything built from them." in html and "at this place" not in html


def test_the_entry_of_a_step_for_one_plot_says_that_no_other_plot_changes(monkeypatch):
    """With "Only <plot>" the step is written where only that plot reads it: "everything built from this place" would be false."""
    w = _world(monkeypatch)
    _flush()
    _set(w, dataclasses.replace(_record(w), nodes=({"for_plot": "p_one"},)))
    with reactive.isolate():
        html = str(w.found["trial_entry_ui"]())
    assert "This step acts on what the recipe has made for p_one. No other plot changes." in html and "everything built from" not in html


def test_the_reason_box_shows_the_tags_already_used_in_the_session(monkeypatch):
    """D-1265: shown beside the box, in the order of first use; the box itself gets nothing."""
    nodes: list = []
    w = _world(monkeypatch, committed=lambda: list(nodes))
    _flush()
    _set(w, _record(w))
    with reactive.isolate():
        assert "Tags used" not in str(w.found["trial_entry_ui"]()), "no step, no line"
    nodes.extend([{"id": "a", "reason": "low depth #qc"}, {"id": "b", "reason": "#contaminated see note #3 and #qc"}, {"id": "c", "reason": "no tag"}])
    with reactive.isolate():
        html = str(w.found["trial_entry_ui"]())
    assert "Tags used in the reasons of this session: #qc #contaminated</div>" in html
    assert 'value="#' not in html
