"""Names that a scale is given (labels of a legend or axis, colours of a legend) and the values of the data (D-0278 point 3; items 610, 675).

A scale that takes `labels` or colour `values` as a mapping `{value: text or colour}` ignores a name that no value has, and says neither. A right figure can hold
such names (a list written for the data of every month), so two things are read from a built plot, for two readers:

- `near_misses`: a name that is ALMOST a value of the data that got no name (`utils.value_variants.near_miss`). Told to everybody (HOME, the export).
- `name_comparison`: the full comparison, names that fit no value and values without a name. For the recipe maker (BLUEPRINT) only.

Nothing is changed in the plot. The values are those of the table the plot is drawn from. A column of numbers or dates is not compared.
"""
from utils.component_names import scale_aesthetic
from utils.scale_labels import yaml_written
from utils.value_variants import near_miss

SHOWN = 8   # pairs or names written in one message
LABELS, COLOURS = "labels", "values"   # the parameter of a scale that holds names
COLOUR_LOOKS = ("fill", "color")

# @deps
# provides: function:near_misses, function:name_comparison, function:gives_names, function:scale_values
# consumes: libs/utils/src/utils/component_names.py, libs/utils/src/utils/scale_labels.py, libs/utils/src/utils/value_variants.py
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/tests/test_label_pairing.py
# @end_deps


def _columns(aesthetic: str, mapping: dict, steps) -> list:
    """The columns mapped to this aesthetic, by the plot and by the layers that write their own mapping."""
    keys = ("color", "colour") if aesthetic == "color" else (aesthetic,)
    found = [mapping.get(k) for k in keys]
    for step in steps:
        own = step.params.get("mapping")
        if isinstance(own, dict):
            found.extend(own.get(k) for k in keys)
    return [c for c in dict.fromkeys(f for f in found if isinstance(f, str))]


def _values(df, columns: list) -> list:
    """The values of the columns that a discrete scale shows, without the missing ones. A column of numbers or dates gets no such scale here."""
    values: list = []
    for column in columns:
        if column not in df.columns or df[column].dtype.kind in "iufcmM":
            return []
        values.extend(v for v in df[column].dropna().unique().tolist() if v not in values)
    return sorted(values, key=str)


def scale_values(df, mapping: dict, aesthetic: str) -> list:
    """The values of the data that the discrete scale of `aesthetic` shows, sorted as plotnine sorts text; empty for numbers and dates."""
    return _values(df, _columns(aesthetic, mapping, []))


def _kind(value) -> str:
    return "true or false" if isinstance(value, bool) else "text" if isinstance(value, str) else "a number"


def _written(value) -> str:
    """A value or a name as a recipe writes it: text in quotes, true/false and numbers bare."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if not isinstance(value, str):
        return str(value)
    return repr(value) if value.isprintable() else yaml_written(value)   # a line break is read by YAML in double quotes only


def _hint(name, values: list) -> str:
    """The unused name, and why it is unused when a value looks the same: other capitals or spaces, or another kind of value (text, number, true/false)."""
    shown = _written(name)
    same = [v for v in values if str(v).casefold() == str(name).casefold() or (isinstance(v, str) and isinstance(name, str) and near_miss(name, v))]
    if not same:
        return shown
    value = same[0]
    if _kind(value) == _kind(name):
        return f"{shown} (the data writes {_written(value)})"
    exact = isinstance(value, (bool, str)) or float(value) == value   # an exact decimal such as 0.1 equals no number a recipe can write
    way = f"write it {_written(value)}" if exact else "turn the column into text in a step of the recipe"
    return f"{shown} (it is {_kind(name)} and the data hold {_kind(value)}: {way})"


def _list_of(items: list) -> str:
    more = f" and {len(items) - SHOWN} more" if len(items) > SHOWN else ""
    return ", ".join(items[:SHOWN]) + more


def _named(df, mapping: dict, steps):
    """For each scale that acts and gives names: `(step, aesthetic, parameter, names, values, shown, unknown, bare)`. `values`: of the data; `shown`: those the
    scale shows; `unknown`: names that no value has; `bare`: shown values without a name. `values` is None when the column is there and the table holds none."""
    scales = {}
    for step in steps:
        aesthetic = scale_aesthetic(step.name)
        if aesthetic:
            scales[aesthetic] = step   # plotnine keeps the last scale of an aesthetic
    for aesthetic, step in scales.items():
        for parameter in (LABELS, COLOURS) if aesthetic in COLOUR_LOOKS else (LABELS,):
            names = step.params.get(parameter)
            if not isinstance(names, dict) or not names:
                continue
            columns = _columns(aesthetic, mapping, steps)
            values = _values(df, columns)
            if not values:
                if columns and all(c in df.columns and df[c].isna().all() for c in columns):
                    yield step, aesthetic, parameter, names, None, [], [], []
                continue
            limits, breaks = step.params.get("limits"), step.params.get("breaks")
            shown = list(limits) if isinstance(limits, (list, tuple)) else values
            if parameter == LABELS and isinstance(breaks, (list, tuple)):   # breaks take a value out of the legend, not its colour
                shown = [v for v in shown if v in breaks]
            unknown = [name for name in names if name not in values and name not in shown]
            bare = [v for v in shown if v not in names]
            yield step, aesthetic, parameter, names, values, shown, unknown, bare


def near_misses(df, mapping: dict, steps) -> list:
    """`(step, aesthetic, parameter, name, value)` for each name that no value has and that is almost a value of the data that got no name of its own.
    A value that has its name is not reported, so a list that writes one name in two ways says nothing when the data hold one of them."""
    return [(step, aesthetic, parameter, name, value)
            for step, aesthetic, parameter, _names, _values_, _shown, unknown, bare in _named(df, mapping, steps)
            for name in unknown for value in bare if isinstance(name, str) and isinstance(value, str) and near_miss(name, value)]


def near_miss_sentence(parameter: str, name: str, value: str) -> str:
    what, unused = ("a label", "the label") if parameter == LABELS else ("a colour", "that colour")
    return f"the recipe gives {what} for {_written(name)} but the data writes {_written(value)}: {unused} is not used."


def name_comparison(df, mapping: dict, steps) -> list:
    """`(step, sentence)` for each scale whose names and the values of the data differ, or were not compared because the table holds no value."""
    found = []
    for step, aesthetic, parameter, names, values, shown, unknown, bare in _named(df, mapping, steps):
        subject = f"the {'labels' if parameter == LABELS else 'colours'} of the {aesthetic} scale"
        if values is None:
            found.append((step, f"{subject} are given by name and were not compared with the data: the table holds no value to compare."))
            continue
        if not unknown and not bare:
            continue
        unused = "label" if parameter == LABELS else "colour"
        parts = []
        if unknown:
            parts.append(f"no value of the data has the name {_list_of([_hint(name, values) for name in unknown])}, so that {unused} is not used")
        if bare:
            without = ("these values have no label and are written as they are" if parameter == LABELS
                       else "these values have no colour and are drawn in the colour of a missing value")
            parts.append(f"{without}: {_list_of([_written(v) for v in bare])}")
        pairs = [f"{_written(v)} -> {str(names[v])!r}" if v in names else f"{_written(v)} -> (no {unused})" for v in shown]
        found.append((step, f"{subject} do not pair with the data: {'; '.join(parts)}. Pairing now: {_list_of(pairs)}."))
    return found


def gives_names(layers) -> list:
    """The names of the scale layers (of a recipe, `{name, params}`) that give labels or colours by name: what needs the data to be compared."""
    found = []
    for layer in layers or []:
        if not isinstance(layer, dict) or not isinstance(layer.get("params"), dict):
            continue
        name = str(layer.get("name"))
        aesthetic = scale_aesthetic(name)
        parameters = (LABELS, COLOURS) if aesthetic in COLOUR_LOOKS else (LABELS,)
        if aesthetic and any(isinstance(layer["params"].get(p), dict) and layer["params"][p] for p in parameters):
            found.append(name)
    return found
