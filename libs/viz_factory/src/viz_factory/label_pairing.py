"""The pairing of labels given by name with the values of the data (D-0278 point 3).

A scale that takes `labels` as a mapping `{value: text}` ignores a name that no value has (a wrong capital, a typing error) and writes a value
that has no label as it is, and says neither. This module reads the scales of a built plot and returns, for each, what does not pair, so that the
factory can tell the author. It changes nothing in the plot. It looks at the values of the table the plot is drawn from.
"""
from utils.component_names import scale_aesthetic

SHOWN = 8   # pairs or names written in one message

# @deps
# provides: function:unpaired_labels
# consumes: libs/utils/src/utils/component_names.py
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/tests/test_label_pairing.py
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
            hints = []
            for name in unknown:
                same = [v for v in values if str(v).casefold() == str(name).casefold()]
                hints.append(f"{str(name)!r}" + (f" (the data writes {str(same[0])!r})" if same else ""))
            parts.append(f"no value of the data has the name {_list_of(hints)}, so that label is not used")
        if bare:
            parts.append(f"these values have no label and are written as they are: {_list_of([repr(str(v)) for v in bare])}")
        pairs = [f"{str(v)!r} -> {str(labels[v])!r}" if v in labels else f"{str(v)!r} -> (no label)" for v in shown]
        sentence = f"the labels of the {aesthetic} scale do not pair with the data: {'; '.join(parts)}. Pairing now: {_list_of(pairs)}."
        found.append((step, aesthetic, sentence, [str(n) for n in unknown], [str(v) for v in bare]))
    return found
