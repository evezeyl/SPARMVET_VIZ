"""The boxes of BLUEPRINT's parts of a form (`form_model.FormParts`), and what a click on them does. Shiny only: which boxes there are and what they write is `form_model`.

The id of a box carries the chosen element and the part, so that a box of one element never keeps the text of another. A click that adds, orders or removes is one
button with a payload; a Save reads the boxes of one part and writes what changed as one change.

# @deps
# provides: class:FormPanels
# consumes: app/blueprint/field_mark.py, app/blueprint/help_view.py, app/blueprint/form_model.py, app/blueprint/form_text.py, app/blueprint/open_forms.py, app/blueprint/typed_values.py (the screen hands it in)
# consumed_by: app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 2.2, 2.5)
# @end_deps
"""
from __future__ import annotations

import hashlib
import itertools
import json
from typing import Any, Callable, List, Optional

from shiny import reactive, ui

from app.blueprint import words
from app.blueprint.field_mark import NEW_ENTRY, tagged
from app.blueprint.form_model import Advice
from app.blueprint.form_text import LIST_HELP, NOT_SET
from app.blueprint.help_view import help_parts
from app.blueprint.open_forms import CHANGED_MEANWHILE, Drawn, Held, content_mark, is_there, mark, mark_at, unmoved
from app.blueprint.screen_model import Done, Refused
from app.blueprint.used_panel import click as _click

_MISSING = object()


def _button(label: str, ns_id: str, payload: Any, **extra: Any) -> Any:
    return ui.tags.button(label, type="button", class_="spv-bp-btn", onclick=_click(ns_id, payload), **extra)


def problem_box(line: str):
    """A problem at a box: an error in the red box; an advice with its word "Warning" (the word of the list of problems) in the amber box."""
    if isinstance(line, Advice):
        return ui.div(f"Warning: {line}", class_="spv-bp-note spv-bp-advice")
    return ui.div(line, class_="spv-bp-note spv-bp-bad")


class FormPanels:
    """One per screen. `current`, `sel_of`, `val`, `finish`, `say`, `changed` are the screen's; `box` is its way to make an input from a `Control`."""

    def __init__(self, input: Any, ns: Callable[[str], str], *, current: Callable, sel_of: Callable, val: Callable, finish: Callable, say: Callable,
                 changed: Callable, box: Callable, typed: Any, from_another_form: Callable[[str], bool], part_div: Callable, of_paths: Callable) -> None:
        self.input, self.ns, self.current, self.sel_of = input, ns, current, sel_of
        self.val, self.finish, self.say, self.changed, self.box, self.typed = val, finish, say, changed, box, typed
        self.from_another_form = from_another_form      # the screen's: True (and said) when a click came from a form of another part (`drawn_for.py`)
        self.part_div, self.of_paths = part_div, of_paths      # the screen's: one form and its stamp (`drawn_for.py`)
        self.added = None                        # (drawing of the button, component) of the last click of "Add layer" that added: its repeat adds nothing
        self.drawing = itertools.count()         # a number for each drawing of the button "Add layer"
        self.layer = reactive.value(None)        # `Held`: the layer whose arguments are shown
        self.field = reactive.value(None)        # (selection key, name of the field whose keys are shown)
        self.drawn = {}                          # (selection key, form) -> `Drawn`: plain memory, written while a form is drawn

    # -- ids -------------------------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def box_id(sel: Any, part: str, row: str) -> str:
        return "sf_" + hashlib.sha1(json.dumps([sel.key, part, row]).encode("utf-8")).hexdigest()[:16]

    def open_layer(self, sel: Any) -> Optional[int]:
        held = self.layer.get()
        return held.index if held and held.key == sel.key else None

    def _hold_layer(self, m: Any, sel: Any, index: int) -> None:
        self.layer.set(Held.of(sel.key, m.layers_of(sel), index))

    def settle(self, m: Any, sel: Any) -> None:
        """The open layer form stays on ITS layer: it follows a layer that only moved, and closes when that layer was changed or taken away. While another
        place is chosen it is left, and judged when its plot is chosen again."""
        with reactive.isolate():
            held = self.layer.get()
        if held is None or sel is None or sel.key != held.key:
            return
        index = held.found(m.layers_of(sel))
        if index is None:
            self.typed.drop("layer")
            self.layer.set(None)
        elif index != held.index:
            self._hold_layer(m, sel, index)

    def open_field(self, sel: Any) -> Optional[str]:
        held = self.field.get()
        return held[1] if held and held[0] == sel.key else None

    def _all_parts(self, m: Any, sel: Any) -> dict:
        """{ident: part} of everything that can be saved for the selection."""
        found = list(m.parts(sel, layer=self.open_layer(sel)))
        if sel.kind == "fields" and self.open_field(sel):
            part = m.field_part(sel, self.open_field(sel))
            found += [part] if part else []
        return {p.ident: p for p in found}

    # -- what a form was drawn from -------------------------------------------------------------------------------------------------------------------------
    def remember(self, m: Any, sel: Any, form: str, paths: List[Any]) -> None:
        self.drawn[(sel.key, form)] = Drawn.of(m.raw(), paths)

    def guard(self, m: Any, sel: Any, form: str, paths: Callable[[], Optional[List[Any]]]) -> Callable[[], bool]:
        """A test, to be made before each write of the form, that the draft still holds what the form showed when it was clicked. It reads the draft again (another
        window may have written it). `paths`: the places the form writes now; None when the form is not there any more."""
        drawn = self.drawn.get((sel.key, form))

        def unchanged() -> bool:
            m.session.reread()
            if drawn is None or (sel.path and not is_there(m.raw(), sel.path)):
                return False
            now = paths()
            return now is not None and Drawn.of(m.raw(), now) == drawn
        return unchanged

    def part_paths(self, m: Any, sel: Any, ident: str) -> Callable[[], Optional[List[Any]]]:
        def paths() -> Optional[List[Any]]:
            part = self._all_parts(m, sel).get(ident)
            return None if part is None else part.written()
        return paths

    def refuse(self) -> None:
        self.say(CHANGED_MEANWHILE)
        self.changed()

    # -- drawing ---------------------------------------------------------------------------------------------------------------------------------------------
    def part_view(self, m: Any, sel: Any, part: Any, *, heading: bool = True) -> Any:
        self.remember(m, sel, part.ident, part.written())
        out: List[Any] = [ui.div(part.title, class_="spv-bp-h")] if heading else []
        if part.note:
            out.append(ui.div(part.note, class_="spv-bp-nodenote"))
        for row in part.rows:
            if row.control is None:
                out.append(ui.div(ui.strong(row.label + ": "), row.text, class_="spv-bp-nodenote"))
            else:
                drawn = tagged(self.box(self.box_id(sel, part.ident, row.name), row.label, row.control, rows=3, group=part.ident), sel.key, row.path)
                if row.remove:                                      # the button that removes it stands beside it
                    drawn = ui.div(drawn, _button(f"Remove {row.label}", self.ns("part_remove"), {"part": part.ident, "row": row.name}), class_="spv-bp-boxrow")
                out.append(drawn)
                if row.control.read == "list":
                    out.append(ui.div(LIST_HELP, class_="spv-bp-nodenote"))
            if row.help:
                out.append(ui.div(row.help, class_="spv-bp-nodenote"))
            for problem in row.problems:
                out.append(problem_box(problem))
            if row.remove and row.control is None:
                out.append(_button(f"Remove {row.label}", self.ns("part_remove"), {"part": part.ident, "row": row.name}))
        if any(row.control is not None for row in part.rows):
            out.append(ui.div(ui.tags.button("Save", type="button", class_="spv-bp-btn spv-bp-primary", onclick=_click(self.ns("part_save"), part.ident),
                                             **{"data-part": part.ident}), class_="spv-bp-row"))
        if part.add:
            out.append(self._add_view(sel, part))
        return self.part_div(part.ident, self.of_paths(part.written()), *out, class_="spv-bp-form", **{"data-part": part.ident})

    def _add_view(self, sel: Any, part: Any) -> Any:
        keys, values = ("aesthetic", "column") if part.add == "mapping" else ("column", "shown as")
        offered = part.add_choices or {}
        group = f"add:{part.ident}"
        key_box = self._open_list(self.box_id(sel, part.ident, "add key"), "Aesthetic (x, y, fill, ...)" if keys == "aesthetic" else "Column", offered.get(keys, ()), group)
        if values == "column":
            value_box = self._open_list(self.box_id(sel, part.ident, "add value"), "Column", offered.get("column", ()), group)
        else:
            box_id = self.box_id(sel, part.ident, "add value")
            value_box = ui.input_text(box_id, "Text shown", value=self.typed.shown(box_id, "", group), width="100%")
        path = (*sel.path, part.add, NEW_ENTRY)
        key_box, value_box = tagged(key_box, sel.key, path), tagged(value_box, sel.key, path)
        return self.part_div(f"add:{part.ident}", self._there(sel), key_box, value_box, ui.div(_button("Add", self.ns("part_add"), part.ident), class_="spv-bp-row"))

    @staticmethod
    def _there(sel: Any) -> Callable[[Any], str]:
        """What a form that only adds compares: that what it adds to is there as when it was drawn. It writes over nothing, so a change inside it is no reason to refuse."""
        return lambda m: content_mark(is_there(m.raw(), sel.path))

    def _open_list(self, box_id: str, label: str, offered: Any, group: str) -> Any:
        """A list that also takes a value typed in it."""
        chosen = self.typed.shown(box_id, "", group)
        choices = {"": NOT_SET} | {c: c for c in offered} | ({chosen: chosen} if chosen and chosen not in offered else {})
        return ui.input_selectize(box_id, label, choices=choices, selected=chosen, width="100%", options={"create": True})

    def layers_view(self, m: Any, sel: Any) -> Any:
        """The layers of a plot (or of the plot defaults), in their order, each with its buttons, and the box that adds one."""
        layers = m.layers_of(sel)
        chosen = self.open_layer(sel)
        out: List[Any] = [ui.div("Layers, in the order they are drawn", class_="spv-bp-h")]
        for i, layer in enumerate(layers):
            held = layer if isinstance(layer, dict) else {}
            args = held.get("params") if isinstance(held.get("params"), dict) else {}
            said = ", ".join(f"{k}: {v}" for k, v in args.items())
            buttons = [_button(label, self.ns("layer_act"), {"act": act, "i": i, "mark": mark(layer), "beside": mark_at(layers, i + step) if step else None})
                       for label, act, step in (("Arguments", "open", 0), ("Up", "up", -1), ("Down", "down", 1), ("Remove", "remove", 0))]
            asked, told = help_parts("component", str(held.get("name", "(no name)")), self.ns(f"help_layer_{i}"), words.HELP_LAYER.format(number=i + 1))
            # no stamp of its own: each button carries the mark of its layer (Up and Down also that of the layer it changes places with)
            out.append(ui.div(ui.div(ui.strong(f"{i + 1}. {held.get('name', '(no name)')}"), ui.span(f" {said}" if said else "", class_="spv-bp-nodenote")),
                              ui.div(*buttons, asked, class_="spv-bp-layerbuttons"), told, **{"data-layer": str(i), "data-open": "true" if i == chosen else "false"}))
        if not layers:
            out.append(ui.div("No layer yet.", class_="spv-bp-nodenote"))
        if sel.kind == "plot":
            out.append(ui.output_ui(self.ns("layer_advices")))      # its own output: drawing the figure does not draw the form again
        new_id = self.box_id(sel, "layers", "new")
        out.append(self.part_div("new layer", self._there(sel),      # adds after the last layer and writes over nothing
                                 tagged(ui.input_selectize(new_id, "Component to add", choices={"": NOT_SET} | {n: n for n in m.component_names()},
                                                           selected=self.typed.shown(new_id, "", "new layer"), width="100%"), sel.key, (*sel.path, "layers", len(layers))),
                                 ui.output_ui(self.ns("new_layer_help")),      # its own output: choosing a component does not draw the form again
                                 ui.div(_button("Add layer", self.ns("layer_act"), {"act": "add", "drawing": next(self.drawing)}), class_="spv-bp-row")))
        return ui.div(*out, class_="spv-bp-form", **{"data-part": "layers"})

    def element_views(self, m: Any, sel: Any) -> List[Any]:
        """Everything of the chosen element beside its single keys."""
        out: List[Any] = []
        parts = {p.ident: p for p in m.parts(sel, layer=self.open_layer(sel))}
        for ident, part in parts.items():
            if ident == "layer":
                continue
            out.append(self.part_view(m, sel, part))
            if ident == "mapping":
                out.append(self.layers_view(m, sel))
                if "layer" in parts:
                    out.append(self.part_view(m, sel, parts["layer"]))
        if sel.element == "plot_defaults":
            out.append(self.layers_view(m, sel))
            if "layer" in parts:
                out.append(self.part_view(m, sel, parts["layer"]))
        return out

    def field_view(self, m: Any, sel: Any) -> List[Any]:
        """Under the list of fields: the keys of the chosen field, and the boxes that add a field."""
        out: List[Any] = []
        name = self.open_field(sel)
        part = m.field_part(sel, name) if name else None
        if part is not None:
            out.append(self.part_view(m, sel, part))
        types = {"": "Choose a type..."} | {t: t for t in m.type_names()}
        name_id, type_id = self.box_id(sel, "new field", "name"), self.box_id(sel, "new field", "type")
        new_path = (*sel.path, "input_fields", NEW_ENTRY)
        out.append(self.part_div("new field", self._there(sel),      # a field of that name written meanwhile is refused by `add_field`
                          ui.div("Add a field (a column of the file)", class_="spv-bp-h"),
                          tagged(ui.input_text(name_id, "Name of the column", value=self.typed.shown(name_id, "", "new field"), width="100%"), sel.key, new_path),
                          tagged(ui.input_select(type_id, "Type", choices=types, selected=self.typed.shown(type_id, "", "new field"), width="100%"), sel.key, new_path),
                          ui.div(_button("Add field", self.ns("field_add"), sel.key), class_="spv-bp-row"), class_="spv-bp-form", **{"data-part": "new field"}))
        return out

    # -- events (call once, inside the server) ---------------------------------------------------------------------------------------------------------------
    def register(self) -> None:
        input = self.input

        def chosen():
            m = self.current()
            sel = self.sel_of(m) if m else None
            return (m, sel) if m is not None and sel is not None else (None, None)

        def do(run: Callable[[bool], Any], done: tuple = ()) -> bool:
            return self.finish(run(False), run, done=done)

        @reactive.effect
        @reactive.event(input.part_save)
        def _part_save():
            if self.from_another_form("panel"):
                return
            m, sel = chosen()          # after the check, which reads the draft again: a part deleted elsewhere is said there
            if m is None:
                return
            ident = str(input.part_save())
            held = self.layer.get() if ident == "layer" else None
            unchanged = None
            if held is None:
                unchanged = self.guard(m, sel, ident, self.part_paths(m, sel, ident))
                if not unchanged():
                    self.refuse()
                    return
            else:
                m.session.reread()
                if sel.key != held.key or held.found(m.layers_of(sel)) != held.index:
                    self.settle(m, sel)
                    self.refuse()
                    return
            part = self._all_parts(m, sel).get(ident)
            if part is None:
                return
            got = {row.name: self.val(self.box_id(sel, part.ident, row.name), _MISSING) for row in part.rows if row.control is not None}
            got = {name: value for name, value in got.items() if value is not _MISSING}
            if held is None:
                do(lambda both: m.save_part(part, got, change_shared=both) if unchanged() else Refused(CHANGED_MEANWHILE), (part.ident,))
                return

            def save_layer(both: bool) -> Any:
                m.session.reread()
                if held.found(m.layers_of(sel)) != held.index:
                    return Refused(CHANGED_MEANWHILE)
                result = m.save_part(part, got, change_shared=both)
                if isinstance(result, Done):
                    self._hold_layer(m, sel, held.index)          # the form is on the layer as it was saved
                return result
            do(save_layer, (part.ident,))

        @reactive.effect
        @reactive.event(input.part_remove)
        def _part_remove():
            if self.from_another_form("panel"):
                return
            m, sel = chosen()          # after the check, which reads the draft again: a part deleted elsewhere is said there
            if m is None:
                return
            act = input.part_remove()
            unchanged = self.guard(m, sel, act["part"], self.part_paths(m, sel, act["part"]))
            if not unchanged():
                self.refuse()
                return
            part = self._all_parts(m, sel).get(act["part"])
            row = next((r for r in part.rows if r.name == act["row"]), None) if part else None
            if row is not None:
                what = f"Remove {row.label} of {sel.label[0].lower() + sel.label[1:]}"
                do(lambda both: m.remove_key_at(row.path, what, change_shared=both) if unchanged() else Refused(CHANGED_MEANWHILE))

        @reactive.effect
        @reactive.event(input.part_add)
        def _part_add():
            if self.from_another_form("panel"):
                return
            m, sel = chosen()          # after the check, which reads the draft again: a part deleted elsewhere is said there
            if m is None:
                return
            part = str(input.part_add())
            key, value = (self.val(self.box_id(sel, part, f"add {end}"), "") for end in ("key", "value"))
            do(lambda both: m.add_entry(sel, part, key, value, change_shared=both), (f"add:{part}",))

        @reactive.effect
        @reactive.event(input.layer_act)
        def _layer_act():
            if self.from_another_form("panel"):
                return
            m, sel = chosen()          # after the check, which reads the draft again: a part deleted elsewhere is said there
            if m is None:
                return
            act = input.layer_act()
            kind = act["act"]
            if kind == "add":
                name = str(self.val(self.box_id(sel, "layers", "new"), "") or "")
                drawing, last = act["drawing"], len(m.layers_of(sel))
                if self.added is not None and self.added[0] == drawing and name in ("", self.added[1]):
                    return                  # the same click twice (a double click): one layer is added

                def add(both: bool) -> Any:
                    result = m.add_layer(sel, name, change_shared=both)
                    if isinstance(result, Done):
                        self.added = (drawing, name)
                    return result
                if do(add, ("new layer",)):
                    self.typed.drop("layer")
                    self._hold_layer(m, sel, last)
                return

            i = int(act["i"])
            to = {"up": i - 1, "down": i + 1}.get(kind)

            def on_that_layer(write: Callable[[], Any]) -> Any:
                m.session.reread()
                return write() if unmoved(m.layers_of(sel), i, act["mark"], to, act.get("beside")) else Refused(CHANGED_MEANWHILE)

            if kind == "open":
                def toggle() -> Done:
                    closing = self.open_layer(sel) == i
                    self.typed.drop("layer")
                    self.layer.set(None) if closing else self._hold_layer(m, sel, i)
                    return Done("")
                result = on_that_layer(toggle)
                if isinstance(result, Refused):
                    self.say(result.text)
                self.changed()
            elif kind == "remove":
                do(lambda both: on_that_layer(lambda: m.remove_layer(sel, i, change_shared=both)))
            else:
                do(lambda both: on_that_layer(lambda: m.move_layer(sel, i, to, change_shared=both)))

        @reactive.effect
        @reactive.event(input.field_open)
        def _field_open():
            m = self.current()
            if m is None:
                return
            sel = self.sel_of(m)
            if sel is None:          # the table was removed by a change of the file and the draft was read again
                self.refuse()
                return
            name = str(input.field_open())
            self.field.set((sel.key, None if self.open_field(sel) == name else name))
            self.changed()

        @reactive.effect
        @reactive.event(input.field_add)
        def _field_add():
            if self.from_another_form("panel"):
                return
            m, sel = chosen()          # after the check, which reads the draft again: a part deleted elsewhere is said there
            if m is None:
                return
            name = str(self.val(self.box_id(sel, "new field", "name"), "") or "")
            type_name = str(self.val(self.box_id(sel, "new field", "type"), "") or "")
            if do(lambda both: m.add_field(sel, name, type_name, change_shared=both), ("new field",)):
                self.field.set((sel.key, name.strip()))


__all__ = ["FormPanels"]
