# engine: python-plotnine (the checked call that draws a plotnine plot and explains its failure; uses matplotlib figures)
"""A plot that explains its own failure: the plot the factory builds, and the one checked call that draws it (VIZ-STANDARD-1, V7).

# @deps
# provides: class:CheckedPlot, class:PlotContext, class:Step, class:NameAdvice, function:plot_name_advices, function:plot_environment, function:draw_checked, function:can_be_drawn, function:show_draw_errors, function:plot_warnings, function:applied_theme, function:explain_build_failure, function:describe_failure, function:error_figure, function:text_error_figure
# consumes: libs/viz_factory/src/viz_factory/errors.py, libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot, TooBig), libs/viz_factory/src/viz_factory/false_plot.py (FalsePlot), libs/viz_factory/src/viz_factory/arguments.py, libs/viz_factory/src/viz_factory/registry.py, libs/utils/src/utils/errors.py, libs/utils/src/utils/formula_check.py (MATH_CONSTANTS, MATH_FUNCTIONS), libs/viz_factory/src/viz_factory/plot_config_resolver.py (is_partial_theme, for applied_theme), plotnine, matplotlib
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, app/handlers/home_theater.py, app/modules/gallery_examples.py, app/shared/build.py (draw_checked: every drawn figure), libs/viz_factory/tests/test_long_titles.py
# doc: .claude/design/decisions_2026-11-14/viz_plan_for_eve.md (V7), .claude/rules/rules_viz_factory.md
# @end_deps

plotnine builds a plot lazily: a wrong value in a layer (`size: big`) is found when the plot is drawn, after the factory
returned it, and arrives as a bare `TypeError` that names no plot and no layer. `VizFactory.render` therefore returns a
`CheckedPlot`: a `ggplot` that knows the layers it was built from. When drawing fails, it finds the layer (and the
parameter) by drawing the plot again layer by layer, and raises the one error form of `errors.plot_failure`. That
extra work happens only when drawing has already failed; a plot that draws is drawn once.

Drawing goes through `ggplot.draw`, which `save`, `save_helper` (Shiny) and `draw_checked` all call, so every way of
drawing a factory plot is checked. Nothing about the picture of a good plot changes.

A plot that would fill the memory or never end (a raster of too many cells, a bin width far too small ...) is refused before
its numbers are made (`plot_size.py`): the system would stop the app, and no message could be given afterwards. A plot that would show something
the data does not say (a 0 on a log axis, a bar outside the limits) is refused too (`false_plot.py`), because plotnine draws it without a word.

A title, subtitle or caption that does not fit is broken into lines when the figure is laid out (`_TextsInside`, D-2069), so on every way of drawing a factory plot.

`show_draw_errors` is for a screen: the failing plot draws the message in the place of the plot instead of raising, and
reports the error to a callback (the alerts panel). A file that is exported never uses it.
"""
from __future__ import annotations

import copy
import difflib
import re
import textwrap
import unicodedata
import warnings
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Optional

import numpy as np
from matplotlib.cbook import is_math_text
from matplotlib.offsetbox import AnchoredOffsetbox
from plotnine import aes, element_text, ggplot, labs, theme
from plotnine._mpl.layout_manager import PlotnineLayoutEngine
from utils.component_names import is_family, scale_aesthetic
from utils.errors import SPARMVET_Error, VisualizationError

from viz_factory.errors import CannotAct, NoRowToDraw, Refused, layer_label, plot_failure
from viz_factory.false_plot import COLOUR_LOOKS, EMPTY_LOOKS, FalsePlot, empty_look_words
from viz_factory.label_pairing import LOOK_WORDS, gap_scales, gap_words, used_looks
from viz_factory.plot_size import GuardedPlot, TooBig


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


@dataclass(frozen=True)
class NameAdvice:
    """What the recipe maker is told about the names one scale is given: `layer` as an error names it, its tier and number, the sentence."""
    layer: str
    tier: Optional[str]
    layer_no: Optional[int]
    text: str


_ARITHMETIC = re.compile(r"unsupported operand|not supported for dtype|could not convert string to float|"
                         r"not supported between instances|must be real number|invalid literal for int")


def _short(exc: BaseException, limit: int = 160) -> str:
    text = str(exc).strip().splitlines()[0] if str(exc).strip() else "it gives no reason"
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


# matplotlib refuses dashes on a line of width 0, which is what the legend key of a shape without an outline has
_NO_OUTLINE = "At least one value in the dash list must be positive"
_NO_OUTLINE_WORDS = ("linetype asks for dashes, and a shape without an outline has no line to draw them on",
                     "write color in the params of that layer (for example color: black), or tie color to a column, or take linetype out")

# mizani places the marks of a short date-time scale at a microsecond that does not exist (some spans of about a second or less; it is not patched here)
_NO_DATE_MARKS = "microsecond must be in 0..999999"
_NO_DATE_MARKS_WORDS = ("plotnine cannot place the marks of a date-time axis or legend for these values, which cover about a second or less",
                        "write the marks in `breaks` of the date-time scale of that column, or draw the time as a number with a step in the recipe")   # PROVISIONAL words

# a violin is the shape of a spread: a group with one value (or one value many times) has none, and an axis then has nothing to take its range from
_RASTER_LEGEND_WORDS = ("plotnine cannot draw the legend of geom_raster with one key for each value",
                        "use plotnine_geom_tile, which draws the same tiles on an evenly spaced grid and has a legend, or hide the legend of this layer with show_legend: false")
_NO_VIOLIN_WORDS = ("no violin can be drawn: a violin needs at least two different values in a group, and no group has them",
                    "keep rows so that a group holds two different values, or write plotnine_geom_point in the place of the violin")   # PROVISIONAL words


def _has_dashes_without_width(figure) -> bool:
    """A line or a shape of the figure asks for dashes of length 0 (dashes on a line of width 0): matplotlib stops on it when it renders.
    Read from what is drawn, so that the figure is not rendered a second time."""
    for artist in figure.findobj(lambda a: getattr(a, "_dash_pattern", None) is not None):
        dashes = artist._dash_pattern[1]
        if artist.get_visible() and dashes is not None and len(dashes) and not any(dashes):
            return True
    return False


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
        return (f"the value {value!r} for '{key}' is refused by plotnine ({_short(exc)})", fix)
    return (f"plotnine refused it ({_short(exc)})",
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
    except TooBig:
        raise   # this is the reason itself, whatever the plot failed with
    except FalsePlot:
        return True   # plotnine draws it; it is a plot of the first steps only, and not what the whole plot failed with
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
        self.name_advices: list = []   # `NameAdvice`: for the recipe maker only, never part of the warnings
        self.plot_limits: Optional[dict] = None   # see GuardedPlot
        self.kept_colours: dict = {}   # {look: {category: colour}} of the original figure (`kept_colours.py`)
        self.in_place = False
        self.shown_as_message = False   # set when the draw failed and the message was drawn in place (see CheckedPlot._build)
        self.on_error: Optional[Callable[[VisualizationError], None]] = None
        self.why_no_row: Optional[Callable[[], str]] = None   # for a screen: what took the rows of a table that has none

    def __deepcopy__(self, memo):
        return self   # the data and the steps are shared by every copy of the plot; only `with_in_place` makes another

    def with_in_place(self, on_error, why_no_row=None) -> "PlotContext":
        other = copy.copy(self)
        other.in_place = True
        other.on_error = on_error
        other.why_no_row = why_no_row
        return other

    def build(self, count: int, skip: Optional[tuple] = None):
        """The plot with the first `count` steps, as a guarded ggplot (it is drawn to find a failure, and must not fill the memory either); `skip` = (step index, parameter) leaves one parameter out."""
        p = GuardedPlot(self.df, aes(**self.mapping))
        p.plot_limits = self.plot_limits
        p.environment = plot_environment()
        for index, step in enumerate(self.steps[:count]):
            params = dict(step.params)
            if skip and skip[0] == index:
                params.pop(skip[1], None)
            p = step.func(p, params)
        return p

    def _empty_look(self) -> Optional[tuple]:
        """(look, layer or None) when the empty cells of a look's column are what makes the draw fail: the plot draws without those rows (when every
        cell is empty: without the look). None when it is not proven."""
        identity = self._identity_looks()
        for look in (*EMPTY_LOOKS, *(colour for colour in COLOUR_LOOKS if colour in identity)):
            column = self.mapping.get(look)
            if not (isinstance(column, str) and column in self.df.columns):
                continue
            empty = self.df[column].isna()
            if not empty.any():
                continue
            other = copy.copy(self)
            if empty.all():
                other.mapping = {key: value for key, value in self.mapping.items() if key != look}
            else:
                other.df = self.df[~empty]
            try:
                if _drawable(other.build(len(other.steps))) is not True:
                    continue
                found = self.locate()
            except Exception:   # noqa: BLE001 - not proven: the failure is told as it is
                continue
            return look, self.steps[found[0]].where if found else None
        return None

    def _raster_legend(self) -> list:
        """The geom_raster layers whose legend of keys is what fails (plotnine's legend key needs `size`, which the geom has not): proven by drawing the
        plot with those layers out of the legend, and naming only those it cannot do without. Empty when not proven. A refusal of the app is raised."""
        rasters = [index for index, step in enumerate(self.steps) if step.name.endswith("geom_raster")]

        def draws_without(hidden: list) -> bool:
            from matplotlib import pyplot as plt
            other = copy.copy(self)
            other.steps = [replace(step, params={**step.params, "show_legend": False}) if index in hidden else step for index, step in enumerate(self.steps)]
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    plt.close(other.build(len(other.steps)).draw(show=False))
            except SPARMVET_Error:
                raise
            except Exception:   # noqa: BLE001 - not proven: the failure is told as it is
                return False
            return True

        if not rasters or not draws_without(rasters):
            return []
        needed = list(rasters)
        for index in rasters:
            rest = [other for other in needed if other != index]
            if rest and draws_without(rest):
                needed = rest
        return [self.steps[index].where for index in needed]

    def _identity_looks(self) -> set:
        """The looks whose scale in force (the last one written) is an identity scale."""
        acting = {scale_aesthetic(step.name): step.name for step in self.steps if scale_aesthetic(step.name)}
        return {aesthetic for aesthetic, name in acting.items() if name.endswith("_identity")}

    def locate(self) -> Optional[tuple]:
        """(step index, (parameter, value) or None) of the step whose layer first makes drawing fail, or None."""
        failing = None
        for count in range(1, len(self.steps) + 1):
            try:
                ok = _drawable(self.build(count))
            except TooBig:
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

    def _refused(self, refused: Refused) -> VisualizationError:
        """The one error form with the layer of the recipe that asks for too much, or that would show something false."""
        if refused.layer_index is not None:
            step = next((step for count, step in enumerate(self.steps, start=1) if len(self.build(count).layers) > refused.layer_index), None)
        else:   # a scale or a guide: the last one written for this aesthetic is the one in force
            step = next((step for step in reversed(self.steps) if refused.asked_by(step.name, step.params)), None)
        return plot_failure(self.plot_id, refused.what, refused.fix, layer=step.where if step else None,
                            evidence={"layer": step.name, "params": str(step.params)[:200]} if step else {})

    def refuse_unmarked(self, layers) -> None:
        """Refuse a figure that a layer would draw without the groups that have no shape, line type, size or transparency, also when plotnine draws it: the
        rows of such a group vanish without a word. A missing value of the data is not refused here for itself: it is no fault of the recipe."""
        gaps = gap_scales(self.df, self.mapping, self.steps)
        used = used_looks(layers, self.mapping) if any(gap[4] for gap in gaps) else set()
        unmarked = [(index, aesthetic, names, groups, bare, False, []) for index, aesthetic, names, groups, bare, _, _ in gaps if bare and aesthetic in used]
        if unmarked:
            # where the figure fails for more than these groups, one message names all that is to be written
            raise self._gap_refusal(self._gap_causes(gaps, used) or unmarked)

    def _draws_with_marks(self, gaps: list, without: Optional[tuple] = None) -> Optional[bool]:
        """Whether the figure draws once every group left out, and the missing values, get a mark; `without` = (number of the gap, "bare", "missing" or
        "empty") leaves that one part unmarked."""
        trial = copy.copy(self)
        trial.steps = list(self.steps)
        for number, (index, aesthetic, names, _groups, bare, missing, empty) in enumerate(gaps):
            mark = LOOK_WORDS[aesthetic][1]
            added = [*(bare if without != (number, "bare") else []), *(empty if without != (number, "empty") else [])]
            more = {**names, **dict.fromkeys(added, mark)} if isinstance(names, dict) else [*names, *[mark] * len(added)]
            params = dict(self.steps[index].params, values=more)
            if missing and without != (number, "missing"):
                params["na_value"] = mark
            trial.steps[index] = replace(trial.steps[index], params=params)
        try:
            return _drawable(trial.build(len(trial.steps)))
        except TooBig:
            raise
        except Exception:
            return False

    def _gap_causes(self, gaps: list, used: set = frozenset()) -> list:
        """The gaps of `gap_scales` cut down to what is a cause: a part is one when the figure fails without its mark while everything else has one, and the
        groups with rows of a look that a layer draws always are. Empty when the figure fails even with every mark: something else is wrong then."""
        if not self._draws_with_marks(gaps):
            return []
        causes = []
        for number, (index, aesthetic, names, groups, bare, missing, empty) in enumerate(gaps):
            def fails(part: str, number: int = number) -> bool:
                return self._draws_with_marks(gaps, (number, part)) is False

            bare = bare if bare and (aesthetic in used or fails("bare")) else []
            missing = bool(missing and fails("missing"))
            empty = empty if empty and fails("empty") else []
            if bare or missing or empty:
                causes.append((index, aesthetic, names, groups, bare, missing, empty))
        return causes

    def _gap_refusal(self, causes: list, evidence: Optional[dict] = None) -> VisualizationError:
        """One refusal that names every cause, at the layer of the first."""
        said = [(self.steps[index].where, *gap_words(aesthetic, names, groups, bare, missing, empty))
                for index, aesthetic, names, groups, bare, missing, empty in causes]
        (where, what, fix), more = said[0], said[1:]
        what += "".join(f". Also, in {other}: {text}" for other, text, _ in more)
        fix += "".join(f"; in {other}, {text}" for other, _, text in more)
        return plot_failure(self.plot_id, what, fix, layer=where, evidence=evidence)

    def _scale_gap(self, exc: BaseException) -> Optional[VisualizationError]:
        """The plain refusal when shapes, line types, sizes or transparencies left out are why the figure does not draw; any other failure is explained as
        before."""
        gaps = gap_scales(self.df, self.mapping, self.steps)
        causes = self._gap_causes(gaps) if gaps else []
        return self._gap_refusal(causes, {"error_type": type(exc).__name__, "error_detail": str(exc)[:200]}) if causes else None

    def _scale_instead(self, refused: Refused) -> Optional[VisualizationError]:
        """A scale that names marks and has none for the missing values says so itself, in the place of the words about the empty cells."""
        look = getattr(refused, "empty_look", None)
        causes = [(index, aesthetic, names, groups, [], True, []) for index, aesthetic, names, groups, _bare, missing, _empty
                  in (gap_scales(self.df, self.mapping, self.steps) if look else []) if aesthetic == look and missing]
        return self._gap_refusal(causes) if causes else None

    def explain_draw(self, exc: BaseException) -> VisualizationError:
        if len(self.df) == 0 and not isinstance(exc, VisualizationError):   # nothing to draw: a layer or a parameter is not the cause
            return NoRowToDraw(self.plot_id)
        if isinstance(exc, Refused):
            return self._scale_instead(exc) or self._refused(exc)
        if isinstance(exc, VisualizationError):
            return exc
        if _NO_OUTLINE in str(exc):   # found when the picture is rendered, which the search for a layer does not do
            return plot_failure(self.plot_id, *_NO_OUTLINE_WORDS, evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        if isinstance(exc, ValueError) and _NO_DATE_MARKS in str(exc):   # the values of the scale, not one layer, are the cause
            return plot_failure(self.plot_id, *_NO_DATE_MARKS_WORDS, evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        if isinstance(exc, KeyError) and exc.args == ("size",):
            try:
                rasters = self._raster_legend()
            except SPARMVET_Error as refusal:
                return self.explain_draw(refusal)   # told as every refusal is
            if rasters:
                what, fix = _RASTER_LEGEND_WORDS
                if len(rasters) > 1:
                    fix = fix.replace("this layer", "these layers")
                return plot_failure(self.plot_id, what, fix, layer=" and ".join(rasters), evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        gap = self._scale_gap(exc)   # before the empty cells: a scale that names marks says what to write in it
        if gap is not None:
            return gap
        cause = self._empty_look()
        if cause is not None:
            look, layer = cause
            return plot_failure(self.plot_id, *empty_look_words(self.df, self.mapping, look, look in self._identity_looks()), layer=layer,
                                evidence={"aesthetic": look, "error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        violin = next((step for step in self.steps if "violin" in step.name), None)
        if violin is not None and isinstance(exc, IndexError) and "with size 0" in str(exc):   # no violin had a value: a scale is not the cause
            return plot_failure(self.plot_id, *_NO_VIOLIN_WORDS, layer=violin.where,
                                evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]})
        try:
            found = self.locate()
        except TooBig as refused:
            return self._refused(refused)
        if found is None:
            return plot_failure(self.plot_id, f"plotnine could not draw it ({_short(exc)})",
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


_TEXTS = ("plot_title", "plot_subtitle", "plot_caption")


def _text_artists(plot, figure) -> list:
    """(kind, artist) of the title, subtitle and caption the figure holds; a text the theme hides has none."""
    found = []
    for kind in _TEXTS:
        made = getattr(plot.theme.targets, kind, None)
        if made is not None and made in figure.texts and made.get_visible() and made.get_text():
            found.append((kind, made))
    return found


class _TextsInside(PlotnineLayoutEngine):
    """plotnine's layout, and then: a title, subtitle or caption that runs out of the picture is broken into lines (D-2069) and the figure is laid out once more to make room.

    The words, the line breaks the recipe wrote, the place (over the panel or over the whole figure) and the alignment stay. A text is as wide as its place allows, and never narrower than
    three quarters of the picture; a block that is then still over the edge is moved in just enough. A legend beside the drawing that reaches up or down to a text is kept clear of it. In a figure whose texts are all inside, nothing is touched, so it is the same to the pixel. PROVISIONAL rule."""

    def __init__(self, plot):
        super().__init__(plot)
        self._written: dict = {}      # the artist -> its text as plotnine made it: every layout starts from it

    def execute(self, fig):
        renderer = fig._get_renderer()
        for artist, text in self._written.items():
            artist.set_text(text)
        for kind, artist in _text_artists(self.plot, fig):
            if artist.get_rotation() % 180 == 90:
                # a turned text runs up the figure; broken before the layout, which cannot place one that is longer than the figure
                written = self._written.setdefault(artist, artist.get_text())
                text = _wrapped(written, _measure(renderer, artist, fig.bbox.height / 2))
                if text != artist.get_text():
                    artist.set_text(text)
                    artist.set_multialignment(_side(self.plot.theme.getp((kind, "ha"), "right")))
        super().execute(fig)
        width = fig.bbox.width
        margin = width * self.plot.theme.getp("plot_margin_left", 0.01)
        limits: dict = {}                           # the artist of a text that is changed -> the stretch (left, right) it has to stay in
        for _ in range(4):                          # fewer or more lines change the height of the panels, and with it where a legend beside them reaches
            changed = False
            for kind, artist in _text_artists(self.plot, fig):
                if artist.get_rotation() % 180 == 90:
                    continue
                box = artist.get_window_extent(renderer)
                outside = box.x0 < -0.5 or box.x1 > width + 0.5
                if not (limits or outside):          # nothing is changed in this figure so far, and this text is inside
                    continue
                low, high = limits.get(artist, (0.0, width))
                for legend in _legend_boxes(fig, renderer):
                    left = min(max(box.x0, low), high - box.width)        # where the text would be once it is moved in
                    if legend.y0 < box.y1 and box.y0 < legend.y1 and legend.x0 < left + box.width and left < legend.x1:
                        if (legend.x0 + legend.x1) / 2 > width / 2:
                            high = min(high, legend.x0 - margin)
                        else:
                            low = max(low, legend.x1 + margin)
                if high - low < width / 2:           # a legend that leaves no half of the picture: the text is not pressed into a column
                    low, high = limits.get(artist, (0.0, width))
                if artist not in limits and not outside and (low, high) == (0.0, width):
                    continue
                written = self._written.setdefault(artist, artist.get_text())
                text = _wrapped(written, _measure(renderer, artist, min(_room(self.plot, kind, box, width), high - low)))
                changed = changed or limits.get(artist) != (low, high)
                limits[artist] = (low, high)
                if text != artist.get_text():
                    artist.set_text(text)
                    artist.set_multialignment(_side(self.plot.theme.getp((kind, "ha"), "right")))
                    changed = True
            if not changed:
                break
            super().execute(fig)
        for artist, (low, high) in limits.items():
            _move_inside(artist, renderer, width, low, high)


def _legend_boxes(figure, renderer) -> list:
    return [made.get_window_extent(renderer) for made in figure.artists if isinstance(made, AnchoredOffsetbox) and made.get_visible()]


def _side(ha) -> str:
    """The alignment of the lines, as the word matplotlib wants, from the theme's `ha` (a word or a number from 0 to 1)."""
    if isinstance(ha, str):
        return ha
    return "left" if ha < 0.25 else "right" if ha > 0.75 else "center"


def _room(plot, kind: str, box, width: float) -> float:
    """The widest line that keeps the text where its alignment puts it. plotnine places the box so that `x0 + ha * box width` is the same for every width (the left edge, the middle or the
    right edge of the place); lines are never asked to be narrower than three quarters of the picture, or wider than the picture without its margins."""
    ha = {"left": 0.0, "center": 0.5, "right": 1.0}[_side(plot.theme.getp((kind, "ha"), "right"))]
    margin = width * plot.theme.getp("plot_margin_left", 0.01)
    fixed = box.x0 + ha * box.width
    limits = [width - 2 * margin]
    if ha > 0:
        limits.append((fixed - margin) / ha)
    if ha < 1:
        limits.append((width - margin - fixed) / (1 - ha))
    return min(max(min(limits), width * 0.75), width - 2 * margin)


def _measure(renderer, artist, room: float):
    """Whether a line is no wider than `room` pixels, as this renderer writes it in the font of the artist. A line with more than a few formulas is measured as the sum of its
    formulas and of the text between them, each measured once: matplotlib reads a new line of formulas anew, which is slow."""
    font = artist.get_fontproperties()
    widths: dict = {}

    def width(text: str) -> float:
        clean, ismath = artist._preprocess_math(text)
        return renderer.get_text_width_height_descent(clean, font, ismath)[0]

    def part(text: str) -> float:
        if text not in widths:
            widths[text] = width(text)
        return widths[text]

    def fits(line: str) -> bool:
        if is_math_text(line) and len(parts := re.split(f"({_FORMULA})", line)) > 7:   # more than three formulas
            return sum(part(p) for p in parts if p) <= room
        return width(line) <= room

    return fits


def _move_inside(artist, renderer, width: float, low: float, high: float) -> None:
    box = artist.get_window_extent(renderer)
    shift = low - box.x0 if box.x0 < low else min(0.0, high - box.x1)
    if shift:
        artist.set_x(artist.get_position()[0] + shift / width)


def _refuse_crowding_texts(plot, figure, plot_id: str) -> None:
    """Refuse a figure whose title, subtitle or caption holds a formula wider than the figure (a formula is not broken), or whose three texts, broken into lines of the whole
    width, take more than half of its height: the drawing would be of no use, and the app neither cuts a text nor changes its size. The count is the least there can be, so a
    figure is never refused that would fit. Only as many lines are measured as are needed to say so. PROVISIONAL limit and words."""
    renderer = figure._get_renderer()
    width, height = figure.bbox.width, figure.bbox.height
    margin = width * plot.theme.getp("plot_margin_left", 0.01)
    texts = [(kind.removeprefix("plot_"), artist, artist.get_rotation() % 180 == 90) for kind, artist in _text_artists(plot, figure)]
    taken: list = []
    for name, artist, turned in texts:
        if not turned:
            line_height = artist.get_fontsize() * figure.dpi / 72
            # twice the lines that half the height holds: enough to say which text is the longest
            lines = _wrapped(artist.get_text(), _measure(renderer, artist, width), int(height / 2 / line_height * 2) + 1).count("\n") + 1
            taken.append((name, lines * line_height))
    if sum(high for _, high in taken) > height / 2:
        longest = max(taken, key=lambda pair: pair[1])[0]
        raise plot_failure(plot_id, f"the title, subtitle and caption would take more than half of the height of the figure, most of it the {longest}",
                           f"write a shorter {longest}, or draw the figure wider or higher")
    # after the height, so that the formulas measured here are those of texts of a few lines
    for name, artist, turned in texts:
        fits = _measure(renderer, artist, (height if turned else width) - margin)
        if not all(fits(formula) for line in artist.get_text().split("\n") if is_math_text(line) for formula in re.findall(_FORMULA, line)):
            raise plot_failure(plot_id, f"a formula in the {name} is wider than the figure, and a formula is not broken into lines",
                               "write a shorter formula, or draw the figure wider; write \\$ for a money sign")


class CheckedPlot(GuardedPlot):
    """A `ggplot` that names the layer and the fix when drawing fails. The factory returns this; it draws like any ggplot."""

    def draw(self, *, show: bool = False):
        context = getattr(self, "_sparmvet", None)
        if context is not None:
            context.shown_as_message = False   # every draw starts from the real plot, so a failing plot is never drawn empty and silent
        try:
            if context is not None:
                context.refuse_unmarked(self.layers)
            figure = super().draw(show=show)
            if context is not None and _has_dashes_without_width(figure):
                raise ValueError(_NO_OUTLINE)   # matplotlib finds it only when it renders, after this method has returned
            engine = figure.get_layout_engine()
            if isinstance(engine, PlotnineLayoutEngine):
                _refuse_crowding_texts(engine.plot, figure, context.plot_id if context is not None else "plot")
                figure.set_layout_engine(_TextsInside(engine.plot))
            return figure
        except Exception as exc:
            error = context.explain_draw(exc) if context is not None else _plain_failure(exc, "plot")
            if context is not None and context.in_place:
                if isinstance(error, NoRowToDraw) and context.why_no_row is not None:
                    error = error.because(context.why_no_row())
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


_CAPTION_SIZE = 9   # points


def _fits_points(points: float, font=None):
    """Whether a line is no wider than `points` in `font` (without it: at the size of the caption the app writes), measured as matplotlib writes it."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextToPath

    measure, font = TextToPath(), font or FontProperties(size=_CAPTION_SIZE)
    return lambda line: measure.get_text_width_height_descent(line, font, ismath=False)[0] <= points


_FORMULA = r"(?<!\\)\$(?:\\.|[^$\\])*(?<!\\)\$"   # text between two dollar signs that are not escaped
_WORD = re.compile(f"(?:{_FORMULA}|[^ ])+")
_PIECE = re.compile(r"\\\$|(?s:.)")   # an escaped dollar sign or one character
_FORMULA_PIECE = re.compile(f"{_FORMULA}|{_PIECE.pattern}")
_DOLLAR = re.compile(r"(?<!\\)\$")
_SHORT = 2000   # pieces that are measured in one go: a text that fits is then measured once, and a longer one is searched from its start


def _may_cut(before: str, after: str) -> bool:
    """A word is not cut inside a sign made of several characters (an accent, an emoji with its modifiers)."""
    return not (unicodedata.category(after).startswith("M") or after == "\u200d" or before == "\u200d" or "\U0001f3fb" <= after <= "\U0001f3ff")


def _pieces(text: str, formulas: bool) -> list:
    """What a line may be cut between: characters, signs of several characters and, in a line that matplotlib reads as mathtext, whole formulas."""
    pieces: list = []
    for piece in (_FORMULA_PIECE if formulas else _PIECE).findall(text):
        if pieces and not _may_cut(pieces[-1][-1], piece[0]):
            pieces[-1] += piece
        else:
            pieces.append(piece)
    return pieces


def _fitting(pieces: list, start: int, fits) -> int:
    """How many pieces from `start` on fit on one line. The search goes up from one piece, so that no measure is much longer than a line, however long the text is."""
    left = len(pieces) - start
    low, high = 0, 1
    while True:
        count = min(high, left)
        if not fits("".join(pieces[start:start + count])):
            break
        if count == left:
            return count
        low, high = count, count * 2
    high = count
    while low + 1 < high:
        middle = (low + high) // 2
        low, high = (middle, high) if fits("".join(pieces[start:start + middle])) else (low, middle)
    return low


def _all_fit(pieces: list, fits) -> bool:
    return fits("".join(pieces)) if len(pieces) <= _SHORT else _fitting(pieces, 0, fits) == len(pieces)


def _wrapped(text: str, fits, limit: Optional[int] = None) -> str:
    """`text` broken into lines for which `fits` is true. A written line that fits is kept as written; a word wider than a line is cut; a formula (mathtext) is not cut. A dollar
    sign that belongs to no formula is escaped on a line that is broken, so that no piece of it is read as one. With `limit`, the work stops once there are more lines than that;
    the text returned then only serves to count them."""
    lines: list = []
    full = lambda: limit is not None and len(lines) > limit
    for written in text.split("\n"):
        if full():
            break
        formulas = is_math_text(written)
        if _all_fit(_pieces(written, formulas), fits):
            lines.append(written)
            continue
        if not formulas:
            written = _DOLLAR.sub(r"\\$", written)
        line = ""
        for word in _WORD.findall(written):
            if full():
                break
            joined = f"{line} {word}" if line else word
            if _all_fit(_pieces(joined, formulas), fits):
                line = joined
                continue
            if line:
                lines.append(line)
            pieces, start = _pieces(word, formulas), 0
            while not full():
                count = max(_fitting(pieces, start, fits), 1)
                if start + count == len(pieces):
                    break
                lines.append("".join(pieces[start:start + count]))
                start += count
            line = "".join(pieces[start:])
        lines.append(line)
    return "\n".join(lines)


def with_sentence_below(plot, sentence: str, width_inches: float):
    """A copy of `plot` with `sentence` under the drawing, after the caption of the recipe, wrapped to the width of the picture.

    For a picture that leaves the app: it is used alone, so what the screen says beside the figure is written in it. The caption then starts at the left edge of the
    picture, not of the panel, so that its width is known before the drawing. PROVISIONAL place."""
    caption = "\n".join(text for text in (plot.labels.caption, sentence) if text)
    # a tenth of the width is left free: the margin of the picture, and a font of the recipe's theme that is wider than the one measured
    wrapped = _wrapped(caption, _fits_points(width_inches * 72 * 0.9))
    # the theme of the recipe may hide the caption (theme_void with a blank element): the sentence must stand
    return plot + labs(caption=wrapped) + theme(plot_caption=element_text(size=_CAPTION_SIZE, ha="left"), plot_caption_position="plot")


def _plain_failure(exc: BaseException, plot_id: str) -> VisualizationError:
    if isinstance(exc, VisualizationError):
        return exc
    return plot_failure(plot_id, f"plotnine could not draw it ({_short(exc)})",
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


def plot_name_advices(plot) -> list:
    """The full comparison of the names a scale is given with the values of the data (`NameAdvice`), for the recipe maker. Not part of `plot_warnings`."""
    context = getattr(plot, "_sparmvet", None)
    return list(context.name_advices) if context is not None else []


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


def can_be_drawn(plot, plot_id: str = "plot") -> bool:
    """Whether `plot` draws; a figure drawn to find out is thrown away. For a screen that writes a sentence under a figure only when there is a figure."""
    from matplotlib import pyplot as plt

    try:
        figure = draw_checked(copy.deepcopy(plot), plot_id)
    except VisualizationError:
        return False
    plt.close(figure)
    return True


def show_draw_errors(plot: CheckedPlot, on_error: Optional[Callable[[VisualizationError], None]] = None,
                     on_warning: Optional[Callable[[Any], None]] = None, why_no_row: Optional[Callable[[], str]] = None) -> CheckedPlot:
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
    other._sparmvet = context.with_in_place(on_error, why_no_row)
    return other
