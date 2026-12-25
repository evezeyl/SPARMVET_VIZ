"""Settings of a figure that are lost without a word: two that contradict each other, and one for something the figure does not show.

The recipe is never refused for them: the figure is drawn as plotnine draws it, and the recipe check gives an ADVICE that names
both settings and says which one acts (BLUEPRINT shows advices, HOME shows none). All words are PROVISIONAL.

`setting_advices(plot, defaults, catalogs)` returns (code, path, what, suggestion):
  PS11  two settings of one thing, only one acts;
  PS13  a setting that does nothing: for something the figure does not show, or without the setting it works with.
`plot` is a plot entry, or None to judge `plot_defaults` alone (`defaults`). `plot_defaults` is how a plot starts: a plot that
writes its own setting over a default one is how the two are meant to work and is not reported. A setting of the plot that a
default one beats IS reported.

What acts is what plotnine does with the settings in the order the factory applies them (`viz_factory.plot_config_resolver`):
the layers of `plot_defaults`, the layers of the plot, its `labels`, its `guides`, its `palette`.

Not judged: whether a column is numbers or text (the data are not read), and the settings of a statistic other than the few
in `_PARTNERS`.

# @deps
# provides: function:setting_advices
# consumes: libs/utils/src/utils/component_names.py, libs/utils/src/utils/plot_text_check.py; catalogues `partial_themes` and `component_creates` (app/shared/catalogues.py)
# consumed_by: libs/utils/src/utils/recipe_check.py
# doc: .claude/design/plot_config_cascade.md (section 3.2), .claude/design/recipe_format_spec.md
# @end_deps
"""
from __future__ import annotations

from typing import Any, Dict, Iterator, List, NamedTuple, Optional, Tuple

from utils.component_names import is_family, plotnine_name_of, scale_aesthetic
from utils.plot_text_check import facet_sides, facet_variables

TWO_SETTINGS = "PS11"
NO_EFFECT = "PS13"

_DEFAULT, _PLOT = 2, 4                      # the tiers of the cascade a recipe writes
_LEGEND = ("color", "fill", "shape", "size", "alpha", "linetype", "stroke")     # aesthetics that have a legend
_PLOT_TEXTS = ("title", "subtitle", "caption", "tag")
_FACET_SETTINGS = ("facet_scales", "facet_space", "facet_margins", "facet_labeller")   # they change a facet, they are none
_GUIDE_SETTINGS = ("title", "nrow", "ncol", "direction", "reverse", "nbin")
_SHORTCUT = {"guide_nrow": "nrow", "guide_ncol": "ncol", "guide_title": "title", "guide_direction": "direction",
             "guide_reverse": "reverse"}
_SHORTCUT_ABSENT = {"direction": "horizontal", "reverse": True}
_KINDS = {"legend": "a legend", "colorbar": "a colour bar", "colourbar": "a colour bar"}
# (parameter, components, holds when the parameter acts, what to write)
_PARTNERS = (
    ("notchwidth", ("geom_boxplot", "stat_boxplot"), lambda p: bool(p.get("notch")), "notch: true"),
    ("filterrad", ("geom_raster",), lambda p: p.get("interpolation") in ("sinc", "lanczos"), "interpolation: sinc or lanczos"),
    ("bins", ("geom_sina", "stat_sina"), lambda p: p.get("method") == "counts", "method: counts"),
    ("binwidth", ("geom_sina", "stat_sina"), lambda p: p.get("method") == "counts", "method: counts"),
)


class _Writing(NamedTuple):
    order: int
    tier: int
    path: str           # where the advice points
    words: str          # how the setting is named in a sentence
    value: Any = None


def _aes(name: Any) -> str:
    return "color" if name == "colour" else str(name)


def _params(layer: dict) -> dict:
    return layer["params"] if isinstance(layer.get("params"), dict) else {}


def _layers(found: Any, prefix: str, tier: int) -> Iterator[Tuple[int, str, str, str, dict]]:
    """(tier, path, words, component name, params) of every well-formed layer of one list."""
    for number, layer in enumerate(found if isinstance(found, list) else [], start=1):
        if isinstance(layer, dict) and isinstance(layer.get("name"), str):
            of = " of plot_defaults" if tier == _DEFAULT else ""
            yield tier, f"{prefix}[{number}]", f"{layer['name']} (layer {number}{of})", layer["name"], _params(layer)


class _Figure:
    """What one plot writes, read in the order the factory applies it."""

    def __init__(self, plot: Optional[dict], defaults: Any, catalogs: dict, path: str) -> None:
        self.only_defaults = plot is None
        plot = plot or {}
        defaults = defaults if isinstance(defaults, dict) else {}
        self.plot, self.defaults, self.path = plot, defaults, path
        self.partial_themes = set(catalogs.get("partial_themes") or ())
        creates = catalogs.get("component_creates") or {}
        self.found: List[Tuple[str, str, str, str]] = []
        self._order = 0

        self.layers: list = []
        for key, value in defaults.items():          # in the order the keys are written, as the factory reads them
            if key == "theme" and isinstance(value, str):
                self.layers.append((_DEFAULT, "plot_defaults.theme", "theme of plot_defaults", value, {}))
            elif key == "layers":
                self.layers += _layers(value, "plot_defaults.layers", _DEFAULT)
        if isinstance(plot.get("theme"), str):
            self.layers.append((_PLOT, f"{path}.theme", "theme of the plot", plot["theme"], {}))
        self.layers += _layers(plot.get("layers"), f"{path}.layers", _PLOT)

        mapping = plot.get("mapping") if isinstance(plot.get("mapping"), dict) else {}
        self.mapping = {_aes(k): v for k, v in mapping.items() if v is not None}
        self.facet_by = plot.get("facet_by") or mapping.get("facet_by")
        computed: set = set()
        for _, _, _, name, params in self.layers:
            computed |= set(creates.get(name) or ())
            if isinstance(params.get("stat"), str):
                computed |= set(creates.get(f"plotnine_stat_{params['stat'].removeprefix('stat_')}") or ())
        self.shown = {a for a in self.mapping if a in _LEGEND} | computed     # the aesthetics a legend can show
        self.geoms = [entry for entry in self.layers if is_family(entry[3], "geom", "stat")]

    # -- saying ------------------------------------------------------------------------------------------------------
    def writing(self, tier: int, path: str, words: str, value: Any = None) -> _Writing:
        self._order += 1
        return _Writing(self._order, tier, path, words, value)

    def says(self, writing: _Writing) -> bool:
        """An advice is given at this plot about its own settings, and at `plot_defaults` about those."""
        return writing.tier == (_DEFAULT if self.only_defaults else _PLOT)

    def lost(self, loser: _Writing, winner: _Writing, what: str, suggestion: str = "") -> None:
        if self.says(loser):
            self.add(TWO_SETTINGS, loser.path, what,
                     suggestion or f"Suggestion: keep one of the two: take out {loser.words}, or take out {winner.words}.")

    def nothing(self, writing: _Writing, what: str, suggestion: str) -> None:
        if self.says(writing):
            self.add(NO_EFFECT, writing.path, what, suggestion)

    def add(self, code: str, path: str, what: str, suggestion: str) -> None:
        if (code, path, what, suggestion) not in self.found:
            self.found.append((code, path, what, suggestion))

    def one_of(self, loser: _Writing, winner: _Writing, thing: str) -> None:
        self.lost(loser, winner, f"{loser.words} and {winner.words} both set {thing}. Only {winner.words} acts, as in plotnine: "
                                 f"what {loser.words} sets is not used.")


def _same_or_more(earlier: Any, later: Any) -> bool:
    """True when the later writing says everything the earlier one says: nothing is lost."""
    (name, params), (later_name, later_params) = earlier, later
    return name == later_name and all(key in later_params and later_params[key] == value for key, value in params.items())


def _one_slot(figure: _Figure, writings: List[_Writing], thing: str) -> Optional[_Writing]:
    """The last writing wins; every earlier one that says something else is reported. Returns the winner."""
    if not writings:
        return None
    winner = writings[-1]
    for writing in writings[:-1]:
        if not _same_or_more(writing.value, winner.value):
            figure.one_of(writing, winner, thing)
    return winner


# -- scales, coordinates, themes, facets, positions ------------------------------------------------------------------
def _scales(figure: _Figure) -> Dict[str, _Writing]:
    writings: Dict[str, List[_Writing]] = {}
    for tier, path, words, name, params in figure.layers:
        if is_family(name, "scale"):
            writings.setdefault(scale_aesthetic(name), []).append(figure.writing(tier, path, words, (name, params)))
        elif plotnine_name_of(name) == "lims":
            for key, value in params.items():
                writings.setdefault(_aes(key), []).append(
                    figure.writing(tier, path, words, ("lims", {key: value})))
    return {aesthetic: _one_slot(figure, found, f"the scale of {aesthetic}") for aesthetic, found in writings.items()}


def _coords_and_themes(figure: _Figure) -> None:
    coords, themes = [], []
    for tier, path, words, name, params in figure.layers:
        if is_family(name, "coord"):
            coords.append(figure.writing(tier, path, words, (name, params)))
        elif is_family(name, "theme") and name not in figure.partial_themes:
            themes.append(figure.writing(tier, path, words, (name, params)))
    _one_slot(figure, coords, "the coordinate system")
    _one_slot(figure, themes, "the whole look of the figure (a complete theme)")


def _split_by(params: dict) -> list:
    """The columns the panels of a facet layer are made from."""
    used: list = []
    for key in ("facets", "rows", "cols"):
        value = params.get(key)
        if key == "facets" and isinstance(value, str) and "~" in value:
            try:
                rows, columns = facet_sides(value)
            except ValueError:
                continue   # two ~: the facet component refuses it
            used += rows + columns
        elif value is not None:
            used += facet_variables(value)
    return used


def _facets(figure: _Figure) -> None:
    facets = [figure.writing(tier, path, words, (name, params)) for tier, path, words, name, params in figure.layers
              if is_family(name, "facet") and plotnine_name_of(name) not in _FACET_SETTINGS]
    winner = _one_slot(figure, facets, "the split into panels")
    for setting in _FACET_SETTINGS:
        _one_slot(figure, [figure.writing(tier, path, words, (name, params)) for tier, path, words, name, params in figure.layers
                           if plotnine_name_of(name) == setting], f"the {setting.removeprefix('facet_')} of the panels")
    column = figure.facet_by
    # a facet layer of the plot replaces facet_by; a default one does not (the panels of facet_by are written over it)
    if isinstance(column, str) and column and winner is not None and winner.tier == _PLOT and column not in _split_by(winner.value[1]):
        mine = figure.writing(_PLOT, f"{figure.path}.facet_by", f"facet_by: {column}")
        figure.lost(mine, winner, f"facet_by: {column} and {winner.words} are two ways of splitting the plot into panels. Only "
                                  f"{winner.words} acts: the panels are not split by {column}.",
                    f"Suggestion: keep one: take facet_by out, or take {winner.words} out; to split by {column} and another column, "
                    "write both in the facet layer.")


def _positions(figure: _Figure) -> None:
    geom = None
    writings: list = []
    groups: list = []
    for tier, path, words, name, params in figure.layers:
        if is_family(name, "geom", "stat"):
            geom, writings = words, []
            groups.append((geom, writings))
            if params.get("position") is not None:
                writings.append(figure.writing(tier, path, f"position: {params['position']} of {words}", ("position", params["position"])))
            elif plotnine_name_of(name) == "geom_jitter":
                writings.append(figure.writing(tier, path, f"the jitter of {words}", ("position", "jitter")))
        elif is_family(name, "position") and geom is not None:
            kind = plotnine_name_of(name).removeprefix("position_")
            if params or not writings or writings[-1].value[1] != kind:
                writings.append(figure.writing(tier, path, words, (name, params)))
    for geom, found in groups:
        _one_slot(figure, found, f"the position of {geom}")


# -- legends -----------------------------------------------------------------------------------------------------------
class _Guide(NamedTuple):
    writing: _Writing
    hides: bool
    settings: dict          # setting -> value; "kind" when the writing says which guide
    block: bool = False     # the `guides:` block replaces what the layers wrote


def _guide_events(figure: _Figure) -> Dict[str, List[_Guide]]:
    events: Dict[str, List[_Guide]] = {}

    def add(aesthetic, tier, path, words, hides, settings, block=False):
        events.setdefault(_aes(aesthetic), []).append(_Guide(figure.writing(tier, path, words), hides, settings, block))

    for tier, path, words, name, params in figure.layers:
        plain = plotnine_name_of(name)
        target = params.get("mapping")
        if plain == "guides":
            for aesthetic, value in params.items():
                if value is False or value == "none":
                    add(aesthetic, tier, path, words, True, {})
                elif isinstance(value, str) and value in _KINDS:
                    add(aesthetic, tier, path, words, False, {"kind": _KINDS[value]})
        elif not isinstance(target, str):
            continue
        elif plain == "guide_none":
            add(target, tier, path, words, True, {})
        elif plain in ("guide_legend", "guide_colorbar", "guide_colourbar"):
            settings = {k: v for k, v in params.items() if k in _GUIDE_SETTINGS and v is not None}
            add(target, tier, path, words, False, {"kind": _KINDS[plain.removeprefix("guide_")], **settings})
        elif plain in _SHORTCUT:
            key = _SHORTCUT[plain]
            value = params.get(key, params.get("value", _SHORTCUT_ABSENT.get(key)))
            if value is not None:
                add(target, tier, path, words, False, {key: value})
    block = figure.plot.get("guides")
    for aesthetic, guide in (block.items() if isinstance(block, dict) else ()):
        at, words = f"{figure.path}.guides.{aesthetic}", f"guides.{aesthetic} of the plot"
        if guide is False or guide == "none":
            add(aesthetic, _PLOT, at, words, True, {}, block=True)
        elif isinstance(guide, dict):
            kind = "a colour bar" if guide.get("name") == "guide_colorbar" else "a legend of separate keys"
            settings = {k: v for k, v in guide.items() if k != "name"}
            add(aesthetic, _PLOT, at, words, False, {"kind": kind, **settings}, block=True)
    return events


def _replay(figure: _Figure, aesthetic: str, events: List[_Guide]) -> Tuple[bool, Dict[str, _Guide]]:
    """(hidden at the end, setting -> the writing that is in force), reporting every writing that a later one undoes."""
    hidden: Optional[_Guide] = None
    in_force: Dict[str, _Guide] = {}
    for event in events:
        new = event.writing
        if event.hides:
            for old in {old.writing for old in in_force.values()}:
                figure.lost(old, new, f"{old.words} sets the guide of {aesthetic}, and {new.words} hides it. The later one acts: "
                                      f"the guide of {aesthetic} is not shown, and what {old.words} sets is not used.")
            hidden, in_force = event, {}
            continue
        if hidden is not None:
            old = hidden.writing
            figure.lost(old, new, f"{old.words} hides the guide of {aesthetic}, and {new.words} sets it. The later one acts: "
                                  f"the guide is shown.")
            hidden = None
        if event.block:
            for key, old in in_force.items():
                if key not in event.settings or event.settings[key] != old.settings[key]:
                    figure.lost(old.writing, new, f"{old.writing.words} and {new.words} both set the guide of {aesthetic}. The guides "
                                                  f"block acts: what {old.writing.words} sets is not used.")
            in_force = {}
        for key, value in event.settings.items():
            old = in_force.get(key)
            if old is not None and old.settings[key] != value and key != "title":   # titles are judged with the other titles
                thing = "the kind of guide" if key == "kind" else key
                figure.lost(old.writing, new, f"{old.writing.words} and {new.words} both set {thing} of the guide of {aesthetic}. "
                                              f"The later one acts: {value}, not {old.settings[key]}.")
            in_force[key] = event
    return hidden is not None, in_force


def _guides(figure: _Figure, scales: Dict[str, _Writing]) -> Tuple[set, Dict[str, List[_Guide]]]:
    """(the aesthetics whose legend is hidden, the guide writings per aesthetic)."""
    events = _guide_events(figure)
    hidden_ones: set = set()
    for aesthetic, found in events.items():
        hidden, in_force = _replay(figure, aesthetic, found)
        if hidden:
            hidden_ones.add(aesthetic)
    for aesthetic, scale in scales.items():
        params = scale.value[1]
        if "guide" in params and params["guide"] in (None, False, "none"):
            shows = [e for e in events.get(aesthetic, []) if not e.hides]
            if not events.get(aesthetic):
                hidden_ones.add(aesthetic)
            elif shows and aesthetic not in hidden_ones:
                winner = shows[-1].writing
                figure.lost(scale, winner, f"guide: none of {scale.words} and {winner.words} disagree about the guide of "
                                           f"{aesthetic}. {winner.words} acts, as in plotnine: the guide is shown.")
    return hidden_ones, events


# -- titles ------------------------------------------------------------------------------------------------------------
def _titles(figure: _Figure, scales: Dict[str, _Writing], guides: Dict[str, List[_Guide]]) -> Dict[str, List[_Writing]]:
    """Report the titles that do not show; return every title writing per aesthetic. A guide title beats the name of a scale,
    which beats `labs`, whatever the order."""
    ranked: Dict[str, List[Tuple[int, _Writing]]] = {}

    def add(key, rank, writing):
        ranked.setdefault(_aes(key), []).append((rank, writing))

    for tier, path, words, name, params in figure.layers:
        plain = plotnine_name_of(name)
        if plain == "labs":
            for key, value in params.items():
                if value is not None:
                    add(key, 1, figure.writing(tier, path, f"{key} of {words}", value))
        elif plain in ("xlab", "ylab", "ggtitle"):
            key = {"xlab": "x", "ylab": "y", "ggtitle": "title"}[plain]
            value = params.get(key, params.get("label", params.get("value")))
            if value is not None:
                add(key, 1, figure.writing(tier, path, words, value))
    labels = figure.plot.get("labels")
    for key, value in (labels.items() if isinstance(labels, dict) else ()):
        if value is not None:
            add(key, 1, figure.writing(_PLOT, f"{figure.path}.labels.{key}", f"labels.{key} of the plot", value))
    for aesthetic, scale in scales.items():
        if scale.value[1].get("name") is not None:
            add(aesthetic, 2, scale._replace(words=f"name of {scale.words}", value=scale.value[1]["name"]))
    for aesthetic, events in guides.items():
        for event in events:
            if "title" in event.settings:
                add(aesthetic, 3, event.writing._replace(value=event.settings["title"]))
    for key, found in ranked.items():
        _, winner = max(found, key=lambda item: (item[0], item[1].order))
        for _, writing in found:
            if writing.value != winner.value:
                what = f"the {key} of the figure" if key in _PLOT_TEXTS else f"the title of {key}"
                figure.lost(writing, winner, f"{writing.words} and {winner.words} both write {what}. {winner.words} acts, "
                                             f"as in plotnine: the figure says {winner.value!r}, not {writing.value!r}.")
    return {key: [writing for _, writing in found] for key, found in ranked.items()}


# -- settings for what the figure does not show -------------------------------------------------------------------------
def _not_shown(figure: _Figure, scales: Dict[str, _Writing], guides: Dict[str, List[_Guide]], hidden: set,
               titles: Dict[str, List[_Writing]]) -> None:
    if figure.only_defaults:
        return              # a default is for the plots it fits
    said: list = []
    for aesthetic in (*_LEGEND, "x", "y"):
        written = [event.writing for event in guides.get(aesthetic, [])]
        if aesthetic in ("x", "y"):
            for writing in written:
                figure.nothing(writing, f"{writing.words} sets a guide of {aesthetic}, and an axis has no legend: it does nothing.",
                               f"Suggestion: take it out; the axis is set with a scale of {aesthetic}.")
            continue
        written += titles.get(aesthetic, [])
        if aesthetic in scales:
            written.append(scales[aesthetic])
        if aesthetic not in figure.shown:
            for writing in written:
                if (writing.path, aesthetic) in said:
                    continue
                said.append((writing.path, aesthetic))
                figure.nothing(writing, f"{writing.words} is for {aesthetic}, and this plot shows no column as {aesthetic}: it changes nothing.",
                               f"Suggestion: take it out, or write a column for {aesthetic} in mapping.")
        elif aesthetic in hidden:
            for writing in titles.get(aesthetic, []):
                if not any(event.writing.path == writing.path for event in guides.get(aesthetic, [])):
                    figure.nothing(writing, f"{writing.words} is a title for the guide of {aesthetic}, and that guide is hidden: "
                                            "the title is not shown.",
                                   "Suggestion: take the title out, or take out what hides the guide.")


def _theme_parts(figure: _Figure, hidden: set, titles: Dict[str, List[_Writing]]) -> None:
    """A theme setting of the plot for a part the figure does not have."""
    if figure.only_defaults:
        return
    legend = bool(figure.shown - hidden)
    panels = bool(figure.facet_by) or any(is_family(name, "facet") and plotnine_name_of(name) != "facet_null"
                                          and plotnine_name_of(name) not in _FACET_SETTINGS for _, _, _, name, _ in figure.layers)
    for tier, path, words, name, params in figure.layers:
        plain = plotnine_name_of(name)
        if plain == "theme":
            parts = [key for key, value in params.items() if value not in (None, False, "none")]
        elif plain == "theme_legend_position":
            parts = ["legend_position"] if params.get("position", params.get("value")) not in (None, "none") else []
        elif plain in ("element_text", "element_line", "element_rect") and isinstance(params.get("target"), str):
            parts = [params["target"]]
        else:
            continue
        for part in parts:
            if part.startswith("legend") and not legend:
                missing = "no legend"
            elif part.startswith("strip") and not panels:
                missing = "no panels"
            elif part.startswith("plot_") and part[5:] in _PLOT_TEXTS and part[5:] not in titles:
                missing = f"no {part[5:]}"
            else:
                continue
            figure.nothing(figure.writing(tier, path, words), f"{words} sets {part}, and this figure has {missing}: it changes nothing.",
                           "Suggestion: take the setting out, or add the part it is for.")


def _partners(figure: _Figure) -> None:
    for tier, path, words, name, params in figure.layers:
        for parameter, components, acts, partner in _PARTNERS:
            if params.get(parameter) is not None and plotnine_name_of(name) in components and not acts(params):
                figure.nothing(figure.writing(tier, f"{path}.params.{parameter}", words),
                               f"{parameter} of {words} works only with {partner}: it changes nothing here.",
                               f"Suggestion: write {partner} in the same layer, or take {parameter} out.")


# -- one thing written two ways, a constant over a column, palettes ----------------------------------------------------
def _spellings(figure: _Figure) -> None:
    places = [(tier, f"{path}.params", words, params) for tier, path, words, _, params in figure.layers]
    places += [(_PLOT, f"{figure.path}.{key}", f"{key} of the plot", figure.plot[key])
               for key in ("mapping", "labels", "guides") if isinstance(figure.plot.get(key), dict)]
    for tier, path, words, mapping in places:
        if "color" in mapping and "colour" in mapping and mapping["color"] != mapping["colour"]:
            writing = figure.writing(tier, path, words)
            figure.lost(writing, writing, f"{words} writes both color and colour, which are one setting. colour acts, as in plotnine: "
                                          f"{mapping['colour']!r}, not {mapping['color']!r}.", "Suggestion: keep one of the two.")


def _constants(figure: _Figure) -> None:
    """A column is written for a look, and every geom writes a fixed value for that look: the column is not shown."""
    if figure.only_defaults or not figure.geoms:
        return
    for aesthetic, column in figure.mapping.items():
        if aesthetic not in _LEGEND:
            continue
        fixed = [(words, params.get(aesthetic, params.get("colour") if aesthetic == "color" else None))
                 for _, _, words, _, params in figure.geoms]
        if all(value is not None for _, value in fixed):
            words, value = fixed[0]
            mine = figure.writing(_PLOT, f"{figure.path}.mapping.{aesthetic}", f"{aesthetic}: {column} of the mapping")
            figure.lost(mine, mine, f"{aesthetic}: {column} of the mapping and {aesthetic}: {value} of {words} set the same look. "
                                    f"The fixed value acts, as in plotnine: the figure does not show {column}.",
                        f"Suggestion: take {aesthetic} out of the params to show {column}, or out of the mapping to keep the fixed value.")


def _palette(figure: _Figure, scales: Dict[str, _Writing]) -> None:
    for tier, found, path in ((_PLOT, figure.plot.get("palette"), f"{figure.path}.palette"),
                              (_DEFAULT, figure.defaults.get("palette"), "plot_defaults.palette")):
        if found:
            break
    else:
        return
    palette = figure.writing(tier, path, f"palette: {found}" + (" of plot_defaults" if tier == _DEFAULT else ""))
    coloured = [a for a in ("fill", "color") if a in figure.mapping]
    if not coloured and tier == _PLOT:
        figure.nothing(palette, f"{palette.words} colours the column written for fill or color, and this plot writes neither: it changes nothing.",
                       "Suggestion: take palette out, or write a column for fill or color in mapping.")
    for aesthetic in coloured:
        scale = scales.get(aesthetic)
        if scale is not None:
            figure.lost(palette, scale, f"{palette.words} and {scale.words} both set the colours of {aesthetic}. {scale.words} acts: "
                                        f"the palette is not used for {aesthetic}.")


def setting_advices(plot: Optional[dict], defaults: Any, catalogs: dict, path: str = "") -> List[Tuple[str, str, str, str]]:
    """(code, path, what, suggestion) for every setting of the plot (or, with `plot` None, of `plot_defaults`) that is lost."""
    figure = _Figure(plot, defaults, catalogs, path)
    scales = _scales(figure)
    _coords_and_themes(figure)
    _facets(figure)
    _positions(figure)
    hidden, guides = _guides(figure, scales)
    titles = _titles(figure, scales, guides)
    _not_shown(figure, scales, guides, hidden, titles)
    _theme_parts(figure, hidden, titles)
    _partners(figure)
    _spellings(figure)
    _constants(figure)
    _palette(figure, scales)
    return figure.found
