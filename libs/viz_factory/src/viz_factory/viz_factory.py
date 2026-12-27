# engine: python-plotnine+python-polars (draws with plotnine; takes a Polars table and hands plotnine a pandas copy)
from collections import OrderedDict

import numpy as np
import pandas as pd
import polars as pl
from plotnine import ggplot, aes
from typing import Dict, Any, List, Optional, Tuple
# Explicit imports to ensure registration occurs
from viz_factory.old_names import OLD_COMPONENT_NAMES, old_name_refusal
from viz_factory.arguments import list_only_arguments
from viz_factory.registry import get_component
from viz_factory.plot_config_resolver import (
    _VALID_PLOT_DEFAULTS_KEYS, BATCHED_COMPONENTS, default_titles, resolve_plot_config, spec_key_names, unknown_spec_keys)
from utils.component_names import plotnine_name_of, scale_aesthetic
from utils.axis_zoom import zoom_refusals
from utils.list_params import text_for_list
from utils.scale_labels import label_list_refusal
from utils.polars_types import times_finer_than_microseconds
from utils.random_layers import SEED_WORDS, is_random_layer, is_seed_value, position_of, unseeded_exact
from viz_factory.font_check import font_problems, family_text, settings_text
from viz_factory.group_order import install_deterministic_groups
from viz_factory.own_defaults import install_owned_defaults
from viz_factory.label_pairing import name_comparison, near_miss_sentence, near_misses, scale_values
from viz_factory.checked_plot import (
    CheckedPlot, NameAdvice, PlotContext, Step, draw_checked, explain_build_failure, plot_environment, plot_name_advices, plot_warnings, show_draw_errors)
from viz_factory.kept_colours import (KEPT_ORIGINALS, colour_key, discrete_columns, kept_palettes, may_colour_by_number, number_ranges, original_mark,
                                      ranges_differ)
from viz_factory.palettes import VIRIDIS_NAMES
from viz_factory.false_plot import brewer_type, groups_without_a_colour, outside_look_limits, rows_without_weight, unshown_in
from viz_factory.errors import CannotAct, layer_label, plot_failure
from utils.engines import engine_problem
from utils.errors import VisualizationError
from utils.filter_values import filter_condition
from utils.missing_values import keep_missing
from utils.na_choice import na_of
from utils.pipeline_error import PipelineError
import copy
import dataclasses
import logging
import difflib
import warnings
from plotnine.exceptions import PlotnineError

# @deps
# provides: class:VizFactory, function:VizFactory.render, constant:DEFAULT_RANDOM_STATE, function:draw_checked and function:show_draw_errors (re-exported from checked_plot.py)
# consumes: libs/viz_factory/src/viz_factory/group_order.py, libs/viz_factory/src/viz_factory/own_defaults.py, libs/viz_factory/src/viz_factory/registry.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/font_check.py, libs/viz_factory/src/viz_factory/errors.py, libs/viz_factory/src/viz_factory/label_pairing.py, libs/utils/src/utils/scale_labels.py, libs/utils/src/utils/errors.py, libs/utils/src/utils/pipeline_error.py, libs/utils/src/utils/filter_values.py, libs/utils/src/utils/engines.py, libs/utils/src/utils/missing_values.py, libs/utils/src/utils/na_choice.py
# consumed_by: libs/viz_factory/src/viz_factory/engine_python_plotnine.py (the entry that app/shared/engines.py hands to app/src/server.py, HOME, the export, Blueprint and the gallery through PlotEngines), app/handlers/home_theater.py (show_draw_errors), app/tests/test_render_every_plot.py, libs/viz_factory/tests/
# doc: .claude/rules/rules_viz_factory.md, .claude/knowledge/architecture_decisions.md (ADR-081, ADR-090, ADR-094, ADR-106)
# @end_deps

# The order of the groups of a plot (the stack of a bar, the missing values last) is the same in every process (D-1299; group_order.py).
install_deterministic_groups()
install_owned_defaults()   # no layer shares the dict or list default of its plotnine class (own_defaults.py)

# Default seed of every random plot component (jitter). With a fixed default the same data and the
# same data analysis recipe give the same picture, which reports and audits need. A layer can set its own
# `random_state`, and VizFactory(random_state=...) changes the default for a whole factory
# (tests that need a known arrangement, or a deliberate different one).
#
# PROVISIONAL (S1, Eve's rule of 2026-11-15): a seed is a number. `random_state: null` or "random" on a layer is
# refused (the same recipe gives the same picture); VizFactory(random_state=None) stays as the handle for a test
# that needs a different arrangement each time.
DEFAULT_RANDOM_STATE = 0
RANDOM = "random"   # the word that means "no seed"; refused in a layer, see _refuse_unseeded_layer


def _generator(seed):
    """A numpy random generator for this seed, or None for "no seed" (random every time).

    "No seed" is None, null in YAML, or the word "random".

    plotnine's jitter does `if not random_state: use the global random generator`, so a seed of 0
    (falsy) would silently mean "no seed". A generator object is always truthy, so every number,
    0 included, really seeds the arrangement. A new one is built per use, so every render of the
    same plot draws the same sequence.
    """
    import numpy as np
    if seed is None or (isinstance(seed, str) and seed.strip().lower() == RANDOM):
        return None
    return np.random.RandomState(int(seed))


# plotnine objects the factory seeds by name (the component is `modif_<name>`; D-0056, ADR-090)
JITTER_COMPONENTS = ("geom_jitter", "position_jitter", "position_jitterdodge")


def _seed_random_components(layer_name: str, params: dict, random_state) -> dict:
    """Give every random layer a seed, unless the layer sets its own `random_state`.

    A layer is random when `utils.random_layers.is_random_layer` says so (the recipe checker uses the same rule).
    It reaches a plot in these ways: a geom's `position: jitter` or `jitterdodge` parameter, `geom_jitter`, the
    `position_jitter` / `position_jitterdodge` layers, `geom_sina` / `stat_sina`, and a bootstrapped summary
    (`fun_data: mean_cl_boot`). The seed goes in as a numpy generator, never a bare number (plotnine reads 0 as
    "no seed" for jitter).
    """
    from plotnine import position_jitter, position_jitterdodge
    params = dict(params)
    position = position_of(params)            # `jitter` and `position_jitter` are the same position (plotnine's rule)
    if position == "position_jitter":
        params["position"] = position_jitter(random_state=_generator(params.pop("random_state", random_state)))
    elif position == "position_jitterdodge":
        params["position"] = position_jitterdodge(random_state=_generator(params.pop("random_state", random_state)))
    elif plotnine_name_of(layer_name) in JITTER_COMPONENTS and not (plotnine_name_of(layer_name) == "geom_jitter" and "position" in params):
        params["random_state"] = _generator(params.get("random_state", random_state))
    elif is_random_layer(layer_name, params):
        # sina and a bootstrapped summary: the seed is a parameter of the stat
        params["random_state"] = _generator(params.get("random_state", random_state))
    return params


def _refuse_unseeded_layer(layer_name: str, params: dict, plot_id: str, where: str, recipe_seed_written: bool = False) -> None:
    """Raise when a random layer writes a `random_state` that is not a number: null, the word random, other text
    (PROVISIONAL S1, Eve's rule of 2026-11-15, "every seed that is used is written"), and when an exact random layer writes no seed at all
    (D-1603). A `modif_` layer that writes nothing takes the factory's seed. `VizFactory(random_state=None)` (a factory built without a seed, the handle for tests) is
    not a layer and is not refused. `where` is how an error names the layer (`layer 2 (geom_point)`)."""
    unseeded = unseeded_exact(layer_name, params, recipe_seed_written)
    if unseeded:   # D-1603: an exact random component writes its seed (on the layer, or once in plot_defaults); no factory default is given to it
        raise plot_failure(plot_id, unseeded[0], unseeded[1], layer=where,
                           evidence={"random_state": params.get("random_state")}, reference="rules_viz_factory.md section 8")
    if "random_state" in params and is_random_layer(layer_name, params):
        _refuse_non_number(where, params["random_state"], plot_id)


def _refuse_text_for_list(layer_name: str, params: dict, plot_id: str, where: str) -> None:
    """Raise when a layer writes a text where plotnine takes a list (`limits: abc`): plotnine would read it letter by letter and draw another picture
    without a word. The same rule as the recipe check (`utils.list_params`; the parameters are read from plotnine, `arguments.list_only_arguments`)."""
    try:
        list_only = list_only_arguments(layer_name)
    except KeyError:
        return      # an unknown component is refused by its own message below
    for key, value in params.items():
        text = text_for_list(layer_name, key, value, list_only)
        if text:
            raise plot_failure(plot_id, f"{layer_name}: {text[0]}", text[1][:1].upper() + text[1][1:], layer=where,
                               evidence={key: value})


logger = logging.getLogger(__name__)


def _transformation_of(trans) -> Optional[str]:
    """None for a plain axis; "reverse" for one that runs from the high value to the low one; else the name of the transformation."""
    try:
        one, two = trans.transform(np.array([1.0, 2.0]))
        if one > two:
            return "reverse"
    except (TypeError, ValueError, AttributeError):   # a transformation of dates or durations takes no plain number: it runs upwards
        return None
    name = type(trans).__name__.removesuffix("_trans")
    return None if name == "identity" else name


def _built_transformations(p) -> dict:
    """{axis: transformation} of each position scale that the plot holds; an axis without one is not in it."""
    return {axis: _transformation_of(getattr(scale, "_trans", None)) for scale in p.scales for axis in ("x", "y") if axis in scale.aesthetics}


def _refuse_label_list(layer_name: str, params: dict, df, mapping: dict, plot_id: str, where: str) -> None:
    """Raise when a scale takes its names as a plain list (FOR_EVE item 557, `utils.scale_labels`); the message shows the values of the data when the scale has them."""
    aesthetic = scale_aesthetic(layer_name)
    found = label_list_refusal(layer_name, params, scale_values(df, mapping, aesthetic)) if aesthetic else None
    if found:
        raise plot_failure(plot_id, f"{layer_name}: {found[0]}", found[1][:1].upper() + found[1][1:], layer=where, evidence={"labels": params.get("labels")})


def _refuse_non_number(where: str, written, plot_id: str) -> None:
    """The one error form of the plot layer (`errors.plot_failure`): what, which plot and layer, and the fix."""
    if not is_seed_value(written):
        raise plot_failure(
            plot_id, f"random_state is {written!r}, but a seed is {SEED_WORDS}",
            "write a number: random_state: 0 (any whole number from 0 to 4294967295; another number gives another arrangement, the same "
            "number gives the same one)",
            layer=where, evidence={"random_state": written}, reference="rules_viz_factory.md section 8")


def _recipe_seed(plot_defaults: dict, plot_id: str, factory_seed):
    """`plot_defaults.random_state` (D-1275: the one seed of the whole recipe; the key name is PROVISIONAL), else the factory's seed.
    null and the word random are refused like in a layer (S1)."""
    if "random_state" not in plot_defaults:
        return factory_seed
    written = plot_defaults["random_state"]
    _refuse_non_number("plot_defaults", written, plot_id)
    return written


def _refuse_plot_engine_not_built(data_analysis_recipe: Dict[str, Any], plot_id: str) -> None:
    """Raise when the recipe names a plot engine this library does not implement (ADR-106 V8).

    No `plot_engine` key (library use outside a recipe, tests) means the implemented engine. The names are in
    `utils.engines`, the same list the recipe checker uses (code T06).
    """
    if "plot_engine" not in data_analysis_recipe:
        return
    problem = engine_problem("plot_engine", data_analysis_recipe["plot_engine"])
    if problem is None:
        return
    what, fix = problem
    raise plot_failure(plot_id, f"it cannot be drawn: {what} (recipe key plot_engine)", f"in the data analysis recipe, {fix}",
                       evidence={"plot_id": plot_id, "plot_engine": data_analysis_recipe["plot_engine"]})


def _is_continuous(df, column) -> bool:
    """True when the column holds numbers (no Boolean): plotnine gives them a continuous scale."""
    if df is None or column not in df.columns:
        return False
    return not pd.api.types.is_bool_dtype(df[column]) and pd.api.types.is_numeric_dtype(df[column])


def _palette_misfit(palette_name: str, df, column: str, *, numbers_too: bool) -> Optional[Tuple[str, str]]:
    """(what, fix) when a named palette cannot colour `column`: dates and times take no named palette; numbers take no list of colours and no
    ColorBrewer palette of plotnine's brewer scale (viridis takes them). The fix is for a palette written in the plot itself. PROVISIONAL words."""
    if df is not None and column in df.columns and df[column].dtype.kind in "mM":
        return (f"the palette '{palette_name}' cannot colour the column '{column}', which holds dates, times or durations",
                "take palette out of the plot, or colour by a column of text or numbers")
    if numbers_too and _is_continuous(df, column):
        return (f"the palette '{palette_name}' colours separate groups, and the column '{column}' holds numbers",
                "write palette: viridis, or a layer plotnine_scale_fill_distiller (for the colour of lines and points: "
                "plotnine_scale_color_distiller) with palette: Blues")
    return None


def _is_refusal(exc: Exception) -> bool:
    """Whether `exc` says that the plot itself is refused. A failed read, a fault of the app's own code and anything unknown say no."""
    if isinstance(exc.__cause__, (OSError, MemoryError)):
        return False
    if isinstance(exc, (VisualizationError, PlotnineError)):
        return True
    if not isinstance(exc, (ValueError, TypeError)):
        return False
    frame = exc.__traceback__
    while frame.tb_next:
        frame = frame.tb_next
    return frame.tb_frame.f_globals.get("__name__", "").split(".")[0] not in ("viz_factory", "utils")   # raised by plotnine or what it calls


def _is_refused(plot) -> bool:
    """Whether the figure of `plot` is known not to exist for the user: plotnine refuses to build it, twice. Only then is no line said about its colours."""
    for _attempt in range(2):   # a failure that does not come back is no refusal
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                copy.deepcopy(plot)._build()
            return False
        except Exception as exc:   # noqa: BLE001 - told apart below, and logged either way
            logger.warning("a figure cannot be built", exc_info=True)
            if not _is_refusal(exc):
                return False
    return True


class VizFactory:
    """
    Electronic Artist Pillar (VizFactory).
    Takes standardized Polars dataframes and applies declarative Plotnine layers.

    Default Injection Policy:
    - Theme: none is injected (D-0258): a plot with no theme written is drawn with plotnine's own default
    - Coord: coord_cartesian (if no coord_ layer defined)
    - Facet: facet_null (if no facet_ layer defined)
    - Position/Stat: These are ggplot2 geom-level defaults (identity); no injection needed.

    Palette registry (BP-COLOR-3):
    - Built-in SPARMVET palettes are always present (no external file required).
    - Deployment palettes are injected at construction via palette_registry kwarg — the app layer
      resolves config/palettes.yaml via bootloader.get_palettes() and passes the dict here.
    - Library is fully independent: works with only built-ins when no registry is passed.
    - Data analysis recipes may declare plot_defaults: palette: <name> to set a default scale for all plots.
    - Individual plot specs may declare palette: <name> to override the data analysis recipe default.
    - Resolution order: plot-level palette > data analysis recipe plot_defaults.palette > none (matplotlib default).
    """

    # Built-in brand palette — always present; no external config required.
    # Uses the authoritative brand colors from rules_css_style_spec.md §1c.
    _BUILTIN_PALETTES: dict = {
        "sparmvet_brand": [
            "#345beb",  # Blue — primary action
            "#10a395",  # Teal — export/upload
            "#ffc107",  # Amber — warning/pending
            "#d62828",  # Red — error/destructive
            "#6c757d",  # Grey — muted
            "#6a4c93",  # Violet — audit nodes
        ]
    }

    def __init__(self, palette_registry: dict | None = None, random_state=DEFAULT_RANDOM_STATE, plot_limits: dict | None = None):
        self._plot_limits = plot_limits   # `plot_size.KINDS`: the limits that the deployment changes, handed in by the app layer
        # Seed used by every random component that does not set its own (see DEFAULT_RANDOM_STATE).
        self._random_state = random_state   # an int, or None / "random" for no seed
        # Merge built-ins with deployment palettes injected by the app layer.
        # Deployment palettes override built-ins when names collide (intentional branding).
        self._palette_registry: dict = {**self._BUILTIN_PALETTES, **(palette_registry or {})}
        self._colour_keys: OrderedDict = OrderedDict()   # mark of an original -> the colours of its categories (kept_colours.py)

    @property
    def default_random_state(self):
        """The seed used by every random component whose recipe writes none (see DEFAULT_RANDOM_STATE)."""
        return self._random_state

    def render(self, df: Any, data_analysis_recipe: Dict[str, Any], plot_id: str,
               seed_pin: dict | None = None, colours_of: Any = None):
        """
        Main entry point for rendering a single plot by ID from a data analysis recipe.
        Supports both Polars LazyFrame and DataFrame.

        Uses the five-tier plot config cascade (VIZFAC-PLOT-CASCADE-1):
        L5 (the seed pin) > L4 (spec) > L3 (optimisation) >
        L2 (plot_defaults) > L1 (built-ins). Delegation to resolve_plot_config()
        is the single merge point — _standardize_config and the old axis-label method
        are no longer called from this path (VIZFAC-RENDER-WIRE-1); the axis text is
        set by compute_optimisation_layer (plot_config_resolver.py).

        seed_pin : dict | None
            The seed pin of this plot (`random_state`, the Reshuffle). Supplied by the app from the audit pin of
            the plot (`app.modules.plot_seeds.render_seed_args`). No other key is read: the recipe decides the colours (D-1304).

        colours_of : LazyFrame or DataFrame | None
            The table of the ORIGINAL figure, given when `df` is the audited one (item 690): every category that is in both keeps the colour
            it has in the original figure (`kept_colours.py`).
        """
        _refuse_plot_engine_not_built(data_analysis_recipe, plot_id)

        # Warnings: the plot still draws, but the author must be told (VIZ-STANDARD-1). They are kept on the plot, where a screen
        # reads them (`plot_warnings`), and also printed. A warning that is the same twice is kept once.
        warnings_found: list = []

        def warn(pe: PipelineError, plot_scoped: bool = True) -> None:
            if plot_scoped:
                pe = dataclasses.replace(pe, problem=f"Plot '{plot_id}': {pe.problem}")
            print(pe.format())
            if not any((w.problem, w.location) == (pe.problem, pe.location) for w in warnings_found):
                warnings_found.append(pe)

        # Ensure LazyFrame for consistent ADR-010 handling
        if isinstance(df, pl.DataFrame):
            df = df.lazy()

        raw_spec = data_analysis_recipe.get('plots', {}).get(plot_id)
        if not raw_spec:
            raise plot_failure(
                plot_id, "it is not in the data analysis recipe",
                "declare it under 'analysis_groups.<group>.plots' in the data analysis recipe and check that its `!include` path resolves",
                evidence={"plot_id": plot_id, "available_plots": list(data_analysis_recipe.get("plots", {}).keys())})

        # A key that is not part of the plot spec format used to be moved to `_meta` and ignored: `theem: theme_bw`
        # drew the plot without the theme and said nothing (VIZ-STANDARD-1, V6).
        unknown = unknown_spec_keys(raw_spec)
        if unknown:
            known = spec_key_names()
            close = difflib.get_close_matches(str(unknown[0]), known, n=1, cutoff=0.6)
            if unknown[0] == "title":
                fix = "remove it and write the figure title in a labs layer (its title argument); the name used by the report is its ui_label"
            else:
                fix = f"write {close[0]}" if close else "remove it, or write one of " + ", ".join(known)
            raise plot_failure(
                plot_id, "; ".join(f"{key!r} is not a key of a plot spec" for key in unknown),
                fix,
                evidence={"unknown_keys": [str(k) for k in unknown]})

        plot_defaults = data_analysis_recipe.get('plot_defaults') or {}
        # D-1275: the seed of a random layer that writes none is the recipe's (plot_defaults; the key name is PROVISIONAL), else the factory's
        recipe_seed = _recipe_seed(plot_defaults, plot_id, self._random_state)

        # 1. Tier 3: Apply UI-driven filters (predicate pushdown on LazyFrame).
        # Must happen before collect() to preserve lazy evaluation.
        # DEMO-4: coerce string filter values to column dtype for numeric columns.
        ui_filters = raw_spec.get('filters', [])
        if ui_filters:
            print(f"  └── Tier 3 (Leaf): Applying {len(ui_filters)} UI filters...")
            try:
                schema = df.collect_schema()
                actual_dtypes = {n: schema[n] for n in schema.names()}
            except Exception:
                actual_dtypes = {}

            for f in ui_filters:
                col = f.get("column")
                if col is None:
                    continue
                # PLOT-TABLE-ORDER-1: a filter that the plot spec writes on a column the data does not have is an error, never
                # skipped. (HOME and the export no longer hand their audited steps to this key: they read the table of the audit
                # copy, in which the audit steps of every tier run in one order, before the factory is called.)
                if actual_dtypes and col not in actual_dtypes:
                    raise plot_failure(
                        plot_id, f"the filter on the column {col!r} names a column that the data does not have",
                        f"write a column of the data ({', '.join(actual_dtypes)}) in the filter, or remove the filter",
                        evidence={"filter_column": col, "columns": list(actual_dtypes)})
                # ADR-104 point 7: the same condition as the HOME table and the recipe action (typed values; a value that
                # cannot be read in the type of the column stops with a plain error). NA-RULE-63: `na` adds the rows with no value.
                dtype = actual_dtypes.get(col) or f.get("dtype")
                condition = filter_condition(col, f.get("op", "eq"), f.get("value"), dtype, f.get("closed", "both"))
                df = df.filter(keep_missing(condition, col, na_of(f)))

        # 2. Single materialisation point — after all Polars filters (ADR-010).
        table = df.collect()
        # A picture cannot hold digits below a microsecond (pandas refuses them): cut to microseconds and SAY so (TIME-NANOSECONDS-DRAW-1, D-0050).
        cut = times_finer_than_microseconds(table)
        if cut:
            table = table.with_columns(((pl.col(n).cast(pl.Int64) // 1000) * 1000).cast(pl.Time) for n in cut)
            warn(PipelineError(
                component="VizFactory",
                problem=(f"The column{'s' if len(cut) > 1 else ''} {', '.join(repr(n) for n in cut)} hold{'' if len(cut) > 1 else 's'} times with digits "
                         "below a microsecond; the picture is drawn with the times cut to microseconds. The data and the tables keep every digit."),
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix="Suggestion: round the times in a step of the recipe if the cut should be part of the data, or plot another column.",
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={"columns": list(cut)},
            ))
        df_pandas = table.to_pandas()

        # 3. Resolve five-tier cascade (L1 built-ins through L5 seed pin).
        try:
            resolved = resolve_plot_config(raw_spec, plot_defaults, df_pandas,
                                           seed_pin=seed_pin)
        except VisualizationError as exc:
            raise plot_failure(plot_id, exc.message, exc.tip) from exc

        # 4. Emit structured warnings for unrecognised plot_defaults keys (ADR-079).
        for key in resolved["_unknown_plot_defaults_keys"]:
            pe = PipelineError(
                component="VizFactory",
                problem=f"Unknown plot_defaults key '{key}' — ignored.",
                location="recipe plot_defaults",
                fix=(
                    f"Remove or correct the key '{key}' in the data analysis recipe 'plot_defaults:' block. "
                    f"Valid keys: {', '.join(sorted(_VALID_PLOT_DEFAULTS_KEYS))}. "
                    "See rules_data_analysis_recipe_structure.md §10."
                ),
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={"unknown_key": key},
                reference="rules_data_analysis_recipe_structure.md §10",
            )
            warn(pe, plot_scoped=False)

        # 5. Validate aesthetics — all mapped columns must exist in the dataset.
        mapping_spec = resolved["mapping"]
        all_cols = list(df_pandas.columns)
        for aesthetic, col_name in mapping_spec.items():
            if col_name not in all_cols:
                matches = difflib.get_close_matches(col_name, all_cols, n=1, cutoff=0.6)
                raise plot_failure(
                    plot_id, f"the aesthetic '{aesthetic}' is mapped to the column '{col_name}', which the data does not have",
                    (f"write '{matches[0]}' (the closest column)" if matches else
                     "use a column that exists in the target_dataset after all wrangling and assembly steps") + ".",
                    evidence={"aesthetic": aesthetic, "column": col_name, "near_match": matches[0] if matches else None,
                              "available_columns": all_cols[:20]},
                    reference="rules_data_analysis_recipe_structure.md §8")

        # 6. Build the plot. It is a CheckedPlot: it keeps the steps it was built from, so that a failure while it is
        # drawn (plotnine builds lazily) is traced to a layer and a parameter and raised in the one error form (V7).
        context = PlotContext(plot_id, df_pandas, mapping_spec)
        p = CheckedPlot(df_pandas, aes(**mapping_spec))
        p.plot_limits = context.plot_limits = self._plot_limits
        p.environment = plot_environment()   # the only names a text evaluated by plotnine can see (PS06)
        context.warnings = warnings_found
        p._sparmvet = context

        def apply(p, step: Step):
            """Apply one step; a failure of the component is the one error form, naming this layer."""
            try:
                out = step.func(p, dict(step.params))
            except Exception as exc:
                raise explain_build_failure(plot_id, p, step, exc) from exc
            context.steps.append(step)
            return out

        # 6b. The default titles (D-0892): the column name with its underscores written as spaces, for each mapped aesthetic that has
        # an axis or legend title. Applied before every layer, so any title the author writes (a labs layer, a scale name, the spec's
        # labels) comes after it and wins. Tick values and facet labels are data and are not touched.
        titles = default_titles(mapping_spec)
        if titles:
            from plotnine import labs
            p = apply(p, Step("default_titles", titles, lambda q, params: q + labs(**params), label="the default titles"))

        # 7. Apply resolved layers sequentially. The element_text layers (axis-text overrides, L3 and above) go last.
        deferred: list = []
        for layer_spec in resolved["layers"]:
            layer_name = layer_spec.get("name")
            tier, number = layer_spec.get("_tier"), layer_spec.get("_layer_no")
            # `_tier` / `_layer_no` are internal markers; only the params go to the component.
            layer_params = {k: v for k, v in layer_spec.get("params", {}).items()}
            where = layer_label(tier, number, str(layer_name))

            if not layer_name:
                raise plot_failure(plot_id, "a layer has no name", "write name: plotnine_geom_point (or another component) for every layer",
                                   layer=where)
            _refuse_text_for_list(layer_name, layer_params, plot_id, where)
            _refuse_label_list(layer_name, layer_params, df_pandas, mapping_spec, plot_id, where)
            if layer_name not in BATCHED_COMPONENTS:
                _refuse_unseeded_layer(layer_name, layer_params, plot_id, where, "random_state" in plot_defaults)
                layer_params = _seed_random_components(layer_name, layer_params, recipe_seed)
            try:
                component_func = get_component(layer_name)
            except ValueError as exc:
                all_registered = list(__import__("viz_factory.registry", fromlist=["PLOT_COMPONENTS"]).PLOT_COMPONENTS.keys())
                matches = difflib.get_close_matches(layer_name, all_registered, n=1, cutoff=0.6)
                renamed = old_name_refusal(layer_name)
                if renamed is not None:   # the old name of a renamed component: the new name, from the table (D-0091), not from similarity
                    fix = renamed[1].removeprefix("Suggestion: ").rstrip(".")
                    raise plot_failure(plot_id, renamed[0], fix[:1].upper() + fix[1:],
                                       layer=where, evidence={"layer_name": layer_name, "new_name": OLD_COMPONENT_NAMES.get(layer_name)},
                                       reference="rules_viz_factory.md §1") from exc
                raise plot_failure(
                    plot_id, f"'{layer_name}' is not a registered plot component",
                    f"write {matches[0]}" if matches else "write the name of a registered component (see libs/viz_factory/README.md)",
                    layer=where, evidence={"layer_name": layer_name, "near_match": matches[0] if matches else None},
                    reference="rules_viz_factory.md §1") from exc

            step = Step(layer_name, layer_params, component_func, tier=tier, layer_no=number)
            if layer_name in BATCHED_COMPONENTS:
                deferred.append(step)
                continue
            p = apply(p, step)
            print(f"Applied layer: {layer_name}")

        for step in deferred:
            p = apply(p, step)
        if deferred:
            print(f"Applied axis text overrides: {[s.params.get('target') for s in deferred]}")

        # A column tied to a look that no layer can show: the writer would believe the figure shows it.
        for look, what, fix in unshown_in(p, mapping_spec)[:1]:
            raise plot_failure(plot_id, what, fix[:1].upper() + fix[1:], evidence={"aesthetic": look, "column": mapping_spec[look]})

        # A zoom is judged against the direction and the transformation of the scales the layers have just made, whichever layer made them.
        for place, _key, what, fix in zoom_refusals(resolved["layers"], _built_transformations(p))[:1]:
            layer_spec = resolved["layers"][place]
            raise plot_failure(plot_id, f"{layer_spec['name']}: {what}", fix[:1].upper() + fix[1:],
                               layer=layer_label(layer_spec.get("_tier"), layer_spec.get("_layer_no"), str(layer_spec["name"])), evidence=layer_spec.get("params"))

        # 8. Apply flat labels / guides blocks (backwards-compat with spec-level dicts).
        # In typical data analysis recipes these come from a labs layer; the flat keys are legacy.
        labels_block = resolved.get("labels", {})
        if labels_block:
            from plotnine import labs
            p = apply(p, Step("labels", dict(labels_block), lambda q, params: q + labs(**params), label="the spec's labels"))
            print(f"Applied labels: {list(labels_block.keys())}")

        guides_block = resolved.get("guides", {})
        if guides_block:
            from plotnine import guides, guide_legend, guide_colorbar
            _guide_ctors = {"guide_legend": guide_legend, "guide_colorbar": guide_colorbar}

            def _guides(q, params):
                guide_map = {}
                for aes_key, guide_spec in params.items():
                    if isinstance(guide_spec, dict):
                        guide_spec = dict(guide_spec)  # copy before pop
                        ctor_name = guide_spec.pop("name", "guide_legend")
                        ctor = _guide_ctors.get(ctor_name, guide_legend)
                        guide_map[aes_key] = ctor(**guide_spec)
                    elif guide_spec is False or guide_spec == "none":
                        guide_map[aes_key] = False
                return q + guides(**guide_map) if guide_map else q

            p = apply(p, Step("guides", dict(guides_block), _guides, label="the spec's guides"))
            print(f"Applied guides: {list(guides_block.keys())}")

        # 9. Palette injection (BP-COLOR-3, §6c).
        # palette_scope encodes which aesthetics still need a scale after dedup —
        # has_fill_scale / has_color_scale invert this for _apply_palette's API.
        palette_name = resolved["palette"]
        if palette_name:
            palette_scope = resolved["palette_scope"]
            has_fill_scale = "fill" not in palette_scope
            has_color_scale = "color" not in palette_scope
            own = resolved["_provenance"].get("palette") == "L4"   # written in this plot, not in plot_defaults
            p = apply(p, Step(
                "palette", {}, lambda q, _params: self._apply_palette(q, palette_name, mapping_spec, has_fill_scale, has_color_scale, warn, df_pandas, own=own),
                label=f"the palette '{palette_name}'"))

        # 9a0. The audited figure keeps the colours of the original (item 690): read from the original plot, set on the scales as they are built.
        kept_counts: dict = {}
        if colours_of is not None and len(df_pandas):
            columns = discrete_columns(df_pandas, mapping_spec, context.steps)
            if columns:
                read = True
                try:
                    key = self._key_of_original(colours_of, data_analysis_recipe, plot_id, seed_pin, columns)
                    context.kept_colours, news = kept_palettes(key, df_pandas, columns)
                    kept_counts = {look: entry["count"] for look, entry in key.items()}
                except Exception:   # noqa: BLE001 - an original that cannot be drawn: today's colours, and that is said
                    logger.warning("the colours of the original figure of %s could not be read", plot_id, exc_info=True)
                    read = False
                    news = ["The colours of the original figure could not be read, so colours are given anew in this figure: a category can "
                            "have another colour than in the original."]
                # a refused figure, this one or the original, is not drawn: there are no two figures to compare
                if news and (_is_refused(p) or (not read and self._original_is_refused(colours_of, data_analysis_recipe, plot_id, seed_pin))):
                    news = []
                for new in news:
                    warn(PipelineError(
                        component="VizFactory",
                        problem=new,
                        location=f"VizFactory.render(plot_id='{plot_id}')",
                        fix="Suggestion: read the legend of each figure.",
                        who="data_analysis_recipe_author",
                        category="visualization",
                        surface="notification",
                        severity="warning",
                        evidence={},
                    ))

        # 9a0b. More groups than the colour scale has colours: the others share one grey, which is said (never silently).
        for short, more in groups_without_a_colour(df_pandas, mapping_spec, context.steps, p.scales, palette_name, resolved["palette_scope"],
                                             kept={look: (colours, kept_counts[look]) for look, colours in context.kept_colours.items()}):
            warn(PipelineError(
                component="VizFactory",
                problem=short,
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix=("Suggestion: put small groups together in a step of the recipe, or show them in panels or with a second sign (a shape, a label). A "
                     "palette with more colours (Paired and Set3 have 12) or a longer list also works, but so many colours are hard to tell apart for "
                     "colour-blind readers and in grey print. " + more).rstrip(),
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={},
            ))

        # 9a0c. An audited figure whose colour scale of numbers stands for another range than in the original: the same colour means another number. PROVISIONAL words; FOR_EVE question 141 is open.
        if colours_of is not None and len(df_pandas) and may_colour_by_number(df_pandas, mapping_spec, context.steps):   # no row: no colour to compare
            try:
                differs = self._colour_range_differs(p, colours_of, data_analysis_recipe, plot_id, seed_pin)
                said = "The colour scale of this figure differs from the original: the same colour can stand for another number." if differs else None
            except Exception:   # noqa: BLE001 - said, never guessed; silent only when one of the two figures is known to be refused
                logger.warning("the colour scales of %s and of its original could not be compared", plot_id, exc_info=True)
                refused = _is_refused(p) or self._original_is_refused(colours_of, data_analysis_recipe, plot_id, seed_pin)
                said = None if refused else ("The colour scale of the original figure could not be read, so the two cannot be compared: the same "
                                             "colour can stand for another number.")
            if said:
                warn(PipelineError(
                    component="VizFactory", problem=said, location=f"VizFactory.render(plot_id='{plot_id}')", fix="Suggestion: read the legend of each figure.",
                    who="data_analysis_recipe_author", category="visualization", surface="notification", severity="warning", evidence={}))

        # 9a1. Written limits of a look that do not name every value: said (on x or y they are refused at the draw).
        mappings = [mapping_spec] + [step.params["mapping"] for step in context.steps if isinstance(step.params.get("mapping"), dict)]
        for outside in outside_look_limits(df_pandas, mappings, p.scales):
            warn(PipelineError(
                component="VizFactory",
                problem=outside,
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix="Suggestion: name these values in the limits, take the limits out of the recipe, or remove the rows in a step of the recipe.",
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={},
            ))

        # 9a. A weight that is empty or 0: a trend line leaves the row out (item 428), and that is said.
        for no_weight in rows_without_weight(df_pandas, mapping_spec, context.steps):
            warn(PipelineError(
                component="VizFactory",
                problem=no_weight,
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix="Suggestion: give these rows a weight in a step of the recipe, or remove them with a filter step, so that the whole figure shows the same rows.",
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={"column": str(mapping_spec.get("weight"))},
            ))

        # 9b. Names of labels or colours that are almost a value of the data are a likely mistake, said to everybody (item 610). The full comparison is for
        # the recipe maker only: it is kept in a list of its own (`plot_name_advices`), which HOME does not read.
        for step, aesthetic, parameter, name, value in near_misses(df_pandas, mapping_spec, context.steps):
            warn(PipelineError(
                component="VizFactory",
                problem=f"In {step.where}, {near_miss_sentence(parameter, name, value)}",
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix="Suggestion: write the name in the recipe exactly as the data writes the value, capitals and spaces included.",
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={"aesthetic": aesthetic, "name_in_recipe": name, "value_in_data": value},
            ))
        context.name_advices = [NameAdvice(step.where, step.tier, step.layer_no, sentence)
                                for step, sentence in name_comparison(df_pandas, mapping_spec, context.steps)]

        # 10. A font family that is not installed is replaced by another font when the picture is drawn, with a log line only:
        # the user is told here (D-0050). The plot still draws, so it is a warning, not an error.
        for settings, asked, used in font_problems(getattr(p, "theme", None)):
            warn(PipelineError(
                component="VizFactory",
                problem=f"The font '{family_text(asked)}' (theme setting: {settings_text(settings)}) is not installed on this machine; '{used}' is used instead.",
                location=f"VizFactory.render(plot_id='{plot_id}')",
                fix=(f"Suggestion: write a font family that is installed (for example '{used}'), or install '{family_text(asked)}' on the machine "
                     "that draws the plot. A picture drawn on another machine can show a different font."),
                who="data_analysis_recipe_author",
                category="visualization",
                surface="notification",
                severity="warning",
                evidence={"font_asked": family_text(asked), "font_used": used, "theme_setting": list(settings)},
            ))

        return p

    def _colour_range_differs(self, p, colours_of, data_analysis_recipe: dict, plot_id: str, seed_pin) -> bool:
        """Whether a colour scale of numbers stands for another range in the figure `p` than in the original one. The original's range is remembered."""
        mine = number_ranges(p)
        if not mine:
            return False
        table = colours_of() if callable(colours_of) else colours_of
        if isinstance(table, pl.LazyFrame):
            table = table.collect()
        mark = original_mark(table, data_analysis_recipe, plot_id, seed_pin, {"numbers": ""})
        if mark not in self._colour_keys:
            self._colour_keys[mark] = number_ranges(self.render(table, data_analysis_recipe, plot_id, seed_pin))
            while len(self._colour_keys) > KEPT_ORIGINALS:
                self._colour_keys.popitem(last=False)
        self._colour_keys.move_to_end(mark)
        return ranges_differ(mine, self._colour_keys[mark])

    def _original_is_refused(self, colours_of, data_analysis_recipe: dict, plot_id: str, seed_pin) -> bool:
        """Whether the original figure is known not to exist: its table was read and the plot itself is refused."""
        try:
            table = colours_of() if callable(colours_of) else colours_of
            table = table.collect() if isinstance(table, pl.LazyFrame) else table
        except Exception:   # noqa: BLE001 - a failed read says nothing about the figure, which may well be drawn
            logger.warning("the original table of %s cannot be read", plot_id, exc_info=True)
            return False
        try:
            plot = self.render(table, data_analysis_recipe, plot_id, seed_pin)
        except Exception as exc:   # noqa: BLE001 - told apart, and logged
            logger.warning("the original figure of %s cannot be made", plot_id, exc_info=True)
            return _is_refusal(exc)
        return _is_refused(plot)

    def _key_of_original(self, colours_of, data_analysis_recipe: dict, plot_id: str, seed_pin, columns: dict) -> dict:
        """The colours of the categories of the original figure, built once for one original table and one set of settings."""
        table = colours_of() if callable(colours_of) else colours_of
        table = table.collect() if isinstance(table, pl.LazyFrame) else table
        mark = original_mark(table, data_analysis_recipe, plot_id, seed_pin, columns)
        if mark not in self._colour_keys:
            self._colour_keys[mark] = colour_key(self.render(table, data_analysis_recipe, plot_id, seed_pin), columns)
            while len(self._colour_keys) > KEPT_ORIGINALS:
                self._colour_keys.popitem(last=False)
        self._colour_keys.move_to_end(mark)
        return self._colour_keys[mark]

    def _apply_palette(
        self,
        p,
        palette_name: str,
        mapping_spec: dict,
        has_fill_scale: bool,
        has_color_scale: bool,
        warn,
        df=None,
        *,
        own: bool = True,
    ):
        """Inject a named palette as a plotnine fill/colour scale (BP-COLOR-3).

        Resolution:
        - Name found in self._palette_registry → scale_*_manual with the hex list.
        - Name not in registry → treat as a matplotlib palette name:
            Sequential/diverging names → scale_*_distiller (continuous-safe fallback).
            Otherwise → scale_*_brewer (categorical).
        - Only injects for aesthetics present in the mapping.
        - Never overwrites a scale already declared in the data analysis recipe layers.
        - A column the palette cannot colour: refused when the palette is written in the plot (`own`); a palette of `plot_defaults` is a wish
          for the plots it fits, so it is left off that column and that is said.
        """
        uses_fill = "fill" in mapping_spec and not has_fill_scale
        uses_color = ("color" in mapping_spec or "colour" in mapping_spec) and not has_color_scale

        if not uses_fill and not uses_color:
            return p

        deployment_colors = self._palette_registry.get(palette_name)
        viridis = not deployment_colors and palette_name in VIRIDIS_NAMES
        kind = None if deployment_colors or viridis else brewer_type(palette_name)
        if deployment_colors or viridis or kind:
            colour_key = "color" if "color" in mapping_spec else "colour"
            for key, used in (("fill", uses_fill), (colour_key, uses_color)):
                found = _palette_misfit(palette_name, df, mapping_spec[key], numbers_too=not viridis) if used else None
                if found is None:
                    continue
                what, fix = found
                if own:
                    raise CannotAct(what, fix)
                warn(PipelineError(
                    component="VizFactory",
                    problem=f"{what}. The palette of plot_defaults is left off this column, which is drawn in the standard colours.",
                    location="_apply_palette",
                    fix="Suggestion: nothing needs to change; to choose the colours of this column, write a colour scale layer for it in the plot.",
                    who="data_analysis_recipe_author",
                    category="visualization",
                    surface="notification",
                    severity="warning",
                    evidence={"palette_name": palette_name, "column": mapping_spec[key]},
                ))
                if key == "fill":
                    uses_fill = False
                else:
                    uses_color = False
        if deployment_colors:
            # Deployment palette — inject scale_*_manual
            if uses_fill:
                from plotnine import scale_fill_manual
                p = p + scale_fill_manual(values=deployment_colors)
                print(f"[VizFactory] Applied deployment palette '{palette_name}' → scale_fill_manual")
            if uses_color:
                from plotnine import scale_color_manual
                p = p + scale_color_manual(values=deployment_colors)
                print(f"[VizFactory] Applied deployment palette '{palette_name}' → scale_color_manual")
        else:
            # a ColorBrewer name (sequential, qualitative or diverging), or one of the viridis family
            if viridis:
                try:
                    # plotnine has no scale_*_viridis_*; the colour map is applied with scale_*_cmap_d (a discrete
                    # aesthetic) or scale_*_cmap (a numeric one), chosen by the dtype of the mapped column.
                    from plotnine import scale_fill_cmap, scale_fill_cmap_d, scale_color_cmap, scale_color_cmap_d

                    if uses_fill:
                        scale = scale_fill_cmap if _is_continuous(df, mapping_spec.get("fill")) else scale_fill_cmap_d
                        p = p + scale(cmap_name=palette_name)
                    if uses_color:
                        scale = scale_color_cmap if _is_continuous(df, mapping_spec.get(colour_key)) else scale_color_cmap_d
                        p = p + scale(cmap_name=palette_name)
                    print(f"[VizFactory] Applied viridis palette '{palette_name}'")
                except Exception as exc:
                    pe = PipelineError(
                        component="VizFactory",
                        problem=f"Viridis palette '{palette_name}' failed to apply: {exc}",
                        location="_apply_palette",
                        fix=f"Check that '{palette_name}' is a valid viridis option (viridis, plasma, magma, inferno, cividis).",
                        who="data_analysis_recipe_author",
                        category="visualization",
                        surface="plot_overlay",
                        severity="warning",
                        evidence={"palette_name": palette_name, "error": str(exc)[:200]},
                    )
                    warn(pe)
            elif kind:
                # the kind goes with the name: plotnine takes every name as sequential unless it is told otherwise
                from plotnine import scale_fill_brewer, scale_color_brewer
                if uses_fill:
                    p = p + scale_fill_brewer(type=kind, palette=palette_name)
                if uses_color:
                    p = p + scale_color_brewer(type=kind, palette=palette_name)
                print(f"[VizFactory] Applied brewer palette '{palette_name}'")
            else:
                pe = PipelineError(
                    component="VizFactory",
                    problem=f"Palette '{palette_name}' not found in the deployment palette registry or plotnine/RColorBrewer.",
                    location="_apply_palette",
                    fix=(
                        f"Check the palette name in the data analysis recipe. "
                        f"Valid deployment palettes: {list(self._palette_registry.keys()) or ['(none registered)']}. "
                        "Or use a matplotlib/RColorBrewer name such as 'Blues', 'Set1', 'viridis'."
                    ),
                    who="data_analysis_recipe_author",
                    category="visualization",
                    surface="plot_overlay",
                    severity="warning",
                    evidence={"palette_name": palette_name},
                )
                warn(pe)

        return p
