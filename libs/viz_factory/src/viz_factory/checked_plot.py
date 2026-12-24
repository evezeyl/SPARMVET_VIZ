# engine: python-plotnine (the checked call that draws a plotnine plot and explains its failure; uses matplotlib figures)
"""A plot that explains its own failure: the plot the factory builds, and the one checked call that draws it (VIZ-STANDARD-1, V7).

# @deps
# provides: class:CheckedPlot, class:GridTooBig, constant:MOST_RASTER_CELLS, class:PlotContext, class:Step, function:plot_environment, function:draw_checked, function:show_draw_errors, function:plot_warnings, function:applied_theme, function:explain_build_failure, function:describe_failure, function:error_figure, function:text_error_figure
# consumes: libs/viz_factory/src/viz_factory/errors.py, libs/viz_factory/src/viz_factory/arguments.py, libs/viz_factory/src/viz_factory/registry.py, libs/utils/src/utils/errors.py, libs/utils/src/utils/formula_check.py (MATH_CONSTANTS, MATH_FUNCTIONS), libs/viz_factory/src/viz_factory/plot_config_resolver.py (is_partial_theme, for applied_theme), plotnine, matplotlib
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, app/handlers/home_theater.py, app/modules/gallery_examples.py
# doc: .claude/design/decisions_2026-11-14/viz_plan_for_eve.md (V7), .claude/rules/rules_viz_factory.md
# @end_deps

plotnine builds a plot lazily: a wrong value in a layer (`size: big`) is found when the plot is drawn, after the factory
returned it, and arrives as a bare `TypeError` that names no plot and no layer. `VizFactory.render` therefore returns a
`CheckedPlot`: a `ggplot` that knows the layers it was built from. When drawing fails, it finds the layer (and the
parameter) by drawing the plot again layer by layer, and raises the one error form of `errors.plot_failure`. That
extra work happens only when drawing has already failed; a plot that draws is drawn once.

Drawing goes through `ggplot.draw`, which `save`, `save_helper` (Shiny) and `draw_checked` all call, so every way of
drawing a factory plot is checked. Nothing about the picture of a good plot changes.

A raster whose grid would fill the memory is refused before it is drawn (`MOST_RASTER_CELLS`): the system would stop the
app, and no message could be given afterwards.

`show_draw_errors` is for a screen: the failing plot draws the message in the place of the plot instead of raising, and
reports the error to a callback (the alerts panel). A file that is exported never uses it.
"""
from __future__ import annotations

import copy
import difflib
import re
import textwrap
import warnings
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import numpy as np
from plotnine import aes, ggplot
from utils.component_names import is_family
from utils.errors import VisualizationError

from viz_factory.errors import CannotAct, layer_label, plot_failure


def plot_environment():
    """The names a text evaluated by plotnine can see: numpy maths and nothing else (PLOT-TEXT-RUNS-CODE-1).

    plotnine evaluates the `formula` of a smoother and a facet expression in the frame where the plot was made, which
    was `VizFactory.render`: its local names (the table, the recipe, `self`) were visible. The recipe check admits only
    the allowed names (`utils.formula_check.MATH_FUNCTIONS`, `np`, `math`, `pi`, `e`); this makes them the only ones
    that exist. `math` is numpy too, so `math.sqrt(x)` works on a column. (Python's own builtins stay visible to any
    `eval`; the check on the text is what keeps them out of reach.)
    """
    from plotnine.mapping._env import Environment
    from utils.formula_check import MATH_CONSTANTS, MATH_FUNCTIONS

    names = {name: getattr(np, name) for name in MATH_FUNCTIONS}
    names.update(MATH_CONSTANTS)
    names.update({"np": np, "numpy": np, "math": np})
    return Environment([names])


@dataclass
class Step:
    """One thing done to the plot, in order: a layer the author wrote, a default, or a block (labels, guides, palette)."""
    name: str
    params: dict
    func: Callable[[Any, dict], Any]
    tier: Optional[str] = None
    layer_no: Optional[int] = None
    label: Optional[str] = None

    @property
    def where(self) -> str:
        return self.label or layer_label(self.tier, self.layer_no, self.name)


_ARITHMETIC = re.compile(r"unsupported operand|not supported for dtype|could not convert string to float|"
                         r"not supported between instances|must be real number|invalid literal for int")


def _short(exc: BaseException, limit: int = 160) -> str:
    text = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _number(text) -> bool:
    try:
        float(text)
        return True
    except (TypeError, ValueError):
        return False


def _default_of(name: str, key: str):
    """The value plotnine uses for `key` of component `name` when the author gives none, or None when it cannot be told."""
    from plotnine.geoms.geom import geom as _Geom
    from plotnine.stats.stat import stat as _Stat
    import inspect

    from viz_factory.arguments import _wrapped_object
    try:
        wrapped = _wrapped_object(name)
    except (KeyError, AttributeError, ImportError):
        return None
    if wrapped is None:
        return None
    try:
        if inspect.isclass(wrapped) and issubclass(wrapped, (_Geom, _Stat)):
            layer = wrapped().to_layer()
            for owner in (layer.geom, layer.stat):
                if key in owner.DEFAULT_AES:
                    return owner.DEFAULT_AES[key]
                if key in owner.DEFAULT_PARAMS:
                    return owner.DEFAULT_PARAMS[key]
            return None
        parameter = inspect.signature(wrapped).parameters.get(key)
        return None if parameter is None or parameter.default is inspect.Parameter.empty else parameter.default
    except Exception:
        return None


def describe_failure(exc: BaseException, name: str, culprit: Optional[tuple], params: Optional[dict] = None) -> tuple:
    """(what, fix) for an exception of plotnine in layer `name`; `culprit` is (parameter, value) when one was found."""
    text = str(exc)
    unknown = re.search(r"Parameters \{(.*?)\},? are not understood", text)
    keyword = re.search(r"got an unexpected keyword argument '([^']+)'", text)
    named = ((re.findall(r"'([^']+)'", unknown.group(1)) or [unknown.group(1)]) if unknown else [keyword.group(1)] if keyword else [])
    # Only a name the author wrote is "not an argument of" this layer; a keyword refused deeper inside plotnine is not.
    names = [n for n in named if params is None or n in params]
    if names:
        from viz_factory.arguments import allowed_arguments
        try:
            allowed = allowed_arguments(name)
        except KeyError:
            allowed = None
        pairs = []
        for bad in names:
            close = difflib.get_close_matches(bad, sorted(allowed), n=1, cutoff=0.6) if allowed else []
            pairs.append((bad, close[0] if close else None))
        what = ", ".join(repr(bad) for bad, _ in pairs) + (" is" if len(pairs) == 1 else " are") + f" not an argument of {name}"
        fix = "; ".join(f"write {good}" if good else f"remove {bad!r}, or see the arguments of {name} in the plotnine documentation"
                        for bad, good in pairs)
        return what, fix
    missing = re.search(r"requires the following missing aesthetics: ([\w, ]+)", text)
    if missing:
        wanted = [a.strip() for a in missing.group(1).split(",") if a.strip()]
        what = (f"{name} needs the aesthetic{'s' if len(wanted) > 1 else ''} "
                + ", ".join(repr(a) for a in wanted) + " and the mapping does not give it" + ("" if len(wanted) == 1 else " to it"))
        return what, f"add {wanted[0]} under mapping, for example {wanted[0]}: <a column of the data>"
    if culprit is not None:
        key, value = culprit
        default = _default_of(name, key)
        # "is not a number" is said only when both facts agree: plotnine's own default for it is a number, and the error
        # is an arithmetic one on text. A palette named 'Set1' where the default is 1 is not that (the argument takes both).
        arithmetic = isinstance(exc, (TypeError, ValueError)) and _ARITHMETIC.search(str(exc))
        if (isinstance(value, str) and isinstance(default, (int, float)) and not isinstance(default, bool)
                and not _number(value) and arithmetic):
            example = 3 if default > 1 else 0.5
            return f"the value {value!r} for '{key}' is not a number", f"write a number, for example {key}: {example}"
        fix = f"check the allowed values of '{key}' for {name} in the plotnine documentation, or remove '{key}' to use its default"
        if (is_family(name, "theme") and name != "step_theme_custom" and isinstance(value, dict)
                and str(value.get("name", "")).startswith("element_")):
            fix += (f". Suggestion: a named theme does not take an element; write the element in a step_theme_custom layer "
                    f"(for axis text, a modif_element_text layer with target: {key})")
        return (f"the value {value!r} for '{key}' is refused by plotnine ({type(exc).__name__}: {_short(exc)})", fix)
    return (f"plotnine refused it ({type(exc).__name__}: {_short(exc)})",
            f"check the parameters of this layer against the plotnine documentation of {name}")


def _find_culprit(try_without: Callable[[dict], bool], params: dict) -> Optional[tuple]:
    """The one parameter whose removal makes `try_without(params_without_it)` succeed, or None."""
    for key in list(params):
        trial = {k: v for k, v in params.items() if k != key}
        try:
            if try_without(trial):
                return key, params[key]
        except Exception:
            continue
    return None


# --- a raster that would fill the memory -------------------------------------------------------------------------------
# geom_raster makes one cell for every smallest step between two values of x, times the same for y, however few rows there
# are: 150 rows with 2 decimals can ask for 97 million cells. The memory cannot be asked for and given back: the system
# stops the app. PROVISIONAL limit, written here only. Measured for one plot (the app before the draw: 0.2 GB), the
# highest memory: 4 million cells 0.5 GB, 10 million 0.9 GB, 20 million 1.5 GB, 50 million more than 3 GB. More cells than
# this are also more than a picture has points (300 dpi, 8 by 5 inches: 3.6 million), so no reader could see them apart.
MOST_RASTER_CELLS = 10_000_000


class GridTooBig(CannotAct):
    """The rasters of a plot need more cells than the app draws; `layer_index` is the layer with the most of them."""

    def __init__(self, what: str, fix: str, layer_index: int):
        self.layer_index = layer_index
        super().__init__(what, fix)


def _refuse_a_grid_too_big(built) -> None:
    """Look at the values of every raster of a plot that is built and not drawn yet; the pictures of all its panels are held at the same time."""
    from plotnine import geom_raster
    from plotnine.coords import coord_cartesian
    if not isinstance(built.coordinates, coord_cartesian):
        return   # plotnine refuses a raster there itself, before it makes the grid
    found = [(cells, index, columns, rows) for index, lay in enumerate(built.layers) if isinstance(lay.geom, geom_raster)
             for cells, columns, rows in _raster_grids(lay, built)]
    total = sum(cells for cells, *_ in found)
    if total <= MOST_RASTER_CELLS:
        return
    _, index, columns, rows = max(found)
    x, y = (f"{name} ('{mapped}')" if isinstance(mapped := built.layers[index].mapping.get(name), str) else name for name in ("x", "y"))
    panels = f" in the largest of {len(found)} grids, {_in_words(total)} in all" if len(found) > 1 else ""
    raise GridTooBig(
        f"the raster needs {_in_words(columns * rows)} cells{panels}, and the app draws at most {_in_words(MOST_RASTER_CELLS)}: it has one cell for every "
        f"smallest step between two values, {_in_words(columns)} along {x} and {_in_words(rows)} along {y}",
        "round the values in the recipe to an even grid (rows that fall in one cell hide each other), or use plotnine_geom_tile with a "
        "written width and height: it draws every row and needs no grid", index)


def _in_words(count: int) -> str:
    return f"{count:,}" if count < 10 ** 12 else "more than a million million"


def _raster_grids(lay, built):
    """(cells, columns, rows) of the grid of each panel, by the rule of `geom_raster.draw_panel`."""
    from plotnine._utils import resolution
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # the draw tells about the rows that are left out
        data = lay.geom.handle_na(lay.data.copy())
    for panel, part in data.groupby("PANEL", observed=True):
        part = built.coordinates.transform(part.copy(), built.layout.panel_params[int(panel) - 1])
        steps = []
        for name in ("x", "y"):
            values = part[name].to_numpy().astype(float)
            steps.append((values.max() - values.min()) / resolution(values, False))
        if np.isfinite(steps).all():   # a panel without a finite range has no grid: the draw says what is wrong with it
            columns, rows = (int(step) + 1 for step in steps)
            yield columns * rows, columns, rows


class _GuardedPlot(ggplot):
    """A `ggplot` that is refused before the draw when a raster of it would fill the memory."""

    def _build(self):
        super()._build()
        _refuse_a_grid_too_big(self)


def explain_build_failure(plot_id: str, p_before, step: Step, exc: BaseException) -> VisualizationError:
    """The one error form for a component that raised while the plot was built."""
    where = step.where
    evidence = {"layer": step.name, "params": str(step.params)[:200], "error_type": type(exc).__name__}
    if isinstance(exc, CannotAct):
        return plot_failure(plot_id, exc.what, exc.fix, layer=where, evidence=evidence)
    if isinstance(exc, VisualizationError):
        return plot_failure(plot_id, exc.message, exc.tip, layer=where, evidence=evidence)

    def builds(params: dict) -> bool:
        step.func(p_before, dict(params))
        return True

    culprit = _find_culprit(builds, step.params)
    what, fix = describe_failure(exc, step.name, culprit, step.params)
    evidence["error_detail"] = str(exc)[:200]
    return plot_failure(plot_id, what, fix, layer=where, evidence=evidence)


def _drawable(p) -> Optional[bool]:
    """True or False when drawing `p` works or fails; None when a plot with no geom cannot be judged."""
    if not len(p.layers):
        return None
    from matplotlib import pyplot as plt
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            figure = p.draw(show=False)
    except GridTooBig:
        raise   # this is the reason itself, whatever the plot failed with
    except Exception:
        return False
    plt.close(figure)
    return True


class PlotContext:
    """What a factory plot was built from, kept so that a failure to draw can be traced to a layer and a parameter."""

    def __init__(self, plot_id: str, df, mapping: dict):
        self.plot_id = plot_id
        self.df = df
        self.mapping = dict(mapping)
        self.steps: list[Step] = []
        self.warnings: list = []   # PipelineError of severity warning: the plot draws, the author is told
        self.in_place = False
        self.shown_as_message = False   # set when the draw failed and the message was drawn in place (see CheckedPlot._build)
        self.on_error: Optional[Callable[[VisualizationError], None]] = None

    def __deepcopy__(self, memo):
        return self   # the data and the steps are shared by every copy of the plot; only `with_in_place` makes another

    def with_in_place(self, on_error) -> "PlotContext":
        other = copy.copy(self)
        other.in_place = True
        other.on_error = on_error
        return other

    def build(self, count: int, skip: Optional[tuple] = None):
        """The plot with the first `count` steps, as a guarded ggplot (it is drawn to find a failure, and must not fill the memory either); `skip` = (step index, parameter) leaves one parameter out."""
        p = _GuardedPlot(self.df, aes(**self.mapping))
        p.environment = plot_environment()
        for index, step in enumerate(self.steps[:count]):
            params = dict(step.params)
            if skip and skip[0] == index:
                params.pop(skip[1], None)
            p = step.func(p, params)
        return p

    def locate(self) -> Optional[tuple]:
        """(step index, (parameter, value) or None) of the step whose layer first makes drawing fail, or None."""
        failing = None
        for count in range(1, len(self.steps) + 1):
            try:
                ok = _drawable(self.build(count))
            except GridTooBig:
                raise
            except Exception:
                continue
            if ok is False:
                failing = count
                break
        if failing is None:
            return None
        for index in range(failing - 1, -1, -1):
            for key in self.steps[index].params:
                try:
                    if _drawable(self.build(failing, skip=(index, key))) is True:
                        return index, (key, self.steps[index].params[key])
                except Exception:
                    continue
        return failing - 1, None

    def _grid_refused(self, grid: GridTooBig) -> VisualizationError:
        """The one error form with the layer of the recipe that made the raster."""
        step = next((step for count, step in enumerate(self.steps, start=1) if len(self.build(count).layers) > grid.layer_index), None)
        return plot_failure(self.plot_id, grid.what, grid.fix, layer=step.where if step else None,
                            evidence={"layer": step.name, "params": str(step.params)[:200]} if step else {})

    def explain_draw(self, exc: BaseException) -> VisualizationError:
        if isinstance(exc, GridTooBig):
            return self._grid_refused(exc)
        if isinstance(exc, VisualizationError):
            return exc
        try:
            found = self.locate()
        except GridTooBig as grid:
            return self._grid_refused(grid)
        if found is None:
            return plot_failure(self.plot_id, f"plotnine could not draw it ({type(exc).__name__}: {_short(exc)})",
                                "check the mapping and the layers of this plot against the plotnine documentation",
                                evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        index, culprit = found
        step = self.steps[index]
        what, fix = describe_failure(exc, step.name, culprit, step.params)
        return plot_failure(self.plot_id, what, fix, layer=step.where,
                            evidence={"layer": step.name, "params": str(step.params)[:200],
                                      "error_type": type(exc).__name__, "error_detail": str(exc)[:200]})


def error_figure(error: VisualizationError, size=(6.4, 4.8)):
    """A figure that shows the error in the place of the plot."""
    return text_error_figure("The plot could not be drawn", str(error), size)


def text_error_figure(heading: str, text: str, size=(6.4, 4.8), color: str = "#d62828"):
    """A figure that holds a heading and a reason in the place of a plot, every line wrapped so that none runs over the edge (the one drawing path of such a picture: the plot's own
    failure above and the failures of the table a plot reads that HOME shows in its place, demo walk 2026-12-05, finding 1)."""
    from matplotlib.figure import Figure
    figure = Figure(figsize=size)
    body = "\n".join(textwrap.fill(line, 72) for line in str(text).splitlines())
    figure.text(0.5, 0.5, f"{heading}\n\n{body}", ha="center", va="center", color=color, fontsize=9)
    return figure


class CheckedPlot(_GuardedPlot):
    """A `ggplot` that names the layer and the fix when drawing fails. The factory returns this; it draws like any ggplot."""

    def draw(self, *, show: bool = False):
        context = getattr(self, "_sparmvet", None)
        if context is not None:
            context.shown_as_message = False   # every draw starts from the real plot, so a failing plot is never drawn empty and silent
        try:
            return super().draw(show=show)
        except Exception as exc:
            error = context.explain_draw(exc) if context is not None else _plain_failure(exc, "plot")
            if context is not None and context.in_place:
                if context.on_error is not None:
                    context.on_error(error)
                try:
                    size = tuple(self.theme.getp("figure_size"))
                except Exception:
                    size = (6.4, 4.8)
                context.shown_as_message = True
                return error_figure(error, size)
            raise error from exc

    def _build(self):
        """Build for drawing; a plot that is shown as its message is rebuilt empty.

        Shiny rebuilds a copy of the plot after drawing it, to map the screen to data coordinates (`get_coordmap_plotnine`).
        For a plot already shown as its message that rebuild would raise the original error a second time, and Shiny would show
        it raw in place of the message. The message has no data coordinates, so the copy is built as an empty plot."""
        context = getattr(self, "_sparmvet", None)
        if context is not None and context.shown_as_message:
            ggplot.__init__(self)   # the context (`_sparmvet`) is kept: it is set again below
            self._sparmvet = context
        super()._build()


def _plain_failure(exc: BaseException, plot_id: str) -> VisualizationError:
    if isinstance(exc, VisualizationError):
        return exc
    return plot_failure(plot_id, f"plotnine could not draw it ({type(exc).__name__}: {_short(exc)})",
                        "check the layers and the mapping of this plot against the plotnine documentation",
                        evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})


def draw_checked(plot, plot_id: str = "plot"):
    """Draw a plot once and return its matplotlib figure; every failure is the one error form.

    A plot from `VizFactory.render` names its layer and parameter. A plain `ggplot` (not built by the factory) gets the
    plot-level form, with `plot_id` as its name. Callers that need the figure (an export, a gallery picture) use the
    returned figure instead of drawing the plot a second time.
    """
    if isinstance(plot, CheckedPlot):
        return plot.draw(show=False)
    try:
        return plot.draw(show=False)
    except Exception as exc:
        raise _plain_failure(exc, plot_id) from exc


def plot_warnings(plot) -> list:
    """The warnings found while the plot was built (an unknown `plot_defaults` key, a palette that could not be applied ...)."""
    context = getattr(plot, "_sparmvet", None)
    return list(context.warnings) if context is not None else []


# Where a step of the plot came from, in the words of the export record (the tiers of the plot cascade, `plot_config_resolver`).
_TIER_WORDS = {"L1": "a built-in default", "L2": "plot_defaults of the recipe", "L3": "the optimisation of the app (from the data)",
               "L4": "the plot entry", "L5": "the audit override"}


def applied_theme(plot) -> Optional[dict]:
    """The theme a plot built by the factory was drawn with, as the steps it applied say (D-0248, D-0258): None for a plot the
    factory did not build.

    `components`: the theme steps in the order they were applied (every `theme_*` component and every `element_*` setting that
    reached the plot), each with its parameters as written and where it came from. `plotnine_default`: whether plotnine's own default
    theme is in force because no complete theme was applied (a partial theme such as `theme_custom` only changes the default), and
    its name as plotnine reports it. Nothing here is typed in: the names come from what was applied and from plotnine itself.
    """
    import json
    from plotnine import theme_get
    from viz_factory.plot_config_resolver import is_partial_theme
    context = getattr(plot, "_sparmvet", None)
    if context is None:
        return None
    steps = [s for s in context.steps if is_family(s.name, "theme", "element")]
    complete = any(is_family(s.name, "theme") and not is_partial_theme(s.name) for s in steps)
    return {
        "components": [{"component": s.name, "params": json.loads(json.dumps(s.params, default=str)),
                        "from": _TIER_WORDS.get(s.tier, "the plot")} for s in steps],
        "plotnine_default": {"applies": not complete, "name": type(theme_get()).__name__},
    }


def show_draw_errors(plot: CheckedPlot, on_error: Optional[Callable[[VisualizationError], None]] = None,
                     on_warning: Optional[Callable[[Any], None]] = None) -> CheckedPlot:
    """A copy of the plot that, when drawing fails, draws the error message in its place and calls `on_error(error)`.

    `on_warning(pipeline_error)` is called once for each warning found while the plot was built (the plot still draws).

    For a screen (HOME, the Blueprint preview): the user reads what is wrong, where the plot would be, and the alerts
    panel gets the same record. The copy draws exactly like the plot when drawing works.
    """
    context = getattr(plot, "_sparmvet", None)
    if context is None:
        raise TypeError("show_draw_errors needs a plot built by VizFactory.render")
    if on_warning is not None:
        for warning in context.warnings:
            on_warning(warning)
    other = copy.deepcopy(plot)
    other._sparmvet = context.with_in_place(on_error)
    return other
