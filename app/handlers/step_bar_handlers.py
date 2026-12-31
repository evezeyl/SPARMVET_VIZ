"""The step bar of HOME in Audit mode: the centre part of the ONE entry that creates an audit step (ledger D-0663, D-0672, D-1490, D-1491; PROVISIONAL words and layout).

Two-Category Law (ADR-045): this module holds @render.* only. The words and the rules of the buttons are `app/modules/step_bar.py` (no Shiny); the effects of Try, Add and Discard are
`app/handlers/trial_handlers.py`; the form of a condition stays in the Filters panel (`app/handlers/filter_and_audit_handlers.py`; see "WHY THE FORM STAYS" below).

WHAT THE USER SEES (Audit mode only), in the order she meets it:
  - in the Filters panel on the left: the button Try of a CONDITION, to the right of "+ Add" on the same row (`step_try_ui`, mounted by `filter_controls_ui`; D-1490), and under the row the one plain
    line that says why it is off when it is off (`step_try_why_ui`);
  - in the centre, a region labelled "Create an audit step" with the data preview:
    1. what it acts on: the band `shown_band_ui` (the item shown with its tag as the lineage writes it, its state original / audited / TRIAL, "First clicked shown, N other places not shown.");
    2. "This step reaches" (only when two or more plots are built from the one place shown): every plot that reads this table (the default), or one plot only;
    3. ONE quiet information line (`.spv-stepbar-info`, D-1491): the step being built in words (the staged condition, or the columns of the column drop), and the one plain sentence that says
       which place will hold the step and which plots it reaches (`app/modules/step_reach.py`); when a figure is shown, the line says so and one button shows the table the plot reads;
    4. the column drop's own button Try, beside the table (`step_bar_drop_actions_ui`; D-1490), with the line that says why it is off;
    5. the fold-out of the answer (`trial_panel_ui`: the places, "Discard"); it is folded with its summary line. The reason and "Confirm and add" are in the
       right panel (`trial_entry_ui`, D-1491).
There is no switch between the kinds of step any more: the button that is pressed names the kind (a condition: Try in the Filters panel; a column drop: Try beside the table), one at a time (D-0672).
In Exploration the bar does not exist (its output is empty: no region, no landmark) and the Filters panel holds the form and its Apply.

WHY THE FORM STAYS IN THE FILTERS PANEL (the brief asked to try to move it; the evidence says it cannot be moved soundly in this slice). The form's inputs and outputs (`fb_col`, `fb_op`,
`filter_rows_ui`, `filter_add_row`, ...) have ids, and an id must be mounted ONCE in the page. The server-side way (the Filters panel and the bar each mount the form's slots, chosen by the mode)
was built and run on 2026-11-27: on a mode switch the browser binds the new container's outputs before it unbinds the old one's in the same flush, and Shiny reports "Duplicate output ID was found"
(`filter_rows_ui`, `filter_form_ui`, `filter_op_ui`, `fb_op`, `fb_value`, 2 each; a client error panel in dev mode, a console warning otherwise). So the form is mounted once, in the Filters
panel, in both modes; the bar names the condition staged there in words. `app/tests/test_step_bar_browser.py` counts the ids of the form in both modes (one each).

R1 to R4 (ui_implementation_contract.md section 14): the outputs only read; `step_bar_ui` reads the mode and nothing else (the buttons are mounted by their own small outputs, which read the
staged rows, the chooser and the place shown and mount the button only, never an input they depend on).

# @deps
# provides: function:define_step_bar_server, output:step_bar_ui, output:step_bar_condition_ui, output:step_bar_drop_ui, output:step_bar_drop_actions_ui, output:step_try_ui, output:step_try_why_ui, output:step_reach_ui, output:step_reach_line_ui, input:step_reach, button:step_try, button:step_try_drop
# consumes: app/modules/step_reach.py (the choice and the sentence), libs/utils/src/utils/display_names.py (plot_namer), app/modules/step_bar.py, app/modules/audit_try.py (COUNTING, COUNTING_DROP, drops_from_selection), app/handlers/trial_handlers.py (trial_panel_ui, mounted by id)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/rules/ui_implementation_contract.md#14, .claude/knowledge/decision_ledger.md (D-0663, D-0672)
# @end_deps
"""
from __future__ import annotations

from typing import Callable, Optional

from shiny import reactive, render, ui

from app.modules.audit_try import COUNTING, COUNTING_DROP, KIND_DROP, KIND_FILTER, condition_lines
from app.modules import step_reach
from utils import display_names
from app.modules.reader_fault import TOLD_BY_THE_TABLE, reader_fault_for
from app.modules.step_bar import CONDITION_EDIT_HINT, CONDITION_HINT, STEP_BAR_LABEL, TRY_BUTTON, drop_words, try_state

FIGURE_LINE = "A figure is shown. A step is written at a table, never at a figure. {plot} reads {place}."          # PROVISIONAL
SHOW_TABLE_LABEL = "Show the table this plot reads"                                                                # PROVISIONAL
TRY_DROP_BUTTON = f"{TRY_BUTTON} the column drop"                                                                   # PROVISIONAL (D-1490: the drop keeps its own Try beside the table)


def define_step_bar_server(input, output, session, *, rows_shown: Callable[[], bool] = lambda: False, in_audit: Callable[[], bool], safe_input, pending_filters, shown_place: Callable[[], Optional[str]],
                           columns_at, home_visits=None, open_graph=None, recipe_raw=None, committed_nodes=None, place_name=None, open_plot=None, notification_log=None):
    """Register the outputs of the step bar.

    Parameters (kwargs):
      rows_shown()     True while the data panel holds the rows of a figure ("Show these rows"): no column drop is offered then
      in_audit()       True in Audit mode (the one function of HOME)
      safe_input       the HOME helper that reads an input with a default
      pending_filters  reactive.Value[list]: the staged rows (the condition); read by the button's state only
      shown_place()    the place shown (the open plot's node when nothing was shown), or None
      columns_at(p)    the names and types of the table present at place `p` in the AUDITED state, or None
      home_visits()    the number of returns of HOME from another user space: the bar is drawn again at a return, with the switch as the user left it (HOME-RETURN-STATE)
      open_graph(), recipe_raw(), committed_nodes(), place_name(node), open_plot()   the graph and the text of the open recipe, the applied steps, the name of a place as the lineage writes it and the
                       plot open: for the choice "This step reaches" and its sentence; without them the choice is not offered
    """

    _reader_fault = reader_fault_for(session, notification_log)      # a reader answers "nothing" for a recipe that cannot be opened; any other fault is told (D-0050)

    def _graph():
        try:
            return open_graph() if open_graph is not None else None
        except Exception as exc:
            _reader_fault(exc, "step_bar._graph", "the step bar cannot read the recipe graph")
            return None

    def _places(place: Optional[str]) -> tuple:
        return step_reach.places_of_trial(place, step_reach.chosen_of(safe_input(input, "lineage_chosen", [])))

    def _reach_value(graph, places) -> str:
        """The choice that counts: the control's value when it is on the page, else every reader (a control that left the page keeps its last value in the browser)."""
        return step_reach.effective_choice(graph, places, safe_input(input, "step_reach", step_reach.ALL))

    def _plan(graph, place: Optional[str]):
        """The plan of the choice at the place shown (None when it cannot be told: no graph, no place, the recipe cannot be read)."""
        if graph is None or not place or recipe_raw is None or str(place).startswith("P:"):
            return None
        places = _places(place)
        try:
            raw = step_reach.recipe_after(recipe_raw(), committed_nodes() if committed_nodes is not None else [])
            value = _reach_value(graph, places)
            problem = step_reach.choice_problem(graph, places, value)
            label = display_names.plot_namer(raw)
            name = place_name or (lambda node: node)
            if problem:
                return step_reach.ReachPlan(problem, step_reach.plot_of_choice(value), "", problem)
            return step_reach.plan_for(raw, graph, places[0], value, label, name)
        except Exception as exc:
            _reader_fault(exc, "step_bar._plan", "the sentence of where the step is written is missing")
            return None

    def _columns_of_shown(place: Optional[str]) -> list:
        """The names of the columns of the table shown (the audited one: a column an applied step dropped is not in it); empty when there is none."""
        if not place:
            return []
        try:
            return [name for name, _ in (columns_at(place) or ())]
        except Exception as exc:
            _reader_fault(exc, "step_bar._columns_of_shown", "the columns of the table shown are not listed", TOLD_BY_THE_TABLE)
            return []

    @output
    @render.ui
    def step_bar_ui():
        """The inside of the bar. Reads the mode and nothing else, so it is drawn when the mode changes and never while the user types or chooses (R4)."""
        if not in_audit():
            return ui.div()
        if home_visits is not None:
            home_visits()
        return ui.div(
            ui.output_ui("shown_band_ui"),
            ui.output_ui("step_reach_ui"),
            ui.div(
                ui.div(ui.output_ui("step_bar_condition_ui"), class_="spv-stepbar-condition"),
                ui.div(ui.output_ui("step_bar_drop_ui"), class_="spv-stepbar-drop"),
                ui.output_ui("step_reach_line_ui"),
                class_="spv-stepbar-info", role="status",
            ),
            ui.output_ui("step_bar_drop_actions_ui"),
            *[ui.div(class_="spv-try-counting", role="status", **{"data-spv-try": button, "data-spv-say": words})      # empty until the click: a screen reader hears what is put in
              for button, words in (("step_try", COUNTING), ("step_try_drop", COUNTING_DROP))],
            ui.output_ui("trial_panel_ui"),
            class_="spv-stepbar spv-stepbar-inner",
            role="region",
            **{"aria-label": STEP_BAR_LABEL},
        )

    @output
    @render.ui
    def step_bar_condition_ui():
        """The step being built when it is a condition, in words: the staged rows (their remove buttons and the form are in the Filters panel of the left column). Reads the staged rows only."""
        if not in_audit():
            return ui.div()
        rows = list(pending_filters.get())
        if not rows:
            return ui.div(ui.div(CONDITION_HINT, class_="spv-stepbar-line"))
        return ui.div(*[ui.div(line, class_="spv-stepbar-line") for line in condition_lines(rows)], ui.div(CONDITION_EDIT_HINT, class_="spv-stepbar-line"))

    @output
    @render.ui
    def step_bar_drop_ui():
        """The step being built when it is a column drop: the columns the column chooser does not select, named (the chooser is mounted by `home_col_selector_ui`, read here only). Empty while
        nothing is deselected, so that the line says nothing about a drop nobody is building; why the drop cannot be tried is told by the line of its button."""
        if not in_audit() or rows_shown():      # as the chooser: no drop is built while the grid holds the rows of a figure
            return ui.div()
        place = shown_place()
        enabled, _why, columns = try_state(KIND_DROP, 0, place, _columns_of_shown(place), safe_input(input, "preview_col_selector", None))
        return ui.div(ui.div(drop_words(columns), class_="spv-stepbar-line")) if enabled else ui.div()

    def _try_state(kind: str):
        """(enabled, why) of the button Try of a kind, at the place shown."""
        place = shown_place()
        plan = _plan(_graph(), place)
        # The columns and the column chooser decide the drop only. The Try of a condition must not read them: the chooser is mounted again at a return to HOME and reports its value after the
        # button was drawn, which drew the button a second time (DRAWN-TWICE).
        columns, selection = (_columns_of_shown(place), safe_input(input, "preview_col_selector", None)) if kind == KIND_DROP else ((), None)
        enabled, why, _columns = try_state(kind, len(pending_filters.get()), place, columns, selection, plan.problem if plan else "")
        return enabled, why

    @output
    @render.ui
    def step_try_ui():
        """The button Try of a CONDITION, mounted in the Filters panel to the right of "+ Add" (D-1490). Audit mode only. It reads the staged rows, the place shown and the choice of the plots
        and mounts the button only."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space: the browser would replay the last draw first
        if not in_audit():
            return ui.span()
        enabled, _why = _try_state(KIND_FILTER)
        return ui.input_action_button(
            "step_try", TRY_BUTTON, class_="btn-primary btn-sm spv-text-xs", disabled=not enabled,
            title="Computes what this condition would do at the place shown (and the other places you chose in Path of the data): the rows it removes at each place, and what is built "
                  "from them. Nothing is applied, saved or exported until you add it to the audit pipeline.")

    @output
    @render.ui
    def step_try_why_ui():
        """Under the buttons of the Filters panel: the one line that says why Try is off (never a silent grey). Audit mode only."""
        if not in_audit():
            return ui.span()
        enabled, why = _try_state(KIND_FILTER)
        return ui.div(why, class_="spv-stepbar-why", role="status") if why and not enabled else ui.span()

    @output
    @render.ui
    def step_bar_drop_actions_ui():
        """The column drop's own button Try, beside the table (D-1490), and, when it is off, the one line that says why."""
        if home_visits is not None:
            home_visits()      # see step_try_ui
        if not in_audit() or rows_shown():      # it would drop from the table shown before, not from the rows the reader sees (D-1799)
            return ui.div()
        enabled, why = _try_state(KIND_DROP)
        return ui.div(
            ui.input_action_button(
                "step_try_drop", TRY_DROP_BUTTON, class_="btn-primary btn-sm spv-text-xs", disabled=not enabled,
                title="Computes what dropping the deselected columns would do at the place shown (and the other places you chose in Path of the data). Nothing is applied, saved or exported "
                      "until you add it to the audit pipeline."),
            ui.div(why, class_="spv-stepbar-why", role="status") if why and not enabled else ui.span(),
            class_="spv-stepbar-actions",
        )

    @output
    @render.ui
    def step_reach_ui():
        """The choice "This step reaches": every plot that reads the table (the default) or one plot only. Mounted only when it is offered (one place shown, two or more plots built from it). It reads the
        place shown, the places chosen, the plot open and the graph, and the control's own value ISOLATED, so choosing never draws it again (R4); it is drawn again at a return to HOME (HOME-RETURN-STATE)."""
        if not in_audit():
            return ui.div()
        if home_visits is not None:
            home_visits()
        graph = _graph()
        place = shown_place()
        places = _places(place)
        if graph is None or not places or recipe_raw is None or not step_reach.offered(graph, places):
            return ui.div()
        try:
            raw = recipe_raw()
            options = step_reach.choices(graph, places[0], display_names.plot_namer(raw), open_plot() if open_plot is not None else None)
        except Exception as exc:
            _reader_fault(exc, "step_bar.step_reach_ui", "the choice of the plots the step reaches is missing")
            return ui.div()
        with reactive.isolate():
            current = safe_input(input, "step_reach", step_reach.ALL)
        return ui.div(ui.input_select("step_reach", step_reach.CHOICE_LABEL, options, selected=current if current in options else step_reach.ALL, width="100%"), class_="spv-stepbar-reach")

    @output
    @render.ui
    def step_reach_line_ui():
        """The one sentence that says which place will hold the step and which plots it reaches, before Try (D-1456, D-1613). When a figure is shown it says that a step is never written at a figure and
        gives one button that shows the table the plot reads. Reads the choice, the place shown and the applied steps."""
        if not in_audit():
            return ui.div()
        graph = _graph()
        place = shown_place()
        if graph is None or not place:
            return ui.div()
        if str(place).startswith("P:"):
            try:
                reads = graph.plot_from(str(place)[2:])
                raw = recipe_raw() if recipe_raw is not None else {}
                words = FIGURE_LINE.format(plot=display_names.plot_namer(raw)(str(place)[2:]), place=(place_name or (lambda n: n))(reads))
            except Exception as exc:
                _reader_fault(exc, "step_bar.step_reach_line_ui", "the sentence about the figure shown is missing")
                return ui.div()
            return ui.div(ui.div(words, class_="spv-stepbar-line", role="status"),
                          ui.tags.button(SHOW_TABLE_LABEL, type="button", class_="spv-lin-show",
                                         onclick=f"Shiny.setInputValue('trial_show', {{place: {reads!r}, t: Date.now()}}, {{priority: 'event'}})"),
                          class_="spv-stepbar-reach-line")
        plan = _plan(graph, place)
        if plan is None:
            return ui.div()
        return ui.div(ui.div(step_reach.reach_sentence(plan), class_="spv-stepbar-line", role="status"), class_="spv-stepbar-reach-line")
