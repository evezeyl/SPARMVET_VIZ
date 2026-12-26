"""Names that a scale is given (labels of a legend or axis, colours of a legend) and the values of the data (D-0278 point 3; items 610, 675).

A scale that takes `labels` or colour `values` as a mapping `{value: text or colour}` ignores a name that no value has, and says neither. A right figure can hold
such names (a list written for the data of every month), so two things are read from a built plot, for two readers:

- `near_misses`: a name that is ALMOST a value of the data that got no name (`utils.value_variants.near_miss`), or the same written text in another kind
  (`"1"` for 1, `"True"` for true; PROVISIONAL). Told to everybody (HOME, the export).
- `name_comparison`: the full comparison, names that fit no value and values without a name. For the recipe maker (BLUEPRINT) only.

Nothing is changed in the plot. The values are those of the table the plot is drawn from. A column of numbers or dates is not compared.
"""
from utils.component_names import scale_aesthetic
from utils.scale_labels import yaml_written
from utils.value_variants import near_miss

SHOWN = 8   # pairs or names written in one message
LABELS, COLOURS = "labels", "values"   # the parameter of a scale that holds names
COLOUR_LOOKS = ("fill", "color")
# the looks that have no colour for a value left out: plotnine cannot draw it (the word of one mark, and a value to try with)
LOOK_WORDS = {"shape": ("shape", "o"), "linetype": ("line type", "solid"), "size": ("size", 1), "alpha": ("transparency", 1.0)}

# @deps
# provides: function:near_misses, function:gap_scales, function:used_looks, function:gap_words, constant:LOOK_WORDS, function:name_comparison, function:gives_names, function:scale_values
# consumes: libs/utils/src/utils/component_names.py, libs/utils/src/utils/scale_labels.py, libs/utils/src/utils/value_variants.py
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/tests/test_label_pairing.py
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
    same = [v for v in values if str(v).casefold() == str(name).casefold() or near_miss(str(name), str(v))]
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


def _almost(name, value) -> bool:
    """A name that reads as the value but is not it: other capitals or spaces, or the same text in another kind (one of the two is text). A number is held
    as it is written, so `"1"` is not almost 1.0."""
    if not (isinstance(name, str) or isinstance(value, str)):
        return False
    return (_kind(name) != _kind(value) and str(name) == str(value)) or near_miss(str(name), str(value))


def near_misses(df, mapping: dict, steps) -> list:
    """`(step, aesthetic, parameter, name, value)` for each name that no value has and that is almost a value of the data that got no name of its own.
    A value that has its name is not reported, so a list that writes one name in two ways says nothing when the data hold one of them."""
    return [(step, aesthetic, parameter, name, value)
            for step, aesthetic, parameter, _names, _values_, _shown, unknown, bare in _named(df, mapping, steps)
            for name in unknown for value in bare if _almost(name, value)]


def near_miss_sentence(parameter: str, name: str, value: str) -> str:
    what, unused = ("a label", "the label") if parameter == LABELS else ("a colour", "that colour")
    if _kind(name) != _kind(value):
        return f"the recipe gives {what} for {_hint(name, [value])}: {unused} is not used."
    return f"the recipe gives {what} for {_written(name)} but the data writes {_written(value)}: {unused} is not used."


def name_comparison(df, mapping: dict, steps) -> list:
    """`(step, sentence)` for each scale whose names and the values of the data differ, or were not compared because the table holds no value."""
    found = []
    for step, aesthetic, parameter, names, values, shown, unknown, bare in _named(df, mapping, steps):
        subject = f"the {'labels' if parameter == LABELS else 'colours'} of the {'colour' if aesthetic == 'color' else aesthetic} scale"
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


def _group_order(df, columns: list, present: list) -> list:
    """The groups in the order plotnine gives them their marks: the categories of an ordered or plain category column (every declared one, also one with no
    row), else the values of the data sorted as plotnine sorts them (text by character, False before True, numbers by size)."""
    if columns and all(c in df.columns and df[c].dtype == "category" for c in columns):
        return list(dict.fromkeys(v for c in columns for v in df[c].cat.categories))
    try:
        return sorted(present)
    except TypeError:
        return present


def gap_scales(df, mapping: dict, steps) -> list:
    """For each scale of `LOOK_WORDS` that writes its marks and acts: `(index, aesthetic, names, groups, bare, missing, empty)`. `names`: a mapping by
    value, or a list in the order of the groups; `groups`: in that order; `bare`: the groups with a row in the data and no mark; `missing`: the column holds
    missing values and the layer writes no `na_value`; `empty`: the groups with no row and no mark (a category the column declares, or a name in `limits`),
    which plotnine can fail on. Only scales with something left out."""
    acting = {}
    for index, step in enumerate(steps):
        aesthetic = scale_aesthetic(step.name)
        if aesthetic:
            acting[aesthetic] = (index, step)
    found = []
    for aesthetic, (index, step) in acting.items():
        names = step.params.get(COLOURS)
        if aesthetic not in LOOK_WORDS or not step.name.endswith("_manual") or not isinstance(names, (dict, list, tuple)) or not names:
            continue
        columns = _columns(aesthetic, mapping, steps)
        values = _values(df, columns)
        if not values:
            continue
        limits = step.params.get("limits")
        shown = list(limits) if isinstance(limits, (list, tuple)) else _group_order(df, columns, values)
        without = [v for v in shown if v not in names] if isinstance(names, dict) else shown[len(names):]
        bare = [v for v in without if v in values]   # a group with no row loses nothing
        missing = "na_value" not in step.params and any(df[c].isna().any() for c in columns)
        empty = [v for v in without if v not in values]
        if bare or missing or empty:
            found.append((index, aesthetic, names, shown, bare, missing, empty))
    return found


def _short_list_words(word: str, given: int, groups: list, bare: list, missing: bool, empty: list) -> tuple:
    what = []
    ways = []
    if bare or empty:
        many = word if given == 1 else f"{word[:-1]}ies" if word.endswith("y") else f"{word}s"
        what.append(f"gives {given} {many} as a list, and there are {len(groups)} groups, which take them in this order: {_list_of([_written(v) for v in groups])}{_no_row(empty)}")
        ways.append(f"write {len(groups)} under values in this layer, one for each group in that order, or give them by name")
    if missing:
        what.append("has no entry for a missing value (an empty cell of the data)")
        ways.append("give the missing values a mark with na_value in this layer, or take those rows out in a step of the recipe")
    return " and ".join(what), "; ".join(ways)


def _no_row(empty: list) -> str:
    """Says which of the groups no row holds: a reader who looks for them in the data does not find them."""
    if not empty:
        return ""
    return f" (no row holds {_list_of([_written(v) for v in empty])}; the column or the scale still lists {'it' if len(empty) == 1 else 'them'})"


def gap_words(aesthetic: str, names, groups: list, bare: list, missing: bool, empty: list = ()) -> tuple:
    """(what, fix) for a figure that is refused because values of the data have no mark under `values` of the scale. PROVISIONAL words."""
    word = LOOK_WORDS[aesthetic][0]
    if not isinstance(names, dict):
        said, fix = _short_list_words(word, len(names), groups, bare, missing, list(empty))
        return f"the {aesthetic} scale {said}. There is no default {word} for a group, so the figure cannot be drawn", fix
    unnamed = [_written(v) for v in [*bare, *empty]]
    left_out = unnamed + (["a missing value (an empty cell of the data)"] if missing else [])
    given = [_hint(name, groups) if name not in groups else _written(name) for name in names]
    what = (f"the {aesthetic} scale gives a {word} by name, and these values of the data have no entry: {_list_of(left_out)}{_no_row(list(empty))}. "
            f"The names the recipe gives: {_list_of(given)}. There is no default {word} for them, so the figure cannot be drawn")
    ways = []
    if unnamed:
        ways.append(f"add an entry under values in this layer for {_list_of(unnamed)}, written as the data writes it")
    if missing:
        ways.append("give the missing values a mark with na_value in this layer, or take those rows out in a step of the recipe")
    return what, "; ".join(ways)


_OUTLINE_LOOKS = ("size", "linetype")


def used_looks(layers, mapping: dict) -> set:
    """The looks of `LOOK_WORDS` that a layer of the built plot draws with: mapped to a column there, not set to a fixed value, and an aesthetic of its
    geom. A box plot draws no mapped shape (its outliers take `outlier_shape`); the size and line type of a filled shape show only when it has an outline."""
    used = set()
    for layer in layers:
        geom = layer.geom
        kind = type(geom).__name__
        mapped = {**(mapping if layer.inherit_aes else {}), **dict(layer.mapping or {})}
        aesthetics = set(geom.DEFAULT_AES) | set(geom.REQUIRED_AES)
        for look in LOOK_WORDS:
            if look not in mapped or look not in aesthetics or look in geom.aes_params or (look == "shape" and kind == "geom_boxplot"):
                continue
            if (look in _OUTLINE_LOOKS and "color" in geom.DEFAULT_AES and geom.DEFAULT_AES["color"] is None
                    and geom.aes_params.get("color") is None and not {"color", "colour"} & set(mapped)):
                continue
            used.add(look)
    return used
