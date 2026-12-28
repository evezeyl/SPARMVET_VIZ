"""Names that were renamed by the configuration rename (ADR-091) and must fail loudly.

Why: an old launch variable or an old key must not work silently (ADR-077, ADR-088) and
must not be ignored silently either: the operator gets a message that names the new one.
Pure module: no Shiny, no I/O. Used by the bootloader at startup and by the validators.
"""
from utils.filter_values import HAS_VALUE
from app.modules.button_words import ADD_LABEL, TRY_LABEL
from app.modules.deployment_error import DeploymentError

# old environment variable -> new environment variable (None: removed, no replacement)
RENAMED_ENV_VARS = {
    "SPARMVET_PERSONA": "SPARMVET_APP_FEATURES",
    "SPARMVET_PROFILE": "SPARMVET_DEPLOYMENT",
    "SPARMVET_CONNECTOR": None,
}

# keys of a deployment file: old -> new
RENAMED_DEPLOYMENT_KEYS = {
    "default_persona": "default_app_features",
    "default_manifest": "default_data_analysis_recipe",
    "prefer_discovery": "pipeline_data (the file a pipeline writes, listing the data file of each table)",
    "data_ingestion_enabled": "app_features_override: {data_ingestion_enabled: ...}",
}

# keys removed from a deployment file: old -> what to know now (names pass, D-0479)
REMOVED_DEPLOYMENT_KEYS = {
    "deployment_name": "a deployment has no name key; the banner's ui_label is what the user sees. A description of the file may be written "
                       "as a comment at the top of it",
    # W5 (D-0967, D-0968; PROVISIONAL words): neither a recipe's path nor the table id finds a data file any more
    "data_lookup": "a recipe names no data file and nothing looks for one by the table id: a pipeline lists its data in the file named by "
                   "pipeline_data, and a template's example data is in its example-data file (<template id>.data.yaml)",
}

# keys of the banner block (branding.banner) of a deployment file: old -> new (D-0411)
RENAMED_BANNER_KEYS = {
    "title": "ui_label",
    "subtitle": "description",
}

# keys of the locations block of a deployment file: old -> new
RENAMED_LOCATION_KEYS = {
    "user_sessions": "user_data",
    "manifests": "data_analysis_recipes",
}

# keys removed from the locations block of a deployment file: old -> what to know now (D-0731, session register slice S2)
REMOVED_LOCATION_KEYS = {
    "cache": "the location `cache` is removed: delete this line; the stored tables are kept in the app's own folder under the user's place",
    "curated_data": "the location `cache` is removed: delete this line; the stored tables are kept in the app's own folder under the user's place",
    # D-1102 (Eve, 2026-12-07): nothing reads it since D-0968 (a recipe names no data file); refused like `cache` was, with what to do now
    "raw_data": "the location `raw_data` is removed: nothing reads it any more (a recipe names no data file); delete this line. The data of a recipe comes from the files you upload "
                "in Data Import, from the example-data file of the template (<template id>.data.yaml) or from the file a pipeline writes (pipeline_data)",
}

# top-level keys of an app features file: old -> new
RENAMED_APP_FEATURES_KEYS = {
    "display_name": "ui_label",
    "features": "flags",
    "manifest_selector": "data_analysis_recipe_selector",
    "theme_css": "branding.theme_css in the deployment file",
    "ui_banner": "branding.banner in the deployment file",
}

# top-level keys removed from an app features file: old -> what to know now (names pass, D-0411, D-0481)
REMOVED_APP_FEATURES_KEYS = {
    "name": "the id of an app features file is its file name; write ui_label for the name shown to the user",
    "persona_id": "the id of an app features file is its file name; write ui_label for the name shown to the user",
    "ui_title": "the banner of a recipe is its info.ui_label; to hide it write show_recipe_name: false in the branding block of the deployment file",
}

# keys removed from the blueprint_agent block of an app features file: old -> (why it is gone, '' when the fix says it all; what to write now)
# (BP-S16c, D-1157; D-1857: a deployment never gives an API key that others use; PROVISIONAL words)
_OWN_KEY = ("each person types their own API key in the Claude tab of BLUEPRINT, or, where the deployment says users: one, uses their own Claude login "
            "(backends: [claude_cli])")
REMOVED_BLUEPRINT_AGENT_KEYS = {
    "backend": ("", "write backends, the list of the allowed backends, for example backends: [claude_cli] or [claude_api]; for a helper that is off write "
                    "enabled: false"),
    "key": ("it let a deployment give its own API key to everyone who uses it, and a deployment gives no key that others use: each person gives their own",
            _OWN_KEY),
    "api_key_env": ("it named the variable of the deployment's own API key, and a deployment gives no key that others use: each person gives their own",
                    _OWN_KEY),
}

# keys inside the flags block of an app features file: old -> new
RENAMED_FLAG_KEYS = {
    "show_persona_badge": "show_app_features_badge",
    "manifest_edit_enabled": "data_analysis_recipe_edit_enabled",
}

# flags that were retired: old -> what to use now (no silent alias, ADR-077)
RETIRED_FLAG_KEYS = {
    "wrangle_studio_enabled": "blueprint_enabled (it now controls the Blueprint Architect tab, its panels and its state)",
    "developer_mode_enabled": "blueprint_enabled for the Blueprint Architect and test_lab_enabled for the Test Lab",
}

# names of shipped app features files: old -> new
RENAMED_APP_FEATURES_NAMES = {
    "project-independent": "standalone",
}

# panel types in the sidebar slot lists of an app features file: old -> new
RENAMED_PANEL_TYPES = {
    "project_info": "data_analysis_recipe_info",
}

# keys written into saved sessions (assembly.json, t3_*.json): old -> new. The old `t3_recipe*` keys are not listed any more (FLOW-3, D-0665): a file with them is older than format 6
# and is refused as a whole by its number (D-0312), never converted.
RENAMED_SESSION_KEYS = {
    "manifest_id": "data_analysis_recipe_id",
    "manifest_sha256": "data_analysis_recipe_sha256",
}

_REF = "issue evezeyl/SPARMVET_VIZ#27 (configuration rename)"


def renamed_env_var_errors(environ) -> list[DeploymentError]:
    errors = []
    for old, new in RENAMED_ENV_VARS.items():
        if not environ.get(old):
            continue
        if new is None:
            problem = f"The environment variable {old} was removed."
            fix = f"Unset {old}. To use another deployment file set SPARMVET_DEPLOYMENT."
        else:
            problem = f"The environment variable {old} was renamed to {new}."
            fix = f"Set {new} with the same value and unset {old}."
        errors.append(DeploymentError(
            component="Bootloader", problem=problem,
            location=f"{old} is set in the environment", fix=fix,
            who="operator", reference=_REF,
        ))
    return errors


def renamed_deployment_key_errors(config: dict, where: str) -> list[DeploymentError]:
    return [
        DeploymentError(
            component="Bootloader",
            problem=f"The deployment key '{old}' was renamed to '{new}'.",
            location=f"{old} in {where}",
            fix=f"Rename the key '{old}' to '{new}' in {where}.",
            who="operator",
            reference=_REF,
        )
        for old, new in RENAMED_DEPLOYMENT_KEYS.items()
        if old in config
    ] + [
        DeploymentError(
            component="Bootloader",
            problem=f"The deployment key '{old}' was removed: {why}.",
            location=f"{old} in {where}",
            fix=f"Delete the key '{old}' from {where}.",
            who="operator",
            reference=_REF,
        )
        for old, why in REMOVED_DEPLOYMENT_KEYS.items()
        if old in config
    ] + [
        DeploymentError(
            component="Bootloader",
            problem=f"The banner key '{old}' was renamed to '{new}'.",
            location=f"branding.banner.{old} in {where}",
            fix=f"Rename the key '{old}' to '{new}' in the banner block of {where}.",
            who="operator",
            reference=_REF,
        )
        for old, new in RENAMED_BANNER_KEYS.items()
        if old in ((config.get("branding") or {}).get("banner") or {})
    ] + [
        DeploymentError(
            component="Bootloader",
            problem=f"The location '{old}' was renamed to '{new}'.",
            location=f"locations.{old} in {where}",
            fix=f"Rename the location '{old}' to '{new}' in {where}.",
            who="operator",
            reference=_REF,
        )
        for old, new in RENAMED_LOCATION_KEYS.items()
        if old in (config.get("locations") or {})
    ] + [
        DeploymentError(
            component="Bootloader",
            problem=f"The location '{old}' was removed: {why}.",
            location=f"locations.{old} in {where}",
            fix=f"Delete the line '{old}' from the locations block of {where}.",
            who="operator",
            reference=_REF,
        )
        for old, why in REMOVED_LOCATION_KEYS.items()
        if old in (config.get("locations") or {})
    ]


def renamed_app_features_key_errors(config: dict, where: str) -> list[DeploymentError]:
    errors = []
    for old, new in RENAMED_APP_FEATURES_KEYS.items():
        if old in config:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The app features key '{old}' was renamed to '{new}'.",
                location=f"{old} in {where}",
                fix=f"Rename the key '{old}' to '{new}' in {where}.",
                who="operator",
                reference=_REF,
            ))
    for old, why in REMOVED_APP_FEATURES_KEYS.items():
        if old in config:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The app features key '{old}' was removed: {why}.",
                location=f"{old} in {where}",
                fix=f"Delete the key '{old}' from {where}.",
                who="operator",
                reference=_REF,
            ))
    agent = config.get("blueprint_agent")
    for old, (why, instead) in REMOVED_BLUEPRINT_AGENT_KEYS.items():
        if isinstance(agent, dict) and old in agent:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The key blueprint_agent.{old} was removed" + (f": {why}." if why else "."),
                location=f"blueprint_agent.{old} in {where}",
                fix=f"Delete the line '{old}' from the blueprint_agent block of {where}; {instead}.",
                who="operator", reference=_REF,
            ))
    selector = config.get("data_analysis_recipe_selector") or {}
    for old in ("fixed_data_analysis_recipe", "fixed_manifest"):
        if old in selector:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The key '{old}' no longer exists: an app features file names no recipe.",
                location=f"data_analysis_recipe_selector.{old} in {where}",
                fix="Delete it and set default_data_analysis_recipe in the deployment file "
                    "(or SPARMVET_DATA_ANALYSIS_RECIPE for one run).",
                who="operator", reference=_REF,
            ))
    flags = config.get("flags", config.get("features", {})) or {}
    for old, new in RENAMED_FLAG_KEYS.items():
        if old in flags:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The flag '{old}' was renamed to '{new}'.",
                location=f"{old} in {where}",
                fix=f"Rename the flag '{old}' to '{new}' in {where}.",
                who="operator",
                reference=_REF,
            ))
    for old, use in RETIRED_FLAG_KEYS.items():
        if old in flags:
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"The flag '{old}' was retired; it is read by nothing any more.",
                location=f"{old} in {where}",
                fix=f"Delete '{old}' from {where}. Use {use}.",
                who="operator",
                reference=_REF,
            ))
    return errors


def legacy_session_problem(raw: dict, where: str, origin: str = "stored") -> str | None:
    """A message naming the fix when a session file uses keys from before the rename, else None. `origin` (`_way_out`) says where the file is."""
    old = [k for k in RENAMED_SESSION_KEYS if k in raw]
    if not old:
        return None
    pairs = ", ".join(f"'{k}' is now '{RENAMED_SESSION_KEYS[k]}'" for k in old)
    # an imported zip or bundle stored nothing, so there is no file to edit and no session to delete
    way_out = "Rename these keys in that file, or delete the session and start a new one from the template." if origin == "stored" else _way_out(origin)
    return f"{where} was saved before the configuration rename ({pairs}). {way_out}"


# Audit steps. A step the app cannot apply is refused with a plain message and never skipped in silence (Eve, 2026-11-15; PLOT-TABLE-ORDER-1).
# Refused: a type that is not known, a type that was removed (AUDIT-RAWYAML-REMOVE-1, Eve 2026-11-12, removed 2026-11-15; nothing creates it
# any more; the tombstone expires with Phase 40) and a step that lacks what it needs to run. One rule for the audit list, a stored session
# file, an imported session zip and the audit record of an imported bundle; `active` does not matter (nothing creates an inactive step today).
# `random_seed` is the seed pin the export adds to its audit record; it is known, and it is not a data step.
KNOWN_AUDIT_STEP_TYPES = ("filter_row", "exclusion_row", "drop_column", "random_seed")
REMOVED_AUDIT_STEP_TYPES = {
    "developer_raw_yaml": "a raw piece of recipe text, which no screen created any more",
    "aesthetic_override": "a change of the colours or the theme of a plot, which only the recipe decides now",
}
_STEP_NOUNS = {"filter_row": "a row filter", "exclusion_row": "a row exclusion", "drop_column": "a column removal"}      # the kinds in words: no message shows a name of the file
_STEP_NEEDS = {"filter_row": ("column", "op", "value"), "exclusion_row": ("column", "op", "value"), "drop_column": ("column",)}
_NEEDS_WORDS = {"column": "the column", "op": "the operator", "value": "the value"}

# What the user can do in the app.
FIX_IN_APP = f"start a new session from the template and add the filter or the column removal again with {TRY_LABEL} and {ADD_LABEL}"


def audit_step_defect(step, type_key: str = "node_type", flat: bool = False, place_required: bool = False) -> str | None:
    """Why the app cannot apply this audit step, in a few words, or None when it can.

    `type_key` is `node_type` in a session file and in the audit list and `action` in the `audit_steps.yaml` of a bundle, where the
    parameters sit in the step itself (`flat`). `place_required`: a step of a session file must say where it is written (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>` or `PS:<steps for this plot>`):
    every audit step is written at a place, none in a per-plot list.
    """
    if not isinstance(step, dict):
        return "it is not a step (a mapping with a type and parameters)"
    kind = step.get(type_key)
    if kind in REMOVED_AUDIT_STEP_TYPES:
        return f"it is a kind of step that was removed from the app ({REMOVED_AUDIT_STEP_TYPES[kind]}), so it cannot be applied"
    if kind not in KNOWN_AUDIT_STEP_TYPES:
        return "it is a kind of step this app does not know, so it cannot be applied"
    if place_required and not str(step.get("place") or "").partition(":")[2]:
        return "it does not say at which table or plot it is written, so it cannot be applied"
    params = step if flat else (step.get("params") or {})
    needs = [k for k in _STEP_NEEDS.get(kind, ()) if not (k == "value" and params.get("op") == HAS_VALUE)]      # `has a value` takes no value
    missing = [k for k in needs if params.get(k) is None or params.get(k) == ""]
    if missing:
        return f"{_STEP_NOUNS[kind]} needs {' and '.join(_NEEDS_WORDS[k] for k in missing)} and it has none, so it cannot be applied"
    return None


def _way_out(origin: str) -> str:
    """What the user does when a file is refused, by where the file is: a session the app stores, a session zip, or an export bundle (words PROVISIONAL)."""
    if origin == "stored":
        return f"Delete this session with Delete Session in the Session panel, then {FIX_IN_APP}."
    if origin == "zip":
        return f"Nothing was imported. To go on, {FIX_IN_APP}."
    if origin == "bundle":
        return f"Nothing was imported. The steps of this export are listed in its file audit_steps.yaml: {FIX_IN_APP}."
    raise ValueError(f"origin must be 'stored', 'zip' or 'bundle', not {origin!r}")


def refused_audit_step_problem(steps: list, where: str, type_key: str = "node_type", flat: bool = False, place_required: bool = False, origin: str = "stored") -> str | None:
    """A message naming the first audit step of the list `steps` that the app cannot apply, else None. `origin` (`_way_out`) says where the file is."""
    number = 0
    for step in steps or []:
        if isinstance(step, dict) and step.get(type_key) == "random_seed":
            continue
        number += 1
        defect = audit_step_defect(step, type_key, flat, place_required)
        if defect:
            reason = f', reason: "{step["reason"]}"' if isinstance(step, dict) and step.get("reason") else ""
            ident = f"id {step.get('id', '?')}" if isinstance(step, dict) and step.get("id") else "no id"
            return (f"{where} cannot be read: audit step {number} ({ident}{reason}) is refused, {defect}. "
                    f"The file is refused as a whole, nothing of it is used. {_way_out(origin)}")
    return None


def refused_audit_step_in_ghost(raw: dict, where: str, origin: str = "stored") -> str | None:
    """`refused_audit_step_problem` for a stored session file: its one flat list `audit_pipeline`, every step with its place."""
    steps = raw.get("audit_pipeline")
    return refused_audit_step_problem(steps, where, place_required=True, origin=origin) if isinstance(steps, list) else None
