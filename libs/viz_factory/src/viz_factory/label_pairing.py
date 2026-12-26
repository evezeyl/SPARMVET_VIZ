"""The pairing of labels given by name with the values of the data (D-0278 point 3).

A scale that takes `labels` as a mapping `{value: text}` ignores a name that no value has (a wrong capital, a typing error) and writes a value
that has no label as it is, and says neither. This module reads the scales of a built plot and returns, for each, what does not pair, so that the
factory can tell the author. It changes nothing in the plot. It looks at the values of the table the plot is drawn from.
"""
from utils.component_names import scale_aesthetic
from utils.scale_labels import yaml_written

SHOWN = 8   # pairs or names written in one message

# @deps
# provides: function:unpaired_labels, function:scale_values
# consumes: libs/utils/src/utils/component_names.py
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
    """The unused name, and why it is unused when a value looks the same: other capitals, or another kind of value (text, number, true/false)."""
    shown = _written(name)
    same = [v for v in values if str(v).casefold() == str(name).casefold()]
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


def unpaired_labels(df, mapping: dict, steps) -> list:
    """For each aesthetic whose last scale with `labels` gives them by name, and where names and values differ:
    `(step, aesthetic, sentence, unknown names, values without a label)`."""
    scales = {}
    for step in steps:
        aesthetic = scale_aesthetic(step.name)
        if aesthetic:
            scales[aesthetic] = step   # plotnine keeps the last scale of an aesthetic
    found = []
    for aesthetic, step in scales.items():
        labels = step.params.get("labels")
        if not isinstance(labels, dict) or not labels:
            continue
        values = _values(df, _columns(aesthetic, mapping, steps))
        if not values:
            continue
        limits, breaks = step.params.get("limits"), step.params.get("breaks")
        shown = list(limits) if isinstance(limits, (list, tuple)) else values
        if isinstance(breaks, (list, tuple)):
            shown = [v for v in shown if v in breaks]
        unknown = [name for name in labels if name not in values and name not in shown]
        bare = [v for v in shown if v not in labels]
        if not unknown and not bare:
            continue
        parts = []
        if unknown:
            parts.append(f"no value of the data has the name {_list_of([_hint(name, values) for name in unknown])}, so that label is not used")
        if bare:
            parts.append(f"these values have no label and are written as they are: {_list_of([_written(v) for v in bare])}")
        pairs = [f"{_written(v)} -> {str(labels[v])!r}" if v in labels else f"{_written(v)} -> (no label)" for v in shown]
        sentence = f"the labels of the {'colour' if aesthetic == 'color' else aesthetic} scale do not pair with the data: {'; '.join(parts)}. Pairing now: {_list_of(pairs)}."
        found.append((step, aesthetic, sentence, [str(n) for n in unknown], [str(v) for v in bare]))
    return found
