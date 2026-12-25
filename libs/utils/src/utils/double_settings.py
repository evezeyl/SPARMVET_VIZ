"""A later setting that cancels an earlier one of the same list, without a word (item 576).

One rule for two readers: the recipe check (code PS11) and the plot factory refuse the same cases with the same words.

# @deps
# provides: function:doubled_layers, function:doubled_spellings, function:lost_facet_by, function:lost_facet_by_of
# consumes: libs/utils/src/utils/component_names.py, libs/utils/src/utils/plot_text_check.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py
# @end_deps

plotnine keeps one scale for each aesthetic, one facet and one coordinate, and reads `color` and `colour` as one name: what was
written first is dropped. Only what ONE author list says twice is refused (the layers of a plot, or the layers of `plot_defaults`):
a plot that overrides `plot_defaults` is how the two are meant to work. A later layer that repeats everything the earlier one
says loses nothing and is left alone.
"""
from __future__ import annotations

from typing import Any, Iterator, Tuple

from utils.component_names import is_family, plotnine_name_of, scale_aesthetic
from utils.plot_text_check import facet_sides, facet_variables

_FACET_SETTINGS = ("facet_scales", "facet_space", "facet_margins", "facet_labeller")   # they change a facet, they are none


def _params(layer: dict) -> dict:
    return layer["params"] if isinstance(layer.get("params"), dict) else {}


def _sets(layer: dict) -> Iterator[Tuple[str, str]]:
    """(kind, aesthetic) of the things of which plotnine keeps one, that this layer sets."""
    name = layer["name"]
    plain = plotnine_name_of(name)
    if is_family(name, "scale"):
        yield "scale", scale_aesthetic(name)
    elif plain == "lims":
        for aesthetic in _params(layer):
            yield "scale", "color" if aesthetic == "colour" else str(aesthetic)
    elif is_family(name, "coord"):
        yield "coord", ""
    elif is_family(name, "facet") and plain not in _FACET_SETTINGS:
        yield "facet", ""


def _loses_nothing(earlier: dict, later: dict) -> bool:
    before, after = _params(earlier), _params(later)
    return earlier["name"] == later["name"] and all(key in after and after[key] == value for key, value in before.items())


def _words(kind: str, aesthetic: str, earlier: str, later: str) -> Tuple[str, str]:
    lost = f"what {earlier} sets is lost without a word"
    if kind == "scale":
        return (f"{earlier} and {later} both set the scale of {aesthetic}, and only the later is used: {lost}",
                f"write one scale of {aesthetic}, with all the settings in its params (the limits of plotnine_lims are its `limits`)")
    if kind == "coord":
        return (f"{earlier} and {later} are two coordinate systems, and only the later is used: {lost}",
                "write one coordinate; a zoom (xlim, ylim) goes in its params, and plotnine_coord_flip takes them too")
    both_one_way = {plotnine_name_of(earlier), plotnine_name_of(later)} == {"facet_rows", "facet_cols"}
    return (f"{earlier} and {later} each split the plot into panels, and only the later is used: {lost}",
            "write one modif_facet_grid with rows and cols" if both_one_way else "write one facet, with all its settings in it")


def doubled_layers(layers: list) -> Iterator[Tuple[int, str, str]]:
    """(number of the later layer counted from 1, what, fix) for every layer of one list that cancels an earlier one."""
    seen: dict = {}
    for number, layer in enumerate(layers or [], start=1):
        if not (isinstance(layer, dict) and isinstance(layer.get("name"), str)):
            continue
        for key in _sets(layer):
            earlier = seen.get(key)
            if earlier is not None and not _loses_nothing(earlier, layer):
                yield number, *_words(*key, earlier["name"], layer["name"])
            seen[key] = layer


def doubled_spellings(value: Any, path: str) -> Iterator[Tuple[str, str, str]]:
    """(path, what, fix) for every mapping inside `value` that writes both `color` and `colour`."""
    if isinstance(value, dict):
        if "color" in value and "colour" in value:
            yield (path, "color and colour are one setting written twice, and only one of the two values is used",
                   "keep one of them")
        for key, inner in value.items():
            yield from doubled_spellings(inner, f"{path}.{key}")
    elif isinstance(value, list):
        for number, inner in enumerate(value, start=1):
            yield from doubled_spellings(inner, f"{path}[{number}]")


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


def lost_facet_by(facet_by: Any, layers: list) -> Iterator[Tuple[int, str, str]]:
    """(number of the facet layer, what, fix) when a facet layer of the plot drops the column of its `facet_by`."""
    if not isinstance(facet_by, str) or not facet_by:
        return
    for number, layer in enumerate(layers or [], start=1):
        if not (isinstance(layer, dict) and isinstance(layer.get("name"), str)) or ("facet", "") not in _sets(layer):
            continue
        if facet_by not in _split_by(_params(layer)):
            yield (number, f"facet_by: {facet_by} and {layer['name']} are two ways of splitting the plot into panels, and only "
                           f"{layer['name']} is used: facet_by is lost without a word",
                   f"keep one: take facet_by out, or take {layer['name']} out; to split by {facet_by} and another column, write both in {layer['name']}")


def lost_facet_by_of(plot: dict) -> Iterator[Tuple[int, str, str]]:
    """`lost_facet_by` for a plot entry: `facet_by` is written in the entry or in its `mapping`."""
    mapping = plot.get("mapping")
    of_mapping = mapping.get("facet_by") if isinstance(mapping, dict) else None
    yield from lost_facet_by(plot.get("facet_by") or of_mapping, plot.get("layers") if isinstance(plot.get("layers"), list) else [])
