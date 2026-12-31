"""Try an audit step before it is applied: the screen of FLOW-1 of the new Audit flow (ledger D-0650, D-0656, D-0662, D-0669, D-0671).

Two-Category Law (ADR-045): this module holds @render.* and @reactive.* only; the rules (where a step is tried, when a trial ends, the lines of the panel, the words) are in `app/modules/audit_try.py`,
the computation is the engine's (`app/modules/audit_trial.py`, `PlaceTrial`).

WHAT THE USER SEES (Audit mode only). A staged step is TRIED with the button "Try" that names its kind, one at a time (D-0672, D-1490): the staged condition with `step_try`, in the Filters panel to the right of "+ Add", and a column drop with `step_try_drop`, beside the table (both drawn by `step_bar_handlers`). The step is written
at the place shown, plus the other places chosen in "Path of the data" when the place shown is among them, and never at a place where the condition does not fit (that is told and
nothing is tried). While the engine counts, a line says so (`app/src/www/trial_counting.js` shows it at the click; the answer comes after). The answer has TWO parts (D-0778: build and Try on the
left, check the places in the centre, reason and add on the right):
  - the CENTRE (`trial_panel_ui`, the fold-out of the bar): the condition, the rows the step removes at each place, what the places reach (information, never ticks) and "Discard";
  - the RIGHT PANEL (`trial_entry_ui`, mounted by `home_theater` in the Pipeline Audit panel): the counter ("written at 2 of 4 places, still pending ..."), the ONE reason of the decision (typed once, D-0782),
    the initials (typed once per session, not checked, D-0677) and, for each pending place, the button "Confirm and add".

ADD, ONE PLACE AT A TIME (D-0780, D-0782; replaces D-0669 "all places at once" and the separate tick of D-0670). "Confirm and add" at a place is ONE act: it records "User verified" (the moment of the
click, D-0815) and writes the step at that place through `PlaceTrial.apply_trial(..., only=<the nodes of the place>)` (the tables the trial computed are reused where their key is the key now wanted: never a
second computation path). The other places stay pending and unchanged; the trial of the places still pending is RECOMPUTED on the new state and the notice says so. The reason is locked once the first place is
written (the same comment at every place). When the last place is written the trial ends, the staged condition (a condition trial) and the reason are cleared. Leaving a decision with places pending by a click of the user (Discard, or a new Try that would replace
the trial) asks once ("N places have no step. Leave them out?"); any other end of the trial (Shiny cannot ask before a mode switch, a recipe change, a changed condition or places; a Restore asks first, D-1706) is ONE notice that
names the places where the step was NOT written. The session is saved after each Add; anything that goes wrong leaves
NOTHING applied (`apply_trial` is all or nothing for a reader; the committed list and the session file are written only after it succeeded).

THE ONE WAY (FLOW-3, D-0662, D-0663, D-0672). This is the only way to create an audit step: show an item, stage the step, Try, reason, Confirm and add; one step at a time. A staged CONDITION is tried
with the button Try of the Filters panel (`step_try`); a COLUMN DROP is tried with its own button "Try the column drop" (`step_try_drop`, beside the table; each kind has its own Try, D-1490; no switch of kinds, D-1690): the columns the chooser
does not select, at the table shown (PROVISIONAL, as the old drop was offered) and the other places chosen. Both give the same panel, reason and Confirm and add; the panel says "drops N columns"
for a drop. The old entries (the pop-up of "Send to Audit", the button of the lineage panel, the small form of a table no plot reads, the staged cards and the separate Apply) are gone.

WHEN A TRIAL ENDS (`audit_try.end_cause`): her own Discard (no notice); or one plain notice for the first thing that changed: the condition, the places chosen, the mode, the recipe or the data, the applied
steps, a restored session. A drop trial is bound to the columns it was made for (a change of the column chooser or of the staged rows does not end it; the panel names the columns). The browser
session's end empties the trial folder.

NOTHING OF A TRIAL REACHES the session file, the export, the audit folder or a key of a stored audited table: the trial is held here as a reactive value (`trial_state`) that no saver reads, its tables are in
the trial's own folder (`<user data>/audit_trial/<token>`, `PlaceTrial`), and the tried nodes are never written to `home_state`.

R1 to R4 (ui_implementation_contract.md section 14): the Try runs in an effect on the click and writes `trial_state` (with an equality guard on the end); the panel only reads; the panel is an output of its
own, so a trial never draws the Filters form again (the typed value would be lost).

PROVISIONAL (the builder's words and choices; the owner reads them): the labels, the panel and its place, the notices; that the effect computes in the event loop (HOME does the same for a table); the order of
the causes; that the reason typed is kept as a draft (not lost when a trial ends or is tried again) and cleared only when the decision is complete or discarded; that the question when leaving with pending places
is asked at Discard, at a new Try and before a Restore (the clicks of the user, D-1706; Shiny cannot ask before a change of mode, recipe, condition or places, so those end the trial with ONE notice that names the places NOT written); that the reason is one for every staged row of the trial (each row is a decision
of its own and all of them are written at a place together); that the optional note of a place (D-0782 point 1) is NOT built.

Why the reason, the initials and the buttons are inputs with the number of the Try in their id (`trial_reason_<serial>`, `place_add_<serial>_<i>`): Shiny keeps the last value of an input whose widget left the page; a
new trial with the same ids could read a click or text of an OLDER trial before the new widget reports its own value. A new id has no value yet, so nothing is inherited.

# @deps
# provides: function:define_trial_server, output:trial_panel_ui, output:trial_entry_ui, output:trial_places_ui, effect:_try_step (the button Try of a condition, in the Filters panel), effect:_try_step_drop (the column drop's own Try, beside the table), effect:_discard, effect:_add, effect:_add_asked, effect:_late_initials, effect:_track_reason, effect:_watch_the_world
# consumes: app/src/www/adding_step.js (holds "Confirm and add" from the click until `_add_asked` answers), app/modules/restore_gate.py (RestoreGate: the question before a Restore, D-1706), app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), app/modules/t3_audit_engine.py (rows_built_elsewhere), app/modules/audit_try.py, app/modules/audit_add.py, app/modules/audit_trial.py (PlaceTrial through the callers' `get_trial`, TrialRefused), libs/utils/src/utils/timestamps.py (now_iso), libs/utils/src/utils/display_names.py (plot_namer), app/modules/audit_places.py (nodes_signature), app/modules/metadata_update.py (stamp: S7, the metadata a step was measured on; effect_place), app/shared/notices.py, app/modules/log_wait.py (LogWait: a step waits for its line in the audit log, item 577), libs/utils/src/utils/key_drop.py (DropGate: the refusal of a key drop by place at Try; drop_warning), app/shared/catalogues.py (action_schemas: the label of a step in a refusal)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/rules/ui_implementation_contract.md#14, .claude/knowledge/decision_ledger.md (D-0650, D-0656, D-0662, D-0671, D-0778, D-0780, D-0782)
# @end_deps
"""
from __future__ import annotations

import logging

import dataclasses
from typing import Callable, Optional

from shiny import reactive, render, ui

from app.shared import dialogs
from app.shared.machine_text import bundle_text
from app.modules.metadata_update import effect_place, stamp as stamp_measured
from utils.recipe_fault import SESSION_COPY_ADVICE
from utils.entity_words import entity_words
from utils.id_completion import METADATA_ID

from app.modules.frame_widths import HOME as HOME_SPACE
from app.modules.audit_add import (ADD_ADVICE, ADD_HELP, ADD_LABEL, acts_on_words, INITIALS_LABEL, NOTE_LABEL, NOTE_PLACEHOLDER, REASON_LABEL, REASON_PLACEHOLDER, TAGS_LEAD, added_notice, can_add, jump_notice, counter_line, decision_ids, leave_question, pending_places, reason_tags, stamp_added,
                                   written_places)
from app.modules import step_reach
from app.modules.session_choice import CHOICE_ID, NEW
from app.modules.audit_places import effective_place, nodes_signature
from app.modules.audit_place_view import step_place_refusal
from app.modules.audit_shown import request_to_show
from app.modules.audit_trial import TrialRefused, with_applied_at
from app.modules.trial_guard import trial_steps_refusal
from app.modules.recipe_open import RECIPE_CANNOT_OPEN, NoRecipeChosen
from utils.timestamps import now_iso
from utils import display_names
from app.modules.step_bar import DROP_PLACE_PREFIXES, NEEDS_PLACE_FOR_DROP, fold_summary
from app.modules.audit_log import NOT_ADDED
from app.modules.audit_session_save import SaveRefused
from app.modules.removal_facts import trial_lines
from app.modules.audit_log_use import entity_id_columns, folder_away_of, record_added, record_not_done
from app.modules.log_wait import LogWait
from app.modules.audit_sections import STEP, AuditFolds, removal_rows, section, warning
from app.modules.audit_try import (DISCARD_LABEL, PLACE_WARNING, TRY_SENTENCE, KIND_DROP, KIND_FILTER, NO_CONDITION, TrialRecord, condition_lines, drop_condition_lines, drop_fit_problem, drops_from_selection, end_cause, fit_problem, panel_model,
                                   trial_has_state, trial_places, tried_drop_nodes, tried_nodes, world_of, stage_sentence,
                                   NEW_SESSION_STARTED, NOT_TRIED_AGAIN, TRIED_IN_NEW_SESSION)
from app.shared.catalogues import action_schemas
from app.modules.reader_fault import TOLD_BY_THE_TABLE, reader_fault_for
from app.shared.notices import make_notifier
from app.shared.plan_composer import PlanComposerBug
from app.modules.t3_audit_engine import BUILT_ELSEWHERE_LINE, rows_built_elsewhere
from utils import key_drop
from utils.step_for_one_plot import NoPlaceError, with_place_for_one_plot


# PROVISIONAL words: by "Confirm and add" for a condition prepared from the rows a figure does not draw, so that nobody expects the other marks to stay as they are
RECALCULATED = "The figure is calculated again without these rows: axes, categories, panels, colours, sizes and jittered points can change. Compare with the original."
# PROVISIONAL words: under the buttons "Confirm and add" from the click until the app has answered (put in by `adding_step.js`)
ADDING = (f'The app is working. This can take a while; the "{ADD_LABEL}" buttons work again when it is done. '
          "The reason and the note of this place cannot be changed meanwhile.")
# PROVISIONAL words: after "Try" of a column drop (the panel says why when it cannot be tried)
DROP_TRIED = f"The drop is tried: the answer is in the bar above the table (the effect at each place, the reason and {ADD_LABEL})."
DROP_NOT_TRIABLE = "The drop cannot be tried: the reason is in the bar above the table."


def define_trial_server(input, output, session, *,
                        trial_state, trial_left_original, in_audit, home_state, pending_filters, safe_input,
                        figure_field: Callable[..., object],
                        recipe_id: Callable[[], str], recipe_keys: Callable[[], tuple], open_graph, lineage_calc, recipe_plans,
                        shown_place: Callable[[], Optional[str]], committed_nodes: Callable[[], list], columns_at, place_name: Callable[[str], str],
                        get_trial, shown_item=None, restored_steps=None, notification_log=None, current_view_key=None, save_session=None, recipe_raw=None, user_data=None, initials_state=None,
                        restore_gate=None, audit_folds=None, home_visits=None, refuses_changed=lambda: False, new_session_outcome=None,
                        log_wait=None, shown=None):
    """Register the Try button's effect, the panel and the ends of a trial.

    Parameters (kwargs):
      trial_state           reactive.Value[TrialRecord | None]: the trial that exists (HOME's readers depend on it)
      trial_left_original   reactive.Value[bool]: Compare beside a trial shows the original on the left (reset when a trial ends)
      in_audit()            True in Audit mode (the one function of HOME)
      home_state            reactive.Value of the HOME state (the primary keys and the saved file of a restored session are read; nothing is written)
      pending_filters       reactive.Value[list]: the staged rows of the Filters panel (the condition)
      recipe_id()           the id of the open recipe (raises when none)
      recipe_keys()         (recipe hash, data hash) of the open recipe
      open_graph(), lineage_calc(), recipe_plans()   the recipe graph, the lineage `(Lineage | None, reason)` and the engine's plan book
      shown_place()         the place shown (the open plot's node when nothing was shown), or None
      committed_nodes()     the applied audit steps (the nodes of the audit copy HOME reads)
      columns_at(place)     the names and types of the table present at the place in the AUDITED state (no trial), or None
      place_name(node id)   the name of a place as the lineage panel writes it
      get_trial()           the `PlaceTrial` of this browser session
      shown_item            reactive.Value of the place shown (written by "Show" beside a place or a reached item of the panel)
      current_view_key()    the view key of the table shown (the rows a condition is stamped with): a condition built on another table is refused
      restored_steps        reactive.Value: the band's note of a restored session, cleared when the user shows something
      recipe_raw()          the resolved dictionary of the open recipe, for the rule of a key drop at Try (`utils.key_drop`); None: no drop is refused here (the engine still refuses it when it runs)
      save_session(state)   writes the session file as the old Apply writes it and returns a plain warning when it could not (None when saved or when ghost save is off); None: nothing is saved
      user_data()           the user's directory (the audit log of the session is written in its app folder, D-0748); None: no log is written
      initials_state        reactive.Value[str]: the initials typed once per session (D-0677), shared with the removal of a step; None: kept here only
      refuses_changed()     True when the session was changed somewhere else (the question is then on the page): nothing is added
      new_session_outcome   reactive.Value written by HOME's sync each time it was to make a new session: (recipe id, the id of the session made, "" when none was made)
      home_visits()         the number of returns of HOME from another user space: the panel, the entry and the places are drawn again at a return (`home_return.py`)
    """
    clean_text = shown or bundle_text()
    audit_folds = audit_folds if audit_folds is not None else AuditFolds()      # which boxes of the right panel are open (this page's)
    _notify = make_notifier(notification_log, "audit")
    log_wait = log_wait if log_wait is not None else LogWait()
    _reader_fault = reader_fault_for(session, notification_log)      # a reader answers "nothing" for a recipe that cannot be opened; any other fault is told (D-0050)
    _counter = [0]                                      # the number of the last Try: the ids of the reason, the initials and the buttons of a trial carry it
    reason_text = reactive.Value("")                    # the reason typed so far (a draft kept across trials; cleared when the decision is complete or discarded)
    reason_ok = reactive.Value(False)                   # whether the draft can be added (not empty): the buttons' state (an equality-guarded copy, R3)
    note_drafts: dict = {}                              # {place: the optional note typed for that place} (D-0782 point 1): plain memory, read by the render and at Add, never reactive (R4)
    initials_text = initials_state if initials_state is not None else reactive.Value("")   # the initials typed once per session (D-0677: not checked; "" = not recorded)

    def _chosen() -> list:
        return step_reach.chosen_of(safe_input(input, "lineage_chosen", []))

    def _reach_choice() -> str:
        """The choice "This step reaches" that counts now (`step_reach.effective_choice`): the control's value while it is on the page, else every reader."""
        try:
            graph = open_graph()
        except Exception as exc:
            _reader_fault(exc, "trial._reach_choice", "the choice of the plots the step reaches is taken as every plot")
            return step_reach.ALL
        return step_reach.effective_choice(graph, step_reach.places_of_trial(shown_place(), _chosen()), safe_input(input, "step_reach", step_reach.ALL))

    def _reach(graph, places) -> tuple:
        """(the plot the step is for, or None for every reader; the sentence that says where it is written; the problem, "" when none). The choice is checked against the places: a stale plot, or one plot
        with several places, stops the Try with one sentence, and so does a plot no place can be made for (the sentence says why)."""
        value = step_reach.effective_choice(graph, places, safe_input(input, "step_reach", step_reach.ALL))
        problem = step_reach.choice_problem(graph, places, value)
        if problem:
            return None, "", problem
        plot = step_reach.plot_of_choice(value)
        if plot is None or recipe_raw is None:
            return plot, "", ""
        raw = step_reach.recipe_after(recipe_raw(), committed_nodes())
        plan = step_reach.plan_for(raw, graph, places[0], value, display_names.plot_namer(raw), place_name)
        return (None, "", plan.problem) if plan.problem else (plot, plan.sentence, "")

    def _for_plot(nodes, plot):
        """The tried nodes marked as steps for ONE plot (`for_plot`, D-1469): the writer (`audit_places.audit_copy_for`) puts them at the place of the plot, never at a shared place."""
        return [{**n, "for_plot": plot} for n in nodes] if plot else list(nodes)

    def _effect_place(record, place: str) -> str:
        """The place the engine reports the effect of the node written at `place`: for a step for one plot it is the place the plot reads in the audit copy (a place the audit makes), else `place`."""
        node = next((n for n in record.nodes if n.get("for_plot")), {"place": place})
        return effect_place(node, record.result.effects)

    def _world_now(drop_of: Optional[TrialRecord] = None):
        """What a trial depends on, now. Reads the reactive values it names, so that the watcher below runs again when any of them changes. For the trial of a DROP (`drop_of`: its record) the
        condition is the columns it was made for: the staged rows of the Filters panel are another thing and a change of the column chooser does not end it (PROVISIONAL: the panel names the columns tried)."""
        try:
            rid = recipe_id()
        except Exception as exc:
            _reader_fault(exc, "trial._world_now", "the trial does not know which recipe it was made for")
            rid = ""
        try:
            keys = tuple(recipe_keys())
        except Exception as exc:
            _reader_fault(exc, "trial._world_now", "the trial does not know the data it was made for", TOLD_BY_THE_TABLE)
            keys = ("?", "?")
        state = home_state.get() if home_state is not None else {}
        world = world_of("audit" if in_audit() else "exploration", rid, keys, list(pending_filters.get()), _chosen(),
                         nodes_signature(committed_nodes()), str((state or {}).get("t3_ghost_file") or ""), _reach_choice())
        return dataclasses.replace(world, rows=drop_of.world.rows) if drop_of is not None and drop_of.kind == KIND_DROP else world

    def _decision_state(record) -> tuple:
        """(the decision ids of the trial, the places already written for them, the places still pending). Reads the committed list: callers isolate it."""
        ids = decision_ids(record.nodes)
        applied = list(committed_nodes())
        intended = tuple(record.intended or record.places)
        return ids, written_places(applied, ids), pending_places(intended, applied, ids)

    def _end(notice: Optional[str]) -> None:
        """End the trial (empty its folder, forget it) and say why when it was not the user's own Discard. Idempotent: no trial, no notice. A decision that is written at some places and not at others
        says so in the notice (the pending places are named: nothing is written there)."""
        with reactive.isolate():
            record = trial_state.get()
            if record is None:
                return
            extra = ""
            if notice:
                try:
                    _ids, written, pending = _decision_state(record)
                    if written and pending:
                        extra = f" The step is written at {len(written)} of {len(written) + len(pending)} places. It was NOT written at: {', '.join(place_name(p) for p in pending)}."
                except Exception as exc:
                    _reader_fault(exc, "trial._end", "the places where the step was written are not listed in the notice")
                    extra = ""
            try:
                get_trial().discard()
            finally:
                note_drafts.clear()
                trial_state.set(None)
                trial_left_original.set(False)
            if notice:
                _notify(notice + extra, type="warning", duration=10)

    # ── Try ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def _answer_fold(serial: int) -> str:
        """The key of the fold of the answer of one Try among the boxes of the page (`audit_sections.AuditFolds`)."""
        return f"trial_answer:{serial}"

    def _ready_to_try():
        """(graph, lineage) when the path of the data can be read, else None (one plain notice was shown)."""
        try:
            graph = open_graph()
            lineage, why = lineage_calc()
        except Exception as exc:
            _notify(f"The recipe cannot be read, so nothing was tried: {exc}", type="error", duration=10)
            return None
        if lineage is None:
            _notify(f"The path of the data cannot be drawn, so nothing was tried. {why}", type="warning", duration=10)
            return None
        return graph, lineage

    def _compute(kind: str, places, nodes, condition, world, intended=(), reach_line: str = "", notes=()) -> None:
        """Run the engine on the tried nodes and keep the answer as THE trial. A failure of the engine is one plain notice and no trial. `intended`: every place the decision was first tried at (the
        places of the first Try); empty for a new Try."""
        try:
            result = get_trial().try_step(recipe_id(), committed_nodes(), nodes, recipe_plans())
        except Exception as exc:
            _end(None)
            _notify(f"The trial could not be computed, so nothing was tried: {exc}", type="error", duration=12)
            return
        trial_left_original.set(False)
        if not intended:
            note_drafts.clear()                         # a new Try is a new decision: the notes of the old one are not carried over
        _counter[0] += 1
        audit_folds.set(_answer_fold(_counter[0]), True)      # every new answer is drawn open; the user's fold of it is then kept
        trial_state.set(TrialRecord(world, places, tuple(nodes), result, condition, _counter[0], kind, tuple(intended or places), reach_line, tuple(notes)))

    def _start_try(kind: str):
        """Try of a kind: the button that was pressed names it (a condition: Try in the Filters panel; a column drop: Try beside the table; one at a time, D-0672, D-1490)."""
        if not in_audit():
            return
        refusal = step_place_refusal(shown_place())     # FIRST: a source file shown (D-0842), or any item that is not a place, is never tried: one plain sentence, nothing computed
        if refusal:
            _notify(refusal, type="warning", duration=10)
            return
        run = _try_drop if kind == KIND_DROP else _try
        audit_folds.set(STEP, True)      # an event opens "Step being added" (item 495); a recompute after an add leaves it as the user left it
        # A new Try replaces the trial that exists. When that trial is a decision written at some places and not at others, the new Try would drop the pending places without a word: ask once
        # (D-0782 point 4), the same question as Discard. PROVISIONAL.
        with reactive.isolate():
            record = trial_state.get()
            if record is not None and trial_has_state(record):
                _ids, written, pending = _decision_state(record)
                if written and pending:
                    _ask_leave(pending, then=run)
                    return
        run()

    @reactive.Effect
    @reactive.event(input.step_try)
    def _try_step():
        """The button Try of a condition (in the Filters panel, D-1490)."""
        _start_try(KIND_FILTER)

    @reactive.Effect
    @reactive.event(input.step_try_drop)
    def _try_step_drop():
        """The column drop's own button Try, beside the table (D-1490)."""
        _start_try(KIND_DROP)

    def _try():
        """Compute the effect of the staged condition at the places, without applying anything. Refusals are one plain sentence and leave the state as it was."""
        rows = list(pending_filters.get())
        if not rows:
            _notify(NO_CONDITION, type="warning", duration=6)
            return
        if current_view_key is not None and rows_built_elsewhere(rows, current_view_key()):
            _notify(BUILT_ELSEWHERE_LINE.format(done="tried"), type="warning", duration=10)
            return
        ready = _ready_to_try()
        if ready is None:
            return
        graph, lineage = ready
        places, problem = trial_places(shown_place(), _chosen(), graph, lineage)
        if problem:
            _notify(problem, type="warning", duration=10)
            return
        plot, reach_line, problem = _reach(graph, places)
        if problem:
            _notify(problem + " Nothing was tried.", type="warning", duration=10)
            return
        problem = fit_problem(rows, (graph.plot_from(plot),) if plot else places, lineage, columns_at, place_name)       # a step for one plot meets the table that plot reads
        if problem:
            _notify(problem, type="warning", duration=12)
            return
        state = home_state.get() if home_state is not None else {}
        nodes = _for_plot(tried_nodes(rows, places, (state or {}).get("primary_keys") or []), plot)
        _compute(KIND_FILTER, places, nodes, condition_lines(rows), _world_now(), reach_line=reach_line)

    def _try_drop():
        """FLOW-3: the column drop is tried like a condition (the one way to create a step). The columns to drop are the ones the column chooser of the table shown does NOT select; the drop is
        written at the places of the trial (the item shown: a table at T1 or T2, or the table a plot reads, D-0878; the other places chosen in Path of the data too, D-0669). A column a join
        step later reads as a key is refused BY PLACE (D-0358, D-0371: `utils.key_drop`), with the sentence of the rule, before anything is computed."""
        shown = shown_place()
        if not shown or not str(shown).startswith(DROP_PLACE_PREFIXES):
            _notify(NEEDS_PLACE_FOR_DROP + " Nothing was tried.", type="warning", duration=8)
            return
        names = [name for name, _ in (columns_at(shown) or ())]
        to_drop = drops_from_selection(names, safe_input(input, "preview_col_selector", None))
        if not to_drop:
            _notify("No column is deselected. Uncheck the columns to drop in the column chooser, then press Try. Nothing was tried.", type="warning", duration=6)
            return
        ready = _ready_to_try()
        if ready is None:
            return
        graph, lineage = ready
        places, problem = trial_places(shown, _chosen(), graph, lineage)
        if problem:
            _notify(problem, type="warning", duration=10)
            return
        plot, reach_line, problem = _reach(graph, places)
        if problem:
            _notify(problem + " Nothing was tried.", type="warning", duration=10)
            return
        problem = drop_fit_problem(to_drop, (graph.plot_from(plot),) if plot else places, lineage, columns_at, place_name)
        if problem:
            _notify(problem, type="warning", duration=12)
            return
        notes, found = [], []             # `found`: per judged place, the later steps that hold a formula (None: the place was not judged)
        if recipe_raw is not None:
            # the gate judges at the place that will really hold the step: for ALL the plots the places tried; for ONE plot the place the audit writes it at (made when the plot shares its place),
            # so a column that plot draws is refused as it is for all the plots (D-0782 point b; the same rule `DropGate` asks the audit copy)
            raw, judged = recipe_raw(), list(places)
            if plot:
                try:
                    raw, plan = with_place_for_one_plot(raw, plot)
                    judged = [plan.node]
                except NoPlaceError:
                    judged = []             # no place can take the step: the audit says so in a plain sentence when it is added
            try:
                gate = key_drop.DropGate(raw, recipe_plans(), action_labels={name: schema["label"] for name, schema in action_schemas().items()},
                                        copy_advice=SESSION_COPY_ADVICE)      # HOME only, and the audit needs the Session panel (D-0018)
            except PlanComposerBug:
                return                                                  # the plain notice was shown by `recipe_plans` (an error of the app): nothing is tried
            for place in judged:
                refusal = gate.plain_refusal(place, to_drop)      # a join key / a column the app cannot follow (D-0358, D-0460), then a later step or plot that reads it (D-0782 point b): one short sentence in the names the user sees (walk 2026-12-05 finding 7)
                if refusal:
                    _notify(f"{refusal} Nothing was tried.", type="error", duration=10)
                    return
                notes += gate.notes(place, to_drop)
                found.append(gate.formula_steps(place, to_drop))
        formulas = [step for steps in found for step in steps or ()]
        if not formulas and (not found or None in found):
            formulas = None                # not everything was judged: the warning does not say that no such step was found
        nodes = _for_plot(tried_drop_nodes(to_drop, places), plot)
        _compute(KIND_DROP, places, nodes, drop_condition_lines(to_drop), _world_now(), reach_line=reach_line, notes=(*dict.fromkeys(notes), key_drop.drop_warning(formulas)))
        record = trial_state.get()
        if record is None:
            return
        if record.result.error:
            _notify(DROP_NOT_TRIABLE, type="warning", duration=8)
        else:
            _notify(DROP_TRIED, type="message", duration=8)

    # ── Discard (her own: no notice; one question when places are still pending, D-0782 point 4) ────────────────────────────────────────────────
    _after_leave = [None]       # what to do once the user agrees to leave the pending places out (Discard: nothing more; a new Try: run it)

    def _ask_leave(pending, then=None) -> None:
        _after_leave[0] = then
        ui.modal_show(dialogs.modal(ui.p(leave_question(len(pending))), ui.p("No step is written at: " + ", ".join(place_name(p) for p in pending) + ".", class_="text-muted"),
                               ui.input_action_button("leave_pending_yes", "Leave them out", class_="btn-primary btn-sm"),
                               ui.input_action_button("leave_pending_no", "Keep going", class_="btn-outline-secondary btn-sm ms-2"),
                               title="Places without the step", easy_close=False, footer=None))

    @reactive.Effect
    @reactive.event(input.trial_discard)
    def _discard():
        with reactive.isolate():
            record = trial_state.get()
            if record is None:
                return
            _ids, written, pending = _decision_state(record)
        if written and pending:
            _ask_leave(pending)
            return
        _end(None)

    def _ask_before_restore(then) -> bool:
        """A Restore while the trial is written at some places and pending at others (D-1706): the same question as Discard; True when it was asked. Any other state: False, the Restore goes on."""
        with reactive.isolate():
            held = _moving.get()
            if held is not None:      # a step held for a new session is not for the session this Restore brings
                _drop_held(held)
            record = trial_state.get()
            if record is None:
                return False
            _ids, written, pending = _decision_state(record)
        if written and pending:
            _ask_leave(pending, then=then)
            return True
        return False

    if restore_gate is not None:
        restore_gate.register(_ask_before_restore)

    @reactive.Effect
    @reactive.event(input.leave_pending_yes)
    def _leave_yes():
        ui.modal_remove()
        then, _after_leave[0] = _after_leave[0], None
        _end(None)
        with reactive.isolate():
            reason_text.set("")
            reason_ok.set(False)
        if then is not None:
            then()

    @reactive.Effect
    @reactive.event(input.leave_pending_no)
    def _leave_no():
        _after_leave[0] = None
        ui.modal_remove()

    # ── The trial ends when what it was made for changes ───────────────────────────────────────────────────────
    @reactive.Effect
    def _watch_the_world():
        # No trial, nothing to watch: in Exploration (and in Audit mode before any Try) `_world_now` is not computed at all. It hashes the data files of the recipe (`recipe_keys`) and
        # reads the whole HOME state, so computing it on every change of the staged rows, the mode or the state slowed every other output of the page. The effect reads `trial_state` first, so it
        # runs again when a trial begins and then watches.
        if trial_state.get() is None:
            return
        with reactive.isolate():
            record = trial_state.get()
        now = _world_now(record)
        with reactive.isolate():
            record = trial_state.get()
            if record is None:
                return
            cause = end_cause(record.world, now)
        if cause:
            _end(cause)

    # ── The end of the browser session empties the trial's folder ───────────────────────────────────────────────
    def _on_ended():
        try:
            get_trial().discard()
        except Exception:      # the session is gone: nobody is left to tell; the folder is emptied at the next start of the app (`clean_trials`, `bootloader.py`)
            pass
    try:
        session.on_ended(_on_ended)
    except Exception:      # the hook could not be registered: the folder is emptied at the next start of the app (`clean_trials`, `bootloader.py`)
        pass

    # ── "Show" beside a place or a reached item: look at what the trial does THERE without changing the places chosen (a change of the places ends the trial) ──────────────
    @reactive.Effect
    @reactive.event(input.trial_show)
    def _show():
        request = input.trial_show()
        place = request.get("place") if isinstance(request, dict) else None
        if not place or shown_item is None:
            return
        lineage, why = lineage_calc()
        if lineage is None:
            _notify(why or "The path of the data cannot be drawn, so nothing can be shown.", type="warning", duration=8)
            return
        try:
            graph = open_graph()
        except Exception as exc:
            _reader_fault(exc, "trial._show", "the place asked for could not be shown")
            if isinstance(exc, RECIPE_CANNOT_OPEN):
                _notify("The recipe cannot be opened now, so nothing can be shown.", type="warning", duration=8)      # PROVISIONAL words
            return
        outcome = request_to_show(place, [], graph, lineage)
        if outcome.place is None:
            _notify(outcome.problem, type="warning", duration=8)
            return
        if shown_item.get() != outcome.place:
            shown_item.set(outcome.place)
        if restored_steps is not None and restored_steps.get():
            restored_steps.set(0)

    # A step for one plot makes a place of its own (D-1514, D-1612): when it is added, the item shown follows to that place, so that the table and the plot the user sees are the audited ones.
    # The made place is a place of the graph only after the shape of the audit has been read again (an effect of HOME), so the wish waits here until the graph holds it (R1: the write is in an effect).
    _follow = reactive.Value(None)

    @reactive.Effect
    def _follow_made_place():
        wish = _follow.get()
        if wish is None or shown_item is None:
            return
        node, recipe, added_text = wish
        # the wish ends with what it was about: the mode left, another recipe, a session that no longer holds the step (a change of session replaces the steps), or the step removed
        try:
            open_now = recipe_id()
        except NoRecipeChosen:      # the empty choice ends the wish, as another recipe does
            open_now = None
        if not in_audit() or open_now != recipe or str(node.get("id")) not in {str(n.get("id")) for n in committed_nodes()}:
            with reactive.isolate():
                _follow.set(None)
            return
        try:
            graph = open_graph()
        except Exception as exc:      # the recipe cannot be opened now: there is no place to follow; the gate or the session panel says why; any other fault is told
            _reader_fault(exc, "trial._follow_made_place", "the place made for the step is not followed")
            return
        place = effective_place(graph, node)
        if place == node.get("place") or not graph.has_node(place):
            return
        lineage, _why = lineage_calc()
        if lineage is None:
            return
        outcome = request_to_show(place, [], graph, lineage)
        with reactive.isolate():
            before = shown_item.get()
            if outcome.place is not None and before != outcome.place:
                shown_item.set(outcome.place)
                # one line says why the page moved; it replaces the result line of the add (same id), so the audit panel keeps ONE result per action (section 14, result lines)
                raw = recipe_raw() if recipe_raw is not None else None
                plot = display_names.plot_namer(raw)(str(node.get("for_plot"))) if isinstance(raw, dict) and node.get("for_plot") else None
                line = jump_notice(added_text, plot, before, outcome.place)
                if line:
                    _notify(line, type="message", duration=10)
            _follow.set(None)

    def _name(node: str) -> str:
        """The name of a place in the panels: as the lineage writes it, and for a place the audit makes for one plot (it is not in the lineage) its plain words."""
        named = place_name(node)
        return named

    def _shown_nodes(record, nodes) -> list:
        """The nodes the buttons "Show" go to: the place of each effect, but for a step for one plot (its place is made by the audit and cannot be shown) the place shown at Try."""
        return [record.places[0] if any(n.get("for_plot") for n in record.nodes) and record.places else node for node in nodes]

    def _show_button(node: str):
        """A small "Show" beside a place or a reached item. The click goes to the server as an event with a time stamp (a button drawn again must still be heard, R4)."""
        return ui.tags.button("Show", type="button", class_="spv-lin-show ms-2", title="Show this item with the step you are trying",
                              onclick=f"Shiny.setInputValue('trial_show', {{place: {node!r}, t: Date.now()}}, {{priority: 'event'}})")

    # ── The reason and the initials: inputs with the number of the Try in their id ──────────────────────────────────────────────────────────────────
    _last_typed = {}                                    # {("reason" | "initials", serial of the Try): the last raw value its box reported}

    def _decision_reason(record) -> str:
        """The reason of a decision that is already written at some place (locked, the same at every place), else ""."""
        ids = set(decision_ids(record.nodes))
        for node in committed_nodes():
            if str(node.get("id")) in ids and str(node.get("reason") or "").strip():
                return str(node.get("reason"))
        return ""

    def _typed_if_user(name: str, record) -> Optional[str]:
        """The text the user typed in the box of this trial (`reason` or `initials`), or None when the box has not reported a value the user changed. A box that leaves the page (the user goes to another
        user space) is reported by Shiny as empty text, and that stale empty value is still there when the user comes back: only a raw value that CHANGED while the panel is on the page is the user's
        (D-0050: a text typed is never dropped silently)."""
        typed = safe_input(input, f"trial_{name}_{record.serial}", None)
        space = safe_input(input, "sidebar_nav", HOME_SPACE)
        if typed is None:
            return None      # not remembered: the value a box was drawn with stays the one its first report is compared with
        changed = _last_typed.get((name, record.serial)) != typed
        _last_typed[(name, record.serial)] = typed
        on_page = space in (None, HOME_SPACE)
        if not (changed and on_page):
            return None
        return str(typed)

    @reactive.Effect
    def _track_reason():
        """Copy the reason typed into the draft and into `reason_ok` (equality-guarded, R3), and the initials into `initials_text`. The inputs of THIS trial only (their ids carry the number of the Try)."""
        record = trial_state.get()
        if record is None:
            return
        reason = _typed_if_user("reason", record)
        _harvest_initials(record)      # outside the isolate below: the effect depends on the box
        with reactive.isolate():
            text = reason_text.get() if reason is None else reason
            if text != reason_text.get():
                reason_text.set(text)
            locked = _decision_reason(record)
            ok = can_add(locked or text)[0]
            if ok != reason_ok.get():
                reason_ok.set(ok)

    @reactive.Effect
    def _track_notes():
        """Copy the optional note typed for each place into the drafts (so a redraw of the list of places, or a recompute after another place was written, shows it again: D-0050, a text typed is never
        dropped silently). The inputs of THIS trial only; only a value the user changed on the page counts (`_typed_if_user`)."""
        record = trial_state.get()
        if record is None:
            return
        _harvest_notes(record)

    def _harvest_initials(record) -> None:
        """Take what the person typed in the initials box of this trial (the box, not the copy): called by the box's tracker and by Add, so that the step never depends on which of the two runs first."""
        typed = _typed_if_user("initials", record)
        if typed is None:
            return
        with reactive.isolate():
            if typed.strip() != initials_text.get():
                initials_text.set(typed.strip())

    def _harvest_notes(record) -> None:
        for index, place in enumerate(record.places):
            typed = _typed_if_user(f"note_{index}", record)
            if typed is not None:
                if typed.strip():
                    note_drafts[place] = typed
                else:
                    note_drafts.pop(place, None)

    # ── Confirm and add, ONE PLACE AT A TIME (D-0780, D-0782; D-0815; D-0790) ─────────────────────────────────────────────────────────────────────────
    _last_clicks = {}                                   # {(serial, index of the place): clicks seen}

    @reactive.Effect(priority=1)       # before the trackers of the reason on purpose: Add reads the reason itself, so it never depends on the order the effects run in
    def _add():
        """The buttons "Confirm and add" of the pending places of the trial that exists: a click at place p writes the step at p, records "User verified" with the moment of the click, and recomputes the
        trial of the places still pending on the new state. Everything is checked BEFORE anything is written; a failure leaves the committed list, the session file and the audit folder as they were."""
        record = trial_state.get()
        if record is None or not trial_has_state(record):
            return
        clicked = None
        for index, place in enumerate(record.places):
            clicks = int(safe_input(input, f"place_add_{record.serial}_{index}", 0) or 0)
            if clicks > _last_clicks.get((record.serial, index), 0):
                clicked = place
            _last_clicks[(record.serial, index)] = clicks
        if clicked is None:
            return
        with reactive.isolate(), _notify.action():              # one click, ONE result line: "Written at 1 of 2 places" and "the trial ... was recomputed" are shown together (ui_implementation_contract.md section 14, result lines)
            _add_at(record, clicked)

    @reactive.Effect
    @reactive.event(input.place_add_asked)
    def _add_asked():
        """The page holds the buttons "Confirm and add" from a click until this answer (`adding_step.js`). The event is sent after the click, so it is handled after `_add` (in the same round after it,
        by priority, or in the next one), whatever `_add` did; the answer goes out after the outputs of the round."""

        async def done() -> None:
            await session.send_custom_message("place_add_done", {})

        session.on_flushed(done, once=True)

    @reactive.Effect
    @reactive.event(input.place_add_initials)
    def _late_initials():
        """Initials typed while the add ran: their box was drawn again, or is gone with the finished decision. The page sends them after the click, so they never enter the step being written; they
        count from the next one."""
        initials_text.set(str(input.place_add_initials() or "").strip())

    def _again(record, place: str):
        """"Try again" after the log could not be written (item 577): the same click, on the trial as it is now; everything is checked again."""
        def retry() -> None:
            with reactive.isolate(), _notify.action():
                if trial_state.get() is not record:
                    _notify("The trial this step came from is gone. Nothing was added. Try the step again.", type="warning", duration=10)     # PROVISIONAL words
                    return
                _add_at(record, place)
        return retry

    def _add_at(record, place: str) -> None:
        if not in_audit():
            return
        locked = _decision_reason(record)
        reason = locked or str(safe_input(input, f"trial_reason_{record.serial}", "") or "").strip()
        ok, why = can_add(reason)
        if not ok:
            _notify(why, type="warning", duration=8)
            return
        cause = end_cause(record.world, _world_now(record))
        if cause:
            _end(cause)
            return
        away = folder_away_of(user_data(), home_state.get()) if user_data is not None else None
        if away:      # item 577: the app waits for the folder and asks; nothing is added
            _notify(away, type="warning", duration=10)
            log_wait.ask(away, _again(record, place))
            return
        if refuses_changed():      # item 665: nothing is added; the trial and the typed reason stay
            return
        applied = list(committed_nodes())
        here = [n for n in record.nodes if n.get("place") == place]
        if not here:
            return                                              # a second click on a place that is written already lands here
        _harvest_notes(record)                                  # the note typed for this place reaches the click even if its tracker has not run yet
        _harvest_initials(record)                               # the step gets what stands in the initials box at the click
        note = note_drafts.get(place, "")
        moment = now_iso()                                      # D-0815: the time of "User verified" is the moment of the click
        removed = None
        if record.kind == KIND_FILTER and user_data is not None:
            try:                                                # the entities that lost all their rows at this place, read BEFORE apply empties the trial's folder (D-0688)
                removed = get_trial().removed_ids(_effect_place(record, place), entity_id_columns(recipe_raw() if recipe_raw is not None else {}))
            except Exception as exc:      # told: the record of the step says "not computed" with the cause
                logging.getLogger(__name__).warning("The lost ids of a step could not be counted", exc_info=exc)
                removed = {"column": None, "ids": None, "distinct": None, "why": clean_text(f"not computed: {exc}")}      # the record goes into a bundle: no folder of this computer
        effects = {place: e for e in record.result.effects[:1]} if _effect_place(record, place) != place else {e.place: e for e in record.result.effects}    # a step for one plot: its one effect is the place's
        state = home_state.get()
        # S7: the step was measured on the metadata the view reads now; a later metadata update applies it again and re-measures it (`metadata_update_handlers`)
        _meta_now = ((state or {}).get("data_files") or {}).get(METADATA_ID)
        meta_sha = str(_meta_now.get("sha256") or "") if _meta_now else None

        def stamped(nodes):
            return stamp_measured(stamp_added(nodes, moment, initials_text.get(), record.intended or record.places, effects, note), meta_sha)

        planned = stamped(with_applied_at([{**n, "reason": reason} for n in here], moment))     # what apply_trial gives below: the line of the log is written from it, BEFORE the step is made
        kept_words = trial_steps_refusal(planned)
        if kept_words:              # asked BEFORE the log and the apply: a reason equal to a placeholder is a matter of the reason, not of the log, and no step is made
            _notify(kept_words, type="warning", duration=10)
            return
        intended = tuple(record.intended or record.places)
        written_now = len(intended) - len(tuple(p for p in record.places if p != place))

        def log_fields():
            panel_warnings = [{"name": "same_step", "text": w} for w in panel_model(record.result, record.condition, place_name, record.kind, nodes=here, applied=applied, notes=record.notes).warnings]
            return dict(
                what_words=lambda node: f"drop the column {node['params'].get('column')}" if node.get("node_type") == "drop_column" else stage_sentence(node.get("params") or {}),
                place_words=place_name(place), initials=initials_text.get(), removed_ids=removed, place_number=(written_now, len(intended)),
                # the figures of the Try when every place it was tried at is written by this click; else computed for this place alone, on top of the steps before it
                figures=None if record.kind != KIND_FILTER else figure_field(applied, here, record.result.figures if len(here) == len(record.nodes) else None),
                reaches=[{"node": r.node, "words": place_name(r.node), "kind": r.kind, "state": r.state} for r in record.result.reaches],
                warnings=lambda node: panel_warnings + ([{"name": "join_key", "text": "this step targets a join key: tables joined to it change"}] if node.get("primary_key_warning") else []))

        def not_added(why: str) -> None:        # the line is on the disk and the step is not made: a second line says so (item 577)
            if user_data is None:
                return
            said = record_not_done(user_data(), state, recipe_id(), planned, place_words=lambda node: place_name(place), initials=initials_text.get(), not_done=NOT_ADDED, why=why, shown=clean_text)
            if not said.written:
                _notify(f"{said.message} The log holds a line for this step, which was NOT added.", type="error", duration=None)

        try:
            get_trial().check_apply(recipe_id(), applied, list(record.nodes), reason, only=here)
        except TrialRefused as exc:
            _end(None)
            _notify(f"{exc}", type="warning", duration=12)
            return
        if user_data is not None:
            logged = record_added(user_data(), state, recipe_id(), planned, **log_fields())
            if not logged.written:                              # item 577: no line, no step; the trial, the reason and the places stay as they are
                _notify(logged.message, type="warning", duration=10)
                log_wait.ask(logged.message, _again(record, place), damaged=logged.damaged)
                return
        try:
            stored = get_trial().apply_trial(recipe_id(), applied, list(record.nodes), reason, recipe_plans(), when=moment, only=here)
        except TrialRefused as exc:
            not_added(str(exc))
            _end(None)
            _notify(f"{exc}", type="warning", duration=12)
            return
        except Exception as exc:
            not_added(f"{type(exc).__name__}: {exc}")
            _end(None)
            _notify(f"The step could not be added: {exc}. Nothing was applied. Try the step again.", type="error", duration=12)
            return
        added = stamped(stored[len(applied):])
        steps = [dict(n) for n in ((state or {}).get("audit_pipeline") or [])] + added
        new_state = {**state, "audit_pipeline": steps, "audit_saves_count": int((state or {}).get("audit_saves_count", 0)) + 1}
        warning = save_session(new_state) if save_session is not None else None      # saved BEFORE the page takes the step: a refused save leaves nothing to undo
        if isinstance(warning, SaveRefused):      # item 665: written somewhere else between the check above and this save
            not_added(str(warning))
            _notify(warning, type="warning", duration=10)
            refuses_changed()                     # puts the question on the page; the step being tried is held by it
            _compute(record.kind, record.places, list(record.nodes), record.condition, _world_now(record), intended, record.reach_line, record.notes)      # the apply emptied the trial's folder
            return
        home_state.set(new_state)                               # the count is the saves of the session (the session panel reads it)
        for_one = [n for n in added if n.get("for_plot")]
        if warning:
            _notify(warning, type="warning", duration=10)
        note_drafts.pop(place, None)                            # written: the note is on the step now
        remaining_places = tuple(p for p in record.places if p != place)
        remaining = [n for n in record.nodes if n.get("place") != place]
        added_text = added_notice(place_name(place), written_now, len(intended))
        _notify(added_text, type="message", duration=8)
        if for_one:
            _follow.set((for_one[-1], recipe_id(), added_text))      # the page follows to the made place; the line that says why is written there
        if user_data is not None and logged.message:
            _notify(logged.message, type="warning", duration=10)
        if not remaining:
            _end(None)                                          # the decision is complete: the trial's folder is empty already
            if record.kind == KIND_FILTER:
                pending_filters.set([])                         # the condition was added at every place: the staged rows go (a drop leaves them: they are another step)
            reason_text.set("")
            reason_ok.set(False)
            return
        # the places still pending are tried again on the new state (the first place is audited now); the panel says so
        _compute(record.kind, remaining_places, remaining, record.condition, _world_now(record), intended, record.reach_line, record.notes)
        if trial_state.get() is not None:
            _notify(f"The trial of the {len(remaining_places)} pending {'place' if len(remaining_places) == 1 else 'places'} was recomputed on the new state: the rows below are counted after the step written at {place_name(place)}.",
                    type="message", duration=8)

    # ── The view reads another state of the session, or another session: the step being tried is held, then tried on the new state ──────────────────
    _held_again = reactive.Value(None)        # "Load the newest state" (item 665): (record, notes)
    _moving = reactive.Value(None)       # "Start a new session" (item 679): (record, notes, the recipe, the session left, the outcome seen at the click)
    outcome = new_session_outcome if new_session_outcome is not None else reactive.Value(None)

    def _tell_typed(notes, *, always: bool = False) -> None:
        """Say that the step was not tried again, with what was typed for it: it is not on the page any more (D-0050)."""
        typed = [f'reason "{reason_text.get()}"'] if reason_text.get().strip() else []
        typed += [f'note for {place_name(place)} "{text}"' for place, text in notes.items()]
        if typed or always:
            _notify(NOT_TRIED_AGAIN + (" You had typed: " + "; ".join(typed) + "." if typed else ""), type="warning", duration=None)

    def _drop_held(held) -> None:
        """The step held for a new session is for no other recipe or session: it goes, with its typed reason, and the person is told. Callers isolate."""
        _moving.set(None)
        _tell_typed(held[1], always=True)
        reason_text.set("")
        reason_ok.set(False)

    def _hold() -> Optional[tuple]:
        """(the trial, the notes typed for its places), or None when no step is being tried. `_end` empties the notes: they are copied first (D-0050)."""
        record = trial_state.get()
        if record is None or not trial_has_state(record):
            return None
        _harvest_notes(record)
        return record, dict(note_drafts)

    def _try_again(record, notes, intended) -> None:
        note_drafts.update(notes)
        if in_audit():
            _compute(record.kind, record.places, list(record.nodes), record.condition, _world_now(record), intended, record.reach_line, record.notes)
        new = trial_state.get()
        if new is None or new is record or new.result.error:      # it cannot be tried there
            _tell_typed(notes)

    @reactive.Effect(priority=10)      # before the Restore of the session handlers, which ends any trial
    @reactive.event(input.session_load_newest)      # `changed_elsewhere.LOAD_ID`
    def _hold_trial():
        held = _hold()
        if held is not None:
            _held_again.set(held)
            _end(None)

    @reactive.Effect(priority=-10)     # after the view follows the session read again
    def _try_held_again():
        held = _held_again.get()
        if held is None:
            return
        with reactive.isolate():
            _held_again.set(None)
            _try_again(held[0], held[1], held[0].intended)

    @reactive.Effect(priority=10)      # before the click starts the new session (`session_list_handlers._choice`)
    @reactive.event(lambda: safe_input(input, CHOICE_ID, None), ignore_none=True)
    def _hold_for_new_session():
        answer = safe_input(input, CHOICE_ID, None) or {}
        if not isinstance(answer, dict) or answer.get("action") != NEW or answer.get("recipe") != recipe_id():
            return
        held = _hold()
        if held is None:
            return
        _moving.set((*held, recipe_id(), str((home_state.get() or {}).get("session_id") or ""), outcome.get()))
        _end(NEW_SESSION_STARTED)

    @reactive.Effect(priority=-10)
    def _try_in_the_new_session():
        held = _moving.get()
        if held is None:
            return
        made = outcome.get()
        try:
            chosen = recipe_id()
        except Exception as exc:
            _reader_fault(exc, "trial._try_in_the_new_session", "the step held for the new session is dropped", TOLD_BY_THE_TABLE)
            chosen = None
        with reactive.isolate():
            record, notes, recipe, left, seen = held
            if chosen == recipe and made is seen:
                return                      # HOME has not tried to make the session yet
            state = home_state.get() or {}
            session_id = str(state.get("session_id") or "")
            if chosen != recipe or made[0] != recipe or not made[1] or made[1] == left or made[1] != session_id or trial_state.get() is not None:
                _drop_held(held)
                return
            _moving.set(None)
            # the new session holds no step: every place still pending is a place of a new decision
            _notify(TRIED_IN_NEW_SESSION, type="warning", duration=10)
            _try_again(record, notes, record.places)

    # ── The centre: the answer of Try, the places and what they reach ───────────────────────────────────────────────────────────────────────────────
    @output
    @render.ui
    def trial_panel_ui():
        """The answer of Try, the fold-out of the step bar (the CENTRE, D-0778): the three-state words, the condition, the rows the step removes at each place, what the places reach (information) and
        Discard. The reason and "Confirm and add" are in the right panel (`trial_entry_ui`). It reads the trial only (R4)."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space (HOME-RETURN-STATE, D-0050)
        if not in_audit():
            return ui.div()
        record = trial_state.get()
        if record is None:
            return ui.div()
        with reactive.isolate():
            already = list(committed_nodes())
        try:
            with reactive.isolate():
                graph_now = open_graph()
        except Exception as exc:
            _reader_fault(exc, "trial.trial_panel_ui", "the lines of who reads a place are missing in the trial panel")
            graph_now = None                      # the recipe cannot be drawn: the lines of who reads a place are left out (the engine's own error shows)
        entity = entity_words(recipe_raw() if recipe_raw is not None else {})
        model = panel_model(record.result, record.condition, _name, record.kind, nodes=record.nodes, applied=already, graph=graph_now, notes=record.notes, entity=entity.short())
        body = [ui.div(model.heading, class_="spv-trial-heading", role="status"), ui.div(TRY_SENTENCE, class_="spv-trial-note"), ui.div(PLACE_WARNING, class_="spv-trial-note")]
        if record.reach_line:
            body.append(ui.div(record.reach_line, class_="spv-trial-reach-line", role="note"))
        for said in model.warnings:
            body.append(ui.div(said, class_="spv-trial-note", role="alert"))
        if model.condition:
            body.append(ui.div(*[ui.div(line, class_="spv-trial-line") for line in model.condition], class_="spv-trial-condition"))
        if model.error:
            body.append(ui.div(model.error, class_="spv-trial-error"))
        else:
            body.append(ui.tags.ul(*[ui.tags.li(line, _show_button(node)) for line, node in zip(model.effects, _shown_nodes(record, model.effect_nodes))], class_="spv-trial-effects"))
            if model.readers:
                body.append(ui.div(ui.tags.b("Before you add the step: who reads this place"), ui.tags.ul(*[ui.tags.li(line) for line in model.readers]), class_="spv-trial-readers", role="note", title=entity.full_on_hover()))
            body.append(ui.div(f"Reason and \"{ADD_LABEL}\" are in the Pipeline Audit panel on the right: one place at a time.", class_="spv-trial-note"))
            body.append(ui.div(model.reach_summary, class_="spv-trial-reach"))
            if model.reach_items:
                body.append(ui.tags.details(ui.tags.summary("Show what they reach"), ui.tags.ul(*[ui.tags.li(item, _show_button(node)) for item, node in zip(model.reach_items, model.reach_nodes)], class_="spv-trial-items")))
        body.append(ui.input_action_button("trial_discard", DISCARD_LABEL, class_="btn-outline-secondary btn-sm"))
        # a `details` element: the user can fold the answer away to see the table under it; it is drawn open again by every new Try (PROVISIONAL), and as the user left it when HOME
        # comes back from another user space (`audit_folds.js` tells the app of the click)
        key = _answer_fold(record.serial)
        return ui.tags.details(ui.tags.summary(fold_summary(record.kind), class_="spv-trial-summary-line"), ui.div(*body, class_="spv-trial-body"), open="" if audit_folds.is_open(key) else None,
                               class_="spv-trial-panel", **{"data-fold": key})

    def _removal_box(record) -> list:
        """What the tried step takes away from the figures (`removal_facts`), read before "Confirm and add": each sentence, with the ids it speaks of behind a fold. Empty when there is nothing to say."""
        entity = entity_words(recipe_raw() if recipe_raw is not None else {})
        said = trial_lines(record.result.figures, record.result.no_value, entity.short(), lambda node: _name(node).removesuffix(": Figure"))
        return removal_rows(said, entity.full_on_hover())

    # ── The right panel: the counter, the reason, the initials and one button for each pending place (D-0778, D-0782) ───────────────────────────────────
    @output
    @render.ui
    def trial_entry_ui():
        """The entry of the step in the right panel: the counter (written at N of M places, the pending ones named), the ONE reason of the decision (locked as text once a place is written), the
        initials and the list of the pending places (`trial_places_ui`). Reads the trial and the committed list (isolated: a removal ends the trial anyway); the reason box is mounted here and never read
        here, the buttons' state is its own output (R4)."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space, with the box as it is now (HOME-RETURN-STATE)
        if not in_audit():
            return ui.div()
        record = trial_state.get()
        if record is None or not trial_has_state(record):
            return ui.div()
        with reactive.isolate():
            _ids, written, pending = _decision_state(record)
            locked = _decision_reason(record)
            draft = reason_text.get()
            initials = initials_text.get()
            tags = reason_tags(committed_nodes())
        intended = tuple(record.intended or record.places)
        title = "; ".join(record.condition) if record.condition else "audit step"
        body = [ui.div(counter_line(title, len(written), len(intended), [place_name(p) for p in pending]), class_="spv-trial-counter", role="status")]
        only = next((n.get("for_plot") for n in record.nodes if n.get("for_plot")), None)
        with reactive.isolate():
            only_label = display_names.plot_namer(recipe_raw() if recipe_raw is not None else {})(only) if only else None
        body.append(ui.div(acts_on_words(len(intended), only_label), class_="spv-trial-note", role="note"))      # D-1995: said at the moment of adding
        body.append(ui.div(ADD_ADVICE, class_="spv-trial-note spv-trial-advice", role="note"))      # D-0094: purpose and advice, where the step is added
        body.extend(_removal_box(record))
        with reactive.isolate():
            prepared = any("prepared" in row for row in pending_filters.get())      # the tried condition was prepared from a line under a figure
        if prepared and record.kind == KIND_FILTER:      # not the drop of a column tried while the prepared condition waits
            body.append(ui.div(RECALCULATED, class_="spv-trial-note spv-trial-recalculated"))
        if locked:
            body.append(ui.div(ui.tags.b("Reason (written at the first place, the same at every place): "), locked, class_="spv-trial-reason-locked"))
        else:
            body.append(ui.input_text(f"trial_reason_{record.serial}", REASON_LABEL, value=draft, placeholder=REASON_PLACEHOLDER, width="100%"))
            if tags:
                body.append(ui.div(f"{TAGS_LEAD} {' '.join(tags)}", class_="spv-trial-note spv-trial-tags"))
        _last_typed.setdefault(("initials", record.serial), initials)      # the box reporting the value it was drawn with is not the person typing: it may be older than what she typed during an add
        body.append(ui.div(ui.input_text(f"trial_initials_{record.serial}", INITIALS_LABEL, value=initials, width="100%"), **{"data-spv-carry": "initials"}))
        body.append(ui.output_ui("trial_places_ui"))
        if written:
            body.append(ui.div("Written already: " + ", ".join(place_name(p) for p in written) + ". Remove one with the bin of its card below.", class_="spv-trial-note"))
        pending_words = (f"Written at {len(written)} of {len(intended)} places; the others are not added" if written
                         else f"Not added yet: {len(pending)} place{'s' if len(pending) != 1 else ''} pending")      # PROVISIONAL words
        return section(audit_folds, STEP, "Step being added", ui.div(*body, class_="spv-trial-entry"), warnings=[warning(pending_words, "teal")])

    @output
    @render.ui
    def trial_places_ui():
        """One line and one button "Confirm and add" for each pending place; enabled only with a reason, and when it is not, one plain line says why (never a silent grey). An output of its own that reads
        `reason_ok` (an equality-guarded copy of "the reason is not empty"): typing redraws it only when the answer changes, and never the field the user types in (R4)."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space: the parent's one draw mounts an empty slot, and an unchanged value would never be sent to it again
        record = trial_state.get()
        if not in_audit() or not trial_has_state(record):
            return ui.div()
        with reactive.isolate():
            locked = _decision_reason(record)
        ok, why = can_add("x" if (locked or reason_ok.get()) else "")
        model = panel_model(record.result, record.condition, _name, record.kind)
        rows = []
        decision = decision_ids(record.nodes)[0]      # the same after the recompute that follows an add, another one after a new Try: a text typed during an add returns only to its own box
        for index, (line, node) in enumerate(zip(model.effects, _shown_nodes(record, model.effect_nodes))):
            rows.append(ui.tags.li(ui.div(line, class_="spv-trial-line"),
                                   ui.div(ui.input_text(f"trial_note_{index}_{record.serial}", NOTE_LABEL, value=note_drafts.get(node, ""), placeholder=NOTE_PLACEHOLDER, width="100%"),
                                          **{"data-spv-carry": f"note:{decision}:{node}"}),
                                   ui.input_action_button(f"place_add_{record.serial}_{index}", ADD_LABEL, class_="btn-primary btn-sm", disabled=not ok,
                                                          title=f"{ADD_HELP} Place: {place_name(node)}."),
                                   class_="spv-trial-place"))
        return ui.div(ui.tags.ul(*rows, class_="spv-trial-places"), ui.div(why, class_="spv-trial-note", role="status") if why else ui.span(),
                      ui.div(class_="spv-step-adding", role="status", **{"data-spv-say": ADDING}), class_="spv-trial-add")
