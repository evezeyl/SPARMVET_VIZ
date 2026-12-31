"""app/handlers/audit_stack.py
Pipeline Audit Shiny wiring (ADR-044 / ADR-045, Phase 22-C).

Entry point:
    define_server(input, output, session, *,
                  active_cfg, active_collection_id, home_mode,
                  home_state, session_manager=None, notification_log=None,
                  bootloader=None, session_processing_issues=None)

Concern: the boxes of the tiers (the recipe's own steps, violet; the audit steps) and of the samples, folded until the user or an event opens them (items 495, 578 to 584); the audit steps that were ADDED to the audit pipeline (the cards of "My Adjustments": the place line, "User verified", the
reason, the bin) and the processing issues. FLOW-3 (2026-11-27): the panel has no staged ("pending") card, no reason box, no Apply button and no Pending badge; a step is created
in ONE way (Try, then "Confirm and add", `trial_handlers.py`), always with its reason, and the right panel only lists and removes the steps that were added (D-0662, D-0672).

Two-Category Law (ADR-045): This file contains @render.* and @reactive.*
decorators only. It MUST NOT be imported by non-Shiny contexts.
"""

from __future__ import annotations

import logging

# @deps
# provides: function:define_server (audit_stack), output:audit_nodes_header_ui, output:audit_nodes_tier3, output:processing_issues_ui, effect:_handle_delete, effect:_remember_fold, effect:_follow_audit_changes
# consumes: app/modules/audit_sections.py (the boxes and which are open), app/modules/audit_tiers.py (recipe_lines, file_audit_lines: the steps of the open file, told apart by the audit id, D-1280), app/modules/metadata_update.py (card_lines, SET_ASIDE: S7, a step applied again or set aside after a metadata update), app/modules/audit_add.py (verified_card_line: the line "User verified" of a step added with Confirm and add), app/modules/audit_shown.py (table_shown_in_panel: the right panel follows the item shown, slice 3b), app/modules/audit_places.py (nodes_reaching_node: the steps at a table shown or above it), app/modules/audit_session_save.py (save_audit_session: the session is saved after a removal), libs/utils/src/utils/display_names.py (the names of the places, shared with the lineage panel), libs/utils/src/utils/filter_words.py (value_text, no_value_words: the words of a filter step, one function), app/modules/frame_widths.py (HOME: the user space of the audit panel), app/modules/audit_places.py (plots_below: the audit steps of every tier), libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2), app/modules/session_manager.py, libs/utils/src/utils/pipeline_error.py (PipelineError), home_mode (the reactive value of app/src/server.py), libs/utils/src/utils/place_names.py (place_name: HOME's name of a place, D-1766)
# consumed_by: app/src/server.py
# doc: .claude/design/spaces/HOME.md sections 8, 11, 13, .claude/knowledge/architecture_decisions.md#ADR-044, .claude/knowledge/architecture_decisions.md#ADR-094
# @end_deps

from shiny import reactive, render, ui
from shiny.session import session_context
from shiny.types import SilentException

from utils.filter_values import HAS_VALUE
from utils.fix_text import fix_label
from utils.recipe_graph import RecipeGraphError, build_graph
from utils import display_names
from utils.filter_words import no_value_words, value_text
from utils.na_choice import na_of
from app.modules.audit_add import decisions, note_line, removal_notice, several_places_line, verified_card_line
from app.modules.metadata_update import SET_ASIDE, card_lines as metadata_card_lines, pending_keys, removal_measured_line
from app.modules.audit_log import NOT_REMOVED
from app.modules.audit_log_use import folder_away_of, record_not_done, record_removed, record_steps_reapplied
from app.modules.audit_log import AuditLog, AuditLogError, log_path
from app.modules.app_root import app_folder
from app.modules.audit_steps_table import card_removed, removed_of
from app.modules.log_wait import LogWait
from app.modules.place_samples import samples_line, samples_title
from app.modules.step_counts import BEFORE_AUDIT_STEPS, NOT_COUNTED, count_words, not_counted_line
from utils.entity_words import entity_words
from app.modules.reader_fault import TOLD_BY_THE_TABLE, reader_fault_for
from utils.timestamps import sort_key
from app.modules.audit_sections import ORPHANS, SAMPLES, AuditFolds, audit_part, recipe_part, removal_rows, section, warning
from app.modules.audit_tiers import file_audit_lines, place_name, recipe_lines, tier_counts, tier_value, tiers_of
from utils.step_for_one_plot import with_places_for_plots
from utils.place_names import place_name as shown_place
from app.modules.audit_places import effective_place, nodes_reaching_node, plots_below
from app.modules.audit_session_save import SaveRefused, save_audit_session
from app.modules.changed_elsewhere import refuse_if_changed
from app.modules.audit_shown import table_shown_in_panel
from app.shared.drawing_note import progress_bar
from app.modules.recipe_steps_block import recipe_steps_block
from app.modules import incomplete_removal
from app.modules.removal_facts import heading_warning, trial_lines

# Node type display config: (icon, label)
_NODE_META = {
    "filter_row":        ("🔍", "Row Filter"),
    "exclusion_row":     ("🚫", "Exclusion"),
    "drop_column":       ("✂️",  "Drop Column"),
}


def _named_from(raw: dict, steps: list) -> dict:
    """The recipe that names the places of `steps`: the author's, with the places the audit made for the steps of one plot (D-1766)."""
    return with_places_for_plots(raw, [n["for_plot"] for n in steps if n.get("for_plot")])


def step_words(node: dict, raw: dict | None = None) -> str:
    """A step as its card names it: the condition (or the column) and the place it was written at."""
    place = node.get("place") or ""
    where = f", written at {shown_place(raw, place)}" if raw is not None and place else (f", written at {place}" if place else "")
    what = f"Drop {_params_summary(node)}" if node.get("node_type") == "drop_column" else f"\"{_params_summary(node)}\""
    return f"{what}{where}"


def removal_refusal(removing: list, steps: list, remaining: list, check, raw: dict | None = None) -> str | None:
    """The sentence that refuses the removal of `removing` (nothing changes), or None when it may go. `check(list of steps)` returns the error that stops the audit for that list, else None. A removal is
    refused only when the steps that would remain stop working and the steps now do work; the steps that fail are named as their cards name them, one after the other (the ones that need the one
    that fails are found again without it)."""
    if check(steps) is not None:
        return None
    error = check(remaining)
    if error is None:
        return None
    blocked: list = []
    rest = list(remaining)
    while error is not None and len(blocked) < len(remaining):
        # by id AND place: a decision written at several places has one id, and only the copy that fails is named
        found = next((n for n in rest if str(n.get("id")) == str(getattr(error, "step_id", None)) and str(n.get("place")) == str(getattr(error, "place", None))), None)
        if found is None:
            break
        blocked.append(found)
        rest = [n for n in rest if n is not found]
        error = check(rest)
    names = " and ".join(step_words(n, raw) for n in blocked)
    gone = " and ".join(step_words(n, raw) for n in removing)
    if names:
        return f"The step {gone} was not removed: {names} cannot work without it. Remove {'that step' if len(blocked) == 1 else 'those steps'} first. Nothing was changed."
    return f"The step {gone} was not removed: the audit would no longer run without it ({error}). Nothing was changed."


def _delete_suffix(node: dict) -> str:
    """The suffix of the bin's input id: the decision id and the place, so that a removal is per place (D-0780, D-0782 point 6, D-0790: the other places of a decision are found by the id the app writes)."""
    return _safe_input_suffix(f"{node.get('id', '')}_{node.get('place', '')}")


def _safe_input_suffix(node_id: str) -> str:
    """Sanitize an AuditStep id for use in a Shiny input ID.

    Shiny input IDs allow only [A-Za-z0-9_]. Legacy ghost files may contain
    UUID4 strings with hyphens, so we replace any invalid char with '_'.
    Current make_audit_step() emits hex (no hyphens), so this is a no-op for
    new nodes.
    """
    return "".join(c if c.isalnum() or c == "_" else "_" for c in node_id)


UNCHECKED_ASK = ("The app could not check whether the other steps still work without this step, so it was not removed. Press the bin again to remove it anyway. Nothing was changed.")   # PROVISIONAL words
UNCHECKED_DONE = "The step was removed. The app could not check the remaining steps, so they were not checked: if a table shows an error now, the step that needed it is the one to remove."   # PROVISIONAL words
ORPHAN_LINE = ("Not applied: the place this step was written at ({place}) is not in the recipe now. While it stays the audited tables cannot be built. Remove it with the bin.")   # PROVISIONAL words

_OP_SYMBOL = {"eq": "=", "ne": "≠", "gt": ">", "ge": "≥",
              "lt": "<", "le": "≤", "in": "∈", "not_in": "∉",
              "between": "↔"}


def _format_value(val) -> str:
    """Render a filter value compactly. Lists become {a, b, c}; long strings truncate."""
    if isinstance(val, (list, tuple)):
        items = [value_text(v) for v in val]
        if len(items) <= 3:
            return "{" + ", ".join(items) + "}"
        return "{" + ", ".join(items[:3]) + f", … +{len(items)-3}}}"
    s = value_text(val)
    return s if len(s) <= 30 else s[:30] + "…"


def _params_summary(node: dict) -> str:
    text = _condition_summary(node)
    if node.get("node_type") in ("filter_row", "exclusion_row"):
        # NA-RULE-63: a step without `na` (made before the choice) always removed the rows with no value
        params = node.get("params") or {}
        text += " · " + no_value_words(na_of(params), str(params.get("column", "?")))
    return text


def _condition_summary(node: dict) -> str:
    p = node.get("params", {})
    nt = node.get("node_type", "")
    if nt == "filter_row":
        col = p.get("column", "?")
        op_raw = p.get("op", "eq")
        if op_raw == HAS_VALUE:
            return f"{col} has a value"
        op = _OP_SYMBOL.get(op_raw, op_raw)
        val = p.get("value", "")
        # 'between' renders with explicit brackets: [ or ( at the lower end, ] or ) at the upper end;
        # a square bracket means the end is included (closed both, left or right, ADR-104 point 8).
        if op_raw == "between" and isinstance(val, (list, tuple)) and len(val) == 2:
            closed = p.get("closed", "both")
            lb = "[" if closed in ("both", "left") else "("
            rb = "]" if closed in ("both", "right") else ")"
            return f"{col} ∈ {lb}{value_text(val[0])}, {value_text(val[1])}{rb}"
        return f"{col} {op} {_format_value(val)}"
    if nt == "exclusion_row":
        col = p.get("column", "?")
        return f"{col} = {_format_value(p.get('value', ''))}"
    if nt == "drop_column":
        return str(p.get("column", ""))
    return str(p)[:40]


def _reaches_no_plot(node: dict, reach_of: dict, place: str = "") -> bool:
    """True for an audit step written at a place that no plot is built from: the place is known to the graph and its plots list is empty. `place`: where the step is written (a step for one plot: the
    place made for it); the node's own place when not given."""
    place = place or node.get("place") or ""
    return bool(place) and place in reach_of and not reach_of[place]


def _place_banner(place: str, reach_of: dict, raw: dict, graph=None, folds: AuditFolds | None = None, key: str = ""):
    """The line of every step card that says at which table or plot, and tier, the step was written (the owner did not see it for a step on a plot, 2026-11-26; she meant the way the
    recipe's own steps are listed under their tier). Always shown, for a pending and a committed step: "Written at T1: ResFinder" (HOME's name of a place, `utils.place_names`, D-1766), and
    under it, for a table, how many plots are built from there, their names behind a fold `key` (or that no figure changes). PROVISIONAL words."""
    if not place:
        return ui.div(ui.div("Written at: no place is recorded in this step.", class_="spv-audit-place spv-audit-place-missing"))
    head = ui.div("Written at ", ui.tags.b(shown_place(raw, place, graph)), class_="spv-audit-place")
    if not reach_of.get(place):
        return ui.div(head, ui.div("No plot is built from there, so no figure changes. The table changes, and its audited file is in the export (made in Audit mode).", class_="spv-text-xxs text-muted"))
    n = len(reach_of[place])
    names = display_names.shown_names(raw)      # the names of the box "Samples": the plot's `ui_label` (D-0409), two equal ones told apart by the id
    plots = ", ".join(display_names.shown_name(names, display_names.PLOT, p) for p in reach_of[place])
    return ui.div(head, ui.tags.details(
        ui.tags.summary(f"{n} plot{'s are' if n != 1 else ' is'} built from there", class_="spv-sec-head spv-reach-head"),
        ui.div(f"{plots}.", class_="spv-text-xxs text-muted"),
        class_="spv-reach", open="" if folds is not None and folds.is_open(key) else None, **{"data-fold": key}))


def _place_warnings(nodes: list, partial: dict) -> list:
    """What the titles of one box of audit steps must still say while folded (`nodes`: the steps of its cards; `partial`: decision id to True when it is written at some places only)."""
    out = []
    if any(n.get("primary_key_warning") for n in nodes):
        out.append(warning("An audit step acts on the primary key"))
    aside = sum(1 for n in nodes if n.get(SET_ASIDE))
    if aside:
        out.append(warning(f"{aside} audit step{'s' if aside != 1 else ''} set aside: not applied", "red"))
    some = sum(1 for n in nodes if partial.get(str(n.get("id"))))
    if some:
        out.append(warning(f"{some} audit step{'s' if some != 1 else ''} written at some places only", "teal"))
    return out


def _tier_boxes(folds: AuditFolds, raw: dict, graph, places, cards_by_place: dict, warns_by_place: dict, file_raw: dict | None = None, counts_of=None):
    """The boxes of the right panel of Audit mode, one for each place of the item shown (`audit_tiers.tiers_of`: the tier 1 of its table, the named T2 and named T3 on its path), each with the
    two parts "Recipe steps" (the recipe's own, violet) and "Audit steps" (the cards, each with its place and its bin) (D-0779; items 578, 637). A step written at a place that is not on the path
    (a table a join reads) gets a box of its own after them. `file_raw`: the recipe file as it was opened, where the audit steps the FILE holds are read (the shape of Audit mode `raw` holds the
    session's audit steps too, and they are the cards, not the file's)."""
    shown = tuple(places) + tuple(p for p in cards_by_place if p not in places and cards_by_place[p] and graph.has_node(p))
    if not shown:
        return ui.span()
    boxes = []
    for place in shown:
        key = tier_value(place)
        lines = recipe_lines(raw, place)
        cards = cards_by_place.get(place, [])
        in_file = file_audit_lines(raw if file_raw is None else file_raw, place)      # audit steps the open file holds (an audit recipe of an export): listed as audit steps, not as the recipe's own
        recipe_body = recipe_steps_block(folds, recipe_part(key), raw, place, None if counts_of is None else counts_of(place, key),
                                         counts_note=BEFORE_AUDIT_STEPS if cards or in_file else "", counts_hover=entity_words(raw if file_raw is None else file_raw).full_on_hover())
        audit_body = [ui.div(line, class_="audit-node-tier3") for line in in_file] + list(cards) or [ui.div("No audit step here yet.", class_="text-muted spv-text-sm")]
        warns = warns_by_place.get(place, [])
        boxes.append(section(folds, key, place_name(graph, raw, place),
                             section(folds, recipe_part(key), "Recipe steps", recipe_body, level=2, count=len(lines)),
                             section(folds, audit_part(key), "Audit steps", *audit_body, level=2, count=len(cards) + len(in_file), warnings=warns),
                             sub=tier_counts(len(lines), len(cards) + len(in_file)), warnings=warns))
    return ui.div(*boxes, id="audit_tier_boxes", class_="spv-audit-tiers")


def define_server(input, output, session, *,
                  active_cfg, active_collection_id, home_mode,
                  home_state, session_manager=None,
                  notification_log=None, bootloader=None,
                  session_processing_issues=None, audit_initials=None, open_recipe=None, audit_folds=None,
                  log_wait=None):
    """Register all Pipeline Audit reactive handlers. `open_recipe`: the handle HOME publishes (`{"graph": function, "raw": function}`), the graph and the recipe of the places of the open mode: in
    Audit mode they hold the places the audit made for steps for one plot (D-1514, D-1612), so that the card of such a step is listed at its place.
    `open_recipe["check"](steps)`: HOME's check of a list of audit steps, the copy built and every audited table read (D-0817); it returns the error that stops it, else None. The bin asks it BEFORE a
    step is removed. `audit_folds`: which boxes of the panel are open (`audit_sections`), the page's own."""
    log_wait = log_wait if log_wait is not None else LogWait()
    folds = audit_folds if audit_folds is not None else AuditFolds()
    check_audit_steps = lambda steps: open_recipe["check"](steps)      # noqa: E731 (read when asked: HOME fills the handle after this function ran)
    from app.shared.notices import make_notifier
    _notify = make_notifier(notification_log)

    def refuses_changed() -> bool:
        return refuse_if_changed(session_manager, (home_state.get() or {}).get("session_id") or "")
    _reader_fault = reader_fault_for(session, notification_log, session_processing_issues)      # a reader answers "nothing" for a recipe that cannot be opened; any other fault is told (D-0050)
    _ghost_save_enabled = (
        bootloader.get_automation_setting("ghost_save", "enabled")
        if bootloader is not None else True
    )

    _graph_memo: dict = {}

    # The counts beside the headed groups of recipe steps (item 579) are taken only for a place whose box and recipe part are open. A draw notes the places it left uncounted; when the user opens
    # one, the panel is drawn once more (the folds are kept by `folds`).
    _uncounted: set = set()
    _counts_asked = reactive.Value(0)

    def _counts_of(place: str, key: str):
        def ask(groups):
            if not open_recipe or not open_recipe.get("step_counts") or not any(g.heading for g in groups):
                return {}
            if not (folds.is_open(key) and folds.is_open(recipe_part(key))):
                _uncounted.add((key, recipe_part(key)))
                return {}
            _uncounted.discard((key, recipe_part(key)))
            try:
                counted, has_ids, fault = open_recipe["step_counts"](place, groups)
            except SilentException:
                raise
            except Exception as exc:      # any fault: the counts are said as not counted and the fault is told just below
                counted, has_ids, fault = {}, False, exc
            if fault is not None:
                graph = _graph_of_open_recipe()
                name = place if graph is None else place_name(graph, _raw_of_open_recipe(), place)
                _reader_fault(fault, "audit_stack.step_counts", "the counts beside the recipe steps are not given", TOLD_BY_THE_TABLE,
                              expected_line=not_counted_line(name))
            entity = entity_words(active_cfg().raw_config).short()
            return {g.start: count_words(counted[g.start], entity, has_ids) if g.start in counted else NOT_COUNTED for g in groups if g.heading}
        return ask

    _open_place_lists: set = set()      # the "All places" lists of the incomplete-removal note that the user has open, by recipe

    @reactive.effect
    @reactive.event(input.audit_incomplete_open)
    def _remember_open_place_list():
        told = input.audit_incomplete_open()
        if isinstance(told, dict) and told.get("key"):      # the value comes from the page: anything else says nothing
            (_open_place_lists.add if told.get("open") else _open_place_lists.discard)(told["key"])

    @reactive.effect
    @reactive.event(input.audit_fold)
    def _remember_fold():
        """The user's fold or unfold of a box (a real click or key press, `audit_folds.js`); only kept, nothing is drawn again (R4)."""
        told = input.audit_fold()
        if isinstance(told, dict) and told.get("key"):
            folds.set(str(told["key"]), bool(told.get("open")))
            if any(told["key"] in pair and all(folds.is_open(k) for k in pair) for pair in _uncounted):
                _uncounted.clear()
                with reactive.isolate():
                    _counts_asked.set(_counts_asked.get() + 1)

    @reactive.effect(priority=10)      # before the outputs: they draw the boxes as this leaves them
    def _follow_audit_changes():
        """A box opens on the event that changed it (a step added, set aside, removed, restored), and another recipe or main data starts folded. Never a redraw, never a change of the table shown."""
        state = home_state.get()
        scope = (str(state.get("session_id") or ""), str((active_cfg().raw_config or {}).get("id") or ""), str(state.get("data_batch_hash") or ""))
        folds.follow(scope, state.get("audit_pipeline") or [])

    def _graph_of_open_recipe():
        """The recipe graph of the open recipe, kept while the recipe is the same object; None when it cannot be drawn (the card then says nothing of the place's reach)."""
        if open_recipe and open_recipe.get("graph"):
            try:
                return open_recipe["graph"]()
            except Exception as exc:
                _reader_fault(exc, "audit_stack._graph_of_open_recipe", "the cards of the audit steps do not say which plots the place reaches")
                return None
        raw = active_cfg().raw_config
        if _graph_memo.get("raw") is not raw:
            try:
                _graph_memo.clear()
                _graph_memo.update(raw=raw, graph=build_graph(raw))
            except RecipeGraphError:
                _graph_memo.update(raw=raw, graph=None)
        return _graph_memo.get("graph")

    def _raw_of_open_recipe():
        """The recipe the places of the open mode are named from (`open_recipe["raw"]`, else the open recipe's own)."""
        if open_recipe and open_recipe.get("raw"):
            try:
                return open_recipe["raw"]()
            except Exception as exc:
                _reader_fault(exc, "audit_stack._raw_of_open_recipe", "the places the audit made are missing in the names of the cards")
        return active_cfg().raw_config

    def _active_target_ds() -> str:
        """Return the table of the item shown: the table the place shown belongs to, else the table the open plot reads (its `from:`).

        Falls back to active_collection_id() (first data analysis recipe collection) when
        no table can be named — so the audit panel always shows something rather than going blank.
        """
        state = home_state.get()
        graph = _graph_of_open_recipe()
        table_place = table_shown_in_panel(state.get("audit_shown_place"))
        if table_place and graph is not None and graph.has_node(table_place):
            # Audit mode, a place is shown (slice 3b): the panel is about the table that place belongs to, and no plot is open
            return graph.node(table_place).table
        subtab = state.get("active_plot_subtab") or ""
        p_id = subtab.removeprefix("subtab_") if subtab else None
        if p_id and graph is not None and graph.has_node(f"P:{p_id}"):
            return graph.plot_table(p_id)
        return active_collection_id()

    # ------------------------------------------------------------------
    # audit_nodes_header_ui — Data analysis recipe + Collection context line
    # ------------------------------------------------------------------

    @output
    @render.ui
    def audit_nodes_header_ui():
        cfg = active_cfg()
        if not cfg.raw_config:
            return ui.div()      # no usable recipe on data: the line would say "None" and a collection that is not there (walk 2026-12-05, finding 5)
        collection_id = _active_target_ds()
        return ui.div(
            ui.div(f"Data analysis recipe: {cfg.raw_config.get('id')}"),
            ui.div(f"Collection: {collection_id}"),
            class_="spv-audit-context mb-1",
        )

    # ------------------------------------------------------------------
    # audit_nodes_tier3 — the audit steps that were added (My Adjustments)
    # ------------------------------------------------------------------

    @output
    @render.ui
    def audit_nodes_tier3():
        _counts_asked()      # drawn again when a place with uncounted groups is opened
        home_visits = (open_recipe or {}).get("home_visits")
        if home_visits:
            home_visits()      # drawn again when HOME returns from another user space, with the boxes as they are now (HOME-RETURN-STATE)
        if not active_cfg().raw_config:
            return ui.div()      # no usable recipe on data (the session was deleted, or a file is missing): the plot kept in the state is not open, so no steps are listed for it
        # The cards are drawn again each time the mode returns to Audit. This read is the only reason for the dependency. The user space is not read: a draw made when HOME is left would be
        # replayed, old, on the return.
        home_mode.get()
        state = home_state.get()
        # The steps this plot is built from, at any tier: written at its own tier 3 or at a table it is built from (the audit copy runs them all in one order).
        # One step is one card here; a decision written at several places has one node per place and the card of this item is its node (the place line says which).
        active_subtab = state.get("active_plot_subtab") or ""
        steps = state.get("audit_pipeline", []) or []
        open_plot = active_subtab.removeprefix("subtab_")
        table_place = table_shown_in_panel(state.get("audit_shown_place"))
        reach_of: dict[str, list[str]] = {}
        graph = _graph_of_open_recipe()

        def _where(node: dict) -> str:
            """The place the step is written at: for a step for one plot the place the audit made for it, not the shared place it started from."""
            return effective_place(graph, node) if graph is not None else (node.get("place") or "")

        if graph is not None:
            for node in list(steps):
                place = _where(node)
                if place and place not in reach_of and graph.has_node(place):
                    reach_of[place] = plots_below(graph, [place])
            # a step written at a table that NO plot reads (D-0627) reaches no plot, so it belongs to none: it is listed with every plot's steps, with the words that no
            # figure changes, so that the step can be removed (PROVISIONAL: listed on every plot)
            if table_place and graph.has_node(table_place):
                # a TABLE is shown (slice 3b, D-0657; PROVISIONAL): the steps written at that table or above it on its path (`nodes_reaching_node`)
                committed_here = nodes_reaching_node(graph, steps, table_place)
            else:
                committed_here = [n for n in steps if open_plot in reach_of.get(_where(n), []) or _reaches_no_plot(n, reach_of, _where(n))]
        else:
            committed_here = []

        # A step whose place is not in the recipe (a session saved when the step that made the place was removed, an imported session): it is listed whatever is shown, so that it can be removed (D-0102:
        # a step the app cannot apply is refused, the audited tables wait for it to go)
        orphans = [n for n in steps if graph is not None and (not _where(n) or not graph.has_node(_where(n)))]
        orphan_ids = {id(n) for n in orphans}
        committed_here = list(committed_here) + [n for n in orphans if n not in committed_here]
        all_nodes = sorted(committed_here, key=lambda n: sort_key(n.get("created_at", "")))

        def _entity():
            """The word for what is counted, of the recipe as it runs (item 643)."""
            return entity_words(active_cfg().raw_config)

        def _samples():
            """The counts of samples before and after for the table shown (D-1650), or None: no table shown, no entity id column, or the tables cannot be read (the fault is told, never a made-up number)."""
            if not table_place or not open_recipe or not open_recipe.get("samples"):
                return None
            try:
                return open_recipe["samples"](table_place)
            except Exception as exc:
                _reader_fault(exc, "audit_stack.samples", f"the count of {_entity().plural} at the table shown is not given", TOLD_BY_THE_TABLE)
                return None

        _log: list = []      # the audit log of the session, read once in this draw: (records, "") or ([], why it cannot be read)

        def _removed_names(node: dict):
            """The names of the entities this step removed at its place (D-2064), behind a fold: the reading of `audit_steps.yaml` and the report (`removed_of`). Nothing for a step that removes
            no row by its kind (a column drop, a seed) and for a step that is set aside (it removes nothing now)."""
            if node.get("node_type") not in incomplete_removal.ROW_STEP_TYPES or node.get(SET_ASIDE):
                return ui.span()
            entity = _entity().short()
            if not _log:
                session_id = str((state or {}).get("session_id") or "")
                try:
                    records = []
                    if session_id and bootloader is not None:
                        records = AuditLog(log_path(app_folder(bootloader.get_location("user_data"), "audit_logs"), session_id)).read()
                    _log.append((records, ""))
                except (AuditLogError, OSError) as exc:      # told: the card says it in place of the names
                    logging.getLogger(__name__).warning("The names a step removed cannot be read from the audit log", exc_info=exc)
                    _log.append(([], "the app could not read the audit log"))
            records, unread = _log[0]
            removed = removed_of(node, records, entity)
            if unread and removed["removed_ids"] is None:
                removed = {**removed, "names_why": unread}
            line, names = card_removed(removed, entity)
            if not names:
                return ui.div(line, class_="spv-audit-removed")
            return ui.tags.details(ui.tags.summary(line), names, class_="spv-trial-removal-ids spv-audit-removed", title=_entity().full_on_hover())

        def _figure(figure):
            """The name of a figure as a button: a click shows that figure, the same request as "Show" on its line in "Path of the data"."""
            return ui.tags.button(figure.name, type="button", class_="spv-audit-figure", title=f"Show {figure.name}", **{"data-place": f"P:{figure.plot}",
                                  "onclick": "Shiny.setInputValue('lineage_show', {place: this.dataset.place, t: Date.now()}, {priority: 'event'})"})

        def _incomplete(here: bool):
            """(the note on removed samples, its element), ("", None) when there is none. The note "incomplete removal" under the counts line (questions 322, 367, 368 and 412, D-1650): for each committed row condition, the figures that still hold rows it removes and where to
            act, or that no checked figure does; ids that look like a removed one remain. The note informs and blocks nothing. The full list is a native `details` element (keyboard reachable); whether the user has it
            open is told by the page (`audit_incomplete_open`) and read isolated, so it stays as the user left it when the panel is drawn again. The fault of a reader is told and no sentence is made up."""
            if not open_recipe or not open_recipe.get("incomplete"):      # also while a figure is shown: a click on a figure named in the note must not remove the note
                return None, None
            try:
                note = open_recipe["incomplete"](table_place, here)
            except Exception as exc:
                _reader_fault(exc, "audit_stack.incomplete", "the check for an incomplete removal is not given", TOLD_BY_THE_TABLE)
                return None, None
            if not note:
                return None, None
            line = lambda text: ui.div(text, class_="spv-text-sm spv-audit-incomplete", role="status")
            full = ui.span()
            if note.listed:
                key = str(active_cfg().raw_config.get("id") or "")      # the list is the same on every table of the recipe
                full = ui.tags.details(
                    ui.tags.summary("All places"),
                    *[ui.div(ui.div(head, class_="spv-audit-places-head"), ui.tags.ul(*[ui.tags.li(_figure(item), item.tail) if isinstance(item, incomplete_removal.Figure) else ui.tags.li(item) for item in items]))
                      for head, items in note.listed],
                    class_="spv-audit-places", open="" if key in _open_place_lists else None,
                    **{"data-key": key, "ontoggle": "Shiny.setInputValue('audit_incomplete_open', {key: this.dataset.key, open: this.open, at: Date.now()}, {priority: 'event'})"})
            def box(block):
                parts = [ui.div(block.title, class_="spv-audit-incomplete-title")] if block.title else []
                for part in block.parts:
                    parts.append(ui.div(
                        ui.div(part.head, class_="spv-audit-incomplete-head") if part.head and not part.places else None,
                        *[ui.div(t) for t in part.lines],
                        ui.div(ui.span(part.head, class_="spv-audit-incomplete-head"), " " + part.places_line()) if part.places else None,
                        *[ui.div(_figure(f), part.rest() if i == len(part.figures) - 1 else "") for i, f in enumerate(part.figures)],
                        *[ui.div(t) for t in part.after],
                        class_="spv-audit-incomplete-part"))
                return ui.div(*parts, class_="spv-text-sm spv-audit-incomplete", role="status")

            return note, ui.div(*[box(b) for b in note.blocks], full, line(note.lookalikes) if note.lookalikes else ui.span(),
                                class_="spv-audit-incomplete-block", title=_entity().full_on_hover())

        def _removal():
            """What the steps in force take away from the figures, against the original recipe (items 615, 628): (the sentences, the warning of the closed box or None). A count that could not be
            made is said, never replaced by silence."""
            if not open_recipe or not open_recipe.get("removal"):
                return [], None
            facts, why = open_recipe["removal"]()
            if facts is None:
                return [ui.div(f"The app could not work out what the audit steps take away from the figures: {why}", class_="spv-trial-removal", role="note")], "cannot tell what the figures no longer count"

            names = display_names.shown_names(active_cfg().raw_config)
            name = lambda node: display_names.shown_name(names, display_names.PLOT, node[2:])      # noqa: E731
            entity = _entity().short()
            return removal_rows(trial_lines(facts, (), entity, name, done=True), _entity().full_on_hover()), heading_warning(facts, entity)

        def _samples_box(here: bool):
            """The last box: the counts and the note on removed samples; its title gives the counts and, while folded, what the note warns of (item 584). Nothing when there is neither."""
            counts = _samples()
            note, note_div = _incomplete(here)
            folds.draw_samples("\n".join([line for b in note.blocks for line in b.text()] + [note.lookalikes]) if note else "")
            removal, lost = _removal()
            if counts is None and note is None and not removal:
                return ui.span()
            entity = _entity()
            shown = entity.short()
            words = [full] if (full := entity.full_on_hover()) else []      # a cut word is given whole on hover
            if counts is not None:
                words.append(samples_title(counts, entity))
            tooltip = "; ".join(words) or None
            count_line = ui.div(samples_line(counts, shown), class_="spv-text-sm spv-audit-samples", role="status", title=tooltip) if counts is not None else ui.span()
            return section(folds, SAMPLES, shown.title(), count_line, *removal, note_div, sub=f"{counts.before} before, {counts.after} after" if counts is not None else "",
                           warnings=([warning(w) for w in note.warnings] if note else []) + ([warning(lost)] if lost else []), tooltip=tooltip)      # what remains in a figure first: it asks for an action

        # The section of the audit steps, below the recipe's own steps (Inherited, Tier 2) and apart from them: its heading is always shown, with the name of the open plot, in the style of
        # the heading of a recipe tier (`#audit_sidebar h6`). The heading words "My Adjustments" are the ones the panel already used.
        # a TABLE shown (slice 3b): the heading names the table as every message does ("T1: ResFinder", D-1766); the plot's name otherwise
        if table_place:
            plot_name = shown_place(_raw_of_open_recipe(), table_place, graph)
            no_steps_text = f"No audit steps are written at {plot_name} or above it yet."
        else:
            plot_name = display_names.shown_name(display_names.shown_names(active_cfg().raw_config), display_names.PLOT, open_plot) if open_plot else "plot"
            no_steps_text = "No audit step yet"
        raw_now = _raw_of_open_recipe()
        shown_places = tiers_of(graph, table_place, open_plot)[1] if graph is not None else ()

        adj_header = ui.div(
            ui.h6(f"My Adjustments — {plot_name}", class_="m-0 spv-flex-1"),
            class_="spv-audit-card-row",
        )

        cards_by_place: dict[str, list] = {}
        orphan_cards: list = []
        nodes_by_place: dict[str, list] = {}
        partial: dict[str, bool] = {}
        seen_keys: set[tuple] = set()  # one card for each (decision, place): a decision written at several places has one card at each, and each has its own bin (D-0780, D-0782 point 6)
        coverage = {d["id"]: d for d in decisions(steps)}
        for node in reversed(all_nodes):  # newest first
            nid = node.get("id", "")
            key = (nid, node.get("place") or "")
            if nid and key in seen_keys:
                continue
            seen_keys.add(key)

            is_active = node.get("active", True)
            nt = node.get("node_type", "unknown")
            icon, label = _NODE_META.get(nt, ("❓", nt))
            summary = _params_summary(node)
            reason = (node.get("reason", "") or "").strip()
            pk_warn = bool(node.get("primary_key_warning"))

            base_style = "opacity:0.45; text-decoration:line-through;" if not is_active else ""

            pk_banner = ui.div(
                "⚠️ Primary key — Primary ID/Key alignment",
                class_="spv-badge-pk-warn",
            ) if pk_warn else ui.span()

            place = _where(node)
            if id(node) in orphan_ids:
                place_banner = ui.div(ui.div(ORPHAN_LINE.format(place=place or "none"), class_="spv-audit-place spv-audit-place-missing", role="status"))
            else:
                place_banner = _place_banner(place, reach_of, _raw_of_open_recipe(), graph, folds, f"reach:{nid}:{place}")
            # a step added with "Confirm and add" says whether its place was user verified (PROVISIONAL words)
            verified_text = verified_card_line(node)
            verified_line = ui.div(verified_text, class_="spv-audit-verified") if verified_text else ui.span()
            reason_line = ui.div(f"Reason: {reason}", class_="spv-audit-reason") if reason else ui.span()
            note_text = note_line(node)
            note_div = ui.div(note_text, class_="spv-audit-note") if note_text else ui.span()
            # S7 (D-0715, D-0987): after a metadata update the card says whether the step was applied again (its rows now and before) or is SET ASIDE (red, not applied)
            update_lines = metadata_card_lines(node)
            set_aside = bool(node.get(SET_ASIDE))
            update_div = ui.div(*[ui.div(line) for line in update_lines], class_="spv-audit-set-aside" if set_aside else "spv-audit-remeasured",
                                role="status" if set_aside else None) if update_lines else ui.span()

            id_suffix = _delete_suffix(node)
            decision = coverage.get(str(nid))
            partial_line = ui.div(f"Written at {len(decision['written'])} of {len(decision['intended'])} places of this decision; not at: "
                                  f"{', '.join(shown_place(_raw_of_open_recipe(), p, graph) for p in decision['not_written'])}.", class_="spv-audit-partial", role="status") \
                if decision and decision["partial"] else ui.span()

            several = several_places_line(decision["written"], lambda p: shown_place(_raw_of_open_recipe(), p, graph)) if decision else None
            several_div = ui.div(several, class_="spv-audit-partial", role="status") if several else ui.span()
            is_orphan = id(node) in orphan_ids
            partial[str(nid)] = bool(decision and decision["partial"])
            if is_orphan:
                folds.draw_card(node, ORPHANS)
            else:
                folds.draw_card(node, tier_value(place), audit_part(tier_value(place)))
                nodes_by_place.setdefault(place, []).append(node)
            bin_title = (several or "Remove this audit step at this place only (the other places of the decision keep it until you remove it there)")

            (orphan_cards if is_orphan else cards_by_place.setdefault(place, [])).append(
                ui.div(
                    ui.div(
                        ui.span(f"{icon} {label}", class_="fw-bold spv-text-sm"),
                        ui.input_action_button(
                            f"t3_delete_{id_suffix}", "🗑",
                            class_="btn btn-sm btn-link p-0 ms-auto text-danger",
                            title=bin_title,
                        ),
                        class_="spv-audit-header-row",
                    ),
                    pk_banner,
                    place_banner,
                    verified_line,
                    partial_line,
                    several_div,
                    ui.div(
                        summary,
                        class_="spv-text-sm mt-1",
                        style=(
                            "color:#212529; "
                            "font-family:ui-monospace,SFMono-Regular,Menlo,monospace; "
                            "background:#fff8d6; padding:2px 6px; border-radius:3px; "
                            "word-break:break-word;"
                        ),
                    ),
                    reason_line,
                    note_div,
                    update_div,
                    _removed_names(node),
                    class_="audit-node-tier3" + (" spv-audit-card-set-aside" if set_aside else ""),
                    style=base_style,
                )
            )

        orphan_block = ui.span()
        if orphan_cards:
            n = len(orphan_cards)
            orphan_block = ui.div(section(folds, ORPHANS, "Steps that cannot be placed", *orphan_cards, count=n,
                                          warnings=[warning(f"{n} audit step{'s' if n != 1 else ''} not applied: the audited tables cannot be built", "red")]), class_="spv-audit-orphans")
        warns_by_place = {p: _place_warnings(found, partial) for p, found in nodes_by_place.items()}
        return ui.div(adj_header, ui.div(no_steps_text, class_="text-muted spv-text-sm", style="padding:4px;") if not all_nodes else ui.span(), orphan_block,
                      _tier_boxes(folds, raw_now, graph, shown_places, cards_by_place, warns_by_place, active_cfg().raw_config, _counts_of),
                      _samples_box(bool(all_nodes)),      # also where no step reaches the table shown: the note does not vanish with the view (412)
                      class_="spv-audit-mine")

    # ------------------------------------------------------------------
    # Delete-step handler: removal of an added step at one place (D-0780)
    # ------------------------------------------------------------------
    # We track click counts per-node-id between effect firings; nodes whose
    # click count increased since last seen are removed at that place (the (id, place) pair, D-0790; the copies at other places stay). This is
    # idempotent — re-clicking a deleted node's ID does nothing because the
    # ID is no longer in state.

    _last_delete_clicks: dict[str, int] = {}
    _asked_unchecked: set = set()      # the removals that were refused once because the check could not run: the same removal again goes on (no dialog)

    def _remove_again(gone: set) -> None:
        """"Try again" after the log could not be written: the same removal, checked again on the steps as they are now."""
        with reactive.isolate():
            _remove(gone)

    @reactive.Effect
    def _handle_delete():
        """Permanent removal of an added step AT ONE PLACE (D-0780, D-0782 point 6: one place removed at a time; the other places of the decision keep it until the user removes it there; D-0314 and
        D-0817: no reason is asked, the session is saved)."""
        state = home_state.get()
        steps: list[dict] = list(state.get("audit_pipeline", []) or [])

        to_delete: list[dict] = []
        for node in steps:
            sid = _delete_suffix(node)
            try:
                clicks = int(getattr(input, f"t3_delete_{sid}")() or 0)
            except Exception as exc:
                _reader_fault(exc, "audit_stack._handle_delete", "a click on the bin of an audit step could not be read, so the step was not removed")
                continue
            prev = _last_delete_clicks.get(sid, 0)
            if clicks > prev:
                to_delete.append(node)
            _last_delete_clicks[sid] = clicks

        if to_delete:
            _remove({(str(n.get("id")), str(n.get("place"))) for n in to_delete})

    def _remove(gone: set) -> None:
        """Take out the steps at these (decision, place) pairs. Item 577: their lines are written in the audit log first; with no line nothing is removed and the app waits for the log."""
        state = home_state.get()
        steps: list[dict] = list(state.get("audit_pipeline", []) or [])
        to_delete = [n for n in steps if (str(n.get("id")), str(n.get("place"))) in gone]
        if not to_delete:
            return
        with reactive.isolate():
            away = folder_away_of(bootloader.get_location("user_data"), state) if bootloader is not None else None
            if away:      # item 577: the app waits for the folder and asks; nothing is removed
                _notify(away, type="warning", duration=10)
                log_wait.ask(away, lambda: _remove_again(gone))
                return
            if refuses_changed():      # item 665: the list on this page is older than the session: nothing is removed
                return

        new_steps = [n for n in steps if (str(n.get("id")), str(n.get("place"))) not in gone]
        # D-0817: the audit recipe is checked WITHOUT the step before it is gone. When the steps that would remain no longer work and they worked now, nothing is removed or saved; when they do not work now
        # either (a session saved in that state), the removal is the way out and goes on. PROVISIONAL: refuse (nothing is lost); the owner may choose "remove both together" later.
        unchecked_removal = False
        if open_recipe and open_recipe.get("check") and len(new_steps) != len(steps):
            with reactive.isolate():
                try:
                    refusal = removal_refusal(to_delete, steps, new_steps, check_audit_steps, _raw_of_open_recipe())
                except Exception:        # a check that cannot run is no verdict: the first press removes nothing; the same press again removes the step, and the notice says the rest was not checked
                    if frozenset(gone) in _asked_unchecked:
                        refusal, unchecked_removal = None, True
                    else:
                        _asked_unchecked.add(frozenset(gone))
                        refusal = UNCHECKED_ASK      # PROVISIONAL words
            if refusal:
                _notify(refusal, type="warning", duration=12)
                return
        _asked_unchecked.clear()
        logged = None
        if bootloader is not None:
            # D-0817: a removed applied step is MARKED in the audit log (a short record: who, when, which step at which place; no reason is asked, D-0684)
            with reactive.isolate():
                raw_now = active_cfg().raw_config
                named = _named_from(raw_now, steps)      # the steps as they were: the place the audit made for a removed step is still named
                logged = record_removed(bootloader.get_location("user_data"), state, str(raw_now.get("id") or ""), to_delete, place_words=lambda n: shown_place(named, n.get("place") or ""),
                                        initials=audit_initials.get() if audit_initials is not None else "", now_in_force=new_steps,
                                        figures_now=open_recipe["figures_now"](new_steps) if open_recipe and open_recipe.get("figures_now") else None)
            if not logged.written:
                with reactive.isolate():
                    _notify(logged.message, type="warning", duration=10)
                    log_wait.ask(logged.message, lambda: _remove_again(gone), damaged=logged.damaged)
                return
        waiting = None
        if open_recipe and open_recipe.get("mark_after_removal") and len(new_steps) != len(steps):
            # D-0817, D-0560: the steps the removal can reach lose their numbers and names at once; they are measured after the page shows that (`_measure_waiting`)
            with reactive.isolate():
                waiting = open_recipe["mark_after_removal"](steps, new_steps)
            if waiting is not None:
                new_steps = waiting
        if unchecked_removal:
            with reactive.isolate():
                _notify(UNCHECKED_DONE, type="warning", duration=12)
        removed_count = len(steps) - len(new_steps)
        # REMOVED-APPLIED-STEP-NOT-SAVED (D-0680): removing an applied step is a change of what the session holds, so the session is saved as an Add saves it (a Restore then no longer brings
        # the step back). A removal needs no reason (D-0314, D-0817). The count of saves moves too (AUDIT-REMOVAL-SESSION-COUNT-1): the session panel counts the saves of the session, and nothing
        # else is touched (the staged condition of the Filters panel is not cleared by a removal).
        saves = int(state.get("audit_saves_count", 0))
        will_save = session_manager is not None and _ghost_save_enabled and bool(removed_count)
        if will_save:
            saves += 1
        new_state = {**state, "audit_pipeline": new_steps, "audit_saves_count": saves}
        if will_save:
            with reactive.isolate():
                ghost_warning = save_audit_session(new_state, session_manager, notif_log=notification_log.get() if notification_log is not None else [])      # before the page changes
                if ghost_warning:
                    _notify(ghost_warning, type="warning", duration=8)
                if isinstance(ghost_warning, SaveRefused):      # item 665: written somewhere else between the check above and this save: the steps stay
                    if logged is not None:                      # the lines of the removal are on the disk: a second line says it was not done
                        said = record_not_done(bootloader.get_location("user_data"), state, str(raw_now.get("id") or ""), to_delete, place_words=lambda n: shown_place(named, n.get("place") or ""),
                                               initials=audit_initials.get() if audit_initials is not None else "", not_done=NOT_REMOVED, why=str(ghost_warning))
                        if not said.written:
                            _notify(f"{said.message} The log says a step was removed, which was NOT removed.", type="error", duration=None)
                    refuses_changed()                           # puts the question on the page
                    return
        home_state.set(new_state)
        with reactive.isolate():      # `_notify` reads and sets the notification log: the effect must not depend on it
            raw = active_cfg().raw_config
            named_from = _named_from(raw, steps)      # the steps as they were: the place the audit made for a removed step is still named
            for node in to_delete:
                _notify(removal_notice(node, new_steps, lambda p: shown_place(named_from, p)), type="message", duration=6)
            if logged is not None and logged.message:
                _notify(logged.message, type="warning", duration=10)

    # ------------------------------------------------------------------
    # The steps that wait after a removal (D-0817, D-0560)
    # ------------------------------------------------------------------
    _queued = [False]
    _tried: list = [None]      # the list of steps the last pass was made on: one pass per list, so that a pass that cannot write its result is not repeated by itself
    _failed: list = []         # the waiting steps (the objects themselves) this page could not measure: a session opened again reads new ones, so they are tried again then

    @reactive.Effect
    def _queue_measurement():
        """A list with waiting steps (a removal just now, or a session opened again) is measured after the page has been drawn with them marked as not known."""
        steps = home_state.get().get("audit_pipeline") or []
        if not open_recipe or "measure_pending" not in open_recipe or _queued[0] or _tried[0] is steps:
            return
        if not pending_keys(n for n in steps if not any(n is f for f in _failed)):
            return
        _queued[0] = True
        session.on_flushed(_measure_waiting, once=True)

    def _measure_waiting() -> None:
        _queued[0] = False
        with session_context(session), reactive.isolate():
            state = home_state.get()
            steps = state.get("audit_pipeline") or []
            _tried[0] = steps
            count = len(pending_keys(steps))
            if not count:
                return
            with progress_bar(session, f"Measuring {count} audit step(s) again after a removal..."):
                result = open_recipe["measure_pending"](steps)
            raw = active_cfg().raw_config
            saves = int(state.get("audit_saves_count", 0))
            will_save = session_manager is not None and _ghost_save_enabled
            new_state = {**state, "audit_pipeline": result.nodes, "audit_saves_count": saves + 1 if will_save else saves}
            if will_save:
                warning = save_audit_session(new_state, session_manager, notif_log=notification_log.get() if notification_log is not None else [])      # before the page changes
                if warning:
                    _notify(warning, type="warning", duration=8)
                if isinstance(warning, SaveRefused):      # written somewhere else: the steps stay marked as not measured
                    refuses_changed()
                    return
            _failed[:] = [n for n in result.nodes if pending_keys([n])]
            home_state.set(new_state)
            if bootloader is not None:
                log_warning = record_steps_reapplied(bootloader.get_location("user_data"), new_state, str(raw.get("id") or ""), result)
                if log_warning:
                    _notify(log_warning, type="warning", duration=10)
            line = removal_measured_line(result)
            if line:
                _notify(line, type="warning", duration=12)

    # ------------------------------------------------------------------
    # processing_issues_ui — DIAG-RUNTIME-AUDIT-1 structured error log
    # ------------------------------------------------------------------

    @output
    @render.ui
    def processing_issues_ui():
        if session_processing_issues is None:
            return ui.div()
        entries = session_processing_issues.get()
        if not entries:
            return ui.div()

        # Only show errors (not warnings) in the sidebar header, warnings go to notification_log
        errors = [e for e in entries if e.get("severity", "error") == "error"]
        if not errors:
            return ui.div()

        items = []
        for e in errors[-10:]:  # cap at 10 most recent
            ts = e.get("timestamp", "")[:19].replace("T", " ")
            comp = e.get("component", "?")
            prob = e.get("problem", "Unknown error")
            fix = e.get("fix")
            who = e.get("who")
            items.append(
                ui.div(
                    ui.div(
                        ui.span(f"[{comp}]", class_="spv-text-xs text-danger fw-bold"),
                        ui.span(ts, class_="spv-text-xs text-muted ms-1"),
                        class_="d-flex justify-content-between",
                    ),
                    ui.div(prob[:120], class_="spv-text-xs"),
                    # ADR-094/PIPELINE-ERROR-WIRE-2: fix/who are only present when the
                    # exception carried the library's real PipelineError (capture_entry()) —
                    # a plain exception's fallback entry has neither, so this stays empty.
                    ui.div(
                        fix_label(fix, who or ""),
                        class_="spv-text-xs text-muted",
                        style="margin-top:2px;",
                    ) if fix else ui.span(),
                    class_="spv-audit-issue-entry mb-1 p-1",
                    style="background:#fff0f0;border-radius:3px;border-left:3px solid #d62828;",
                )
            )

        return ui.div(
            ui.div(
                ui.tags.strong(f"Processing issues ({len(errors)})", class_="spv-text-xs text-danger"),
                class_="mb-1",
            ),
            *items,
            class_="p-2",
            id="processing_issues_panel",
        )
