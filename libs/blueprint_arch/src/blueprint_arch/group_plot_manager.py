"""group_plot_manager.py
Pure CRUD for analysis_groups in SPARMVET data analysis recipes.

Headless — no Shiny imports. All functions take a data_analysis_recipe_path string and
operate directly on the YAML file, preserving !include directives via the
_IncludeLoader/_IncludeDumper pattern (mirrors migrate_plot_specs.py).

Decoupled from the sidebar UI (ADR-082 Q6) so the v2 TubeMap context menu
is a purely additive affordance over the same functions, with no refactor.
"""

# @deps
# provides: func:list_groups_plots, func:plot_ui_label, func:create_group, func:delete_group,
#           func:create_plot, func:delete_plot, func:assign_plot,
#           class:_IncludeTag (re-exported for tests)
# consumes: yaml, pathlib, libs/utils/src/utils/portable_names.py (slug_problem: the id of a new group or plot is what the recipe check accepts)
# consumed_by: app/handlers/blueprint_handlers.py (bp_groups_inventory_ui + CRUD Effects — BP-GROUPS-1)
# doc: .claude/knowledge/architecture_decisions.md#ADR-082
# @end_deps

from pathlib import Path

import yaml

from utils import portable_names


# ── !include round-trip support ───────────────────────────────────────────

class _IncludeTag:
    """Opaque wrapper for a YAML !include directive — preserved verbatim on round-trip."""
    __slots__ = ("path",)

    def __init__(self, path: str) -> None:
        self.path = path

    def __repr__(self) -> str:
        return f"!include {self.path}"


class _IncludeLoader(yaml.SafeLoader):
    pass


_IncludeLoader.add_constructor(
    "!include",
    lambda loader, node: _IncludeTag(loader.construct_scalar(node)),
)


class _IncludeDumper(yaml.SafeDumper):
    pass


_IncludeDumper.add_representer(
    _IncludeTag,
    lambda dumper, tag: dumper.represent_scalar("!include", tag.path),
)


# ── Internal helpers ──────────────────────────────────────────────────────

def _validate_id(value: str, kind: str) -> str | None:
    """Return an error string if `value` is not an id of `kind` ("group" or "plot") that the recipe check accepts, else None (one definition: `utils.portable_names.slug_problem`)."""
    return portable_names.slug_problem(value, kind)


def _load(data_analysis_recipe_path: str) -> dict:
    with open(data_analysis_recipe_path, encoding="utf-8") as f:
        return yaml.load(f, Loader=_IncludeLoader) or {}


def _save(data_analysis_recipe_path: str, raw: dict) -> None:
    with open(data_analysis_recipe_path, "w", encoding="utf-8") as f:
        yaml.dump(raw, f, Dumper=_IncludeDumper,
                  default_flow_style=False, sort_keys=False, allow_unicode=True)


# ── Public API ────────────────────────────────────────────────────────────

def list_groups_plots(data_analysis_recipe_path: str) -> dict:
    """Return the analysis_groups dict from the data analysis recipe.

    A plot entry is the plot itself (D-0252): an _IncludeTag object when the whole entry is in its own file,
    or a dict when it is written in the recipe. Callers handle both forms (`plot_ui_label` reads the short name of either).
    """
    return _load(data_analysis_recipe_path).get("analysis_groups", {})


def plot_ui_label(data_analysis_recipe_path: str, plot_entry, plot_id: str) -> str:
    """The short name of a plot (`ui_label`, D-0253) as `list_groups_plots` returns it: from the dict, or from the plot's own
    file when the entry is an !include. The plot id when the name cannot be read (no file, no `ui_label`)."""
    if isinstance(plot_entry, _IncludeTag):
        try:
            with open(Path(data_analysis_recipe_path).parent / plot_entry.path, encoding="utf-8") as f:
                plot_entry = yaml.load(f, Loader=_IncludeLoader)
        except (OSError, yaml.YAMLError):
            return plot_id
    label = plot_entry.get("ui_label") if isinstance(plot_entry, dict) else None
    return label if isinstance(label, str) and label else plot_id


def create_group(data_analysis_recipe_path: str, group_id: str, label: str) -> tuple[bool, str]:
    """Add a new empty group to analysis_groups. Returns (success, message)."""
    err = _validate_id(group_id, "group")
    if err:
        return False, err
    raw = _load(data_analysis_recipe_path)
    ag = raw.setdefault("analysis_groups", {})
    if group_id in ag:
        return False, f"Group '{group_id}' already exists."
    ag[group_id] = {"ui_label": label.strip() or group_id, "plots": {}}
    _save(data_analysis_recipe_path, raw)
    return True, f"Group '{group_id}' created."


def delete_group(data_analysis_recipe_path: str, group_id: str) -> tuple[bool, str]:
    """Delete a group. Fails if it still has plots (prevents accidental loss).

    Returns (success, message).
    """
    raw = _load(data_analysis_recipe_path)
    ag = raw.get("analysis_groups", {})
    if group_id not in ag:
        return False, f"Group '{group_id}' not found."
    n = len(ag[group_id].get("plots", {}))
    if n:
        return False, f"Remove all {n} plot(s) from '{group_id}' before deleting the group."
    del ag[group_id]
    _save(data_analysis_recipe_path, raw)
    return True, f"Group '{group_id}' deleted."


def create_plot(data_analysis_recipe_path: str, group_id: str,
                plot_id: str, label: str) -> tuple[bool, str]:
    """Add a plot stub to a group and create its file.

    Writes the plot entry (its `ui_label` and an empty content to fill) to
    {data_analysis_recipe_dir}/{data_analysis_recipe_stem}/plots/{plot_id}.yaml and registers a !include reference in the
    master data analysis recipe (`<plot_id>: !include ...`, the whole entry is in the file, D-0252).
    Returns (success, message).
    """
    err = _validate_id(plot_id, "plot")
    if err:
        return False, err
    raw = _load(data_analysis_recipe_path)
    ag = raw.get("analysis_groups", {})
    if group_id not in ag:
        return False, f"Group '{group_id}' not found."
    grp_plots = ag[group_id].setdefault("plots", {})
    if plot_id in grp_plots:
        return False, f"Plot '{plot_id}' already exists in group '{group_id}'."

    # Create the stub file (only if absent — never overwrite existing work).
    stem = Path(data_analysis_recipe_path).stem
    plot_dir = Path(data_analysis_recipe_path).parent / stem / "plots"
    plot_dir.mkdir(parents=True, exist_ok=True)
    plot_file = plot_dir / f"{plot_id}.yaml"
    if not plot_file.exists():
        stub = {"ui_label": label.strip() or plot_id, "target_dataset": "", "mapping": {}, "layers": []}
        with open(plot_file, "w", encoding="utf-8") as f:
            yaml.safe_dump(stub, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    rel = f"{stem}/plots/{plot_id}.yaml"
    grp_plots[plot_id] = _IncludeTag(rel)
    _save(data_analysis_recipe_path, raw)
    return True, f"Plot '{plot_id}' created in group '{group_id}'."


def delete_plot(data_analysis_recipe_path: str, group_id: str, plot_id: str) -> tuple[bool, str]:
    """Remove a plot entry from a group. Does NOT delete the plot's own file.

    Returns (success, message).
    """
    raw = _load(data_analysis_recipe_path)
    ag = raw.get("analysis_groups", {})
    if group_id not in ag:
        return False, f"Group '{group_id}' not found."
    plots = ag[group_id].get("plots", {})
    if plot_id not in plots:
        return False, f"Plot '{plot_id}' not found in group '{group_id}'."
    del plots[plot_id]
    _save(data_analysis_recipe_path, raw)
    return True, f"Plot '{plot_id}' removed from group '{group_id}'."


def assign_plot(data_analysis_recipe_path: str, plot_id: str,
                from_group: str, to_group: str) -> tuple[bool, str]:
    """Move a plot from one group to another. Returns (success, message)."""
    if from_group == to_group:
        return False, "Source and target group are the same."
    raw = _load(data_analysis_recipe_path)
    ag = raw.get("analysis_groups", {})
    if from_group not in ag:
        return False, f"Source group '{from_group}' not found."
    if to_group not in ag:
        return False, f"Target group '{to_group}' not found."
    src = ag[from_group].get("plots", {})
    if plot_id not in src:
        return False, f"Plot '{plot_id}' not found in group '{from_group}'."
    tgt = ag[to_group].setdefault("plots", {})
    if plot_id in tgt:
        return False, f"Plot '{plot_id}' already exists in group '{to_group}'."
    tgt[plot_id] = src.pop(plot_id)
    _save(data_analysis_recipe_path, raw)
    return True, f"Plot '{plot_id}' moved from '{from_group}' to '{to_group}'."
