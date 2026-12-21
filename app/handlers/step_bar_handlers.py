"""The step bar of HOME in Audit mode: the screen of the ONE entry that creates an audit step (ledger D-0663, D-0672; built 2026-11-27, PROVISIONAL words and layout).

Two-Category Law (ADR-045): this module holds @render.* only. The words and the rules of the button are `app/modules/step_bar.py` (no Shiny); the effects of Try, Add and Discard are
`app/handlers/trial_handlers.py`; the form of a condition stays in the Filters panel (`app/handlers/filter_and_audit_handlers.py`; see "WHY THE FORM STAYS" below).

WHAT THE USER SEES (Audit mode only). A bar with the data preview, in a region labelled "Create an audit step", in the order the user meets it:
  1. what it acts on: the band `shown_band_ui`, mounted by the bar (the item shown with its tag as the lineage writes it, its state original / audited / TRIAL, "First clicked shown, N other places not shown. Select individually to show." with their names on hover);
  2. the plain switch "Step to create": Condition on rows | Drop columns (one kind at a time, D-0672);
  2b. "This step reaches" (only when two or more plots are built from the one place shown): every plot that reads this table (the default), or one plot only, and under it ONE plain sentence that says which
      place will hold the step and which plots it reaches (`app/modules/step_reach.py`); when a figure is shown, the line says so and one button shows the table the plot reads;
  3. the step being built, in words: for a condition, the staged rows (built in the Filters panel of the left column); for a drop, the columns deselected in the column chooser, named;
  4. the button Try, with the one plain line that says why it is off when it is off;
  5. the fold-out of the answer (`trial_panel_ui`: the places, the marks "User verified", the reason, "Add to audit pipeline", "Discard"); it is folded with its summary line.
In Exploration the bar does not exist (its output is empty: no region, no landmark) and the Filters panel holds the form.

WHY THE FORM STAYS IN THE FILTERS PANEL (the brief asked to try to move it; the evidence says it cannot be moved soundly in this slice). The form's inputs and outputs (`fb_col`, `fb_op`,
`filter_rows_ui`, `filter_add_row`, ...) have ids, and an id must be mounted ONCE in the page. The server-side way (the Filters panel and the bar each mount the form's slots, chosen by the mode)
was built and run on 2026-11-27: on a mode switch the browser binds the new container's outputs before it unbinds the old one's in the same flush, and Shiny reports "Duplicate output ID was found"
(`filter_rows_ui`, `filter_form_ui`, `filter_op_ui`, `fb_op`, `fb_value`, 2 each; a client error panel in dev mode, a console warning otherwise). The alternatives are a two-phase mount with an
acknowledgment from the browser, or a script that moves one set of elements between containers that three outputs redraw (`dynamic_tabs`, the left sidebar, the bar) and that must unbind and bind
them again at every redraw: neither is sound enough for one slice. So the form is mounted once, in the Filters panel, in both modes; the bar names the condition staged there in words and holds
the one button Try. `app/tests/test_step_bar_browser.py` counts the ids of the form in both modes (one each).

R1 to R4 (ui_implementation_contract.md section 14): the outputs only read; `step_bar_ui` reads the mode and nothing else (the kind switch is mounted by it and read by the two small outputs beside it,
never by itself); the visibility of the condition and of the drop part follows the switch in the browser (`app/src/www/step_bar.js`, an attribute of the bar), so typing in the form never redraws it.

# @deps
# provides: function:define_step_bar_server, output:step_bar_ui, output:step_bar_condition_ui, output:step_bar_drop_ui, output:step_bar_actions_ui, output:step_reach_ui, output:step_reach_line_ui, input:step_kind, input:step_reach, button:step_try
# consumes: app/modules/step_reach.py (the choice and the sentence), app/modules/step_bar.py, app/modules/audit_try.py (COUNTING, drops_from_selection), app/handlers/trial_handlers.py (trial_panel_ui, mounted by id)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/rules/ui_implementation_contract.md#14, .claude/knowledge/decision_ledger.md (D-0663, D-0672)
# @end_deps
"""
from __future__ import annotations

from typing import Callable, Optional

from shiny import reactive, render, ui

from app.modules.audit_try import COUNTING, KIND_FILTER, condition_lines
from app.modules import step_reach
from app.modules.reader_fault import TOLD_BY_THE_TABLE, reader_fault_for
from app.modules.step_bar import CONDITION_EDIT_HINT, CONDITION_HINT, KIND_CHOICES, KIND_LABEL, STEP_BAR_LABEL, TRY_BUTTON, drop_words, kind_of_input, try_state

FIGURE_LINE = "A figure is shown. A step is written at a table, never at a figure. {plot} reads {place}."          # PROVISIONAL
SHOW_TABLE_LABEL = "Show the table this plot reads"                                                                # PROVISIONAL


def define_step_bar_server(input, output, session, *, in_audit: Callable[[], bool], safe_input, pending_filters, shown_place: Callable[[], Optional[str]],
                           columns_at, home_visits=None, open_graph=None, recipe_raw=None, committed_nodes=None, place_name=None, open_plot=None, notification_log=None):
    """Register the outputs of the step bar.

    Parameters (kwargs):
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
            label = lambda plot: step_reach.plot_label_of(raw, plot)       # noqa: E731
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
        with reactive.isolate():        # the switch is read here only to draw it as the user left it, never to follow it (R4)
            kind = kind_of_input(safe_input(input, "step_kind", KIND_FILTER))
        return ui.div(
            ui.output_ui("shown_band_ui"),
            ui.div(
                ui.tags.span("Step:", class_="spv-stepbar-kind-label", **{"aria-hidden": "true"}),
                ui.input_radio_buttons("step_kind", label=ui.span(KIND_LABEL, class_="visually-hidden"), choices=KIND_CHOICES, selected=kind, inline=True),
                class_="spv-stepbar-kind",
            ),
            ui.div(ui.output_ui("step_bar_condition_ui"), class_="spv-stepbar-condition"),
            ui.div(ui.output_ui("step_bar_drop_ui"), class_="spv-stepbar-drop"),
            ui.output_ui("step_reach_ui"),
            ui.output_ui("step_reach_line_ui"),
            ui.output_ui("step_bar_actions_ui"),
            ui.div(COUNTING, class_="spv-try-counting", role="status"),
            ui.output_ui("trial_panel_ui"),
            class_="spv-stepbar spv-stepbar-inner",
            role="region",
            **{"aria-label": STEP_BAR_LABEL, "data-kind": kind},
        )

    @output
    @render.ui
    def step_bar_condition_ui():
        """The step being built when it is a condition, in words: the staged rows (their remove buttons and the form are in the Filters panel of the left column). Reads the staged rows only."""
        if not in_audit():
            return ui.div()
        rows = list(pending_filters.get())
        if not rows:
            return ui.div(ui.div(CONDITION_HINT, class_="spv-stepbar-line", role="status"))
        return ui.div(*[ui.div(line, class_="spv-stepbar-line") for line in condition_lines(rows)], ui.div(CONDITION_EDIT_HINT, class_="spv-stepbar-why"))

    @output
    @render.ui
    def step_bar_drop_ui():
        """The step being built when it is a column drop: the columns the column chooser does not select, named (the chooser is mounted by `home_col_selector_ui`, read here only)."""
        if not in_audit():
            return ui.div()
        place = shown_place()
        enabled, why, columns = try_state("drop", 0, place, _columns_of_shown(place), safe_input(input, "preview_col_selector", None))
        return ui.div(ui.div(drop_words(columns) if enabled else why, class_="spv-stepbar-line", role="status"))

    @output
    @render.ui
    def step_bar_actions_ui():
        """The button Try and, when it is off, the one line that says why. It reads the switch, the staged rows and the chooser's choice (all mounted elsewhere) and mounts the button only."""
        if not in_audit():
            return ui.div()
        kind = kind_of_input(safe_input(input, "step_kind", KIND_FILTER))
        place = shown_place()
        plan = _plan(_graph(), place)
        enabled, why, _columns = try_state(kind, len(pending_filters.get()), place, _columns_of_shown(place), safe_input(input, "preview_col_selector", None), plan.problem if plan else "")
        return ui.div(
            ui.input_action_button(
                "step_try", TRY_BUTTON, class_="btn-primary btn-sm spv-text-xs", disabled=not enabled,
                title="Computes what this step would do at the place shown (and the other places you chose in Path of the data): the rows or columns it removes at each place, and what is built "
                      "from them. Nothing is applied, saved or exported until you add it to the audit pipeline."),
            ui.div(why, class_="spv-stepbar-why", role="status") if why else ui.span(),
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
            options = step_reach.choices(graph, places[0], lambda plot: step_reach.plot_label_of(raw, plot), open_plot() if open_plot is not None else None)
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
                words = FIGURE_LINE.format(plot=step_reach.plot_label_of(raw, str(place)[2:]), place=(place_name or (lambda n: n))(reads))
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
