# @deps
# provides: constant:SESSION_FIELDS, function:swap
# consumes: none
# consumed_by: app/handlers/home_theater.py, app/tests/test_steps_aside.py
# doc: .claude/rules/ui_implementation_contract.md#12d
# @end_deps
"""Setting aside the audit state of a session the view leaves, and giving it back on return.

What belongs to one session and is written by name (a table or plot id): the applied audit steps (`audit_pipeline`) and the Reshuffle seed pins (`t3_plot_overrides`, keyed by the
plot's tab id). Two recipes may use the same plot id (D-0771, D-1168), so both must move together when the view changes recipe or main data: a pin made on plot p of recipe A is never
used for plot p of recipe B. Pure (no Shiny, no reactive values): `home_theater._move_steps` calls it.
Consumed by: app/handlers/home_theater.py. If deleted: a seed pin crosses recipes.
"""
from __future__ import annotations

from typing import Any

SESSION_FIELDS = ("audit_pipeline", "t3_plot_overrides")      # the fields of the home state that belong to one session


def _empty(field: str):
    return [] if field == "audit_pipeline" else {}


def swap(after: dict, leaving: dict, set_aside: dict[str, dict[str, Any]], prev_key: str, new_key: str, count_steps: int) -> dict:
    """`after` with the audit state of the session `prev_key` (taken from `leaving`) set aside in `set_aside` and the one of `new_key` given back (empty when none was set aside).

    `count_steps` is the number of applied steps that were in the view; the state is set aside when there is a step or a pin. `set_aside` is changed in place."""
    pins = leaving.get("t3_plot_overrides") or {}
    if count_steps or pins:
        set_aside[prev_key] = {f: leaving.get(f, _empty(f)) for f in SESSION_FIELDS}
    coming = set_aside.pop(new_key, None)
    out = dict(after)
    if count_steps or pins or coming:
        for f in SESSION_FIELDS:
            out[f] = (coming or {}).get(f, _empty(f))
    return out
