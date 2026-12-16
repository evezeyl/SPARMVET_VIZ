"""Who may use BLUEPRINT's Claude helper, and where the API key comes from (slice BP-S16b; design of BLUEPRINT round 2, section 7.3; D-1143, D-1146, D-1152).

Two levels of on and off. Off at either level never affects building a recipe through the screens (D-1143, D-1146): the building code imports nothing of this
module or of the adapters, and the adapters are made here only when both levels are on.

- LEVEL 1, the deployment (D-1146): `deployment_helper` reads the flag `blueprint_agent_enabled` and the `blueprint_agent:` block of the app features file (ADR-076)
  and says whether the helper exists at all and which backends (the command line, the API) the deployment allows. Off: nothing of the helper is made; `anthropic`
  and `keyring` are never imported and `claude` is never started (ADR-071).
- LEVEL 2, the person (D-1143), only inside an allowed deployment: `HelperPreferences` (a switch, and the backend when the deployment allows both). `status` joins
  the two levels and says in a sentence why the helper is not usable. When the deployment allows both backends the person chooses; the app does not pick one
  for them.

THE KEY (D-1143: each person's key is used by that person only and kept safely; the credential rule: never in a recipe, a session, a log or an export). `ApiKeyHolder`
holds, in this order of use: the key typed in the panel (only in the memory of that holder, never bound to an output, never pickled, never in `repr`), the key
remembered in the system keyring (only when the deployment is for one user: the keyring belongs to the account that runs the app, D-1152), and the deployment's own
environment variable (only when the caller names it: the deployment says so, design 7.3). `keyring` is imported only where it is offered (D-1152). A failing keyring
is told in a plain sentence that never holds the key.

THE DEPLOYMENT KEYS (slice S16c, D-1157; read by `app/shared/helper_deployment.py`, checked at start by the validator): `users` (top level of the deployment file; a
missing line counts as many) decides that the keyring is offered only on `one` and that the command line is not used on `many` (the app starts with the helper off and says why, D-1300); `backends` lists the allowed
backends (absent: the one the older key `backend` names); `key: deployment` says that the deployment's own key is used. `deployment_helper` takes `users` from
the caller (the deployment file) and `key_holder` makes the holder from them. No file names the folder of the preferences file (the caller gives the path).
The deployment's `instructions_file` is NOT read here:
the app's part of the instructions is not named by any deployment key (D-1150, `helper_request.APP_INSTRUCTIONS_FILE`), so it cannot be given twice.

PROVISIONAL (the builder's; the owner has not seen them): the helper is OFF until the person switches it on; with both backends allowed nothing is chosen until the
person chooses; a block `enabled: false` inside `blueprint_agent:` turns the helper off (it only ever turns it off); the file of the preferences (JSON with
`on` and `backend`, no key) and an unreadable one counts as the defaults with a notice; every sentence.

Consumed by: the Claude panel (slice S20), `app/src/server.py` (the composition root, S20). If deleted: no deployment or person can switch the helper on or off, and no key
is held; building recipes is unaffected.

# @deps
# provides: class:DeploymentHelper, class:HelperPreferences, class:HelperStatus, class:ApiKeyHolder, class:KeyStoreError, class:KeyringNotOffered, class:HelperOff, function:deployment_helper, function:key_holder, function:status, function:load_preferences, function:save_preferences, function:make_adapter, constant:BACKEND_CLI, constant:BACKEND_API
# consumes: app/shared/helper_deployment.py (the three keys), app/blueprint/helper_adapters.py (CliAdapter, ApiAdapter; imported only inside make_adapter), keyring (imported only inside ApiKeyHolder when it is offered), anthropic (only through helper_adapters, when the API is used)
# consumed_by: app/blueprint/helper_tab.py, app/tests/test_blueprint_helper_access.py, app/tests/test_helper_deployment_keys.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 7.3), .claude/knowledge/decision_ledger.md (D-1143, D-1146, D-1152, D-1157)
# @end_deps
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Tuple

from app.shared.helper_deployment import (BACKEND_API, BACKEND_CLI, KEY_DEPLOYMENT, USERS_ONE, allowed_backends, backends_problem, effective_users,
                                          key_problem, users_problem)

# The two backends are named in app/shared/helper_deployment.py (as the deployment keys `backend` and `backends` name them, ADR-076, D-1157).
_BACKEND_WORDS = {BACKEND_CLI: "the Claude login (the claude command)", BACKEND_API: "an API key"}
_NOT_BUILT = {"local": "The 'local' backend is not built; the Claude helper is off."}

KEYRING_SERVICE = "SPARMVET-VIZ"
KEYRING_ACCOUNT = "anthropic-api-key"


class HelperOff(Exception):
    """The helper cannot be made now; the message is the plain reason."""


class KeyStoreError(Exception):
    """The key could not be stored, read or removed; one plain sentence that never holds the key."""


class KeyringNotOffered(KeyStoreError):
    """The deployment is not for one user, so the keyring is not offered (it belongs to the account that runs the app)."""


# -- level 1: the deployment ---------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class DeploymentHelper:
    """What the deployment says. `backends`: the allowed ones, in the order of `(BACKEND_CLI, BACKEND_API)`; `reason`: why it is off ('' when enabled)."""
    enabled: bool
    backends: Tuple[str, ...] = ()
    model: str = ""
    api_key_variable: str = "ANTHROPIC_API_KEY"
    reason: str = ""
    users: str = "many"                  # `one` or `many` (a missing line counts as many, D-1157)
    key_from_deployment: bool = False    # `key: deployment`: the deployment's own key may be used

    @property
    def keyring_offered(self) -> bool:
        """The keyring belongs to the account that runs the app: offered only on a deployment for one user (D-1152)."""
        return self.enabled and self.users == USERS_ONE

    @property
    def deployment_variable(self) -> Optional[str]:
        """The name of the environment variable of the deployment's own key, or None when the deployment names no own key."""
        return self.api_key_variable if self.enabled and self.key_from_deployment else None


def deployment_helper(agent_flag: bool, agent_config: Optional[Mapping[str, Any]], *, blueprint_enabled: bool = True,
                      users: Any = None) -> DeploymentHelper:
    """The deployment's side. `agent_flag`: `is_enabled("blueprint_agent_enabled")`; `agent_config`: the `blueprint_agent:` block; `blueprint_enabled`: the agent needs
    BLUEPRINT (the validator refuses the other case at start, Rule 7; checked again here so that no adapter is made without it); `users`: the `users` line of the
    deployment file (None when it is missing: counts as many, D-1157). The allowed backends are the list `backends`, or the one the key `backend` names when
    there is no list (S16c). The command line is never allowed on a deployment for many users (the app starts with the helper off and says why, D-1300; checked again here)."""
    if not agent_flag:
        return DeploymentHelper(False, reason="The Claude helper is not offered by this deployment.")
    if not blueprint_enabled:
        return DeploymentHelper(False, reason="The Claude helper needs BLUEPRINT, which this deployment does not offer.")
    config = dict(agent_config or {})
    if config.get("enabled") is False:
        return DeploymentHelper(False, reason="The Claude helper is switched off in the deployment's settings.")
    for name, problem in (("users", users_problem(users) if users is not None else ""),
                          ("backends", backends_problem(config["backends"]) if "backends" in config else ""),
                          ("key", key_problem(config["key"]) if "key" in config else "")):
        if problem:
            return DeploymentHelper(False, reason=f"{problem} The Claude helper is off.")
    who = effective_users(users)
    if "backends" in config:
        backends = allowed_backends(config)
    else:
        backend = config.get("backend", "disabled")
        if backend == "disabled":
            return DeploymentHelper(False, reason="The Claude helper is switched off in the deployment's settings (backend: disabled).")
        if backend in _NOT_BUILT:
            return DeploymentHelper(False, reason=_NOT_BUILT[backend])
        if backend not in (BACKEND_CLI, BACKEND_API):
            return DeploymentHelper(False, reason=f"The deployment names a Claude backend that does not exist ('{backend}'); the Claude helper is off. "
                                                  f"The backends are {BACKEND_CLI} and {BACKEND_API}.")
        backends = (backend,)
    if BACKEND_CLI in backends and who != USERS_ONE:
        return DeploymentHelper(False, reason="The Claude login (the claude command) belongs to the account that runs the app, so it is not allowed on a deployment "
                                              "for several users. Write users: one in the deployment file, or allow only the API key; the Claude helper is off.")
    model = str(config.get("model") or "").strip()
    if not model:
        return DeploymentHelper(False, reason="The deployment does not name the model for the Claude helper (blueprint_agent.model); the Claude helper is off.")
    variable = str(config.get("api_key_env") or "").strip() or "ANTHROPIC_API_KEY"
    return DeploymentHelper(True, backends, model, variable, users=who, key_from_deployment=config.get("key") == KEY_DEPLOYMENT)


def key_holder(deployment: DeploymentHelper, **options: Any) -> "ApiKeyHolder":
    """The holder of the key for a deployment: the keyring only on a deployment for one user, the deployment's own variable only when the deployment says
    `key: deployment`. `options` go to `ApiKeyHolder` (the tests give `keyring_module`, `environ`)."""
    return ApiKeyHolder(keyring_offered=deployment.keyring_offered, deployment_variable=deployment.deployment_variable, **options)


# -- level 2: the person ------------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class HelperPreferences:
    """The person's own choices. Never holds a key."""
    on: bool = False
    backend: Optional[str] = None


@dataclass(frozen=True)
class LoadedPreferences:
    preferences: HelperPreferences
    notice: str = ""          # '' when the file was read or there is none; a plain sentence when it was unreadable and the defaults are used


def load_preferences(path: Optional[Path]) -> LoadedPreferences:
    """The person's preferences from `path`. No file: the defaults (off). A file that cannot be read, is not what the app writes or names a backend that
    does not exist: the defaults and a notice (nothing is guessed from it)."""
    if path is None or not Path(path).exists():
        return LoadedPreferences(HelperPreferences())
    name = Path(path).name
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return LoadedPreferences(HelperPreferences(), f"The file {name} with your Claude helper settings cannot be read; the helper is off until you set it again.")
    on, backend = (data.get("on"), data.get("backend")) if isinstance(data, dict) else (None, None)
    if not isinstance(on, bool) or backend not in (None, BACKEND_CLI, BACKEND_API):
        return LoadedPreferences(HelperPreferences(), f"The file {name} with your Claude helper settings is not in the form the app writes; the helper is off until you set it again.")
    return LoadedPreferences(HelperPreferences(on, backend))


def save_preferences(path: Path, preferences: HelperPreferences) -> None:
    """Write the preferences (a switch and a backend name, nothing else) to `path`, replacing the file in one step."""
    if preferences.backend not in (None, BACKEND_CLI, BACKEND_API):
        raise ValueError(f"'{preferences.backend}' is not a Claude backend")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"on": bool(preferences.on), "backend": preferences.backend}, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


@dataclass(frozen=True)
class HelperStatus:
    """What the panel shows. `enabled`: both levels are on; `usable`: enabled and a backend is chosen; `backend`: the one that will be used (None until chosen);
    `choices`: the backends the person may choose between (empty when the deployment fixes it); `off_at`: 'deployment', 'user' or '' ; `reason`: the plain sentence."""
    enabled: bool
    usable: bool
    backend: Optional[str]
    choices: Tuple[str, ...]
    off_at: str
    reason: str


def status(deployment: DeploymentHelper, preferences: HelperPreferences) -> HelperStatus:
    if not deployment.enabled:
        return HelperStatus(False, False, None, (), "deployment", deployment.reason)
    if not preferences.on:
        return HelperStatus(False, False, None, (), "user", "The Claude helper is switched off. Switch it on to ask Claude for help with the recipe.")
    allowed = deployment.backends
    if len(allowed) == 1:
        note = ""
        if preferences.backend not in (None, allowed[0]):
            note = f"This deployment allows only {_BACKEND_WORDS[allowed[0]]}."
        return HelperStatus(True, True, allowed[0], (), "", note)
    if preferences.backend in allowed:
        return HelperStatus(True, True, preferences.backend, allowed, "", "")
    return HelperStatus(True, False, None, allowed, "", "Choose how Claude is reached: " + " or ".join(_BACKEND_WORDS[b] for b in allowed) + ".")


# -- the key -------------------------------------------------------------------------------------------------------------------------------------------------

class ApiKeyHolder:
    """The API key of one person's session. Typed key: in memory here only. Keyring: only when `keyring_offered` (a deployment for one user). Deployment key:
    only when `deployment_variable` names the environment variable (the deployment says so). `keyring_module` and `environ` are for the tests."""

    def __init__(self, *, keyring_offered: bool = False, deployment_variable: Optional[str] = None, keyring_module: Any = None,
                 environ: Optional[Mapping[str, str]] = None) -> None:
        self._offered = bool(keyring_offered)
        self._variable = (deployment_variable or "").strip() or None
        self._module = keyring_module
        self._environ = os.environ if environ is None else environ
        self._typed: Optional[str] = None
        self.problem = ""          # the last plain sentence about a source that failed (the panel shows it); never holds a key

    # never reveal the key by accident
    def __repr__(self) -> str:
        return f"ApiKeyHolder(source={self.source()!r})"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("an ApiKeyHolder holds a key and cannot be copied into a file or another process")

    @property
    def deployment_variable(self) -> Optional[str]:
        return self._variable

    @property
    def keyring_offered(self) -> bool:
        return self._offered

    def _keyring(self) -> Any:
        if not self._offered:
            raise KeyringNotOffered("The system keyring is not offered here: this deployment may be used by several people, and the keyring belongs to the account "
                                    "that runs the app. Type the key again in each session.")
        if self._module is not None:
            return self._module
        try:
            import keyring                                   # only where the keyring is offered (D-1152)
        except ImportError:
            raise KeyStoreError("The keyring package is not installed in this app; the key cannot be remembered on this computer.")
        return keyring

    def type_key(self, key: str) -> None:
        """Hold the key typed in the panel for this session. An empty key, or one with spaces inside, is refused (it is not echoed)."""
        text = str(key or "").strip()
        if not text:
            raise ValueError("No key was typed.")
        if any(ch.isspace() for ch in text):
            raise ValueError("The key has spaces or line breaks inside; it was not kept. Paste the key alone.")
        self._typed = text

    def forget_typed(self) -> None:
        self._typed = None

    def end(self) -> None:
        """The session ends: the typed key is dropped. What is remembered in the keyring stays there (the person chose it)."""
        self._typed = None
        self.problem = ""

    def remember(self) -> None:
        """Keep the typed key in the system keyring ("Remember on this computer"). Only where the keyring is offered."""
        module = self._keyring()
        if not self._typed:
            raise KeyStoreError("There is no typed key to remember. Type the key first.")
        try:
            module.set_password(KEYRING_SERVICE, KEYRING_ACCOUNT, self._typed)
        except Exception as error:                           # every keyring backend has its own errors; none may carry the key into a message
            raise KeyStoreError(f"The system keyring did not keep the key ({error.__class__.__name__}). The key is held for this session only.") from None

    def forget_remembered(self) -> None:
        module = self._keyring()
        try:
            module.delete_password(KEYRING_SERVICE, KEYRING_ACCOUNT)
        except Exception as error:
            if error.__class__.__name__ == "PasswordDeleteError":     # nothing was remembered: nothing to remove
                return
            raise KeyStoreError(f"The system keyring did not remove the key ({error.__class__.__name__}).") from None

    def _remembered(self) -> Optional[str]:
        if not self._offered:
            return None
        try:
            value = self._keyring().get_password(KEYRING_SERVICE, KEYRING_ACCOUNT)
        except KeyStoreError as error:
            self.problem = str(error)
            return None
        except Exception as error:
            self.problem = f"The system keyring could not be read ({error.__class__.__name__}); it is not used."
            return None
        return value or None

    def _deployment(self) -> Optional[str]:
        return (self._environ.get(self._variable) or None) if self._variable else None

    def source(self) -> Optional[str]:
        """'typed', 'keyring', 'deployment' or None: where the key in use comes from."""
        if self._typed:
            return "typed"
        if self._remembered():
            return "keyring"
        if self._deployment():
            return "deployment"
        return None

    def key(self) -> Optional[str]:
        """The key in use, or None. Read at each call by the adapter; never kept by it."""
        return self._typed or self._remembered() or self._deployment()

    def describe(self) -> str:
        where = self.source()
        if where is None:
            return "No API key yet. Type your key, or switch to the Claude login."
        return {"typed": "Your key, typed in this session, is used. It is forgotten when the session ends.",
                "keyring": "Your key, remembered on this computer, is used.",
                "deployment": "This app's own key is used."}[where]


# -- making an adapter ---------------------------------------------------------------------------------------------------------------------------------------

def make_adapter(deployment: DeploymentHelper, preferences: HelperPreferences, holder: ApiKeyHolder, **options: Any) -> Any:
    """The adapter for the person's backend, only when both levels are on and a backend is chosen; else `HelperOff` with the plain reason and NOTHING imported or
    started. The adapter classes (and through them `anthropic`) are imported here, not at the top of the module. `options` go to the adapter class (the tests give
    `command`, `env`, `client_factory`)."""
    state = status(deployment, preferences)
    if not state.usable:
        raise HelperOff(state.reason)
    from app.blueprint.helper_adapters import ApiAdapter, CliAdapter
    if state.backend == BACKEND_CLI:
        return CliAdapter(deployment.model, **options)
    return ApiAdapter(deployment.model, key=holder.key, key_name=holder.deployment_variable, **options)
