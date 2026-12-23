"""
The lineage panel of HOME in Audit mode (LINEAGE-VIEW-G, D-0629, D-0634, D-0627).

Two-Category Law (ADR-045): this module contains @render.* / @reactive.* only; the words and the layout are in libs/utils/src/utils/lineage_layout.py.

WHAT THE USER SEES. In Audit mode, below the header strip of HOME, a collapsible panel "Path of the data" (open when Audit mode is entered). Inside: a list of the tables and plots of the recipe by
independent graph (the reader and the text twin of every dot) and a map of dots with arrows. The user chooses the places of an audit step in either, and shows one of them. The panel is drawn once for
a recipe; hover, focus, choice, the switch "Whole recipe / Around my selection" and the keyboard are the browser's (app/src/www/lineage_view.js), so a click never draws the panel again
(ui_implementation_contract.md section 14, R4). The browser tells the server the choice (`input.lineage_chosen`); the server's reading of it is the Try of a step (`trial_handlers.py`), which writes
the step at the places chosen. FLOW-3: the panel has no button that creates a step and no form (the step is created in ONE way: show an item, stage the step, Try, reason, Add to audit pipeline,
D-0662, D-0663, D-0672); a table no plot reads is shown with "Show" like any place and its condition is built in the Filters panel.

THE MARKS. Every place that holds a committed audit step gets a text mark in the list and a mark on its dot: sent to the browser as the custom message `lineage_marks`
(an effect that reads `home_state`; the panel is not drawn again).

PROVISIONAL (the builder's choices, not decided by the owner): the title and the words of the panel; that the panel is open when it is drawn (slice 3a).

# @deps
# provides: function:define_server (lineage_handlers), output:lineage_panel_ui, effect:_send_marks, effect:_send_shown, effect:_show_place
# consumes: app/modules/audit_shown.py (request_to_show), libs/utils/src/utils/lineage_layout.py (view_data), libs/utils/src/utils/lineage_data.py (lineage_of), app/modules/audit_places.py (place_words), app/src/www/lineage_view.js
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/rules/ui_implementation_contract.md#14, .claude/knowledge/decision_ledger.md (D-0627, D-0629, D-0634)
# @end_deps
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from shiny import reactive, render, ui

from app.modules.audit_places import effective_place
from app.modules.audit_shown import request_to_show
from utils.lineage_layout import HOME_DY, view_data
from app.modules.reader_fault import reader_fault_for
from app.shared.notices import make_notifier
from app.modules.orchestrator_helpers import accordion_open
from app.modules.plan_composer import PlanComposerBug
from utils.lineage_data import Lineage, lineage_of
from utils.recipe_graph import RecipeGraphError

PANEL_TITLE = "Path of the data"   # PROVISIONAL


def _safe_json(data: Any) -> str:
    """JSON for a `<script type="application/json">` tag: the text cannot close the tag or open a comment or a script in it. Every `<` is written as the escape `\\u003c` (the JSON reads it back as `<`):
    a `why` of a recipe holding `<!--<script>` would otherwise change how the browser reads the rest of the fragment."""
    return json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")


def define_server(input, output, session, *,
                  active_cfg, in_audit, recipe_plans, home_state, safe_input,
                  notification_log=None, data_refresh_trigger=None,
                  lineage_calc=None, shown_item=None, restored_steps=None, effective_shown_place=None, open_graph=None,
                  home_visits=None):
    """Register the lineage panel and its marks.

    Parameters (kwargs):
      active_cfg()            the open recipe's config (`.raw_config` is the resolved dictionary)
      in_audit()              True in Audit mode (the one function of HOME)
      recipe_plans()          the engine's plan book of the open recipe, or None (`home_theater._recipe_plans`)
      home_state              reactive.Value of the audit steps and the rest of the HOME state
      safe_input(input, key, default)
      data_refresh_trigger    reactive.Value raised when data is imported (the plan book depends on the data files)
      lineage_calc            the reactive calc of the lineage of the open recipe, `(Lineage | None, reason)`, made in `home_theater` (the reader of the shown item uses it too);
                              without it the handler makes its own (the tests of the panel alone)
      shown_item              reactive.Value of the place shown in Audit mode (slice 3a); written here by the buttons "Show" and "Show selection"
      restored_steps          reactive.Value: the band's note of a restored session, cleared when the user shows something
      effective_shown_place() the place shown now, the open plot's node included (what the lineage marks as shown)
      open_graph()            the recipe graph of the open recipe (`utils.recipe_graph`)
    """
    _notify = make_notifier(notification_log)
    _reader_fault = reader_fault_for(session, notification_log)      # a reader answers "nothing" for a recipe that cannot be opened; any other fault is told (D-0050)

    if lineage_calc is not None:
        _lineage = lineage_calc
    else:
        @reactive.Calc
        def _lineage() -> Tuple[Optional[Lineage], str]:
            """The lineage of the open recipe, or (None, the plain reason). Follows the recipe and the data; never reads the choice or the audit steps."""
            if data_refresh_trigger is not None:
                data_refresh_trigger.get()
            raw = active_cfg().raw_config
            try:
                return lineage_of(raw, recipe_plans()), ""
            except PlanComposerBug:
                return None, "The engine's plan of the recipe could not be made (it was reported)."
            except (RecipeGraphError, KeyError, TypeError, ValueError) as exc:
                return None, f"The recipe cannot be drawn as a lineage: {exc}"

    @output
    @render.ui
    def lineage_panel_ui():
        """The container of the panel, in Audit mode only. Reads the mode and the recipe, nothing the panel itself writes (R4); the data goes to the browser as JSON."""
        if not in_audit():
            return ui.div()
        if home_visits is not None:
            home_visits()       # drawn again when HOME returns from another user space, with the panel's own state (open or folded) as the user left it (HOME-RETURN-STATE)
        with reactive.isolate():
            panel_open = accordion_open(input, "acc_lineage", "lineage_panel", True)
        found, problem = _lineage()
        if found is None:
            body = ui.div(problem, class_="text-muted spv-lin-error")
        elif not found.nodes:
            body = ui.div("The recipe has no table or plot to draw.", class_="text-muted")
        else:
            payload = view_data(found, dy=HOME_DY)
            # the places chosen are remembered by the page across a return to HOME; the recipe id is part of its key, so places chosen in recipe A are not kept for recipe B that has the same node ids
            payload["recipe_id"] = str((active_cfg().raw_config or {}).get("id") or "")
            body = ui.div(ui.div(ui.tags.script(_safe_json(payload), type="application/json"), class_="spv-lineage", id="lineage_root"))
        return ui.div(
            ui.accordion(
                ui.accordion_panel(PANEL_TITLE, body, value="lineage_panel"),
                id="acc_lineage", open=True if panel_open else [],
            ),
            class_="spv-panel overflow-visible spv-lin-panel",
        )

    def _chosen() -> List[str]:
        value = safe_input(input, "lineage_chosen", [])
        if isinstance(value, str):
            return [value]
        return [v for v in (value or []) if isinstance(v, str)]

    @reactive.Effect
    @reactive.event(input.lineage_show)
    def _show_place():
        """"Show" on a line of the chosen places, or "Show selection" (no place: the first place clicked): the place becomes the SHOWN ITEM (slice 3a, D-0655). A place that cannot be shown
        (a stale id, the metadata, a node that cannot be chosen) is told in plain words and nothing changes. Showing the place already shown changes nothing, so a condition being built
        on it is kept (D-0654)."""
        if shown_item is None or open_graph is None:
            return
        request = input.lineage_show()
        requested = request.get("place") if isinstance(request, dict) else None
        found, problem = _lineage()
        if found is None:
            _notify(problem or "The path of the data cannot be drawn, so nothing can be shown.", type="warning", duration=8)
            return
        try:
            outcome = request_to_show(requested, _chosen(), open_graph(), found)
        except Exception as exc:
            _notify(f"Nothing was shown: {exc}", type="warning", duration=8)
            return
        if outcome.place is None:
            _notify(outcome.problem, type="warning", duration=8)
            return
        if shown_item.get() != outcome.place:
            shown_item.set(outcome.place)
        if restored_steps is not None and restored_steps.get():
            restored_steps.set(0)

    @reactive.Effect
    async def _forget_the_choice():
        """The browser keeps the places chosen in the panel while HOME is away from this user space, so that they are chosen again when the panel is drawn again (HOME-RETURN-STATE). It must
        not keep them across a leave of Audit mode: this tells the page to forget them then (the panel is not on the page, so nothing else can)."""
        if not in_audit():
            await session.send_custom_message("lineage_forget", {})

    @reactive.Effect
    async def _send_shown():
        """Tell the browser which place is shown (the open plot's node when nothing was shown yet), so that the list and the map mark it with a word and not only a colour. Follows the shown item,
        the open plot and the panel's redraw (`lineage_ready`); draws nothing itself."""
        safe_input(input, "lineage_ready", None)
        if effective_shown_place is None or not in_audit():
            return
        await session.send_custom_message("lineage_shown", {"place": effective_shown_place()})

    @reactive.Effect
    async def _send_marks():
        """Tell the browser which places hold an audit step: `{place: number of steps}`, a decision counted once at a place. Follows the steps and the panel's
        redraw (`lineage_ready`); draws nothing itself."""
        safe_input(input, "lineage_ready", None)
        if home_state is None or not in_audit():
            return
        state = home_state.get()
        try:
            graph = open_graph() if open_graph is not None else None
        except Exception as exc:
            _reader_fault(exc, "lineage._send_marks", "the mark of a step written for one plot sits on the shared place, not on the place of its plot")
            graph = None
        seen: Dict[str, set] = {}
        for node in list(state.get("audit_pipeline", []) or []):
            # a step for ONE plot is marked on the place the audit made for it (the place its plot reads), never on the shared place it started from (D-1514, D-1612)
            place = effective_place(graph, node) if graph is not None else node.get("place") or ""
            if place:
                seen.setdefault(place, set()).add(node.get("id"))
        await session.send_custom_message("lineage_marks", {place: len(ids) for place, ids in seen.items()})
