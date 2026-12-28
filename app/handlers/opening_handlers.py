"""
@deps
provides: function:opening_problems_view, function:loaded_text, output:opening_problems_ui, function:define_server (HOME's opening of a recipe: build, store, draw once, progress; writes the shared shown_recipe), function:opening_waits, function:opening_cover_text, function:cover_ui, constant:COVER_ID (the cover of the screen while a recipe opens, HOME-WALK A), function:ProvenDrawings
consumes: app/modules/id_check_run.py (run_id_checks: the checks of the ids and their log, at the opening; id_log_folder), app/shared/opening_build.py (build_plan, run_opening, opening_signature, progress_text), app/src/bootloader.py (data_status, available_data_analysis_recipes, data_analysis_recipe_gate_version), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe), app/shared/build.py (inputs_changed_during_build_notice, draw_plot_proof: the proof that a plot draws, BP-S8c); reader_fault (app/modules/reader_fault.py), notify (the Alerts notifier) and shown_recipe (a reactive.Value of server.py, read by recipe_gate_handlers) are handed in
consumed_by: app/handlers/home_theater.py
doc: .claude/knowledge/decision_ledger.md (D-0326, D-0343, D-0335, D-0334, D-0336, D-0327), .claude/rules/ui_implementation_contract.md#14, .claude/rules/rules_data_analysis_recipe_structure.md#11
@end_deps

HOME opens a recipe (opening-build, D-0326): the first selection, a change of recipe, a restored session, a change of the data.

One effect, no render: it builds and stores every table, draws every plot once, shows a progress line while it works, and says what it found. A recipe that cannot be
built or drawn does NOT make the recipe a bug (D-0766): it may be a problem of the data, so the recipe stays in the list, the plot (or table) and the reason are told in plain words,
and the other plots open if they can. A recipe whose data is not usable (a file missing or refused) is not opened at all: HOME says which file (`dynamic_tabs`, D-0760).
Nothing here writes from a render (`ui_implementation_contract.md` section 14): the effect writes `opening_state` with an equality guard, and the theater reads it.

Rules this file keeps:
- the tables are built here and ONLY here (`dynamic_tabs` waits for the opening of the open recipe, then reads the stored tables);
- the keys are computed once per opening (`view_keys`, HOME's calc) and handed down;
- a later opening with equal keys builds nothing, and does not draw again what was drawn in this process for the same recipe files and data (`ProvenDrawings`);
- the opening blocks the session while it works, as every build in HOME does: the progress line is sent while it runs.
"""
from __future__ import annotations

import threading

from app.handlers.recipe_gate_handlers import view_data_status
from shiny import reactive, render, ui

from app.modules.reader_fault import TOLD_BY_THE_TABLE
from app.modules.recipe_start import recipe_choice
from utils.table_keys import load_data_analysis_recipe
from app.shared.build import draw_plot_proof, inputs_changed_during_build_notice, schemas_of
from utils.errors import IngestionError
from app.modules.id_check_run import id_log_folder, run_id_checks, write_id_log
from app.shared.opening_build import build_plan, opening_signature, progress_text, run_opening


NOTICE_ID = "home_opening_problems"
PROBLEM_CUT = 600


def loaded_text(recipe_id: str) -> str:
    """PROVISIONAL words: told after the opening, only when it found nothing (demo walk 2026-12-05, findings 1 and 4: it used to be told on the choice of the recipe, before anything was built)."""
    return f"Data analysis recipe '{recipe_id}' loaded \u2014 plots are ready."


def opening_problems_view(state: dict, recipe_id):
    """The notice on the page for a recipe that opened with problems (D-0766: the notice names the plot or table and the reason and says it may be a problem of the data file; the plot shows its own
    error in its place). Empty unless the opening of THIS recipe found problems. Every problem is listed (the engine's own reason, the plan of the engine cut), in a box that scrolls. PROVISIONAL words."""
    if not recipe_id or (state or {}).get("status") != "problems" or state.get("recipe_id") != recipe_id or not state.get("problems"):
        return ui.div()
    problems = [str(p) if len(str(p)) <= PROBLEM_CUT else str(p)[:PROBLEM_CUT].rstrip() + " ..." for p in state["problems"]]
    return ui.div(
        ui.tags.strong(f"The data analysis recipe '{recipe_id}' opened with {len(problems)} problem(s)."),
        ui.p("What can be drawn is shown. A plot or a table with a problem shows its own error in its place.", class_="mb-1"),
        ui.tags.ul(*[ui.tags.li(p) for p in problems], class_="mb-1", style="max-height: 30vh; overflow-y: auto;"),
        ui.p("This may be a problem of the data file and not of the recipe: look at the data first.", class_="mb-0"),
        id=NOTICE_ID, class_="alert alert-warning m-2 p-2", role="alert", style="font-size: 0.8rem;")


class ProvenDrawings:
    """The recipes whose plots were all drawn once in this process, by signature (recipe, its files, its data): a later opening with the same signature
    does not draw them again. In memory only: a restart proves again. Thread-safe (sessions run in one process).

    PROVISIONAL (D-0335 says "every plot is drawn once as the proof that it draws" and nothing about a second opening of the same recipe and data): the memory
    exists so that a second session or a second visit does not pay the drawing of every plot again. What it cannot see is a change of the plot code, of the
    palette file or of a library between two openings of the same process; these are fixed for a process, a restart proves again."""

    def __init__(self):
        self._lock = threading.Lock()
        self._signatures: set = set()

    def has(self, signature: tuple) -> bool:
        with self._lock:
            return signature in self._signatures

    def add(self, signature: tuple) -> None:
        with self._lock:
            self._signatures.add(signature)

    def clear(self) -> None:
        with self._lock:
            self._signatures.clear()


PROVEN = ProvenDrawings()

COVER_ID = "home_opening_cover"


def opening_cover_text(recipe_id: str) -> str:
    """The sentence of the screen while a recipe is opened (HOME-WALK A, D-0334). PROVISIONAL: the words are the builder's; D-0334 asks for the progress
    line, the owner's yes of 2026-11-20 for "the recipe NAME is being opened". The progress line (tables n of N, plots n of N) is the toast it points to."""
    return (f"Opening the data analysis recipe '{recipe_id}': building its tables and drawing its plots once. "
            "This takes a while the first time; the progress is shown at the bottom of the page.")


def cover_ui(recipe_id: str):
    return ui.div(ui.tags.p(opening_cover_text(recipe_id), class_="mb-0"), id=COVER_ID, class_="alert alert-info m-3")


def opening_waits(state: dict, available, recipe_id, signature) -> bool:
    """True while the theater must wait for the opening of the open recipe: the recipe is one HOME can open and its opening has not finished for this
    signature. The ONE definition, read by the theater (`dynamic_tabs`) and by the effect, so they cannot disagree."""
    return bool(recipe_id) and recipe_id in available and (state or {}).get("signature") != signature


def empty_cell_lines(orchestrator, recipe_id: str, raw: dict, reader_fault) -> list:
    """The warnings of D-1855 for the Alerts, one per table: empty cells that stayed empty texts. A table that cannot be read says nothing here (the opening
    told it); any other fault is told once (`reader_fault`)."""
    lines = []
    for table, schema in schemas_of(raw).items():
        try:
            said = orchestrator.empty_cells_of(table, schema, recipe_id)
        except IngestionError:
            continue
        except Exception as exc:  # noqa: BLE001 - said once, never dropped
            reader_fault(exc, "empty_cells", "empty cells could not be looked for", TOLD_BY_THE_TABLE)
            continue
        if said:
            lines.append(said)
    return lines


def define_server(input, output, session, *, bootloader, orchestrator, viz_factory, safe_input, view_keys, recipe_gate_version, opening_state,
                  notify, reader_fault, proven: ProvenDrawings | None = None, shown_recipe=None, id_run_state=None, home_state=None, recipe_run_version=None):
    """Registers the effect that opens the recipe HOME shows.

    `view_keys`: HOME's calc of the keys of the open recipe (computed once per project state). `recipe_gate_version`: server.py's shared value, read by
    `active_cfg`; this effect reads it so that it runs again when the gate changed. `opening_state`: a
    `reactive.Value({})` made by the caller and read by the theater; `notify(text, type=, duration=)`: the Alerts notifier. `reader_fault`: HOME's teller of a fault of the app's own code (`app/modules/reader_fault.py`), shared with the readers so that one cause is one line. `shown_recipe`: the
    `reactive.Value` of the recipe HOME shows in this session (server.py); the effect writes the recipe it opens before it builds, so that the gate follower
    can name it on the first screen, when the selector value has not reached the server.
    `id_run_state`: the `reactive.Value` that holds what the checks of the ids found for the recipe HOME shows (read by `id_warning_handlers`, the red warning);
    this effect writes it, with an equality guard, once per opening. `home_state`: HOME's state, read by the effect that writes the log of the ids
    into the log of the session the view is on (S9: the log is per session; the session is known only after HOME's provenance sync has run). `recipe_run_version`: server.py's
    value raised when the view runs another session's copy or answers the example-data question (W4b): the opening looks again (a recipe that was waiting opens then)."""
    memory = proven if proven is not None else PROVEN

    @output
    @render.ui
    def opening_problems_ui():
        """The notice of the problems the opening found, above the theater; empty in another user space and for another recipe. Reads only (R1); mounts no control (R4)."""
        state = opening_state.get()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return ui.div()
        return opening_problems_view(state, recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe()))

    @reactive.Effect
    def _open_recipe():
        recipe_gate_version.get()
        if recipe_run_version is not None:
            recipe_run_version.get()      # W4b: after "Continue" the data of the view is usable: the waiting recipe opens now (an equal signature builds nothing)
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
            return
        if not view_data_status(bootloader, orchestrator, recipe_id).usable:      # W2: the session's copy of the template and the data this view reads (D-1002)
            return   # a file is missing or refused (D-0760): HOME says which, nothing is built or read; the data is checked again when the user chooses the recipe again (D-0768)
        try:
            keys = view_keys()
            loaded = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id))
        except Exception as exc:
            # the theater shows the error of reading the recipe or its data; nothing is opened from it. Any other fault is told, once per cause for the whole
            # session (`reader_fault`: the one teller of HOME's readers, so the same cause met by a reader is not a second line; D-0050)
            reader_fault(exc, "_open_recipe", "the recipe was not opened", TOLD_BY_THE_TABLE)
            return
        signature = opening_signature(recipe_id, keys)
        with reactive.isolate():
            if shown_recipe is not None and shown_recipe.get() != recipe_id:   # idempotent guard (section 14, R3)
                shown_recipe.set(recipe_id)
            if opening_state.get().get("signature") == signature:
                return
        # HOME-WALK A (D-0334): the opening blocks the server, and Shiny sends the outputs only at the end of the flush, so the theater would keep the
        # previous recipe on screen for the whole build. These two messages are sent at once (`immediate`): a cover that the stylesheet puts in the place of the
        # theater (and hides the Pipeline Audit panel's recipe line) and that is removed after the flush has sent the new theater.
        ui.remove_ui(f"#{COVER_ID}", immediate=True)
        ui.insert_ui(cover_ui(recipe_id), selector="#dynamic_tabs", where="beforeBegin", immediate=True)
        session.on_flushed(lambda: ui.remove_ui(f"#{COVER_ID}", immediate=True), once=True)
        status, result = "ready", None
        try:
            plan = build_plan(loaded.raw, keys)
            total = len(plan)
            already = memory.has(signature)
            with ui.Progress(min=0, max=max(total, 1)) as bar:
                def progress(tables_done, tables_total, plots_done, plots_total):
                    bar.set(tables_done + plots_done, message=progress_text(recipe_id, tables_done, tables_total, plots_done, plots_total))

                result = run_opening(
                    orchestrator, recipe_id, loaded.raw, keys, bootloader.get_app_folder("tables"),
                    draw=(lambda plot_id, table: None) if already else (lambda plot_id, table: draw_plot_proof(viz_factory, loaded.raw, plot_id, table)),
                    progress=progress, plan=plan)
        except Exception as error:   # a fault of the opening itself, not of the recipe: HOME goes on and builds as it did, and says so
            # PROVISIONAL (no ledger line states what happens when the opening itself stops): HOME goes on, builds what it shows when it is asked, and the text and the
            # duration of the toast are the builder's. The same holds for the stop of `run_opening` below (status "error").
            status = "error"
            notify(f"The opening of '{recipe_id}' stopped: {error}. HOME builds what it shows when it is asked.", type="error", duration=20)
        if result is not None:
            # PROVISIONAL: the texts and the durations (in seconds: 25 a warning, 12 a change of the inputs, 30 a refusal or a stop) of these toasts are the builder's;
            # no ledger line states them (D-0336 asks for a warning in plain words, D-0327 for a plain reason).
            for text in result.warnings:
                notify(text, type="warning", duration=25)
            for text in empty_cell_lines(orchestrator, recipe_id, loaded.raw, reader_fault):
                notify(text, type="warning", duration=25)
            for text in dict.fromkeys(result.inputs_changed):
                notify("⚠️ " + inputs_changed_during_build_notice(text), type="warning", duration=12)
            if result.stopped:
                # The machine, the store or a failure the app does not know stopped the opening: nothing is refused (it is not the recipe's fault), HOME goes on
                # and builds what it shows when asked, and the page is told in plain words. The recipe problems found before the stop are told, not acted on.
                status = "error"
                found = (f" Before it stopped, {len(result.problems)} problem(s) of the recipe were found; the first: {result.problems[0]}" if result.problems else "")
                notify(result.stopped + found, type="error", duration=30)
            elif result.problems:
                # D-0766: not a refusal of the recipe. A plot that cannot be drawn may be a problem of the data, so the recipe stays listed and the report names
                # the plot and the reason; the plots that can be drawn open as they do (the theater shows the error of one that cannot, in its own place).
                status = "problems"
                notify(f"The data analysis recipe '{recipe_id}' opened with {len(result.problems)} problem(s): {result.problems[0]}"
                       + (f" (and {len(result.problems) - 1} more)" if len(result.problems) > 1 else "")
                       + " This may be a problem of the data file and not of the recipe: look at the data first.", type="error", duration=30)
            else:
                memory.add(signature)
                if status == "ready":
                    notify(loaded_text(recipe_id), type="message", duration=5)      # after the opening and only when it found nothing (walk 2026-12-05, findings 1 and 4)
        # The three checks of the ids and their log (D-0581, D-0582): written automatically, warnings only, never a refusal and never a stop. What they found is
        # handed to the warning of HOME (`id_warning_handlers`, the red warning and its button "I have read this"); the log is in the user folder and in the export.
        # The log is per session (S9): the checks are made here, the entry is written by `_write_id_log` below when the session of this recipe and data is known.
        id_run = run_id_checks(orchestrator, recipe_id, loaded.raw, keys, bootloader.get_location("user_data"))
        if id_run_state is not None:
            with reactive.isolate():
                if (id_run_state.get() or {}).get("signature") != signature:   # idempotent guard (section 14, R3)
                    id_run_state.set({"signature": signature, "recipe_id": recipe_id, "recipe_sha256": keys.data_analysis_recipe_sha256,
                                      "data_batch_hash": keys.data_batch_hash, "folder": id_log_folder(bootloader.get_location("user_data")), "session_id": None, "run": id_run})
        opening_state.set({"signature": signature, "recipe_id": recipe_id, "status": status, "problems": list(result.problems) if result is not None else []})

    @reactive.Effect
    def _write_id_log():
        """S9: write the entry of the checks into the log of the session the view is on, as soon as HOME's provenance sync has moved the view to the session of THIS recipe and data
        (its recipe hash and data hash are the ones the checks were made on). Until then nothing is written; the state keeps `session_id` None and the warning says a click cannot be kept.
        Written once per session and state (the equality guard, section 14 R3); a new session on the same data (the old one deleted) writes again."""
        if id_run_state is None or home_state is None:
            return
        state = id_run_state.get()
        cur = home_state.get()
        sid = cur.get("session_id") or ""
        if not state or not sid or state.get("session_id") == sid:
            return
        if cur.get("data_analysis_recipe_sha256") != state["recipe_sha256"] or cur.get("data_batch_hash") != state["data_batch_hash"]:
            return      # the view is still on the session of another recipe or other data
        with reactive.isolate():
            run = write_id_log(state["run"], state["recipe_id"], state["recipe_sha256"], state["data_batch_hash"], bootloader.get_location("user_data"), sid)
            id_run_state.set({**state, "session_id": sid, "run": run})
