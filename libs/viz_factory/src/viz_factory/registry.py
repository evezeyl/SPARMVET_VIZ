# engine: python-plotnine (the registry of plot components and their plotnine field, with names of plotnine objects)
import difflib
import functools
import logging
from typing import Callable, Dict, Any, Optional, Tuple, Union

from utils.component_names import PREFIX_OF_FIELD, is_family, plotnine_name_of
from utils.engines import PLOT_ENGINE, engine_problem
from utils.plot_text_check import FacetTextError, facet_wrap_spec, layer_text_problems

from viz_factory.parameters import ComponentParameterError, exact_parameters

logger = logging.getLogger(__name__)

# What the form says for `na_rm`, the same on every component that has it (the wording is D-1513's, provisional)
NA_RM_TEXT = {"label": "Ignore missing values",
              "help": "Ignore rows with missing values without any message. This also hides rows cut off by axis limits. "
                      "Use it only when you are sure that removing them is right for this plot, and say why."}

# @deps
# provides: decorator:register_plot_component, function:refuse_unsafe_texts, registry:PLOT_COMPONENTS, registry:COMPONENT_SCHEMAS, registry:COMPONENT_ENGINES, registry:COMPONENT_OLD_NAMES, function:get_component
# consumes: libs/utils/src/utils/engines.py (PLOT_ENGINE, engine_problem), libs/viz_factory/src/viz_factory/parameters.py (exact_parameters), libs/utils/src/utils/plot_text_check.py (layer_text_problems, facet_wrap_spec, FacetTextError), libs/viz_factory/src/viz_factory/errors.py (CannotAct)
# consumed_by: libs/viz_factory/tests/test_component_plotnine_field.py, libs/viz_factory/src/viz_factory/geoms/core.py, libs/viz_factory/src/viz_factory/themes/core.py, libs/viz_factory/src/viz_factory/scales/core.py, libs/viz_factory/src/viz_factory/positions/core.py, libs/viz_factory/src/viz_factory/guides/core.py, libs/viz_factory/src/viz_factory/facets/core.py, libs/viz_factory/src/viz_factory/coords/core.py, libs/viz_factory/src/viz_factory/viz_factory.py
# doc: .claude/rules/rules_viz_factory.md, .claude/knowledge/architecture_decisions.md (ADR-075)
# @end_deps

# The Central Repository for all Registered Plotting Components (geoms, scales, themes, etc.)
# Components MUST accept (plot, spec) and return a modified plot.
PLOT_COMPONENTS: Dict[str, Callable[[Any, Dict[str, Any]], Any]] = {}

# Parallel registry: component_name → ui_schema dict (ADR-075 BLUEPRINT IDE form catalog)
# Only populated when @register_plot_component(..., ui_schema={...}) is provided.
COMPONENT_SCHEMAS: Dict[str, Dict[str, Any]] = {}

# Parallel registry: component_name -> the engine that draws it (D-0238). Every registered component has an entry, whatever its
# prefix: `plotnine_` names will say it, `modif_` and `step_` names do not, so the checker reads this field and not the name.
COMPONENT_ENGINES: Dict[str, str] = {}

# Parallel registry: component_name -> the name it had before the rename of FROM-KEYWORD-FORMAT (D-0091, D-1517). Written by the decorator
# argument `renamed_from`; `viz_factory.old_names.OLD_COMPONENT_NAMES` (old -> new) is generated from it, so a recipe that still writes an old
# name is refused with the new name.
COMPONENT_OLD_NAMES: Dict[str, Tuple[str, ...]] = {}


# Parameters a recipe may not write, per component: (why, what to write instead). Some plotnine takes and a recipe may not (`rc`
# sets any matplotlib setting, `fname` reads a file, D-0280); the others plotnine does not have, so they always failed.
_USE_ELEMENTS = "use modif_element_* layers or step_theme_custom"
_NO_RC = ("it sets any setting of matplotlib, which a recipe may not do", _USE_ELEMENTS)
_NO_FNAME = ("it reads a file of the computer as a style file, which a recipe may not do", _USE_ELEMENTS)
_NO_BASE_SIZE = ("this theme of plotnine has no base size", "write a modif_element_text layer with target: text and size")
_NO_BASE_FAMILY = ("this theme of plotnine has no base font", "write a modif_element_text layer with target: text and family")
_NO_DIRECTION = ("plotnine's colour map scale has no direction", "write the reversed map as option: viridis_r (or magma_r, inferno_r, ...)")
_NO_RANGE = ("plotnine's colour map scale cannot use a part of the map", "give the colours yourself with plotnine_scale_fill_gradientn or plotnine_scale_color_gradientn")
_NO_BAR_SIZE = ("plotnine's colour bar guide has no bar size", "write legend_key_width or legend_key_height in a step_theme_custom layer")
_NO_LABEL_POSITION = ("plotnine's legend guide has no label position", "write legend_text_position in a step_theme_custom layer")
_NO_AXIS_GUIDE = ("a position scale has no legend", "to hide the text of an axis, write a modif_element_blank layer with target: axis_text_x or axis_text_y")
_NO_PATH_EFFECTS = ("it takes drawing objects of Python, which a recipe cannot write",
                    "to make a text stand out from what lies behind it, use plotnine_geom_label, which puts it in a box")
_POSITION_SCALES = tuple(f"plotnine_scale_{axis}_{kind}" for axis in ("x", "y") for kind in
                         ("continuous", "date", "datetime", "discrete", "log10", "reverse", "sqrt", "symlog", "timedelta")
                         ) + ("modif_scale_x_continuous", "modif_scale_y_continuous")
REFUSED_PARAMETERS: Dict[str, Dict[str, Tuple[str, str]]] = {
    **{f"plotnine_geom_{kind}": {"path_effects": _NO_PATH_EFFECTS} for kind in ("text", "label")},
    "plotnine_theme_matplotlib": {"rc": _NO_RC, "fname": _NO_FNAME},
    "modif_theme_matplotlib": {"base_size": _NO_BASE_SIZE, "base_family": _NO_BASE_FAMILY},
    "modif_theme_seaborn": {"base_size": _NO_BASE_SIZE, "base_family": _NO_BASE_FAMILY},
    "modif_theme_xkcd": {"base_family": _NO_BASE_FAMILY},
    **{f"step_scale_{aesthetic}_viridis_c": {"direction": _NO_DIRECTION, "begin": _NO_RANGE, "end": _NO_RANGE} for aesthetic in ("color", "fill")},
    **{f"step_scale_{aesthetic}_viridis_d": {"direction": _NO_DIRECTION} for aesthetic in ("color", "fill")},
    "modif_guide_colorbar": {"barwidth": _NO_BAR_SIZE, "barheight": _NO_BAR_SIZE},
    "modif_guide_colourbar": {"barwidth": _NO_BAR_SIZE, "barheight": _NO_BAR_SIZE},
    "modif_guide_legend": {"label_position": _NO_LABEL_POSITION},
    **{name: {"guide": _NO_AXIS_GUIDE} for name in _POSITION_SCALES},
}
def _refuse_arguments(name: str, spec: Any) -> None:
    """Refuse what plotnine would take and a recipe may not write (D-0280), and a name that a component of this library would drop."""
    from viz_factory.arguments import closed_own_arguments
    from viz_factory.errors import CannotAct

    if not isinstance(spec, dict):
        return
    known = closed_own_arguments(name) if name in COMPONENT_SCHEMAS else None
    for parameter in spec if known is not None else ():
        if parameter not in known:
            close = difflib.get_close_matches(str(parameter), sorted(known), n=1, cutoff=0.6)
            raise CannotAct(f"{parameter!r} is not an argument of {name}", f"write {close[0]}" if close else f"remove {parameter!r}")
    for parameter, (why, instead) in REFUSED_PARAMETERS.get(name, {}).items():
        if parameter in spec:
            raise CannotAct(f"'{parameter}' cannot be written for {name}: {why}", f"remove {parameter}; {instead}")


def refuse_unsafe_texts(name: str, p: Any, spec: Any) -> None:
    """Refuse a layer whose text plotnine would evaluate as Python (PLOT-TEXT-RUNS-CODE-1, check PS06).

    Runs before the component is called, for every component handed out by `get_component` (the one way the factory
    reaches a component), so the same rule covers a plot drawn by the factory and a component fetched by name. The columns of the plot's data are given when the plot has them: a facet
    variable must then be a column.
    """
    from viz_factory.errors import CannotAct

    data = getattr(p, "data", None)
    columns = list(data.columns) if hasattr(data, "columns") else None
    problems = layer_text_problems(name, spec, columns)
    if problems:
        raise CannotAct("; ".join(what for _param, what, _suggestion in problems),
                        " ".join(s if s[-1:] in ".!?" else s + "." for s in dict.fromkeys(suggestion for _param, _what, suggestion in problems)))


def register_plot_component(name: str, ui_schema: Optional[Dict[str, Any]] = None, *, engine: Any = PLOT_ENGINE, renamed_from: Union[str, Tuple[str, ...], None] = None):
    """
    Standard Plugin Decorator for Plotting Components.
    Any function decorated with `@register_plot_component("name")`
    will automatically become available to the VizFactory.

    Optional `ui_schema` kwarg populates COMPONENT_SCHEMAS for BLUEPRINT IDE form generation
    (ADR-075). Schema format: {label, category, context, tags, plotnine, params: {param: {widget, ...}}}.

    `plotnine` (ADR-106 V1) says what the component is to plotnine, like the field `polars` of an action:
    `exact` (only passes its parameters to the plotnine object of the same name), `modified` (adds logic or wraps another
    object; its description says what it changes), `own` (no plotnine object of that name). It is declared in every
    schema and re-derived from the code by `tests/test_component_plotnine_field.py`.

    The parameter list of an `exact` component is read from plotnine here, at registration (ADR-106 V3): its schema
    carries a small `overlay` (label, widget, options per parameter name) and optionally `not_exposed` (name: reason),
    and `params` is filled in from plotnine. A `modified` or `own` component writes its own `params`. A schema that
    mixes the two, or a list that cannot be read, is an error that names the component.

    The NAME carries what the component is to plotnine (D-0091, D-0092): `plotnine_<name>` for `exact`, `modif_<name>` for `modified`,
    `step_<name>` for `own`. A name whose prefix and `plotnine` field disagree cannot be registered. `renamed_from` is the name the
    component had before the prefixes (a tuple when it had more than one: a removed shortcut that an exact component
    replaces, D-0211, leaves its name here too); none for a component that is new.

    `engine` is the field of the entry (D-0238): the engine that draws this component. The library holds one engine, so it is
    that engine unless written; an entry whose engine the app has no library for cannot be registered, so no entry lacks the field.
    """
    refusal = engine_problem("plot_engine", engine)
    if refusal is not None:
        raise ValueError(f"Plot component '{name}' cannot be registered: {refusal[0]}. {refusal[1]}.")

    def decorator(func: Callable):
        if ui_schema is not None:
            _prefix_agrees_with_field(name, ui_schema)
            _read_exact_parameters(name, ui_schema)  # a refused schema leaves both registries as they were
            if "na_rm" in ui_schema.get("params", {}):
                ui_schema["params"]["na_rm"] = {**ui_schema["params"]["na_rm"], **NA_RM_TEXT}
        if name in PLOT_COMPONENTS:
            logger.warning(f"Overwriting plotting component: {name}")
        PLOT_COMPONENTS[name] = func
        COMPONENT_ENGINES[name] = engine
        if renamed_from is not None:
            COMPONENT_OLD_NAMES[name] = (renamed_from,) if isinstance(renamed_from, str) else tuple(renamed_from)
        _CHECKED.pop(name, None)
        if ui_schema is not None:
            COMPONENT_SCHEMAS[name] = ui_schema
        return func
    return decorator


def _prefix_agrees_with_field(name: str, schema: Dict[str, Any]) -> None:
    """The prefix of the name says what the component is to plotnine (D-0092); a disagreement is refused at registration."""
    kind = schema.get("plotnine")
    expected = PREFIX_OF_FIELD.get(kind)
    if expected is None or not name.startswith(expected):
        raise ValueError(f"Plot component '{name}' cannot be registered: its field `plotnine` is {kind!r}, so its name must start with "
                         f"{expected!r}. Write {expected}{plotnine_name_of(name)}.")


def _read_exact_parameters(name: str, schema: Dict[str, Any]) -> None:
    """Fill `params` and `not_exposed` of an `exact` schema from plotnine; refuse a schema that mixes the two kinds."""
    if schema.get("plotnine") != "exact":
        if "overlay" in schema or "not_exposed" in schema:
            raise ComponentParameterError(f"{name}: `overlay` and `not_exposed` belong to an `exact` component; a `{schema.get('plotnine')}` one writes its own `params`")
        return
    if "params" in schema:
        raise ComponentParameterError(f"{name}: an `exact` component does not write `params`; they are read from plotnine (write an `overlay`)")
    schema["params"], schema["not_exposed"] = exact_parameters(name, schema)
    for parameter, (why, _instead) in REFUSED_PARAMETERS.get(name, {}).items():   # never offered: a form shows only what acts
        if schema["params"].pop(parameter, None) is not None:
            schema["not_exposed"][parameter] = why


def _scale_values(name: str, spec: Any) -> Any:
    """Two values a form or a recipe writes for a scale, as plotnine takes them: `guide: none` is no guide (plotnine reads the text
    "none" of a scale as the name of a guide and fails), and the `direction` a form writes as text is the number."""
    if not is_family(name, "scale") or not isinstance(spec, dict):
        return spec
    if spec.get("guide") == "none":
        spec = {**spec, "guide": None}
    if spec.get("direction") in ("1", "-1"):
        spec = {**spec, "direction": int(spec["direction"])}
    return spec


def _exact_facets(name: str, p: Any, spec: Any) -> Any:
    """`facet_wrap` gets its variables as a list of exact column names (`facet_grid`, `facet_rows`, `facet_cols` do the same in their own handlers)."""
    if name != "plotnine_facet_wrap" or not isinstance(spec, dict):
        return spec
    from viz_factory.errors import CannotAct

    data = getattr(p, "data", None)
    try:
        return facet_wrap_spec(spec, list(data.columns) if hasattr(data, "columns") else None)
    except FacetTextError as exc:
        raise CannotAct(exc.what, exc.suggestion) from exc


# `get_component` hands out each component inside the text check; the registered function itself stays as written
# (a test reads its code to prove it is `exact`, and the check must not change what it is).
_CHECKED: Dict[str, Callable] = {}


def get_component(name: str) -> Callable:
    """Returns the function for a given plotting component, inside the text check (PS06), or raises error."""
    if name not in PLOT_COMPONENTS:
        renamed = {old: new for new, olds in COMPONENT_OLD_NAMES.items() for old in olds}.get(name)
        if renamed is not None:
            raise ValueError(f"Plot component '{name}' is the old name of '{renamed}': every plot component now starts with "
                             f"plotnine_, modif_ or step_. Write {renamed}.")
        available = ", ".join(PLOT_COMPONENTS.keys())
        raise ValueError(
            f"Plot component '{name}' not found. Available: {available}")
    if name not in _CHECKED:
        func = PLOT_COMPONENTS[name]

        @functools.wraps(func)
        def checked(p, spec):
            refuse_unsafe_texts(name, p, spec)
            _refuse_arguments(name, spec)
            return func(p, _exact_facets(name, p, _scale_values(name, spec)))

        _CHECKED[name] = checked
    return _CHECKED[name]
