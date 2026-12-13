"""The deployment keys of BLUEPRINT's Claude helper: `users`, `backends`, `key` (slice BP-S16c; D-1146, D-1151, D-1152, D-1157; design of BLUEPRINT round 2, 7.3).

One place that reads and judges the three keys, so that the startup validator (`app/modules/app_features_validator.py`) and the helper's own access rules
(`app/blueprint/helper_access.py`) say the same thing. Pure functions, no Shiny, no `anthropic`, no `keyring`.

- `users` (top level of the DEPLOYMENT file, D-1157): `one` or `many`; a missing line counts as `many`. The keyring is offered only on `one` (D-1152); the command
  line (the login of the account that runs the app) is not offered on `many`: the app starts with the helper OFF for the run and says why (D-1300; it no longer
  refuses to start, `helper_off_reason`).
- `backends` (in the block `blueprint_agent:` of the app features file, D-1157): the list of the allowed backends, `claude_cli` and/or `claude_api`.
  Absent: the one backend the older key `backend` names, as before (the old chat panel still reads `backend` until slice S21 retires it).
- `key` (in the same block; PROVISIONAL, the form of the design is a proposal that Eve has not confirmed): `deployment` says that the deployment's own key
  (the variable `api_key_env`) is used. Absent: no deployment key.

Words the operator sees are PROVISIONAL.

# @deps
# provides: function:helper_off_reason, function:users_problem, function:backends_problem, function:key_problem, function:effective_users, function:allowed_backends, constant:BACKEND_CLI, constant:BACKEND_API, constant:USERS_ONE, constant:USERS_MANY, constant:KEY_DEPLOYMENT
# consumes: none
# consumed_by: app/modules/app_features_validator.py, app/src/bootloader.py, app/handlers/home_theater.py, app/blueprint/helper_access.py, app/tests/test_helper_deployment_keys.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 7.3), .claude/knowledge/decision_ledger.md (D-1146, D-1152, D-1157)
# @end_deps
"""
from __future__ import annotations

from typing import Any, Mapping, Optional, Tuple

BACKEND_CLI = "claude_cli"
BACKEND_API = "claude_api"
BACKENDS = (BACKEND_CLI, BACKEND_API)
USERS_ONE = "one"
USERS_MANY = "many"
KEY_DEPLOYMENT = "deployment"


def users_problem(value: Any) -> str:
    """'' when the value of a `users` line is fine; else one plain sentence. Call it only when the line is there (a missing line counts as many); an empty
    line (None) is not a value."""
    if value in (USERS_ONE, USERS_MANY):
        return ""
    return f"users: {value!r} is not a value the app knows. Write users: one (one person uses this deployment) or users: many; a missing line counts as many."


def effective_users(value: Any) -> str:
    """`one` or `many` from the deployment's `users` value (None when the line is missing); a missing line counts as many (D-1157). A wrong value is
    `users_problem`'s to refuse; here it counts as many too, the safe side."""
    return USERS_ONE if value == USERS_ONE else USERS_MANY


def backends_problem(value: Any) -> str:
    """'' when the value of a `backends` line is fine; else one plain sentence (not a list, empty, an unknown name, a name twice). Call it only when the line is there."""
    if not isinstance(value, (list, tuple)):
        return f"backends must be a list such as [{BACKEND_CLI}, {BACKEND_API}]; it is {value!r}."
    if not value:
        return f"backends is empty: name at least one of {BACKEND_CLI} and {BACKEND_API}, or switch the helper off with blueprint_agent_enabled: false."
    for name in value:
        if name not in BACKENDS:
            return f"backends names {name!r}, which is not an allowed backend. The allowed names are {BACKEND_CLI} and {BACKEND_API}."
    if len(set(value)) != len(value):
        return "backends names the same backend twice."
    return ""


def key_problem(value: Any) -> str:
    """'' when the value of a `key` line is fine; else one plain sentence. Call it only when the line is there."""
    if value == KEY_DEPLOYMENT:
        return ""
    return f"key: {value!r} is not a value the app knows. Write key: {KEY_DEPLOYMENT} (the deployment's own key) or leave the line out."


def allowed_backends(block: Optional[Mapping[str, Any]]) -> Tuple[str, ...]:
    """The backends the block allows, in the order of BACKENDS. `backends` when present and valid; else the one the older key `backend` names (none for
    `disabled`, `local`, a missing or an unknown name). A `backends` that is not valid allows none."""
    config = dict(block or {})
    if "backends" in config:
        if backends_problem(config["backends"]):
            return ()
        return tuple(b for b in BACKENDS if b in config["backends"])
    backend = config.get("backend")
    return (backend,) if backend in BACKENDS else ()


def helper_off_reason(block: Optional[Mapping[str, Any]], users_value: Any, helper_on: bool) -> str:
    """D-1300: '' when nothing is wrong; else the one plain sentence that says why the Claude helper is OFF for this run: the helper is on, the command line
    (the Claude login of the account that runs the app) is allowed, and the deployment does not say `users: one` (a missing line counts as many). A `users`
    value the app does not know is not this case (the validator refuses it); the same for a bad `backends` list. Words PROVISIONAL."""
    if not helper_on or users_problem(users_value) and users_value is not None:
        return ""
    if BACKEND_CLI not in allowed_backends(block) or effective_users(users_value) == USERS_ONE:
        return ""
    return ("The Claude helper is off: this deployment does not say `users: one`, and the Claude login of the account that runs the app would be shared by every user. "
            f"Add `users: one` to the deployment file for a single-user computer, or allow only the API key (`backends: [{BACKEND_API}]`).")
