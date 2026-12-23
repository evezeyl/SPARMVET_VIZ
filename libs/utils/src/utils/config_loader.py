# @deps
# provides: class:ConfigManager, func:_normalise_yaml_boolean_keys, func:project_root_of, func:inside_root, func:include_refusal
# consumes: utils.deployment_error
# consumed_by: app/modules/orchestrator.py, app/handlers/home_theater.py, libs/utils/src/utils/recipe_loader.py, app/src/bootloader.py (_recipe_files)
# doc: .claude/knowledge/architecture_decisions.md#ADR-041, ADR-078, .claude/rules/rules_data_analysis_recipe_structure.md#7
# @end_deps

import yaml
from utils.strict_yaml import NoShortcutLoader
import os
from pathlib import Path

from utils.deployment_error import DeploymentError, exit_if_errors
from utils.legacy_keys import renamed_data_analysis_recipe_file_key_errors

_REF = "ADR-041 + .claude/rules/rules_data_analysis_recipe_structure.md"


# The shape the loader and its neighbours index into: a path of keys ("*" is any key) -> whether an empty value (`key:` with nothing) is tolerated; the value must be a mapping.
# ONE table and one walk (`_shape_errors`): a list or a text where a mapping is expected would otherwise end the load with an AttributeError or a TypeError, which is not a recipe
# error (BROAD-EXCEPT review, point 6). What a key must HOLD inside (the steps, the actions, the plot layers) is the checker's (`recipe_check`), not this table's.
_SHAPE = {
    ("info",): True, ("joins",): True, ("join_manifests",): True, ("additional_datasets_schemas",): True,  # audit:allow-old-word: the retired key is shape-checked so that its own refusal (legacy_keys) can read it
    ("metadata_schema",): True, ("analysis_groups",): True, ("plot_defaults",): True,
    ("analysis_groups", "*"): False, ("analysis_groups", "*", "plots"): False, ("analysis_groups", "*", "plots", "*"): False,
    ("joins", "*"): False,
}
# Not in the table: the tiers of a table and of a join. A tier written as a flat list is the checker's to judge, with its own code, its place and the replacement named
# (rules_data_engine.md section 3, "Flat List Rejection"); refusing it here would hide that and give a second, vaguer message.


def _values_at(node, pattern: tuple, shown: tuple = ()):
    """(the keys down to a value, the value) for every value the pattern reaches; it goes down through mappings only."""
    if not pattern:
        yield shown, node
        return
    if not isinstance(node, dict):
        return
    head, rest = pattern[0], pattern[1:]
    for key, child in node.items():
        if head == "*" or key == head:
            yield from _values_at(child, rest, shown + (key,))


def _shape_errors(raw, where: str) -> list[DeploymentError]:
    """The refusals of a recipe whose keys hold the wrong kind of value, each naming the file and the key. The root must be a mapping (an empty file is none)."""
    def refusal(key: str, problem: str, fix: str) -> DeploymentError:
        return DeploymentError(component="ConfigManager", problem=problem, location=f"{key} in {where}", fix=fix, who="developer", reference=_REF)

    if not isinstance(raw, dict):
        what = "is empty" if raw is None else f"holds {type(raw).__name__}, not a mapping"
        return [refusal("the whole file", f"The data analysis recipe file {what}; a recipe is a YAML mapping of keys.",
                        "Write the recipe as 'key: value' lines (id, info, data_schemas, analysis_groups, ...).")]
    errors = []
    for pattern, empty_ok in _SHAPE.items():
        for keys, value in _values_at(raw, pattern):
            if isinstance(value, dict) or (value is None and empty_ok):
                continue
            name = ".".join(str(k) for k in keys)
            got = "nothing" if value is None else type(value).__name__
            errors.append(refusal(name, f"'{name}:' must be a YAML mapping (key: value lines), got {got}.",
                                  f"Write '{name}:' as a mapping, or remove it. The key may sit in a file that the recipe includes."))
    return errors


def _normalise_yaml_boolean_keys(config, data_analysis_recipe_path: str) -> None:
    """Recursively convert boolean True dict keys to the string 'on'.

    Unquoted 'on:' in YAML is parsed as Python True by SafeLoader (YAML boolean
    trap — rules_data_analysis_recipe_structure.md §7). This post-load walk catches the mistake,
    converts the key in place, and warns the data analysis recipe author. The DataAssembler has a
    step.get(True) fallback, but correcting the loaded dict here means every downstream
    consumer (assembler, navigator) sees a structurally correct config
    without needing their own guards.
    """
    if isinstance(config, dict):
        if True in config:
            print(
                f"  [ConfigManager] WARNING: Unquoted 'on:' key found in data analysis recipe "
                f"(YAML boolean trap — always quote as '\"on\":'). "
                f"Auto-corrected for this load; fix the YAML source. "
                f"See rules_data_analysis_recipe_structure.md §7. ({data_analysis_recipe_path})"
            )
            config["on"] = config.pop(True)
        for v in list(config.values()):
            _normalise_yaml_boolean_keys(v, data_analysis_recipe_path)
    elif isinstance(config, list):
        for item in config:
            _normalise_yaml_boolean_keys(item, data_analysis_recipe_path)


def project_root_of(yaml_path) -> str:
    """The folder an `!include` may not leave: the nearest ancestor of the recipe with a pyproject.toml, else the recipe's folder."""
    folder = os.path.dirname(os.path.realpath(str(yaml_path)))
    probe = folder
    while True:
        if os.path.isfile(os.path.join(probe, "pyproject.toml")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            return folder
        probe = parent


def inside_root(resolved: str, root: str) -> bool:
    """True when the real path `resolved` is the root or lies under it (both already passed through realpath)."""
    return resolved == root or resolved.startswith(root + os.sep)


def include_refusal(base_dir, name: str, root: str):
    """The one border rule of an `!include` (check T11), shared by both loaders and the start-up scan of recipe files.

    Returns (the real path of the target, the reason it is refused or None). A link is resolved before the border is judged.
    Refused: an absolute path, a target outside `root`, and a target inside that exists but is neither a regular file nor a
    folder (a pipe or a device: reading it could wait forever). A target that does not exist is not refused here."""
    resolved = os.path.realpath(os.path.join(str(base_dir), name))
    if os.path.isabs(name):
        return resolved, "an absolute path"
    if not inside_root(resolved, root):
        return resolved, "outside the project"
    if os.path.exists(resolved) and not os.path.isfile(resolved) and not os.path.isdir(resolved):
        return resolved, "not a regular file"
    return resolved, None


class ConfigManager:
    def __init__(self, yaml_path, include_root=None, *, require_plot=True):
        """`require_plot=False` is only for BLUEPRINT's preview of a half-built draft (design BLUEPRINT.md section 4): a recipe with no plot yet is read so that its tables can be
        shown. Every other reader (HOME's gate, the app's start, the data check) keeps the default and refuses a recipe with no plot."""
        yaml_path = str(yaml_path)
        # An `!include` may reach anything inside this folder and nothing outside it (check T11): a recipe from
        # outside must not read any file the user can read.
        include_root = os.path.realpath(str(include_root)) if include_root else project_root_of(yaml_path)
        _include_errors: list[DeploymentError] = []
        # Every file read to build raw_config: the entry file first, then each !include
        # target in the order it was read. The cache chain (ADR-089) hashes this file set
        # and checks it by size and modification time to detect a data analysis recipe changed on disk.
        self.loaded_files: list[str] = [yaml_path]

        def include_constructor(loader, node):
            included_file = loader.construct_scalar(node)
            filename = os.path.join(os.path.dirname(yaml_path), included_file)

            resolved, refusal = include_refusal(os.path.dirname(yaml_path), included_file, include_root)
            if refusal:
                _include_errors.append(DeploymentError(
                    component="ConfigManager",
                    problem=f"!include target is {refusal}: '{included_file}'",
                    location=f"{yaml_path} — !include {included_file}",
                    fix=(f"Put the fragment inside the project ('{include_root}') and write its path relative to the recipe "
                         f"(check T11)."),
                    who="developer",
                    reference=_REF,
                ))
                return {}

            try:
                with open(filename, 'r', encoding="utf-8") as f:
                    content = yaml.load(f, Loader=NoShortcutLoader)
                if filename not in self.loaded_files:
                    self.loaded_files.append(filename)
            except FileNotFoundError:
                _include_errors.append(DeploymentError(
                    component="ConfigManager",
                    problem=f"!include target not found: '{included_file}'",
                    location=f"{yaml_path} — !include {included_file}",
                    fix=(
                        f"Create the missing file at '{filename}' or correct the "
                        f"!include path. Verify the basename mirroring directory "
                        f"exists (rules_data_analysis_recipe_structure.md §1)."
                    ),
                    who="developer",
                    reference=_REF,
                ))
                return {}

            # Defensive Unnesting (ADR-014 Resilience):
            # Fragment files may be authored with a top-level wrapper key so they
            # are valid standalone YAML (e.g. input_fields: {...}).  When !include
            # pulls such a fragment into a position that already provides the key
            # name, the wrapper would become a redundant double-nesting.
            # Example: data_schemas.amr_data.input_fields: !include amr_data.yaml
            #   where amr_data.yaml starts with  input_fields: {...}
            #   Without unnesting → data_schemas.amr_data.input_fields.input_fields: {...}  ← wrong
            #   With unnesting    → data_schemas.amr_data.input_fields: {...}               ← correct
            # This is WHY data analysis recipes work even when fragment files have wrapper keys.
            # The ingestor and DataWrangler both rely on this
            # behaviour — do NOT remove it without updating those layers.
            # `wrangling` and `spec` are not keys of a recipe any more (D-0250, D-0237): a fragment under them is no longer unwrapped.
            # `steps` is not in the list: a tier file `steps: [...]` included under `tier1` holds the content of the tier (D-0250).
            # `output_fields` is not a key of a recipe any more (the checker refuses it, FD01): a file that holds only that key is
            # no longer unwrapped, so the wrapper stays where it is and is refused instead of being read as if it were right.
            redundant_keys = {"input_fields", "source"}
            if isinstance(content, dict) and len(content) == 1:
                key = list(content.keys())[0]
                if key in redundant_keys:
                    print(
                        f"  [ConfigManager] Auto-unnesting redundant key '{key}' from {included_file}")
                    return content[key]
            return content

        yaml.SafeLoader.add_constructor('!include', include_constructor)

        # Stage 1: file existence + YAML parse
        try:
            with open(yaml_path, 'r', encoding="utf-8") as f:
                self.raw_config = yaml.load(f, Loader=NoShortcutLoader)
        except FileNotFoundError:
            exit_if_errors([DeploymentError(
                component="ConfigManager",
                problem=f"Data analysis recipe file not found: '{yaml_path}'",
                location=yaml_path,
                fix=(
                    "Verify the data analysis recipe path set in the deployment "
                    "('default_data_analysis_recipe' key) or the data analysis recipe selector dropdown."
                ),
                who="operator",
                reference=_REF,
            )])
            self.raw_config = {}  # unreachable
        except yaml.YAMLError as exc:
            exit_if_errors([DeploymentError(
                component="ConfigManager",
                problem=f"Malformed YAML in data analysis recipe: {exc}",
                location=yaml_path,
                fix=(
                    "Open the data analysis recipe in a YAML linter and fix the syntax error. "
                    "Common causes: unquoted 'on:' key (YAML boolean trap — use 'on':), "
                    "bad indentation, or a missing !include closing."
                ),
                who="developer",
                reference=_REF,
            )])
            self.raw_config = {}  # unreachable

        # Normalise YAML boolean trap: unquoted 'on:' → Python True key → string 'on' key.
        # Runs after !include constructors have already merged all fragments into raw_config,
        # so one pass covers both the main file and every included fragment.
        _normalise_yaml_boolean_keys(self.raw_config, yaml_path)

        # Stage 2: !include failures collected during parsing
        exit_if_errors(_include_errors)

        # Stage 2b: the kind of value each key holds, before anything indexes into it (one table: `_SHAPE`)
        exit_if_errors(_shape_errors(self.raw_config, str(yaml_path)))

        # Stage 3: structural validation
        struct_errors: list[DeploymentError] = []
        struct_errors.extend(renamed_data_analysis_recipe_file_key_errors(self.raw_config, str(yaml_path)))

        # LEGACY-FLAT-PLOTS-1: root-level plots: key is removed (Phase 21-B, ADR-083)
        if self.raw_config.get('plots'):
            struct_errors.append(DeploymentError(
                component="ConfigManager",
                problem="Root-level 'plots:' key is not a valid authoring format.",
                location=f"plots: key in {yaml_path}",
                fix=(
                    "The flat 'plots:' root key was removed in Phase 21-B (LEGACY-FLAT-PLOTS-1). "
                    "Declare all plots inside 'analysis_groups:'. "
                    "See rules_data_analysis_recipe_structure.md §8."
                ),
                who="developer",
                reference=_REF,
            ))

        if require_plot and not self.raw_config.get("analysis_groups"):
            struct_errors.append(DeploymentError(
                component="ConfigManager",
                problem="Data analysis recipe is missing the required 'analysis_groups:' block.",
                location=f"analysis_groups: key in {yaml_path}",
                fix=(
                    "Add an 'analysis_groups:' block with at least one group containing "
                    "at least one plot. See rules_data_analysis_recipe_structure.md §8 for the "
                    "required structure."
                ),
                who="developer",
                reference=_REF,
            ))

        data_schemas = self.raw_config.get("data_schemas", {})
        if not isinstance(data_schemas, dict):
            struct_errors.append(DeploymentError(
                component="ConfigManager",
                problem=f"'data_schemas:' must be a YAML mapping, got {type(data_schemas).__name__}.",
                location=f"data_schemas: key in {yaml_path}",
                fix="Restructure 'data_schemas:' as a YAML mapping of schema_id → schema config.",
                who="developer",
                reference=_REF,
            ))
        else:
            for schema_id, schema_cfg in data_schemas.items():
                if not isinstance(schema_cfg, dict):
                    struct_errors.append(DeploymentError(
                        component="ConfigManager",
                        problem=f"data_schemas.{schema_id} must be a mapping, got {type(schema_cfg).__name__}.",
                        location=f"data_schemas.{schema_id} in {yaml_path}",
                        fix=(
                            f"Ensure 'data_schemas.{schema_id}' is a YAML mapping with at least "
                            f"a 'source:' block with its 'type:' (local_tsv or local_parquet)."
                        ),
                        who="developer",
                        reference=_REF,
                    ))
                elif not schema_cfg.get("source"):
                    struct_errors.append(DeploymentError(
                        component="ConfigManager",
                        problem=f"data_schemas.{schema_id} is missing the required 'source:' block.",
                        location=f"data_schemas.{schema_id}.source in {yaml_path}",
                        fix=(
                            f"Add a 'source:' block with its 'type:' (local_tsv or local_parquet) to 'data_schemas.{schema_id}'; "
                            f"the data file is named in the example-data file of the template, never in the recipe."
                        ),
                        who="developer",
                        reference=_REF,
                    ))

        exit_if_errors(struct_errors)

        # Flatten analysis_groups into top-level 'plots' for VizFactory (engine detail only —
        # root-level plots: in YAML authoring is a ConfigurationError, see check above).
        self.raw_config['plots'] = {}
        groups = self.raw_config.get('analysis_groups') or {}
        for _g_id, g_spec in groups.items():
            g_plots = g_spec.get('plots', {})
            for p_id, p_entry in g_plots.items():
                # The plot entry holds its content directly (D-0237): the engine's plot config is the entry itself.
                self.raw_config['plots'][p_id] = p_entry

        self.defaults = self.raw_config.get('plot_defaults', {})

    def get_plot_config(self, group_name, plot_id):
        """
        Retrieves a plot config and merges it with defaults.
        Specific plot values 'shout louder' (overwrite) defaults.
        """
        # 1. Grab specific plot rules
        group = self.raw_config.get('analysis_groups', {}).get(group_name, {})
        plot_entry = group.get('plots', {}).get(plot_id, {})

        if not plot_entry:
            return None

        # 2. Merge logic: start with defaults, update with the entry (it holds the plot's content directly, D-0237)
        final_config = self.defaults.copy()
        final_config.update(plot_entry)

        return final_config

    def get_metadata_rules(self):
        """Returns the 'Doorman' rules for the Ingestion Layer."""
        return self.raw_config.get('metadata_schema', {})

    def get_data_schemas(self):
        """Returns the dictionary of datasets to ingest for this pipeline."""
        return self.raw_config.get('data_schemas', {})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Manual execution hook for testing.")
    parser.add_argument("--test", action="store_true", help="Run in test mode")
    args = parser.parse_args()
    if args.test:
        print(f"Executing {__file__} in test mode.")
