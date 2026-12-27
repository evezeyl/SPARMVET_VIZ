# engine: python-plotnine (the shape of the names of plot components, which carry plotnine's own names after a prefix)
"""The shape of the name of a plot component: one place that reads it (D-0091, D-0210, FROM-KEYWORD-FORMAT slice SV).

A registered plot component is named `<prefix><name>`:

  plotnine_<name>   exactly the plotnine object `<name>` (registry field `exact`)
  modif_<name>      the plotnine object `<name>` with a documented change (registry field `modified`)
  step_<name>       the project's own: no plotnine object of that name (registry field `own`)

Code that must know what KIND of component a name is (a geom, a theme, a fill scale) asks here and never tests the
start of the name itself: `name.startswith("geom_")` is false for `plotnine_geom_point`, and a layer would silently
stop being seen as a geom. `tests/test_no_prefix_test_on_component_names.py` of `libs/viz_factory` fails when such a
test comes back.

Names written as VALUES (`geom: geom_area`, `stat: stat_bin`, `position: position_identity`, an element of
`theme_custom`) stay plotnine's own names (D-0214, D-0277); this module is for the names of components only.

# @deps
# provides: constant:COMPONENT_PREFIXES, function:split_component_name, function:plotnine_name_of, function:component_family, function:scale_aesthetic, function:is_family, function:has_component_prefix, function:old_name_sentence
# consumed_by: libs/viz_factory/src/viz_factory/old_names.py, libs/utils/src/utils/recipe_factory.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py, libs/viz_factory/src/viz_factory/errors.py, libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/random_layers.py, app/shared/catalogues.py
# doc: .claude/rules/rules_viz_factory.md
# @end_deps
"""
from typing import Optional, Tuple

PLOTNINE_PREFIX = "plotnine_"
MODIF_PREFIX = "modif_"
STEP_PREFIX = "step_"
COMPONENT_PREFIXES = (PLOTNINE_PREFIX, MODIF_PREFIX, STEP_PREFIX)

# the prefix that follows from the registry field `plotnine` of a component
PREFIX_OF_FIELD = {"exact": PLOTNINE_PREFIX, "modified": MODIF_PREFIX, "own": STEP_PREFIX}


def split_component_name(name: str) -> Tuple[Optional[str], str]:
    """(prefix, name without the prefix); the prefix is None when the name has none."""
    for prefix in COMPONENT_PREFIXES:
        if name.startswith(prefix):
            return prefix, name[len(prefix):]
    return None, name


def has_component_prefix(name: str) -> bool:
    return split_component_name(name)[0] is not None


def old_name_sentence(name: str, new: str) -> str:
    """The sentence that refuses the old name `name` of a plot component and tells its new name `new`; the one wording of the recipe check, the build of a plot and the recipe factory."""
    return f"{name!r} is the old name of the plot component {new!r}: every plot component now starts with plotnine_, modif_ or step_"


def plotnine_name_of(name: str) -> str:
    """The name of the plotnine object a component is built on (the component name without its prefix)."""
    return split_component_name(name)[1]


def component_family(name: str) -> str:
    """The family of a component: its first word without the prefix (`geom`, `stat`, `scale`, `theme`, `coord`, `facet`,
    `guide`, `position`, `element`); a component of one word (`labs`, `guides`, `annotate`) is its own family."""
    return plotnine_name_of(name).split("_", 1)[0]


def is_family(name: str, *families: str) -> bool:
    return component_family(name) in families


def canonical_mapping(mapping: dict) -> dict:
    """A plot's mapping with `colour` written `color`, the name plotnine keeps: whoever reads it then looks up one name only."""
    return {("color" if aesthetic == "colour" else aesthetic): column for aesthetic, column in mapping.items()}


def scale_aesthetic(name: str) -> str:
    """The aesthetic a scale component acts on (`fill`, `color`, `x`, `y`, `alpha`, ...); `colour` and `color` are one."""
    parts = plotnine_name_of(name).split("_")
    if parts[0] != "scale" or len(parts) < 2:
        return ""
    return "color" if parts[1] == "colour" else parts[1]
