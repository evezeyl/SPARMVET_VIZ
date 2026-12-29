"""The parts of the forms of BLUEPRINT that are not one box per key of an element (without Shiny; design BLUEPRINT.md section 2.2): the source of a table, what an added
line means (`completion`), the engine of its tier 1, the columns a join reads and the display names, the fields of a table, the mapping, the layers and the Gallery axes of a plot.

A `Part` is one group of boxes with one Save. A `Row` is one box and the path of the recipe it writes. A Save reads only the boxes the user changed and writes them as ONE
change (one undo). A section that the recipe does not have yet (`info`, `entity`, `plot_defaults`, `completion`, ...) is made by the first value written into it.
What a key allows comes from the recipe specification and the registries (`utils.recipe_forms`); nothing here judges a value (the check does).

# @deps
# provides: class:FormParts, class:Part, class:Row, const:REMOVE, const:KEYS_WITH_A_PART, function:element_value
# consumes: app/blueprint/form_text.py, app/blueprint/open_forms.py (CHANGED_MEANWHILE), libs/utils/src/utils/recipe_forms.py, libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/recipe_edit.py, libs/utils/src/utils/recipe_check.py (spec)
# consumed_by: app/blueprint/screen_model.py, app/blueprint/form_panels.py, app/tests/test_blueprint_form_parts.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 2.2, 2.5)
# @end_deps
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.blueprint.form_text import NOT_SET, Control, element_control, param_control, param_value, parse_lines, parse_list, untouched
from app.blueprint.preview_service import Place, Preview
from utils import recipe_tiers
from utils.recipe_check import spec
from utils.recipe_edit import AddKey, Compound, EditRefused, InsertItem, MoveItem, RemoveItem, RemoveKey, SetValue, same_recipe
from utils.recipe_forms import choices, form_of, layer_form
from utils.step_words import Known

REMOVE = object()           # the key is taken away (or stays absent)

# the keys of an element that have a part (or a view of their own), so the list of single boxes does not show them
KEYS_WITH_A_PART = frozenset({"source", "completion", "mapping", "layers", "taxonomy", "labels", "input_fields", "tier1", "tier2", "tier3", "steps", "plots",
                              "info", "entity", "data_schemas", "additional_datasets_schemas", "metadata_schema", "joins", "analysis_groups", "plot_defaults"})
# keys of a field that only one type takes are shown for that type, or when the field holds one (so that it can be removed)
FIELD_ORDER = ("type", "is_entity_id", "original_name", "null_values", "strip", "categories", "format", "time_unit", "time_zone", "precision", "scale")


class BadValue(ValueError):
    """A box holds text that the key cannot take; nothing is written."""


@dataclass(frozen=True)
class Row:
    """One box: its `name` in the part, the label, the path it writes, the control (None: the value is shown as text), `value` turns what the box holds into the value to
    write (`REMOVE`: take the key away). `remove`: the row offers to take its key away."""
    name: str
    label: str
    path: Tuple[Any, ...]
    control: Optional[Control]
    value: Callable[[Any], Any]
    help: str = ""
    text: str = ""
    problems: Tuple[str, ...] = ()
    remove: bool = False


@dataclass(frozen=True)
class Part:
    """A group of boxes with one Save. `add`: what can be added to it ("mapping"), or ""."""
    ident: str
    title: str
    rows: Tuple[Row, ...]
    note: str = ""
    add: str = ""
    add_choices: Optional[Mapping[str, Sequence[str]]] = None

    def written(self) -> List[Tuple[Any, ...]]:
        """The places of the recipe the boxes and buttons of the part can write: what its form compares."""
        return [row.path for row in self.rows if row.control is not None or row.remove]


def element_value(kind: str, control: Control, got: Any, *, required: bool = False) -> Any:
    """The value a changed box of a key of an element stands for, by the kind of the key."""
    if control.multi:
        return list(got or ()) if (got or required) else REMOVE
    if control.read in ("list", "lines"):
        items = (parse_list if control.read == "list" else parse_lines)(str(got or ""))
        return items if (items or required) else REMOVE
    text = "" if got is None else got
    if text == "":
        return REMOVE
    if kind == "bool":
        return text if isinstance(text, bool) else str(text).strip().lower() == "true"
    if kind == "whole_number":
        try:
            return int(str(text).strip())
        except ValueError:
            raise BadValue(f"'{text}' is not a whole number.") from None
    return str(text)


def _at(raw: Any, path: Sequence[Any]) -> Any:
    value = raw
    for part in path:
        try:
            value = value[part]
        except (KeyError, IndexError, TypeError):
            return None
    return value


# The sections a form makes that no recipe element requires: one that lost its last key goes too (the check refuses `entity: {}` and no form removes it).
# `info` and `source` are required by their element and stay.
_GOES_WHEN_EMPTY = frozenset({"entity", "plot_defaults", "completion", "labels", "mapping", "taxonomy", "params"})


class Advice(str):
    """The text of a box problem that is only an advice of the check: the box draws it as a warning, never as an error."""


def problem_line(problem: Any, words: str) -> str:
    """`words` about the checker's `problem`, marked when it is an advice (severity A)."""
    return Advice(words) if problem.severity == "A" else words


def problem_texts(problems: Sequence[Any]) -> Tuple[str, ...]:
    return tuple(problem_line(p, p.text()) for p in problems)


class FormParts:
    """Mixed into `ScreenModel`. Uses its `raw`, `_at`, `_apply`, `catalogs`, `report_problems`, `columns_of_table`, `preview_service`, `_declared`."""

    # -- writing ---------------------------------------------------------------------------------------------------------------------------------------------
    def write_values(self, changes: Sequence[Tuple[Tuple[Any, ...], Any]], what: str, *, change_shared: bool = False):
        """Write several values as ONE change. A value equal to what is written is left; `REMOVE` takes a key away; a mapping that the path needs and the recipe does not
        have is made."""
        from app.blueprint.screen_model import Done
        sim = copy.deepcopy(self.raw())
        edits: List[Any] = []
        removed: List[Tuple[Any, ...]] = []
        for path, value in changes:
            parent = _at(sim, path[:-1]) if len(path) > 1 else sim
            present = isinstance(parent, dict) and path[-1] in parent
            if value is REMOVE:
                if present:
                    edits.append(RemoveKey(path))
                    del parent[path[-1]]
                    removed.append(path)
                continue
            if present:
                if not same_recipe(parent[path[-1]], value):
                    edits.append(SetValue(path, value))
                    parent[path[-1]] = copy.deepcopy(value)
                continue
            if isinstance(parent, dict):
                edits.append(AddKey(path[:-1], path[-1], value))
                parent[path[-1]] = copy.deepcopy(value)
                continue
            cut = len(path) - 2                                  # the deepest mapping that exists takes the missing part as one value
            while cut > 0 and not isinstance(_at(sim, path[:cut]), dict):
                cut -= 1
            holder = _at(sim, path[:cut]) if cut else sim
            nested = value
            for part in reversed(path[cut + 1:]):
                nested = {part: nested}
            if path[cut] in holder:                              # written but empty (`labels:`)
                edits.append(SetValue(path[:cut + 1], nested))
            else:
                edits.append(AddKey(path[:cut], path[cut], nested))
            holder[path[cut]] = copy.deepcopy(nested)
        for path in removed:                                      # after all changes: one of them may have put a key in the section
            section = path[:-1]
            while section and section[-1] in _GOES_WHEN_EMPTY and _at(sim, section) == {}:
                edits.append(RemoveKey(section))
                del (_at(sim, section[:-1]) if section[:-1] else sim)[section[-1]]
                section = section[:-1]
        if not edits:
            return Done("Nothing changed.")
        return self._apply(edits[0] if len(edits) == 1 else Compound(tuple(edits), what), what, change_shared)

    def save_part(self, part: Part, got: Mapping[str, Any], *, change_shared: bool = False):
        """Write the boxes of a part that the user changed, as one change. `got`: {row name: what the box holds}; a box that is not there is left."""
        from app.blueprint.screen_model import Refused
        changes: List[Tuple[Tuple[Any, ...], Any]] = []
        for row in part.rows:
            if row.control is None or row.name not in got or untouched(row.control, got[row.name]):
                continue
            try:
                changes.append((row.path, row.value(got[row.name])))
            except BadValue as error:
                return Refused(f"{row.label}: {error} Nothing was changed.")
        return self.write_values(changes, f"Change {part.title[0].lower() + part.title[1:]}", change_shared=change_shared)

    def remove_key_at(self, path: Tuple[Any, ...], what: str, *, change_shared: bool = False):
        return self.write_values([(path, REMOVE)], what, change_shared=change_shared)

    # -- the parts of the chosen element ---------------------------------------------------------------------------------------------------------------------
    def parts(self, sel: Any, *, layer: Optional[int] = None) -> List[Part]:
        """The groups of boxes of the chosen element beside its single keys. `layer`: the layer whose arguments are shown."""
        raw = self.raw()
        if not isinstance(raw, dict) or sel.element is None:
            return []
        if sel.element == "schema":
            return self._table_parts(raw, sel)
        if sel.element == "join":
            return self._join_parts(raw, sel)
        if sel.element == "plot":
            return self._plot_parts(raw, sel, layer)
        if sel.element == "plot_defaults":
            found = self._layer_part(raw, sel, layer, Known((), False))
            return [found] if found else []
        return []

    def _element_rows(self, raw: dict, path: Tuple[Any, ...], element: str, *, prefix: str, keys: Optional[Sequence[str]] = None) -> List[Row]:
        """One row per key of `element` written at `path`."""
        form = form_of(element, _at(raw, path), recipe=raw, catalogs=self.catalogs, path=".".join(map(str, path)), problems=self.report_problems())
        required = set(spec()["elements"][element]["required"])
        rows = []
        for f in form.fields:
            if keys is not None and f.key not in keys:
                continue
            options = f.choices or (choices(f.choices_from, raw, self.catalogs) if f.choices_from else None) or ()
            control = element_control(f.kind, f.value, options)
            rows.append(Row(prefix + f.key, f.key, path + (f.key,), control,
                            lambda got, kind=f.kind, c=control, need=f.key in required: element_value(kind, c, got, required=need),
                            help=f.help, text="" if control is not None else "kept as written. Change it in the recipe text.", problems=problem_texts(f.problems)))
        return rows

    def _engine_part(self, raw: dict, sel: Any) -> Part:
        rows = self._element_rows(raw, sel.path + ("tier1",), "tier", prefix="tier1.", keys=("data_engine",))
        return Part("engine", f"Engine of tier 1 of {sel.ident}", tuple(rows))

    def _table_parts(self, raw: dict, sel: Any) -> List[Part]:
        parts = [Part("source", f"How the file of table {sel.ident} is read", tuple(self._element_rows(raw, sel.path + ("source",), "source", prefix="source.")))]
        if sel.path[0] in ("data_schemas", recipe_tiers.METADATA_SCHEMA):
            block = _at(raw, sel.path + ("completion",))
            block = block if isinstance(block, dict) else {}
            declared = spec()["completion"]
            rows = []
            for key in declared["keys"]:
                control = element_control("long_text" if key == "meaning" else "text", block.get(key))
                rows.append(Row(f"completion.{key}", key, sel.path + ("completion", key), control,
                                lambda got, c=control: element_value("text", c, got),
                                help=("The name of the yes/no column that is true on a line the app adds." if key == "marker"
                                      else "What such a line means for this table, in your words."),
                                text="" if control is not None else "kept as written. Change it in the recipe text."))
            parts.append(Part("completion", f"What an added line means in table {sel.ident}", tuple(rows),
                              note=f"A table with an entity id needs both. A first marker: {sel.ident}_{declared['marker_suffix']}. A first meaning: {declared['starting_meaning']}"))
        parts.append(self._engine_part(raw, sel))
        return parts

    def _join_parts(self, raw: dict, sel: Any) -> List[Part]:
        held = _at(raw, sel.path + ("from",))
        held = [str(t) for t in held] if isinstance(held, list) else []
        tables = [t for t in (choices("recipe.tables", raw, self.catalogs) or ()) if t != sel.ident]
        labels = {t: t for t in held} | {t: t for t in tables}
        control = Control("selectize", tuple(held), "choice", labels, True)
        row = Row("from", "from: the tables this one reads, the first is the base", sel.path + ("from",), control,
                  lambda got: element_value("text", control, got, required=True), help="The order is the order you choose them in.")
        out = [Part("from", f"Tables of join {sel.ident}", (row,))]
        out.append(self._engine_part(raw, sel))
        return out

    # -- a plot ----------------------------------------------------------------------------------------------------------------------------------------------
    def columns_of_place(self, raw: dict, name: str) -> Known:
        """The columns of what a plot draws from: a table, a joined table or a named place."""
        index = recipe_tiers.named_place_index(raw)
        if name not in index:
            return self.columns_of_table(name) if name else Known((), False)
        tier = index[name][0]
        shown = self.preview_service.preview(Place(name, int(tier[-1]), None))
        if isinstance(shown, Preview):
            return Known(tuple(column for column, _ in shown.columns), True)
        return self._declared().columns_before(f"T{tier[-1]}:{name}", len(recipe_tiers.place_steps(raw, name))) or Known((), False)

    def is_gallery_recipe(self, raw: dict) -> bool:
        """A recipe that already carries something only a Gallery example has: axes on a plot, or the date or source of a submission on its info card."""
        info = raw.get("info")
        if isinstance(info, dict) and ("submission_date" in info or "source_url" in info):
            return True
        return any(isinstance(plot, dict) and "taxonomy" in plot for _, plot in recipe_tiers.plot_entries(raw).items())

    def _plot_parts(self, raw: dict, sel: Any, layer: Optional[int]) -> List[Part]:
        columns = self.columns_of_place(raw, str(_at(raw, sel.path + ("from",)) or ""))
        mapping = _at(raw, sel.path + ("mapping",))
        mapping = mapping if isinstance(mapping, dict) else {}
        rows = []
        for aesthetic, value in mapping.items():
            control = param_control("column_selector", False, value, (), columns.names, complete=columns.complete)
            rows.append(Row(f"map.{aesthetic}", str(aesthetic), sel.path + ("mapping", aesthetic), control,
                            lambda got, c=control: (lambda v: REMOVE if v is None else v)(param_value(c, "column_selector", False, got)), remove=True))
        used = set(mapping)
        out = [Part("mapping", f"What is drawn by what in plot {sel.ident}", tuple(rows), add="mapping",
                    add_choices={"aesthetic": [a for a in (self.catalogs.get("aesthetics") or ()) if a not in used], "column": list(columns.names)},
                    note="" if columns.complete else "The app cannot know all the columns here; a column can be typed.")]
        found = self._layer_part(raw, sel, layer, columns)
        if found:
            out.append(found)
        if self.is_gallery_recipe(raw):
            held = _at(raw, sel.path + ("taxonomy",))
            held = held if isinstance(held, dict) else {}
            axis_rows = []
            for axis, terms in choices("gallery.terms", raw, self.catalogs) or ():
                control = element_control("choice", held.get(axis), terms)
                axis_rows.append(Row(f"axis.{axis}", axis, sel.path + ("taxonomy", axis), control, lambda got, c=control: element_value("choice", c, got),
                                     text="" if control is not None else "kept as written. Change it in the recipe text."))
            out.append(Part("taxonomy", f"Gallery axes of plot {sel.ident}", tuple(axis_rows)))
        return out

    def layers_of(self, sel: Any) -> List[dict]:
        held = _at(self.raw(), sel.path + ("layers",))
        return held if isinstance(held, list) else []

    def component_names(self) -> Tuple[str, ...]:
        return tuple(sorted(self.catalogs.get("components") or ()))

    def _layer_part(self, raw: dict, sel: Any, layer: Optional[int], columns: Known) -> Optional[Part]:
        layers = self.layers_of(sel)
        if layer is None or not 0 <= layer < len(layers):
            return None
        held = layers[layer] if isinstance(layers[layer], dict) else {}
        name = str(held.get("name", ""))
        base = sel.path + ("layers", layer)
        title = f"Arguments of layer {layer + 1} ({name})"
        if name not in (self.catalogs.get("component_schemas") or {}):
            return Part("layer", title, (), note="The app does not know this component; change the layer in the recipe text.")
        form = layer_form(name, held, catalogs=self.catalogs, path=".".join(map(str, base)), problems=self.report_problems())
        rows = []
        for f in form.fields:
            control = param_control(f.widget, f.multi, f.value, f.choices or (), columns.names if f.widget == "column_selector" else (), complete=columns.complete)
            problems = problem_texts(f.problems)
            if f.widget == "number" and isinstance(f.value, (str, bool)):
                problems += (f"{f.value!r} is not a number: {f.key} of {name} takes a number (written as text it stays text).",)
            rows.append(Row(f"arg.{f.key}", f.label + (" (required)" if f.required else ""), base + ("params", f.key), control,
                            lambda got, c=control, w=f.widget, m=f.multi: (lambda v: REMOVE if v is None else v)(param_value(c, w, m, got)),
                            help=f.help, problems=problems))
        comment = element_control("long_text", held.get("comment"))
        if comment is not None:
            rows.append(Row("layer.comment", "comment", base + ("comment",), comment, lambda got, c=comment: element_value("text", c, got)))
        note = "A box left as it is writes nothing; the plot library uses its own value."
        if form.extra_keys:
            note += f" Written here and not an argument of this component: {', '.join(form.extra_keys)}."
        return Part("layer", title, tuple(rows), note=note)

    # -- layers: add, order, remove --------------------------------------------------------------------------------------------------------------------------
    def add_layer(self, sel: Any, name: str, *, change_shared: bool = False):
        from app.blueprint.screen_model import Refused
        if name not in self.component_names():
            return Refused("Choose a component. Nothing was changed.")
        if self.gone(sel):
            return Refused(CHANGED_MEANWHILE)
        base = sel.path + ("layers",)
        what = f"Add the layer {name} to {sel.label[0].lower() + sel.label[1:]}"
        held = _at(self.raw(), base)
        if isinstance(held, list):
            return self._apply(InsertItem(base, len(held), {"name": name}), what, change_shared)
        return self.write_values([(base, [{"name": name}])], what, change_shared=change_shared)

    def remove_layer(self, sel: Any, index: int, *, change_shared: bool = False):
        from app.blueprint.screen_model import Refused
        if not 0 <= index < len(self.layers_of(sel)):
            return Refused("There is no such layer. Nothing was changed.")
        return self._apply(RemoveItem(sel.path + ("layers",), index), f"Remove layer {index + 1} of {sel.label[0].lower() + sel.label[1:]}", change_shared)

    def move_layer(self, sel: Any, index: int, to: int, *, change_shared: bool = False):
        from app.blueprint.screen_model import Done
        if not (0 <= index < len(self.layers_of(sel)) and 0 <= to < len(self.layers_of(sel))):
            return Done("Nothing to move.")
        return self._apply(MoveItem(sel.path + ("layers",), index, to), f"Move layer {index + 1} of {sel.label[0].lower() + sel.label[1:]} to place {to + 1}", change_shared)

    # -- an entry of a mapping -------------------------------------------------------------------------------------------------------------------------------
    def add_entry(self, sel: Any, kind: str, key: str, value: str, *, change_shared: bool = False):
        """Add `key: value` to a mapping of a part (`kind` "mapping": the mapping of a plot)."""
        from app.blueprint.screen_model import Refused
        key, value = str(key or "").strip(), str(value or "").strip()
        if not key or not value:
            return Refused("Choose both boxes. Nothing was changed.")
        if self.gone(sel):
            return Refused(CHANGED_MEANWHILE)
        path = sel.path + (kind, key)
        if _at(self.raw(), path) is not None:
            return Refused(f"{key} is written already; change its box. Nothing was changed.")
        return self.write_values([(path, value)], f"Add {key} to {sel.label[0].lower() + sel.label[1:]}", change_shared=change_shared)

    # -- the fields of a table -------------------------------------------------------------------------------------------------------------------------------
    def field_part(self, sel: Any, name: str) -> Optional[Part]:
        """Every key the field `name` of a table may hold; a key that only another type takes is left out unless the field holds it."""
        raw = self.raw()
        path = sel.path + ("input_fields", name)
        held = _at(raw, path)
        if not isinstance(held, dict):
            return None
        form = form_of("field", held, recipe=raw, catalogs=self.catalogs, path=".".join(map(str, path)), problems=self.report_problems())
        shown = [f.key for f in form.fields if f.applies_to is None or f.present or held.get("type") in f.applies_to]
        rows = self._element_rows(raw, path, "field", prefix="field.", keys=shown)
        rows.sort(key=lambda r: FIELD_ORDER.index(r.path[-1]) if r.path[-1] in FIELD_ORDER else len(FIELD_ORDER))
        return Part(f"field:{name}", f"Field {name} of table {sel.ident}", tuple(rows),
                    note="is_entity_id says that this column identifies the entity (for example the sample): the app uses it to match the tables.")

    def add_field(self, sel: Any, name: str, type_name: str, *, change_shared: bool = False):
        from app.blueprint.screen_model import Refused
        name = str(name or "").strip()
        if not name:
            return Refused("Write the name of the column. Nothing was changed.")
        if type_name not in self.type_names():
            return Refused("Choose the type of the column (the app does not guess it). Nothing was changed.")
        if self.gone(sel):
            return Refused(CHANGED_MEANWHILE)
        fields = _at(self.raw(), sel.path + ("input_fields",))
        if isinstance(fields, dict) and name in fields:
            return Refused(f"The table {sel.ident} has a field {name} already. Nothing was changed.")
        return self.write_values([(sel.path + ("input_fields", name), {"type": type_name})], f"Add the field {name} to table {sel.ident}", change_shared=change_shared)
