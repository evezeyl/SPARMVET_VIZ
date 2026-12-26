# engine: python-plotnine (reads from plotnine which legends the statistic of a component makes by itself)
"""
Which arguments a plot component accepts: its schema's parameters plus what the wrapped plotnine function accepts.

# @deps
# provides: function:closed_own_arguments, function:allowed_arguments, function:unknown_arguments, function:argument_catalog, function:list_only_arguments, function:list_only_catalog, function:computed_legend_catalog
# consumes: libs/viz_factory/src/viz_factory/registry.py (COMPONENT_SCHEMAS), libs/viz_factory/src/viz_factory/parameters.py (accepted_names), plotnine
# consumed_by: app/modules/data_analysis_recipe_validator.py (the recipe checker's catalogs), libs/viz_factory/tests/test_component_arguments.py
# doc: .claude/design/recipe_format_spec.md (section 8, RG5; check PS04), libs/viz_factory/README.md (allow_extra_params)
# @end_deps

Plot instructions are part of the recipe, so an unknown argument in a layer is found before the plot is drawn.
The schemas list only the common arguments and every component sets `allow_extra_params: true` on purpose (the
layer's params are passed on to plotnine), so the schema alone would refuse valid arguments such as `color`.

What a component accepts, by what it wraps (`wraps` of its schema):

- a plotnine geom or stat: only what plotnine accepts, namely the aesthetics and parameters of its geom and of its stat, and the layer arguments
  (`data`, `mapping`, `show_legend`, `inherit_aes`, `raster`). This is the rule plotnine itself applies when it
  builds the layer (`geom._verify_arguments`); `tests/test_component_arguments.py` checks every enumerated name
  against plotnine, so a plotnine release that changes the rule fails a test here.
- any other plotnine class or function (scales, themes, coords, facets, guides, positions): its signature.
- a function that takes `**kwargs` (`annotate`, `element_*`, `theme_custom`), or a component that wraps nothing:
  the names cannot be listed, `None` is returned and nothing is flagged.

The result is plain data (`argument_catalog`), so the recipe checker in `libs/utils` can receive it without
importing this library (spec section 14).
"""
import functools
import importlib
from typing import Iterable, Optional

from viz_factory.parameters import accepted_names, is_geom, is_layer, list_only_parameters
from viz_factory.registry import COMPONENT_SCHEMAS, REFUSED_PARAMETERS


def _wrapped_object(name: str):
    wraps = COMPONENT_SCHEMAS[name].get("wraps") or []
    if not wraps:
        return None
    obj = importlib.import_module(wraps[0]["lib"])
    for attr in wraps[0]["attr_path"]:
        obj = getattr(obj, attr)
    return obj


def closed_own_arguments(name: str) -> Optional[frozenset]:
    """The names of a component of this library that reads its parameters itself and takes no others: plotnine never sees them, so an unknown name
    would be dropped without a word (`step_theme_legend_position`, the facet settings, `modif_stat_identity`). None for every other component.
    The facet settings also read `value` as their one setting."""
    schema = COMPONENT_SCHEMAS[name]
    if schema.get("allow_extra_params") is not False or not (schema.get("plotnine") == "own" or not schema.get("wraps")):
        return None
    if _wrapped_object(name) is not None and accepted_names(name, schema) is not None:
        return None   # plotnine's own list judges it (step_facet_rows, the guides)
    aliases = {"value"} if name.startswith("step_facet_") else set()
    return frozenset(schema.get("params") or {}) | aliases


def allowed_arguments(name: str) -> Optional[frozenset]:
    """The argument names a component accepts, or None when they cannot be listed (free-form). KeyError if unknown."""
    schema = COMPONENT_SCHEMAS[name]
    closed = closed_own_arguments(name)
    if closed is not None:
        return closed
    wrapped = _wrapped_object(name)
    if wrapped is None:
        return None
    # One reading of plotnine for the schema and for the checker (`viz_factory.parameters`): the list a form offers and
    # the names the checker accepts cannot drift apart.
    accepted = accepted_names(name, schema)
    if accepted is None:
        return None
    if is_layer(wrapped):
        # a geom accepts `colour` wherever it accepts `color` (it renames the spelling on the way in); a stat only as the aesthetic
        return accepted | frozenset(n.replace("color", "colour") for n in accepted if "color" in n and (is_geom(wrapped) or n == "color"))
    return (frozenset(schema.get("params") or {}) | accepted) - frozenset(REFUSED_PARAMETERS.get(name, {}))


def unknown_arguments(name: str, names: Iterable[str]) -> list:
    """The given argument names that the component does not accept (empty for a free-form component)."""
    allowed = allowed_arguments(name)
    if allowed is None:
        return []
    return [n for n in names if n not in allowed]


def aesthetic_names() -> tuple:
    """The names a plot's `mapping:` can give a column to, read from plotnine."""
    from plotnine.mapping.aes import ALL_AESTHETICS
    return tuple(sorted(ALL_AESTHETICS))


def look_catalog() -> dict:
    """What every geom and statistic of plotnine takes, for the recipe checker (`utils.plot_looks`): {"known": every look,
    "objects": {name: {"takes": looks, "stat" or "geom": what it is drawn with when the layer writes none,
    "inherits": whether a layer of it takes the mapping of the plot when the recipe does not say (not the reference lines)}}}."""
    import plotnine
    from viz_factory.false_plot import known_looks, looks_replaced, looks_taken

    objects = {}
    for name in dir(plotnine):
        family = name.split("_", 1)[0]
        if family not in ("geom", "stat"):
            continue
        found = getattr(plotnine, name)
        other = "stat" if family == "geom" else "geom"
        params = getattr(found, "DEFAULT_PARAMS", {})
        default = params.get(other)
        objects[name] = {"takes": looks_taken(found), other: default if isinstance(default, str) or default is None else default.__name__,
                         "inherits": params.get("inherit_aes", True)}
    replaced = {name: looks_replaced(name, {}) for name in objects if name.startswith("stat_")}
    return {"known": known_looks(), "objects": objects, "replaced": {name: looks for name, looks in replaced.items() if looks}}


def argument_catalog() -> dict:
    """{component: sorted argument names, or None when free-form}: plain data for the recipe checker."""
    catalog = {}
    for name in sorted(COMPONENT_SCHEMAS):
        allowed = allowed_arguments(name)
        catalog[name] = None if allowed is None else sorted(allowed)
    return catalog


@functools.lru_cache(maxsize=None)
def list_only_arguments(name: str) -> frozenset:
    """The arguments of a component that take a list and no text (read from plotnine's annotation, `parameters.list_only_parameters`): a text written there
    is refused by the recipe check and by the plot factory (`utils.list_params`). Empty for a component that wraps nothing. KeyError if unknown."""
    schema = COMPONENT_SCHEMAS[name]
    if _wrapped_object(name) is None:
        return frozenset()
    return list_only_parameters(name, schema)


def list_only_catalog() -> dict:
    """{component: sorted argument names that take a list and no text} for the components that have any: plain data for the recipe checker."""
    return {name: sorted(found) for name in sorted(COMPONENT_SCHEMAS) if (found := list_only_arguments(name))}


_LEGEND_AESTHETICS = ("color", "fill", "shape", "size", "alpha", "linetype", "stroke")


def computed_legend_catalog() -> dict:
    """{component: the aesthetics with a legend that its statistic makes by itself} (the counts of a 2D histogram are its fill): plain
    data for the recipe check, read from plotnine's own `DEFAULT_AES`."""
    import plotnine

    catalog = {}
    for name in sorted(COMPONENT_SCHEMAS):
        wrapped = _wrapped_object(name)
        if wrapped is None or not is_layer(wrapped):
            continue
        stat = wrapped
        if is_geom(wrapped):
            default = wrapped.DEFAULT_PARAMS.get("stat")
            stat = getattr(plotnine, f"stat_{default}", None) if isinstance(default, str) else default
        made = sorted(aesthetic for aesthetic, value in getattr(stat, "DEFAULT_AES", {}).items()
                      if aesthetic in _LEGEND_AESTHETICS and getattr(value, "after_stat", None) is not None)
        if made:
            catalog[name] = made
    return catalog
