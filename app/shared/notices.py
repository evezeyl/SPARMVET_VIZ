"""The notices of the panels: a toast with a result id, and the result lines (idle -> action -> ONE result -> idle) (UX-NOTIF-1; Eve, 2026-12-06; PROVISIONAL words and names).

Shared by HOME and BLUEPRINT (D-1137; design round 2, section 1.6): it imports Shiny and nothing of HOME (`app/tests/test_import_boundary.py`, rule 2).

`make_notifier(notification_log, panel, part)` returns `_notify(msg, type, duration)`, which shows a toast (`ui.notification_show`) and
appends `{"ts": "HH:MM:SS", "msg": ..., "type": ..., "src": "home"}` to `notification_log` (the last 20 entries of the space, the Alerts panel of HOME; D-1412). With no log it only shows.

The result lines: a panel (Data Import, Export, Session, the audit trial) writes the result of an action as ONE line. The line belongs to its
action: the next action of the same panel replaces it (one fixed notification id for each panel), and it is removed when the thing it talks
about is gone. This module is the one place that names the panels, the ids and the moments of that removal; the handlers only ask it.

Moments (`scope_change`): a change of the recipe or of the mode (Exploration / Audit) removes every result line of every panel. A change of the
session removes the result areas that stay on the page (the report of an imported bundle, the result block of the metadata update) when it goes
from one session to another; the notices of the panels are not removed by it, because every change of session is an action of a panel and its own
result line replaces the earlier one (a session that is made by the upload itself, from no session, must not take away the line of that upload).

# @deps
# provides: constant:BLUEPRINT_PICK_INPUT, function:alert_row, function:space_of, function:lines_of_space, function:restore_home_lines, function:append_line, constant:SPACES, constant:ALERT_CAP, function:sync_source_lines, function:make_source_alert, function:make_notifier (returns _notify, with _notify.action and _notify.as_one_result), function:result_id, function:panel_ids, function:all_result_ids, class:Scope, class:Change, constant:PANELS, function:scope_change, function:combine
# consumes: shiny.ui, datetime
# consumed_by: app/src/server.py, app/handlers/session_handlers.py, app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/filter_and_audit_handlers.py, app/handlers/export_handlers.py, app/handlers/data_import_handlers.py, app/handlers/example_data_handlers.py, app/handlers/lineage_handlers.py, app/handlers/metadata_update_handlers.py, app/handlers/recipe_gate_handlers.py, app/handlers/session_list_handlers.py, app/handlers/template_notice_handlers.py, app/handlers/trial_handlers.py, app/handlers/result_lines_handlers.py, app/tests/test_result_lines.py, app/tests/test_alert_lines_sync.py, app/tests/blueprint_map_app.py, app/blueprint/screen.py (through app/src/server.py), app/handlers/home_theater.py (alert_row)
# doc: .claude/rules/ui_implementation_contract.md#result-lines-of-the-panels
# @end_deps
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from functools import wraps

from shiny import ui

# panel -> the parts of its result line. A part is a second line of the same action (the steps applied again after a metadata upload; `changed`: the note that a source data file of the project changed); the next action of the panel removes all of them.
PANELS: dict[str, tuple[str, ...]] = {
    "data_import": ("", "steps", "changed"),
    "export": ("",),
    "session": ("",),
    "audit": ("",),
}



# The user spaces an Alerts line can belong to: the `src` of a line (D-1412). The Alerts of a space show only its own lines; the cap is per space.
HOME_SPACE = "home"
BLUEPRINT_SPACE = "blueprint"
SPACES = (HOME_SPACE, BLUEPRINT_SPACE, "gallery", "test_lab")
ALERT_CAP = 20


def space_of(entry: dict) -> str:
    """The user space a line belongs to. A line with no `src` (every line written before D-1412, also in a saved session) is HOME's."""
    return entry.get("src") or HOME_SPACE


def lines_of_space(log: list[dict], space: str) -> list[dict]:
    """The lines of the Alerts log that the Alerts panel of `space` shows (D-1412): its own, never those of another user space."""
    return [e for e in log if space_of(e) == space]


def restore_home_lines(live: list[dict], saved: list[dict]) -> list[dict]:
    """The log after a Restore (D-1412, D-1395): a session is HOME's, so only the HOME lines of the saved log come back; the lines of the other spaces stay as they are now (BLUEPRINT's come from the live check of its open draft). Lines of another space inside an older save are dropped."""
    return [e for e in live if space_of(e) != HOME_SPACE] + lines_of_space(saved, HOME_SPACE)


def append_line(log: list[dict], entry: dict, keep: int = ALERT_CAP) -> list[dict]:
    """The log with `entry` added; the cap is per user space: only the oldest lines of the same space go out, the lines of another space never do (D-1412)."""
    space = space_of(entry)
    new = list(log) + [entry]
    mine = [i for i, e in enumerate(new) if space_of(e) == space]
    drop = set(mine[:max(0, len(mine) - keep)])
    return [e for i, e in enumerate(new) if i not in drop]


def sync_source_lines(log: list[dict], source: str, lines: list[tuple], keep: int = ALERT_CAP) -> list[dict]:
    """The log with the lines of `source` (a user space, D-1412) made equal to `lines` (list of (text, type) or (text, type, key)): a line whose problem is gone is removed (D-1395), a new one is added, a line still there is kept as it is; the lines of other spaces are untouched. The cap `keep` is per space, so `source` never pushes out another space's lines; a line that does not fit is not written (a repeated sync with the same set writes nothing). `key` is the place that fixes the problem (a node of BLUEPRINT's tree, D-1407); "" or absent means the line has no place and stays plain text. A line is the same line when text and key are both the same."""
    def parts(line: tuple) -> tuple[str, str, str]:
        return line[0], line[1], (line[2] if len(line) > 2 and line[2] else "")

    wanted = {(text, key) for text, _, key in map(parts, lines)}
    mine = [e for e in log if space_of(e) == source and (e.get("msg"), e.get("key", "")) in wanted][:keep]
    have = {(e.get("msg"), e.get("key", "")) for e in mine}
    stamp = datetime.now().strftime("%H:%M:%S")
    for text, kind, key in map(parts, lines):
        if len(mine) >= keep:
            break
        if (text, key) not in have:
            entry = {"ts": stamp, "msg": text, "type": kind, "src": source}
            if key:
                entry["key"] = key
            mine.append(entry)
            have.add((text, key))
    allowed = {id(e) for e in mine}
    kept = [e for e in log if space_of(e) != source or id(e) in allowed]
    kept += [e for e in mine if all(e is not k for k in kept)]
    return kept


# The Alerts line of BLUEPRINT is a button that sets this input of the BLUEPRINT screen (the module id "bp" of app/src/ui.py and server.py) to the key of the place (D-1407).
BLUEPRINT_PICK_INPUT = "bp-alert_pick"


def alert_row(entry: dict, color: str):
    """One line of an Alerts panel. A BLUEPRINT line that carries the place that fixes it is a button (reachable by keyboard); only BLUEPRINT's own Alerts panel shows such lines (D-1412),
    so no switch of user space is needed. A click sets `BLUEPRINT_PICK_INPUT` to the place and the screen picks it like a tree click (D-1407). Any other line, and a BLUEPRINT line without a place, is plain text."""
    style = f"color:{color};"
    if entry.get("src") == BLUEPRINT_SPACE and entry.get("key"):
        text = ui.tags.button(entry.get("msg", ""), type="button", class_="spv-text-xs spv-alert-link", style=style, title="Open the place that fixes this",
                              onclick=f"Shiny.setInputValue({json.dumps(BLUEPRINT_PICK_INPUT)}, {json.dumps(entry['key'])}, {{priority: 'event'}});")
    else:
        text = ui.tags.span(entry.get("msg", ""), class_="spv-text-xs", style=style)
    return ui.div(ui.tags.span(entry.get("ts", ""), class_="text-muted spv-text-meta", style="white-space:nowrap; margin-right:6px;"), text, class_="spv-tag-row")


def make_source_alert(notification_log, source: str):
    """The hook that hands a source's present problems to the Alerts log (a reactive value): it writes only when the log changes."""
    from shiny import reactive

    def _alert(lines: list) -> None:
        with reactive.isolate():
            current = notification_log.get()
            new = sync_source_lines(current, source, lines)
            if new != current:
                notification_log.set(new)
    return _alert


def result_id(panel: str, part: str = "") -> str:
    """The notification id of a panel's result line (a part of it when `part` is given)."""
    if panel not in PANELS or part not in PANELS[panel]:
        raise ValueError(f"No result line '{panel}' / '{part}'. Known: {PANELS}")
    return f"spv-result-{panel}" + (f"-{part}" if part else "")


def panel_ids(panel: str) -> tuple[str, ...]:
    return tuple(result_id(panel, part) for part in PANELS[panel])


def all_result_ids() -> tuple[str, ...]:
    return tuple(i for panel in PANELS for i in panel_ids(panel))


@dataclass(frozen=True)
class Scope:
    """What a result line talks about: the recipe, the mode and the session the view was on."""
    recipe: str = ""
    mode: str = ""
    session: str = ""


@dataclass(frozen=True)
class Change:
    notices: bool       # remove the result lines of every panel
    areas: bool         # remove the result areas that stay on the page


def scope_change(before: Scope | None, now: Scope) -> Change:
    """What must be removed when the scope moved from `before` to `now`. `before` None is the first look: nothing to remove."""
    if before is None or before == now:
        return Change(False, False)
    base = before.recipe != now.recipe or before.mode != now.mode
    switched = bool(before.session) and before.session != now.session      # from no session to a session is the upload that made it, not a change
    return Change(notices=base, areas=base or switched)


# -- one action, one line ---------------------------------------------------------------------------------------------------------------

_SEVERITY = {"default": 0, "message": 0, "success": 1, "warning": 2, "error": 3}


def combine(messages: list[tuple[str, str, float]]) -> tuple[list[str], str, float]:
    """The ONE result line of an action that said several things: `(lines, type, duration)`.

    `messages` are `(text, type, duration)` in the order they were said. The lines keep that order; the type is the most serious one said (error, warning, success, message);
    the duration is the longest (None, a notice that stays until it is closed, wins over a number), so that nothing is taken away sooner than it would have been alone. No message gives no line.
    """
    if not messages:
        return [], "message", 0
    kind = max((m[1] for m in messages), key=lambda t: _SEVERITY.get(t, 0))
    return [m[0] for m in messages], kind, (None if any(m[2] is None for m in messages) else max(m[2] for m in messages))


# -- the notifier --------------------------------------------------------------------------------------------------------------------------

def make_notifier(notification_log=None, panel: str | None = None, part: str = ""):
    """Return a _notify callable bound to notification_log.

    Parameters
    ----------
    panel, part : str | None
        The result line this notifier writes (the result lines above): the notification gets that panel's fixed id, so the next result of the panel REPLACES the
        earlier one (idle -> action -> ONE result). With no panel the notification is a plain one (as before).
    notification_log : reactive.Value[list] | None
        Shared reactive list for the Alerts panel. When None, notifications
        are shown but not logged.

    Returns
    -------
    _notify(msg, type="message", duration=5)
        Drop-in replacement for ui.notification_show with identical call
        signature for the positional msg and keyword type/duration args.
    """

    nid = result_id(panel, part) if panel else None
    held: list = []          # the messages of the action in progress (`_notify.action()`): shown as ONE line when it ends
    depth = [0]

    def _log(msg, type):
        if notification_log is None:
            return
        ts = datetime.now().strftime("%H:%M:%S")
        entry = {"ts": ts, "msg": str(msg), "type": type, "src": HOME_SPACE}      # the panels of the notifier are HOME's (D-1412)
        notification_log.set(append_line(notification_log.get(), entry))

    def _show(msg, type, duration):
        if nid:
            ui.notification_show(msg, type=type, duration=duration, id=nid)
        else:
            ui.notification_show(msg, type=type, duration=duration)

    def _notify(msg, type="message", duration=5):
        if depth[0] and nid:
            held.append((str(msg), type, duration))
        else:
            _show(msg, type, duration)
        _log(msg, type)

    @contextmanager
    def action():
        """One action of the panel, one result line: what the action says inside this block is shown together, as ONE line, when the block ends (also when it ends by an error
        or a return). Without a panel it changes nothing."""
        depth[0] += 1
        try:
            yield
        finally:
            depth[0] -= 1
            if depth[0] == 0 and held:
                lines, kind, duration = combine(list(held))
                held.clear()
                _show(lines[0] if len(lines) == 1 else ui.div(*[ui.div(line) for line in lines]), kind, duration)

    def as_one_result(fn):
        """Decorator: the whole call of `fn` is one action of the panel, so what it says is ONE result line."""
        @wraps(fn)
        def wrapper(*args, **kwargs):
            with action():
                return fn(*args, **kwargs)
        return wrapper

    _notify.action = action
    _notify.as_one_result = as_one_result
    return _notify
