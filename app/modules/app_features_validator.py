"""
@deps
provides: class:AppFeaturesValidator
consumes: config/app_features/*.yaml, app/modules/deployment_error.py, app/shared/helper_deployment.py (the helper keys users, backends, key; BP-S16c)
consumed_by: app/tests/test_flag_comments.py, assets/scripts/flag_comments.py, app/src/bootloader.py (ignored_requirements), app/src/server.py (validate_file with the deployment's app_features_override, D-0018), scripts/validate_app_features_config.py, scripts/audit_app_features_flags.py, app/tests/test_app_features_validator.py
doc: .claude/knowledge/architecture_decisions.md#adr-077, #adr-078, #adr-099 (Consequences: Rule 6c), .claude/rules/rules_app_features_flags.md (Rule 6, D-0018)
"""
from pathlib import Path
from typing import Optional
import yaml

from app.modules.deployment_error import DeploymentError
from app.shared.helper_deployment import BACKEND_API, BACKEND_CLI, backends_problem, helper_off_reason, users_problem

# The slot of the right panel of HOME where the reason of an audit step is written (`sidebar_registry.PANEL_REGISTRY`, gate `t3_sandbox_enabled`).
AUDIT_SLOT = "audit_stack"

# All feature flags that every template must declare
_REQUIRED_FLAGS = [
    "interactivity_enabled",
    "t3_sandbox_enabled",
    "gallery_enabled",
    "blueprint_enabled",
    "test_lab_enabled",
    "comparison_mode_enabled",
    "session_management_enabled",
    "import_helper_enabled",
    "export_enabled",
    "metadata_ingestion_enabled",
    "data_ingestion_enabled",
    "data_analysis_recipe_edit_enabled",
    "blueprint_agent_enabled",
]

# Child flags that require their master gate to be True — soft cascade.
# These are SILENTLY SUPPRESSED by the bootloader and produce a Rule 5 WARNING.
# Exception (D-1535): comparison_mode_enabled with interactivity off is FATAL (Rule 6b), never suppressed.
# Reason: there are many legacy templates with these inconsistencies and the
# silent suppression preserves backward-compatible behaviour.
_CASCADE_GATES: dict[str, list[str]] = {
    "interactivity_enabled": [
        "t3_sandbox_enabled",
        "comparison_mode_enabled",
        "session_management_enabled",
    ],
    "import_helper_enabled": ["data_ingestion_enabled"],
}

# Group D cascades — FATAL. The bootloader does NOT silently suppress these:
# the user's flag value passes through unchanged and Rule 7 raises a fatal
# error at startup if a template declares the child on while the master is off.
# Reason: these flags gate advanced/IDE features where silent divergence between
# YAML intent and runtime state is more harmful than a hard failure.
# (ADR-075 data_analysis_recipe_edit_enabled, ADR-076 blueprint_agent_enabled.)
_FATAL_CASCADE_GATES: dict[str, list[str]] = {
    "blueprint_enabled": [
        "data_analysis_recipe_edit_enabled",
        "blueprint_agent_enabled",
    ],
}

# The FATAL requirements between two flags of the audit and of comparison: (flag, needs, rule). validate() reads this table to raise them, and
# flag_requirements() reads it for the comments of the files: one source (question 331). Rule 6 (D-0018): the audit needs comparison, sessions and
# export, and comparison needs the audit; Rule 6b (D-1535): comparison needs interactivity.
_AUDIT_RULES: list[tuple[str, str, str]] = [
    ("t3_sandbox_enabled", "comparison_mode_enabled", "6"),
    ("t3_sandbox_enabled", "session_management_enabled", "6"),
    ("t3_sandbox_enabled", "export_enabled", "6"),
    ("comparison_mode_enabled", "t3_sandbox_enabled", "6"),
    ("comparison_mode_enabled", "interactivity_enabled", "6b"),
]

# Flags whose control is created only inside the panel that another flag gates: (flag, needs, panel). Not enforced by the validator (a flag on without its
# panel creates nothing and is not an error), said in the comments of the files so that the person who writes the file is told. A test checks that the
# control is not created without the panel flag (app/tests/test_flag_comments.py).
_NO_EFFECT_WITHOUT: list[tuple[str, str, str]] = [
    ("bundle_import_enabled", "export_enabled", "Export panel"),
    ("session_zip_import_enabled", "session_management_enabled", "Session panel"),
]

# Rule 9 (D-1880): whoever may upload data may also upload metadata. It holds only while the data upload itself is on, which needs `import_helper_enabled`
# (without it the data upload is ignored, `_CASCADE_GATES`), so it is a rule of three flags and not one of the pairs of `flag_requirements()`.
_UPLOAD_HELPER, _UPLOAD_DATA, _UPLOAD_METADATA = "import_helper_enabled", "data_ingestion_enabled", "metadata_ingestion_enabled"

# Requirements that are not a flag needing another flag, said in the comment of the flag (words PROVISIONAL).
_EXTRA_ON_CLAUSES: dict[str, list[str]] = {
    # D-1888 (enforced by Bootloader.get_sidebar_config)
    "test_lab_enabled": ["TEST_LAB brings its right panel (the standard one when none is written for it or it says visible: false)"],
    # Rule 6c
    "t3_sandbox_enabled": [
        f"when interactivity_enabled is on, the right panel of HOME must have a visible {AUDIT_SLOT} slot (else the app does not start)"
    ],
    # Rule 9
    _UPLOAD_DATA: [f"when {_UPLOAD_HELPER} is on, {_UPLOAD_METADATA} must be on too (else the app does not start)"],
    # Rule 8 (D-1300)
    "blueprint_agent_enabled": [
        "the Claude command line helper runs only when the deployment says users: one (else the helper is off for the run, the app starts)"
    ],
}


# The same for a flag that is off.
_EXTRA_OFF_CLAUSES: dict[str, list[str]] = {
    # Rule 9
    _UPLOAD_METADATA: [f"{_UPLOAD_DATA} must be off while {_UPLOAD_HELPER} is on (else the app does not start)"],
}


def ignored_requirements() -> list[tuple[str, str]]:
    """The (flag, needs) pairs whose flag the Bootloader switches off, with a warning, when `needs` is off (Group B and C): the Bootloader reads this list."""
    return [(f, n) for f, n, k in flag_requirements() if k == "ignored"]


def flag_requirements() -> list[tuple[str, str, str]]:
    """Every requirement between two flags that this module enforces, as (flag, needs, kind): the flag, when on, needs `needs` on.

    kind is "fatal" (the app does not start) or "ignored" (the Bootloader switches the flag off and a warning says so). Built from the
    tables above, so the comments of the app features files (flag_comment_lines) and the checks read the same rules.
    """
    rules: list[tuple[str, str, str]] = []
    rules += [(f, n, "fatal") for f, n, _ in _AUDIT_RULES]
    rules += [(child, master, "ignored") for master, kids in _CASCADE_GATES.items() for child in kids
              if not (child == "comparison_mode_enabled")]
    rules += [(child, master, "fatal") for master, kids in _FATAL_CASCADE_GATES.items() for child in kids]
    seen: set = set()
    return [r for r in rules if not (r in seen or seen.add(r))]


def _join(names: list[str], word: str) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" {word} " + names[-1]


def flag_comment_lines(flag: str) -> list[str]:
    """The comment lines (text after "# ") that say what `flag` requires; empty when it has no rule. One source for the comments in config/app_features/*.yaml."""
    rules = flag_requirements()
    on_parts: list[str] = []
    for kind, tail in (("fatal", "else the app does not start"), ("ignored", "else this flag is ignored")):
        needs = [n for f, n, k in rules if f == flag and k == kind]
        if needs:
            on_parts.append(f"{_join(needs, 'and')} must be on ({tail})")
    on_parts += [f"no effect unless {n} is on (its control is in the {panel})" for f, n, panel in _NO_EFFECT_WITHOUT if f == flag]
    on_parts += _EXTRA_ON_CLAUSES.get(flag, [])
    off_parts: list[str] = []
    for kind, tail in (("fatal", "else the app does not start"), ("ignored", "")):
        deps = [f for f, n, k in rules if n == flag and k == kind]
        if deps:
            off_parts.append(f"{_join(deps, 'and')} must be off ({tail})" if kind == "fatal" else f"{_join(deps, 'and')} {'has' if len(deps) == 1 else 'have'} no effect")
    no_effect = [f for f, n, _ in _NO_EFFECT_WITHOUT if n == flag]
    if no_effect:
        off_parts.append(f"{_join(no_effect, 'and')} {'has' if len(no_effect) == 1 else 'have'} no effect")
    off_parts += _EXTRA_OFF_CLAUSES.get(flag, [])
    lines = []
    if on_parts:
        lines.append("rule, if on: " + "; ".join(on_parts))
    if off_parts:
        lines.append("rule, if off: " + "; ".join(off_parts))
    return lines


def flags_with_rules() -> list[str]:
    """The flags that have a comment line, in a fixed order."""
    names = {f for f, _, _ in flag_requirements()} | {n for _, n, _ in flag_requirements()} | set(_EXTRA_ON_CLAUSES) | set(_EXTRA_OFF_CLAUSES) | {f for f, _, _ in _NO_EFFECT_WITHOUT} | {n for _, n, _ in _NO_EFFECT_WITHOUT}
    return sorted(names)


def deployment_comment_block() -> list[str]:
    """The comment block of config/deployment/templates/deployment_template.yaml (app_features_override): one line per flag and rule."""
    out = [
        "# app_features_override: flags written here win over the app features file; the flag rules are checked on the file and the override together.",
        "#   Example: app_features_override: {data_ingestion_enabled: false}",
        "#   What each flag asks of the others (generated from AppFeaturesValidator, checked by a test):",
    ]
    for flag in flags_with_rules():
        for line in flag_comment_lines(flag):
            out.append(f"#   {flag}: {line}")
    return out


class AppFeaturesValidator:
    """Validates app features file completeness at startup.

    Call validate() before define_server(). Errors are fatal; warnings are logged.
    """

    def validate(self, template: dict, template_path: str,
                 flag_overrides: Optional[dict] = None,
                 deployment_config: Optional[dict] = None) -> list[DeploymentError]:
        """Return a list of DeploymentError records. Empty list means template is valid.

        flag_overrides is the deployment's app_features_override block: the flag rules are
        checked on the RESOLVED flags (file plus override), the same ones the app runs with
        (Bootloader.flags), so an override cannot break a rule unseen (D-0018).

        deployment_config is the deployment file as read (BP-S16c, D-1157). Given (even an empty dict: a missing `users` line counts as many), the rules of
        the Claude helper that depend on who uses the deployment are checked; not given (None, a check of the app features file alone), they are skipped.

        Errors carry full operator-facing context (component, problem, location,
        fix, who, reference). Warnings are still printed inline for missing-flag
        and soft-cascade cases — they do not block startup.
        """
        errors: list[DeploymentError] = []
        warnings: list[str] = []

        file_features = template.get("flags", {})
        overrides = dict(flag_overrides or {})
        features = {**file_features, **overrides}

        # Rule 3: all required feature flags must be present (warn if missing, use defaults)
        for flag in _REQUIRED_FLAGS:
            if flag not in features:
                warnings.append(
                    f"Feature flag '{flag}' missing from template '{template_path}' — defaulting to False"
                )

        # Rule 4 (removed, ADR-091): an app features file names no data analysis recipe; the deployment does,
        # and the bootloader stops the app if the selector is hidden and no data analysis recipe is named.

        # Rule 6 (D-0018): the audit (t3_sandbox_enabled) requires comparison, sessions and
        # export; comparison requires the audit. FATAL, never silently rewritten.
        def _where(*flags: str) -> str:
            from_override = [f for f in flags if f in overrides]
            where = f"flags in {template_path}"
            if from_override:
                where += " and app_features_override of the deployment (" + ", ".join(from_override) + ")"
            return where

        for flag, needs, rule in _AUDIT_RULES:
            if rule != "6" or not features.get(flag, False) or features.get(needs, False):
                continue
            if flag == "t3_sandbox_enabled":
                errors.append(DeploymentError(
                    component="AppFeaturesValidator",
                    problem=(
                        f"t3_sandbox_enabled is true but {needs} is false: "
                        "the audit requires comparison, sessions and export"
                    ),
                    location=_where("t3_sandbox_enabled", needs),
                    fix=(
                        f"Set {needs}: true, or set t3_sandbox_enabled: false. "
                        "Both flags must agree."
                    ),
                    who="operator",
                    reference=".claude/rules/rules_app_features_flags.md (Rule 6)",
                    related=("t3_sandbox_enabled", needs),
                ))
            # With interactivity off, Rule 6b below is the one line for comparison (the audit is off then too: one thing said per flag).
            elif features.get("interactivity_enabled", False):
                errors.append(DeploymentError(
                    component="AppFeaturesValidator",
                    problem=(
                        "comparison_mode_enabled is true but t3_sandbox_enabled is false: "
                        "comparison requires the audit"
                    ),
                    location=_where("comparison_mode_enabled", "t3_sandbox_enabled"),
                    fix=(
                        "Set t3_sandbox_enabled: true (with session_management_enabled and "
                        "export_enabled), or set comparison_mode_enabled: false. Both flags must agree."
                    ),
                    who="operator",
                    reference=".claude/rules/rules_app_features_flags.md (Rule 6)",
                    related=("comparison_mode_enabled", "t3_sandbox_enabled"),
                ))

        # Rule 6c (ADR-099 "Consequences": the sandbox flag requires the `audit_stack` slot; D-0778, D-1491): the reason of an audit step is written in the right panel of HOME, in the slot
        # `audit_stack`. With the audit on and no such slot (or the panel not shown) no audit step can be added and nothing says why: refused at start, never rewritten.
        # Judged on the RESOLVED flag (file plus override). With interactivity off the audit is off at run time and the lines above already speak (one thing said per flag).
        # A file with no `workspaces:` has no right panel (`Bootloader.get_sidebar_config`: the right panel is not shown by default), so it is refused too. PROVISIONAL words.
        if features.get("t3_sandbox_enabled", False) and features.get("interactivity_enabled", False):
            right = ((template.get("workspaces") or {}).get("home") or {}).get("right_sidebar")
            right = right if isinstance(right, dict) else {}
            slots = [p.get("type") for p in (right.get("panels") or []) if isinstance(p, dict)]
            why = None
            if AUDIT_SLOT not in slots:
                why = f"the right panel of HOME has no {AUDIT_SLOT} slot"
            elif not right.get("visible", True):
                why = f"the right panel of HOME is not shown (workspaces.home.right_sidebar.visible is false), so its {AUDIT_SLOT} slot cannot be seen"
            if why:
                errors.append(DeploymentError(
                    component="AppFeaturesValidator",
                    problem=(
                        f"t3_sandbox_enabled is true but {why}: "
                        "the reason of an audit step is written there, so no audit step could be added"
                    ),
                    location=f"workspaces.home.right_sidebar in {template_path}; {_where('t3_sandbox_enabled')}",
                    fix=(
                        f"Add '- type: {AUDIT_SLOT}' to workspaces.home.right_sidebar.panels with visible: true "
                        "(see config/ui/sidebars/home_standard_right.yaml), or set t3_sandbox_enabled: false."
                    ),
                    who="operator",
                    reference=".claude/rules/rules_app_features_flags.md (Rule 6c)",
                    related=("t3_sandbox_enabled", AUDIT_SLOT),
                ))

        # Rule 6b (D-1535): comparison on while interactivity is off is refused, never switched off silently. Judged on the RESOLVED flags (file plus override).
        for flag, needs, rule in _AUDIT_RULES:
            if rule == "6b" and features.get(flag, False) and not features.get(needs, False):
                errors.append(DeploymentError(
                    component="AppFeaturesValidator",
                    problem=(
                        "comparison_mode_enabled is true but interactivity_enabled is false: "
                        "comparison needs interactivity"
                    ),
                    location=_where("comparison_mode_enabled", "interactivity_enabled"),
                    fix=(
                        "Set interactivity_enabled: true, or set comparison_mode_enabled: false. "
                        "Both flags must agree."
                    ),
                    who="operator",
                    reference=".claude/rules/rules_app_features_flags.md (Rule 6b, cascade 1)",
                    related=("comparison_mode_enabled", "interactivity_enabled"),
                ))

        # Rule 9 (D-1880): data upload on with metadata upload off is refused, never changed. Judged on the RESOLVED flags (file plus override). With
        # import_helper_enabled off nobody may upload data (the flag is ignored, warned below), so the start is not refused. PROVISIONAL words.
        if features.get(_UPLOAD_HELPER, False) and features.get(_UPLOAD_DATA, False) and not features.get(_UPLOAD_METADATA, False):
            errors.append(DeploymentError(
                component="AppFeaturesValidator",
                problem=f"{_UPLOAD_DATA} is true but {_UPLOAD_METADATA} is false: whoever may upload data must also be able to upload metadata",
                location=_where(_UPLOAD_DATA, _UPLOAD_METADATA, *([_UPLOAD_HELPER] if _UPLOAD_HELPER in overrides else [])),      # the helper is named when the override switched it on
                fix=f"Set {_UPLOAD_METADATA}: true, or set {_UPLOAD_DATA}: false. Both flags must agree.",
                who="operator",
                reference=".claude/rules/rules_app_features_flags.md (Rule 9)",
                related=(_UPLOAD_DATA, _UPLOAD_METADATA),
            ))

        # Rule 5: child flags must not be True when their master gate is False
        # (Soft cascade — bootloader will silently suppress at runtime; warn so operator knows.)
        # A flag that a fatal rule below already names is not warned about as well: the output says one thing (D-0018).
        fatal_flags = {f for e in errors for f in e.related}
        for master, children in _CASCADE_GATES.items():
            if not features.get(master, False):
                for child in children:
                    if features.get(child, False) and child not in fatal_flags:
                        warnings.append(
                            f"'{child}=True' has no effect — '{master}=False' "
                            f"(bootloader cascade will suppress it at runtime). Fix the template."
                        )

        # Rule 7: Group D FATAL cascades — child must NOT be True while master is False.
        # No silent suppression (ADR-077). YAML state and runtime state must match.
        for master, children in _FATAL_CASCADE_GATES.items():
            if not features.get(master, False):
                for child in children:
                    if features.get(child, False):
                        errors.append(DeploymentError(
                            component="AppFeaturesValidator",
                            problem=f"'{child}=True' requires '{master}=True'",
                            location=f"features.{child} in {template_path}",
                            fix=(
                                f"Edit the template — either set '{child}: false' "
                                f"(simplest), or set '{master}: true' if you intend to "
                                f"give this app features access to the parent feature. "
                                f"Both flags must agree."
                            ),
                            who="operator",
                            reference=(
                                ".claude/rules/rules_app_features_flags.md "
                                "§Cascade-D (Rules 4–5)"
                            ),
                            related=(master,),
                        ))

        # Rule 8 (BP-S16c, D-1146, D-1152, D-1157): the Claude helper's keys. A wrong value is FATAL, never rewritten; the one case that is not (D-1300): the helper on, the command line allowed and `users` not `one` only warns, the Bootloader switches the helper off for the run. The shape of `backends` is checked whenever it is
        # written; the rules that depend on who uses the deployment need the deployment file.
        block = template.get("blueprint_agent") or {}
        helper_on = bool(features.get("blueprint_agent_enabled", False)) and not (isinstance(block, dict) and block.get("enabled", True) is False)
        ref8 = ".claude/design/spaces/BLUEPRINT.md (7.3)"

        def _helper_error(problem: str, location: str, fix: str, related: tuple) -> None:
            errors.append(DeploymentError(component="AppFeaturesValidator", problem=problem, location=location, fix=fix, who="operator",
                                          reference=ref8, related=related))

        if isinstance(block, dict) and "backends" in block and (bad := backends_problem(block["backends"])):
            _helper_error(bad, f"blueprint_agent.backends in {template_path}",
                          f"Write backends: [{BACKEND_CLI}, {BACKEND_API}] (or one of them).", ("backends",))
        if deployment_config is not None:
            if "users" in deployment_config and (bad := users_problem(deployment_config["users"])):
                _helper_error(bad, "users in the deployment file", "Write users: one or users: many (a missing line counts as many).", ("users",))
            elif helper_on and isinstance(block, dict) and (why := helper_off_reason(block, deployment_config.get("users"), helper_on)):
                # D-1300: not fatal; the app starts with the helper off (Bootloader) and says why here and in BLUEPRINT
                warnings.append(why + f" (blueprint_agent in {template_path}"
                                + ("; the users line is missing, which counts as many)" if "users" not in deployment_config else ")"))
        # Print warnings (non-fatal)
        for w in warnings:
            print(f"[AppFeaturesValidator] WARNING: {w}")

        return errors

    def validate_file(self, template_path: str,
                      flag_overrides: Optional[dict] = None,
                      deployment_config: Optional[dict] = None) -> list[DeploymentError]:
        """Load YAML file and validate. Returns DeploymentError list.

        flag_overrides: the deployment's app_features_override block; deployment_config: the deployment file (see validate()).

        Supports !include in app features files (paths relative to the template file).
        Uses a SafeLoader subclass to avoid polluting the global constructor registry.
        """
        path = Path(template_path)
        if not path.exists():
            return [DeploymentError(
                component="AppFeaturesValidator",
                problem="App features file file not found",
                location=template_path,
                fix=(
                    "Set SPARMVET_APP_FEATURES to an existing template id "
                    "(e.g. 'developer', 'pipeline-static') OR provide an absolute "
                    "path to your custom template file. Available built-in templates "
                    "live under config/app_features/."
                ),
                who="operator",
                reference=".claude/rules/rules_app_features_flags.md (app features resolution)",
            )]
        try:
            class _Loader(yaml.SafeLoader):
                pass

            def _include(loader: yaml.SafeLoader, node: yaml.Node):
                rel = loader.construct_scalar(node)
                abs_path = path.parent / rel
                try:
                    with open(abs_path, encoding="utf-8") as inc_f:
                        return yaml.safe_load(inc_f) or {}
                except FileNotFoundError:
                    return {}

            _Loader.add_constructor("!include", _include)
            with open(path, encoding="utf-8") as f:
                template = yaml.load(f, Loader=_Loader) or {}
        except Exception as e:
            return [DeploymentError(
                component="AppFeaturesValidator",
                problem=f"Failed to parse app features file YAML: {type(e).__name__}",
                location=template_path,
                fix=(
                    "The file is not valid YAML. Check for: tab vs space indentation, "
                    "unquoted special characters (':', '#', '@'), missing colons after "
                    "keys, mismatched brackets. Try `python -c 'import yaml; "
                    f"yaml.safe_load(open(\"{template_path}\"))'` to see the parse error.\n"
                    f"Original error: {e}"
                ),
                who="operator",
                reference=".claude/rules/rules_app_features_flags.md",
            )]
        return self.validate(template, template_path, flag_overrides, deployment_config)
