# @deps
# provides: safe_input, accordion_values, accordion_open, blueprint_is_open, DEFAULT_HOME_STATE
# consumes: app/modules/frame_widths.py (HOME, BLUEPRINT: the nav values)
# consumed_by: app.src.server, app/modules/wrangle_studio.py (blueprint_is_open), app/handlers/blueprint_handlers.py (blueprint_is_open)
# doc: ADR-045 (Two-Category Law §5 — shared utility functions)
# @end_deps
"""Pure helper functions and constants shared across server.py and all handler modules.

These are plain utilities that carry no Shiny state and no reactive logic; the only import is
`frame_widths` (the nav values), inside `blueprint_is_open`.
They live here rather than in server.py to keep that file within the 250-line cap.
"""


def safe_input(input_obj, key, default):
    """Return input_obj.<key>() or default when the input is missing or raises."""
    try:
        val = getattr(input_obj, key)()
        return val if val is not None else default
    except Exception:
        return default


def accordion_values(input_obj, key: str):
    """The panels of the accordion `key` that the page last said are open, or None while the page has not told the app yet (HOME-RETURN-STATE).

    A closed accordion is an answer ([]): its value is empty (None or an empty tuple), which `safe_input` would take for "no answer", so this reads the input itself. Call it isolated:
    reading it must not draw the output again (R4).
    """
    from shiny.types import SilentException
    try:
        value = getattr(input_obj, key)()
    except SilentException:
        return None
    except Exception:
        return None
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def accordion_open(input_obj, key: str, panel: str, default: bool = True) -> bool:
    """Whether the panel `panel` of the accordion `key` is open, as the page last said; `default` while the page has not told the app yet."""
    values = accordion_values(input_obj, key)
    return default if values is None else panel in values


def blueprint_is_open(input_obj, read=safe_input) -> bool:
    """True only while BLUEPRINT is the open user space.

    Reads the nav input, so a reactive function that calls it is invalidated when the user space
    changes and computes again when BLUEPRINT is opened. `read` is the handler's own safe_input. A BLUEPRINT output that reads HOME state
    (the active recipe, its tables) calls this first: hidden, it must not compute on another recipe's
    table (its stale error would make the browser drop HOME's whole update; ADR-094, ADR-104).
    """
    from app.modules import frame_widths
    return read(input_obj, "sidebar_nav", frame_widths.HOME) == frame_widths.BLUEPRINT


# Default home module state — see .claude/design/spaces/HOME.md, section "Code names and carried statements from the rules files (D-1260)".
# server.py initialises: home_state = reactive.Value(dict(DEFAULT_HOME_STATE))
DEFAULT_HOME_STATE: dict = {
    # Navigation
    "active_group_tab": None,
    "active_plot_subtab": None,
    # Audit mode: the lineage node of the item shown ("T3:<plot>", "T1:<table>", "T2:<table>"), None in Exploration (slice 3b; the right panel follows it)
    "audit_shown_place": None,
    # Accordion collapse states
    "accordion_plots_expanded": True,
    "accordion_data_expanded": True,
    # Row filters (left sidebar)
    "_pending_filters": [],
    "applied_filters": [],
    # audit steps — Phase 22-J / ADR-049: per-plot stacks.
    # Each plot subtab id maps to a list of committed AuditSteps.
    # Propagated nodes appear in multiple stacks but share the same `id`
    # for linked deletion.
    "audit_pipeline": [],                          # the audit steps that were added, ONE flat list in the order added; each carries its `place`
    "audit_saves_count": 0,                   # bumps at each save of the session (an Add, a removal): the session panel counts the saves
    "primary_keys": [],                    # union of all join keys (§12g.2)
    "orphaned_t3_nodes": [],               # legacy/orphan nodes from ghost restore
    # T3 plot overrides {plot_subtab_id: {random_state}}: the Reshuffle seed pin only (D-1304)
    "t3_plot_overrides": {},
    # Assembly provenance
    "data_analysis_recipe_sha256": None,
    "assembly_timestamp": None,
    # The session this view is on: the id of the register of the open recipe on its main data (S1; `session_manager.ensure_register`); "" until it is known
    "session_id": "",
    # Session ghost provenance
    "t3_ghost_file": None,
    "t3_ghost_saved_at": None,
}
