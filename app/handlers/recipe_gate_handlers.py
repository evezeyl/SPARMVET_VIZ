"""
@deps
provides: function:define_server (HOME's load gate follower, GATE-GAP-1), function:usable_config, function:view_data_status (W2: the checks of the session's copy), function:tell_tables_rebuilt, function:follow_gate, function:gate_notes
consumes: the shared reactive.Value shown_recipe (made by server.py, also written by app/handlers/opening_handlers.py), app/src/bootloader.py (take_stored_tables_notice: the one-time notice of the cache version, recheck_changed_data_analysis_recipes, data_analysis_recipe_gate_version, data_status, available/rejected recipes)
consumed_by: app/src/server.py
doc: .claude/rules/rules_data_analysis_recipe_structure.md#11, .claude/knowledge/architecture_decisions.md#ADR-094, .claude/rules/ui_implementation_contract.md#14
@end_deps

HOME follows the load gate while the app runs (GATE-GAP-1).

The gate (ADR-094) is re-run for a recipe whose files changed (`Bootloader.recheck_changed_data_analysis_recipes`). There is no periodic check
(D-0768): this handler runs it when the user chooses a recipe or enters HOME, publishes the gate version (`recipe_gate_version`, read by
`active_cfg` and the theater), keeps the recipe selector in step with it and draws the notes under the selector (what is unavailable and why,
advices, the warnings of the data of the chosen recipe). The data of a recipe is checked when it is chosen (`Bootloader.data_status`).

The selector is updated, never rebuilt (`ui_implementation_contract.md` section 14, R4): rebuilding a widget the user is using
wipes what the user just did.
"""
from types import SimpleNamespace

from shiny import reactive, render, ui

from app.shared.notices import make_notifier
from app.modules.session_choice import CHOOSE_HEADING, CHOOSE_TEXT, NO_LIST_HEADING, NO_LIST_TEXT
from app.modules.pipeline_data import PIPELINE_REFUSED, refusal_text as _pipeline_refusal_text      # noqa: F401 - W6: a refused handoff of a pipeline's data; PIPELINE_REFUSED is read by its tests


def unusable_heading(other):
    """The heading HOME shows when the data of the open recipe is not usable; `other` is `DataStatus.other` (the problems that are not a file)."""
    if CHOOSE_TEXT in other:      # nothing is wrong: several sessions hold the data and the user chooses
        return CHOOSE_HEADING
    if NO_LIST_TEXT in other:
        return NO_LIST_HEADING
    if any(o.startswith(TEMPLATE_PROBLEM) for o in other):
        return "This data analysis recipe is not available: the template cannot be read"
    from app.modules.template_notice import CHANGED_WAITING
    if any(o.startswith(CHANGED_WAITING) for o in other):
        return "The template of this session changed: choose in the notice"
    if any(o.startswith(COPY_PROBLEM) for o in other):
        return "This session cannot run: its copy of the template cannot be used"
    return "This data analysis recipe has no usable data yet"


def follow_gate(available, current, remembered, keep_empty=False):
    """What the recipe selector becomes when the gate changed: (choices, selected, switched).

    `current` is the value of the selector now (None when it is not on the page), `remembered` the last value it had. When
    the recipe that was open is no longer available the selector moves to the first one that is, and `switched` is
    (the recipe that was open, the one shown instead) so that HOME says so; otherwise `switched` is None.
    """
    choices = list(available)
    previous = current or remembered
    if current in choices:
        return choices, current, None
    if keep_empty and (current == "" or (current is None and not remembered)):
        return choices, "", None     # D2, D-0765: the prompt is a choice, the gate never moves the user off it, and never picks for a user who has chosen nothing
    selected = choices[0] if choices else None
    switched = (previous, selected) if previous and previous not in choices and selected else None
    return choices, selected, switched


def follow_step(available, current, remembered, notice, keep_empty=False):
    """One check of the gate: (choices, selected, notice, announce).

    `notice` is (the recipe that was left, the recipe shown instead) or None. It is set when the gate drops the open recipe and
    it stays, over any number of later checks, until the recipe passes its checks again, a newer replacement takes its place, or
    the user picks a recipe (`notice_after_pick`): the user is informed and never silently switched (ADR-104). `announce` is True
    when the notice is new, so that it is written once to the Alerts log."""
    choices, selected, switched = follow_gate(available, current, remembered, keep_empty)
    if switched:
        return choices, selected, switched, switched != notice
    if notice and notice[0] in choices:
        notice = None
    return choices, selected, notice, False


def notice_after_pick(notice, previous, value, available):
    """(notice, announce) after the recipe selector changed from `previous` to `value` (None: off the page).

    Three kinds of change:
    - the recipe the selector held was dropped by the gate and the selector now holds another (the sidebar was built again
      from the new list before the check saw the change, for example on the way back from Blueprint): that is a replacement
      nobody announced yet, so it becomes the notice (and is announced) unless it already is;
    - the change the app makes itself (to the replacement), or a selector built again: the notice stays and, if the selector
      came back on another recipe, names the one that is open now;
    - a change away from the replacement: the user's own pick, the notice goes."""
    if not value:       # None: off the page; "": the prompt of the selector (D2), a choice that replaces nothing
        return notice, False
    if previous and previous != value and previous not in available:
        new = (previous, value)
        return new, new != notice
    if not notice or value == notice[1]:
        return notice, False
    if previous == notice[1]:
        return None, False
    return (notice[0], value), False


def gate_notes_text(switched):
    """The sentence of the notice: the recipe that was left and the one now open."""
    return f"'{switched[0]}' was open and no longer passes its checks: HOME shows '{switched[1]}' instead."


def gate_notes(rejected, switched, warnings=None):
    """The notes under the selector: the recipe that was replaced, the recipes that have a bug and why (D-0766), the warnings of the data of the
    chosen recipe (a table with no rows, D-0745: `warnings` is {recipe: [sentences]}). A data problem is never told here: it is told in HOME's own area
    for the recipe that was chosen (D-0760). The advices of the checker are not told in HOME: they are for the recipe's author, in BLUEPRINT."""
    blocks = []
    if switched:
        blocks.append(ui.tags.small(
            gate_notes_text(switched),
            class_="d-block fw-bold spv-gate-box", style="font-size: 0.72rem; color: #d62828;"))
    if rejected:
        blocks.append(ui.div(
            ui.tags.small(f"{len(rejected)} recipe(s) unavailable — a bug in the recipe (failed structure check):",
                          class_="text-muted d-block mt-2 mb-1", style="font-size: 0.68rem;"),
            *[ui.div(
                ui.tags.div(name, style="font-size: 0.72rem; font-weight: 600; color: #d62828;"),
                ui.tags.div("; ".join(r["problems"][:2]) + (" ..." if len(r["problems"]) > 2 else ""),
                            style="font-size: 0.68rem;"),
                ui.tags.div(f"Contact: {r['contact']}" if r.get("contact") else "Contact: not configured for this deployment",
                            style="font-size: 0.68rem; color: #6c757d;"),
                class_="spv-gate-box", style="margin: 2px 0 6px 0; padding: 4px 6px; background: #ffe0e0; border-radius: 3px;")
              for name, r in sorted(rejected.items())],
        ))
    if warnings:
        blocks.append(ui.div(
            ui.tags.small("Warnings about the data:", class_="text-muted d-block mt-2 mb-1", style="font-size: 0.68rem;"),
            *[ui.div(
                ui.tags.div(name, style="font-size: 0.72rem; font-weight: 600;"),
                *[ui.tags.div(text, style="font-size: 0.68rem;") for text in texts],
                class_="spv-gate-box", style="margin: 2px 0 6px 0; padding: 4px 6px; background: #fff3cd; border-radius: 3px;")
              for name, texts in sorted(warnings.items())],
        ))
    return ui.div(*blocks)


EXAMPLE_WAITING = "the template's example data waits for your answer:"      # W4b: before the first run on example data HOME asks "Replace it" or "Continue" (D-0967; PROVISIONAL words)
TEMPLATE_PROBLEM = "the template cannot be read now, so no session copy could be made (the template has to be corrected, in Blueprint or by the person who runs this app):"      # GATE-GAP: an unreadable template is the template's fault, not a session's (PROVISIONAL words)
COPY_PROBLEM = "the session's copy of the template cannot be used:"      # W2: how a problem of the session's copy starts (HOME's heading names it apart from a data problem; PROVISIONAL words)


def view_data_status(bootloader, orchestrator, recipe_id):
    """The data check of a recipe AS THIS VIEW RUNS IT (W2): the structure check and the data check of the session's flat copy of the template (`orchestrator.run_path`), with the files
    of the view (its per-session mapping, S5). Made at every opening (D-1002; kept by the bootloader while the files keep their size and date). A copy that cannot be used (gone or changed
    outside the app, D-0960; more than one session of this template on this data) is a problem of its own, never replaced by the template. The ONE place HOME asks it."""
    from app.modules.data_analysis_recipe_validator import DataStatus
    from app.modules.example_data_use import can_replace
    if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
        return bootloader.data_status(recipe_id, orchestrator.session_files(recipe_id))
    if orchestrator.example_offer(recipe_id):
        # W4b (D-0967): nothing runs on the example data before the user answers; HOME's theater shows the question (`example_data_handlers`), nothing is built or read
        offered = "replace it with your own files, or continue on it" if can_replace(bootloader.is_enabled) else "continue on it"
        return DataStatus(other=(f"{EXAMPLE_WAITING} {offered}",))
    refused = _pipeline_refusal_text(orchestrator, recipe_id) if getattr(orchestrator, "pipeline_refusal", None) else ""
    if refused:
        # W6 (D-0764, D-0968): the pipeline's handoff was refused as a whole; every reason is named and nothing is read at a path in its place (`pipeline_data_handlers`)
        return DataStatus(other=(refused,))
    from app.modules import template_notice as tn
    from app.modules.recipe_copy import SeveralSessions, TemplateUnreadable
    # Eve, 2026-12-06: a template that changed since the session took its copy is neither run nor drawn before the user answers the notice ("Keep my copy" / "Start a new session")
    _sessions = getattr(getattr(orchestrator, "copy_opener", None), "session_manager", None)
    changed = None if orchestrator.is_copy_only(recipe_id) else tn.pending(_sessions, orchestrator, recipe_id, lambda path: bootloader.copy_gate(path))      # the gate is asked only when a session exists; no template, no change (D-1252)
    if changed is not None:
        return DataStatus(other=(f"{tn.CHANGED_WAITING} 'Keep my copy' (the session goes on with its own copy) or 'Start a new session on the new template'.",))
    try:
        path = orchestrator.run_path(recipe_id)
    except SeveralSessions as exc:
        return DataStatus(other=tuple(line for line in (CHOOSE_TEXT if bootloader.is_enabled("session_management_enabled") else NO_LIST_TEXT, exc.identical) if line))      # D-1339: the identical ones are said where the user is asked to pick
    except TemplateUnreadable as exc:      # no session copy exists yet and the template cannot be read: the template's fault (ADR-107, section 11a)
        return DataStatus(other=(f"{TEMPLATE_PROBLEM} {exc}",))
    except Exception as exc:      # noqa: BLE001 - `recipe_copy.CopyError`, `DuplicateSessions`: the reason is told in HOME's place of the theater
        return DataStatus(other=(f"{COPY_PROBLEM} {exc}",))
    return bootloader.data_status(recipe_id, orchestrator.session_files(recipe_id), path, session_only=orchestrator.reads_only_session(recipe_id),
                                  kept_for=orchestrator)      # the checks that passed are kept for this browser session, by content


def usable_config(bootloader, recipe_id, load, orchestrator):
    """The parsed recipe for HOME's readers (`active_cfg`): the session's flat copy of the template (W2, D-0954), or an empty stand-in when it is not usable.

    Not usable: the template failed the load gate (structure), the session's copy does not pass its own checks or cannot be used, or its data is not usable (missing or refused file, told
    by HOME for the chosen recipe). Nothing is computed from a failing recipe: every reader of `active_cfg` only reads `.raw_config` and shows its own empty state. The template on disk is
    never read here: the copy is (`orchestrator.recipe_file`)."""
    if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
        return SimpleNamespace(raw_config={})
    if not view_data_status(bootloader, orchestrator, recipe_id).usable:
        return SimpleNamespace(raw_config={})   # HOME says what is missing or wrong; nothing is read or built from it
    try:
        return load(orchestrator.recipe_file(recipe_id)).config
    except ValueError:      # a load error, or `recipe_copy.CopyError`
        return SimpleNamespace(raw_config={})


def tell_tables_rebuilt(bootloader, notify) -> bool:
    """Tell the user, once, that the stored tables are rebuilt (D-0240); True when it was told.

    The bootloader gives the sentence to the first session that asks after a start that removed stored tables of another cache
    version, and to nobody after or when nothing was removed. The wording is PROVISIONAL (`table_keys.stored_tables_rebuilt_notice`).
    """
    text = bootloader.take_stored_tables_notice()
    if text:
        notify(text, type="message", duration=20)
    return bool(text)


def define_server(input, output, session, *, bootloader, safe_input, recipe_gate_version, notification_log=None, shown_recipe=None, orchestrator=None,
                  recipe_run_version=None, data_refresh_trigger=None):
    """Registers the check of the gate (on a choice, never periodic), the selector follower and the notes output. `recipe_gate_version` is a reactive.Value
    created by server.py (shared state read by `active_cfg`); `notification_log` is the Alerts log. `shown_recipe` is the
    `reactive.Value` that holds the recipe HOME shows in this session (server.py): the selector writes it here, and the opening
    of a recipe writes it too (`opening_handlers`), because on the first screen the selector value has not reached the server
    when the opening refuses the recipe, and the notice still has to name the recipe that was left. `recipe_run_version` and
    `data_refresh_trigger` are server.py's values raised when the view runs another copy or reads other files (the answer to the example-data
    question, an upload, a Restore): the notes are drawn again, because the warnings of the data are those of what the view reads now."""
    _notify = make_notifier(notification_log)

    @reactive.Effect
    def _check_gate():
        """The explicit check (D-0768, no poll): when the user chooses a recipe or enters a user space, the recipes whose files changed are checked again
        and the new gate version is published for the session (idempotent guard, section 14 R3)."""
        safe_input(input, "data_analysis_recipe_id", None)
        safe_input(input, "sidebar_nav", "Home")
        bootloader.recheck_changed_data_analysis_recipes()
        v = bootloader.data_analysis_recipe_gate_version
        with reactive.isolate():
            if recipe_gate_version.get() != v:
                recipe_gate_version.set(v)

    @reactive.Effect
    def _tell_tables_rebuilt():
        """Runs once when the session starts: it reads no input."""
        tell_tables_rebuilt(bootloader, _notify)

    def _listed() -> dict:
        """The recipes this view may show: the deployment's usable templates and the recipes it runs only on a session's copy (D-1252)."""
        return orchestrator.listed_recipes(bootloader.available_data_analysis_recipes) if orchestrator is not None else bootloader.available_data_analysis_recipes

    _remembered = shown_recipe if shown_recipe is not None else reactive.Value(None)   # the last recipe HOME showed (the selector is off the page while Blueprint is open)
    _switched = reactive.Value(None)     # (recipe that was open, recipe shown instead) after the gate dropped the open one

    @reactive.Effect
    def _remember_choice():
        v = safe_input(input, "data_analysis_recipe_id", None)
        if v is not None and v in _listed():
            _remembered.set(v)
        elif v == "":
            with reactive.isolate():
                if _remembered.get() is not None:   # idempotent guard (section 14, R3): the user went back to the empty choice (D-0765), HOME shows no recipe
                    _remembered.set(None)

    _last_value = [None]                 # the selector's value at the previous change (plain state, not reactive)

    @reactive.Effect
    @reactive.event(recipe_gate_version, ignore_init=True)
    def _follow():
        current = safe_input(input, "data_analysis_recipe_id", None)
        with reactive.isolate():
            remembered = _remembered.get()
            notice = _switched.get()
        choices, selected, new_notice, announce = follow_step(_listed(), current, remembered,
                                                              notice, keep_empty=True)
        if new_notice != notice:
            _switched.set(new_notice)
        if announce:
            _notify(gate_notes_text(new_notice), type="warning", duration=10)
        ui.update_select("data_analysis_recipe_id", choices=bootloader.recipe_selector_choices(choices, copy_only=(orchestrator.copy_only if orchestrator is not None else ())),
                         selected=selected if selected is not None else "")

    @reactive.Effect
    def _user_picks():
        """The notice goes when the user picks a recipe by hand (the selector changes away from the replacement)."""
        value = safe_input(input, "data_analysis_recipe_id", None)
        previous, _last_value[0] = _last_value[0], value
        if orchestrator is not None and previous and value is not None and value != previous:
            # D-1057 (Eve, 2026-12-06): choosing a template never loads earlier data by itself. The files this view read for the template it leaves are forgotten (D-1059, PROVISIONAL): coming
            # back, its tables wait for data the user chooses (Data Import, or a Restore from the session list: a session is listed, never opened by itself, D-1058). `value is None`
            # is the selector leaving the page (another user space), not a choice.
            with reactive.isolate():
                orchestrator.set_session_files(previous, None)
                if orchestrator.is_copy_only(previous):
                    # D-1252: a recipe that runs only on a session's copy leaves the selector with the choice of another; the session is still in the Session panel
                    orchestrator.remove_copy_only(previous)
                    ui.update_select("data_analysis_recipe_id", choices=bootloader.recipe_selector_choices(_listed(), copy_only=orchestrator.copy_only), selected=value)
        with reactive.isolate():
            notice = _switched.get()
        after, announce = notice_after_pick(notice, previous, value, _listed())
        if after != notice:
            _switched.set(after)
        if announce:
            _notify(gate_notes_text(after), type="warning", duration=10)

    @output
    @render.ui
    def recipe_gate_notes_ui():
        """Reads the gate version, the recipe shown, the switched notice and what changes the data the view reads (never the selector it sits under: R4)."""
        recipe_gate_version.get()
        for moved in (recipe_run_version, data_refresh_trigger):
            if moved is not None:
                moved.get()
        shown = _remembered.get()
        warnings = {}
        if shown and shown in _listed():
            texts = list((view_data_status(bootloader, orchestrator, shown) if orchestrator is not None else bootloader.data_status(shown)).warnings)
            if texts:
                warnings = {shown: texts}
        return gate_notes(bootloader.rejected_data_analysis_recipes, _switched.get(), warnings)
