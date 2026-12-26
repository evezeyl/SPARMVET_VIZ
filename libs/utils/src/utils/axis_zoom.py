"""A zoom that would show another part of an axis than its numbers say, or an axis without numbers, is refused (FOR_EVE item 573, Eve 2026-12-25).

Measured 2026-12-25 with plotnine 0.15.4 (table in `.claude/design/current_limits.md`): `plotnine_coord_trans` with `xlim` or `ylim` is right on a plain axis
only, and a zoom whose two ends run against the direction of the axis draws no numbers. One rule and one wording for the recipe check and the drawing. The drawing
reads the direction and the transformation from the scale that plotnine built; the recipe check has no plot and reads them from the layers that make a position
scale (a scale and `plotnine_lims`). All words are PROVISIONAL.
"""
# @deps
# provides: function:zoom_refusals
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/viz_factory/src/viz_factory/viz_factory.py
# @end_deps
import datetime as dt
from typing import Optional, Sequence

from utils.component_names import is_family, plotnine_name_of, scale_aesthetic

_OWN_SCALES = ("log10", "sqrt", "reverse")   # a scale of its own name; every other transformation is written as `trans:`


def _number(end) -> bool:
    """A number or a date: what has an order along an axis."""
    return isinstance(end, (int, float, dt.date)) and not isinstance(end, bool)


def _ordered(low, high) -> bool:
    """Two ends that can be compared: two numbers, two days or two times."""
    return (isinstance(low, (int, float)) and isinstance(high, (int, float))) or type(low) is type(high)


def _named(layers: Sequence) -> list:
    return [(place, plotnine_name_of(one["name"]), one["name"], one["params"] if isinstance(one.get("params"), dict) else {})
            for place, one in enumerate(layers) if isinstance(one, dict) and isinstance(one.get("name"), str)]


def _transformation(layers: list, axis: str) -> Optional[str]:
    """The transformation of the last position scale of `axis` that the layers make; None for a plain one."""
    scales = [(plain, params) for _, plain, name, params in layers
              if scale_aesthetic(name) == axis or (plain == "lims" and isinstance(params.get(axis), (list, tuple)))]
    if not scales:
        return None
    plain, params = scales[-1]
    if plain == "lims":   # plotnine_lims makes a new scale: reversed when the first end is the higher one, plain otherwise
        ends = params[axis]
        both = len(ends) == 2 and all(_number(end) for end in ends) and _ordered(*ends)
        return "reverse" if both and ends[0] > ends[1] else None
    kind = plain.split("_", 2)[-1]
    if kind in _OWN_SCALES:
        return kind
    trans = params.get("trans")
    return None if trans in (None, "identity") else str(trans)


def _scale_form(axis: str, trans: str) -> str:
    return f"plotnine_scale_{axis}_{trans}" if trans in _OWN_SCALES else f"modif_scale_{axis}_continuous with trans: {trans}"


def zoom_refusals(layers: Sequence, built: Optional[dict] = None) -> list:
    """(place of the coordinate in `layers`, the parameter, what is wrong, what to write) for each zoom of the coordinate that the plot keeps (the last one).

    `built` is {axis: transformation, None for a plain axis} as read from the scales of the plot; an axis it does not hold is judged from the layers."""
    named = _named(layers)
    coords = [(place, plain, name, params) for place, plain, name, params in named if is_family(name, "coord")]
    if not coords:
        return []
    place, plain, name, params = coords[-1]
    found = []
    for axis in ("x", "y"):
        key = f"{axis}lim"
        ends = params.get(key)
        if not (isinstance(ends, (list, tuple)) and len(ends) == 2 and any(_number(end) for end in ends)):
            continue
        own = params.get(axis) if plain == "coord_trans" and params.get(axis) not in (None, "identity") else None
        scale = built[axis] if built and axis in built else _transformation(named, axis)
        if plain == "coord_trans" and (own or scale):
            why = f"{name} transforms the axis" if own else "the scale of the axis is transformed"
            what = f"the zoom shows another part of the {axis} axis than the numbers say: {why}, and plotnine cannot zoom there"
            if own:
                turned = f", with {key} from the high end to the low end" if own == "reverse" else ""
                fix = (f"write the transformation on the scale ({_scale_form(axis, str(own))}) in the place of {axis}: {own}, and the zoom in "
                       f"plotnine_coord_cartesian{turned}")
            else:
                fix = f"write the zoom in plotnine_coord_cartesian in the place of {name}"
            found.append((place, key, what, fix))
            continue
        # plotnine stops there with a technical error: the drawing says it in plain words, in the place of that plot only
        if built is not None and scale and any(end is None for end in ends):
            what = f"{key} {['null' if end is None else end for end in ends]} has a free end, and the {axis} axis is transformed: plotnine cannot zoom there".replace("'", "")
            found.append((place, key, what, f"write both ends of {key}" + (", from the high end to the low end" if scale == "reverse" else "")))
            continue
        if not all(_number(end) for end in ends) or not _ordered(*ends) or ends[0] == ends[1] or (ends[0] > ends[1]) == (scale == "reverse"):
            continue
        way = "from the high end to the low end" if scale == "reverse" else "from the low end to the high end"
        fix = f"write {key}: [{ends[1]}, {ends[0]}]"
        if scale != "reverse":
            fix += f" (to turn the axis round, add plotnine_scale_{axis}_reverse to the plot and keep these numbers)"
        found.append((place, key, f"{key} {list(ends)} on an axis that runs {way} gives an axis without numbers", fix))
    return found
