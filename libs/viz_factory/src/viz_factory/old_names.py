# engine: python-plotnine (the names plot components had before the prefixes plotnine_, modif_ and step_)
"""The old names of the plot components and the sentence that refuses one (D-0091, D-1517).

Before the rename a component was written as plotnine writes it (`geom_point`, `theme_bw`). Every component now starts with
`plotnine_`, `modif_` or `step_`. An old name is not accepted next to the new one: it is refused with the new name, where it
is written (the recipe check, the build of a plot, the registry). The table is GENERATED from the registry: each renamed
component carries the name it had (`renamed_from` of its decorator), so a component cannot be renamed without leaving its
old name here. `tests/test_old_component_names.py` proves that every old name of the 190 components (and the removed alias) is covered.

# @deps
# provides: constant:OLD_COMPONENT_NAMES, function:old_name_refusal
# consumes: libs/viz_factory/src/viz_factory/registry.py (COMPONENT_OLD_NAMES)
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, app/shared/catalogues.py, libs/utils/src/utils/recipe_check.py (through the catalogue `old_components`)
# doc: .claude/rules/rules_viz_factory.md
# @end_deps
"""
from typing import Dict, Optional, Tuple

from viz_factory.registry import COMPONENT_OLD_NAMES


def old_component_names() -> Dict[str, str]:
    """old name -> new name, for every registered component that was renamed."""
    return {old: new for new, olds in COMPONENT_OLD_NAMES.items() for old in olds}


OLD_COMPONENT_NAMES: Dict[str, str] = old_component_names()


def old_name_refusal(name: str, table: Optional[Dict[str, str]] = None) -> Optional[Tuple[str, str]]:
    """(what, suggestion) when `name` is the old name of a component, else None. The new name is told (D-0091)."""
    new = (OLD_COMPONENT_NAMES if table is None else table).get(name)
    if new is None:
        return None
    return (f"{name!r} is the old name of the plot component {new!r}: every plot component now starts with plotnine_, modif_ or step_",
            f"Suggestion: write {new}.")
