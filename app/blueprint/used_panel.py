"""The screen part of BLUEPRINT's two lists: "Where is it used?" and "These texts still say ..." in the right panel. The reading and the words of each line are in `app.blueprint.used_lists`
(no Shiny); a line with a place opens it through the screen's own `pick` input.

# @deps
# provides: function:mount, function:click
# consumes: app/blueprint/used_lists.py, app/blueprint/words.py
# consumed_by: app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import json
from typing import Any, Callable

from shiny import reactive, render, ui

from app.blueprint import used_lists, words
from app.blueprint.open_forms import CHANGED_MEANWHILE


def old_text_head(text):
    """The first line of an entry of the list of texts that may be old: where it is and, when a word was found, the word."""
    return ui.div(ui.tags.b(text.where), f" ({words.OLD_SAYS.format(word=text.word)})" if text.word else None)


def click(ns_id: str, payload: Any) -> str:
    """The inline handler of a list button: send one value to the module's input `ns_id` (an event, so the same click twice still counts)."""
    return f"Shiny.setInputValue({json.dumps(ns_id)}, {json.dumps(payload)}, {{priority: 'event'}});"


def _link(ns: Callable[[str], str], line: used_lists.Line):
    if not line.key:
        return ui.div(line.text, class_="spv-bp-row")
    return ui.div(ui.tags.button(line.text, type="button", class_="spv-bp-btn spv-bp-use", onclick=click(ns("pick"), line.key)), class_="spv-bp-row")


def mount(input, output, session, *, current, shown_sel, rev, changed, say, ns: Callable[[str], str], form_of: Callable, from_another_form: Callable[[str], bool]) -> Callable[[str], None]:
    """Registers the outputs `old_texts_box`, `used_box` and `used_column_list`; returns the function that shows the uses of one column (the button of the Fields view)."""
    chosen = reactive.Value("")
    drawn: dict = {}      # what "I checked it" was shown for (plain memory, set by a render)

    @render.ui
    def old_texts_box():
        rev.get()
        m = current()
        if m is None:
            return None
        found = used_lists.old_texts(m)
        if found.problem:
            return ui.div(found.problem, class_="spv-bp-note")
        if not found.texts and not found.guide_changed and not found.compared:
            return None
        out: list = []
        if found.compared:
            out.append(ui.div(found.compared, class_="spv-bp-nodenote"))
        if found.guide_changed:
            out.append(ui.div(words.GUIDE_CHANGED, class_="spv-bp-note"))
            drawn["checked"] = (m, used_lists.checked_drawn(m))
            out.append(ui.input_action_button("guide_checked_do", words.GUIDE_CHECKED, class_="spv-bp-btn"))
        if found.texts:
            out.append(ui.h5(words.OLD_TITLE))
            out.append(ui.div(words.OLD_EXPLAIN, class_="spv-bp-note"))
        if found.texts or found.guide_changed:
            out.append(ui.div(words.OLD_NOT_SEARCHED, class_="spv-bp-nodenote"))
        def entry(text: used_lists.OldText):
            buttons = []
            if text.opens:
                buttons.append(ui.tags.button(words.OLD_OPEN, type="button", class_="spv-bp-btn", onclick=click(ns("pick"), text.opens)))
            elif text.in_guide:      # the tab Guide, at the sentence (app/blueprint/guide_tab.py)
                buttons.append(ui.tags.button(words.OLD_OPEN, type="button", class_="spv-bp-btn", onclick=click(ns("guide_at"), text.key)))
            buttons.append(ui.tags.button(words.OLD_RIGHT, type="button", class_="spv-bp-btn", onclick=click(ns("old_right"), text.key)))
            return ui.div(old_text_head(text), ui.div(text.sentence, class_="spv-bp-nodenote"),
                          ui.div(*buttons, class_="spv-bp-row"), class_="spv-bp-form")

        shown, grouped = used_lists.guide_groups(found.texts)
        out += [entry(text) for text in shown]
        for word, held in grouped:
            out.append(ui.tags.details(ui.tags.summary(words.GUIDE_GROUP.format(word=word, n=len(held))), *[entry(text) for text in held]))
        return form_of("check", *out, id=ns("old_texts_list"))

    @render.ui
    def used_box():
        rev.get()
        m = current()
        sel = shown_sel()
        if m is None or sel is None:
            return None
        columns = used_lists.column_choices(m, sel)
        readers, figures, problem = used_lists.place_lines(m, sel)
        if not columns and not readers and not figures and not problem:
            return None
        out: list = [ui.h5(words.USED_TITLE)]
        if problem:
            out.append(ui.div(problem, class_="spv-bp-note"))
        elif sel.kind != "fields":
            out.append(ui.div(used_lists.place_count(len(readers) + len(figures)), class_="spv-bp-note"))
            if readers:
                out.append(ui.div(words.PLACE_READ_BY, class_="spv-bp-nodenote"))
                out += [_link(ns, line) for line in readers]
            if figures:
                out.append(ui.div(words.PLACE_FIGURES, class_="spv-bp-nodenote"))
                out += [_link(ns, line) for line in figures]
        if columns:
            with reactive.isolate():                  # the choice must not draw the control again (R4)
                held = chosen.get()
            out.append(ui.input_select("used_column", words.COLUMN_CHOICE, {"": words.COLUMN_NOT_CHOSEN, **{c: c for c in columns}}, selected=held if held in columns else ""))
            out.append(ui.output_ui("used_column_list"))
        return ui.div(*out)

    @render.ui
    def used_column_list():
        rev.get()
        m = current()
        sel = shown_sel()
        name = chosen.get()
        if m is None or sel is None or not name or name not in used_lists.column_choices(m, sel):
            return None
        head, lines, notes = used_lists.column_uses_view(m, sel, name)
        return ui.div(*[_link(ns, line) for line in used_lists.made_lines(m, sel, name)], ui.div(head, class_="spv-bp-note"), *[_link(ns, line) for line in lines], *[ui.div(n, class_="spv-bp-nodenote") for n in notes])

    @reactive.effect
    @reactive.event(input.used_column)
    def _column_chosen():
        value = str(input.used_column() or "")
        with reactive.isolate():
            if chosen.get() != value:
                chosen.set(value)

    @reactive.effect
    @reactive.event(input.old_right)
    def _right():
        m = current()
        if m is not None:
            used_lists.this_is_right(m, str(input.old_right()))
            changed()

    @reactive.effect
    @reactive.event(input.guide_checked_do)
    def _checked():
        m = current()
        if m is None or from_another_form("check"):
            return
        held = drawn.get("checked")
        if held is None or held[0] is not m or not used_lists.guide_checked(m, held[1]):
            say(CHANGED_MEANWHILE)
        changed()

    def show_column(name: str) -> None:
        chosen.set(name)
        ui.update_select("used_column", selected=name)

    return show_column
