# engine: python-polars (shows the first rows of a previewed Polars table as HTML)
"""BLUEPRINT screen (design 8.1, 8.2; slice BP-S18): the user space in which a recipe is made: start from data files or import one, see the input fields and change their types,
choose actions, work on the steps, see the table, the plot, the recipe text and the problems.

It is a Shiny MODULE (`blueprint_ui`, `blueprint_server`): every input id is namespaced by the module, so it can be mounted where the frame wants it and tested in a small app.
All the doing is in `ScreenModel` (`app/blueprint/screen_model.py`, headless, tested); this file only draws and routes clicks. Rules kept:
* a render reads state and returns UI; it never sets a reactive value (rules R1 to R4): every change is made in an event handler, then the counter `rev` goes up;
* a control is not mounted by an output that reads what the control holds (R4): the forms are mounted by outputs that read the selection, the action choice and `rev`
  only; the values are read when the button is clicked, isolated;
* building is never blocked (D-0009): the check line informs; a change that the checker dislikes is made and the problem is shown;
* words are those of design 8.2, kept as they are (D-1367); every other sentence is PROVISIONAL.

Imports only libraries and `app/shared` and `app/blueprint` (test_import_boundary rule 1); HOME's name check arrives with the settings.

# @deps
# provides: function:blueprint_ui, function:blueprint_server (the input alert_pick: a click on a BLUEPRINT line of the Alerts panel picks its place, D-1407)
# consumes: app/blueprint/words.py, app/blueprint/screen_model.py, app/blueprint/settings.py (BlueprintSettings.helper, ScreenHooks: the Claude helper's tab is given by the composition root and only mounted here, BP-S20), app/blueprint/map_panel.py, app/blueprint/form_panels.py, app/blueprint/new_recipe_flow.py, app/blueprint/used_lists.py, app/blueprint/used_panel.py, app/blueprint/guide_tab.py, app/blueprint/scaffold.py, app/blueprint/field_mark.py, app/blueprint/help_view.py, app/shared/recipe_text_view.py, app/blueprint/drawn_for.py, app/blueprint/open_forms.py, app/src/www/formula_columns.js (put into the page), libs/blueprint_arch/src/blueprint_arch/draft_session.py
# consumed_by: app/tests/test_blueprint_new_recipe_steps_browser.py, app/tests/test_blueprint_new_recipe_refused_then_right_browser.py, app/tests/test_blueprint_add_table_browser.py, app/tests/blueprint_screen_app.py, app/tests/blueprint_map_app.py, app/tests/test_blueprint_screen_browser.py, app/tests/test_blueprint_map_browser.py, app/tests/blueprint_helper_app.py, app/tests/test_blueprint_helper_tab.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 8.1, 8.2, 14.2), config/ui/theme.css (sections 37, 41); the tree shows TreeNode.problems with "!" and TreeNode.infos with "i" (D-1405)
# @end_deps
"""
from __future__ import annotations

import html
import json
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

import polars as pl
from shiny import module, reactive, render, ui
from shiny.module import ResolvedId, resolve_id
from shiny.types import SilentException

from app.shared import dialogs
from app.shared.drawing_note import announce_drawing
from app.shared.file_check import size_refusal
from app.blueprint.map_panel import BRANCH_LABELS, map_server, map_ui
from app.blueprint.new_recipe_flow import CardChoice, Created, UploadedFiles, card_key, create_session, id_clashes, empty_id_warning, id_column_choices, preview_of
from app.blueprint.scaffold import KIND_ADDITIONAL, KIND_DATA, KIND_METADATA, ScaffoldRefused, TableChoice, TableInfo, column_note
from app.shared import column_note_view
from app.shared.plot_rows_line import show_rows_words
from app.blueprint.screen_model import NOTE_KEYS, Done, Refused, ScreenModel, Selection, Shared, KINDS_EDITED_IN_A_FORM, STEP_MARK, step_count_lines
from app.blueprint import field_mark, guide_tab, into_view, used_lists, used_panel, words
from app.blueprint.field_mark import tagged
from app.blueprint.help_view import help_parts
from app.blueprint.used_panel import click as _click
from app.blueprint.form_panels import FormPanels, problem_box
from app.blueprint.form_model import problem_texts
from app.blueprint.form_text import LIST_HELP, Control, param_control
from app.shared.recipe_text_view import MARKED_CLASS, TEXT_CLASS, recipe_text_ui
from app.blueprint.settings import BlueprintSettings, ScreenHooks
from app.blueprint.typed_values import RefusedCells, TextDrafts, TypedValues, resend_after_redraw
from app.blueprint.drawn_for import TextBoxes, kind_of, script as drawn_script, stamp
from app.blueprint.open_forms import CHANGED_MEANWHILE, Held, content_mark, mark, mark_at, unmoved, value_at
from app.blueprint.preview_service import Drawn, NotDrawn, Preview, PreviewFailed
from blueprint_arch.draft_session import DraftStore, OutsideIncludes, SessionRefused
from utils import join_keys
from utils.entity_words import entity_words
from utils.join_keys import JOIN_ACTIONS
from utils.polars_types import FORMAT_EXAMPLES, exact_times_as_text
from utils.recipe_edit import EditRefused
from utils.recipe_flat_text import as_yaml_lines
from utils.recipe_uses import RIGHT_TABLE_PARAMS
from utils.step_words import Known

JOIN_KINDS = ("inner", "left", "right", "full")
JOIN_KEY_BOXES = ("right_ingredient", "on", "left_on", "right_on", "nulls_equal")      # the boxes of a join form that say which tables and keys (`join_ids`)
HEAD_SHOWN = 100
MARK_CONTEXT = 2                          # lines shown before and after the marked ones, above the box for typing
MISSING = object()                       # a box that is not drawn: the value it stands for stays as it is


# the boxes of the words of a step (heading and sentence: item 579; PROVISIONAL words)
NOTE_LABELS = {"comment": "Comment", "ui_label": "Heading of this group of steps", "description": "Sentence under the heading",
               "column_descriptions": "What columns mean, as {column: sentence}"}


FORMULA_COLUMNS_JS = Path(__file__).resolve().parents[1] / "src" / "www" / "formula_columns.js"


def step_fields(m: ScreenModel, sel: Selection, action: str, index: Optional[int], box: Any) -> List[Any]:
    """What the form of a step shows above its buttons: the problems of the step as a whole, then each parameter with its box (`box`), its help and its problems."""
    form, _, controls = m.step_controls(sel, action, index)
    out: List[Any] = [problem_box(line) for line in m.whole_step_problems(sel, action, index)]
    at = len(m.steps(sel)) if index is None else index      # a new step is written at the end of the list
    formulas = m.formula_columns(sel, action, index)
    for f in form.fields:
        control = controls.get(f.key)
        if control is None:
            continue
        note = f.key in NOTE_KEYS
        label = NOTE_LABELS[f.key] if note else f.label + (" (required)" if f.required else "")
        element = tagged(box(f"sp_{f.key}", label, control, rows=2, group="comment" if note else "step"), sel.key, (*sel.steps_path, at, f.key))      # the notes stay while the action is chosen again
        out.append(offering_columns(element, formulas[f.key]) if f.key in formulas else element)
        if f.help:
            out.append(ui.div(f.help, class_="spv-bp-nodenote"))
        if control.read == "list":
            out.append(ui.div(LIST_HELP, class_="spv-bp-nodenote"))
        out.extend(problem_box(line) for line in problem_texts(f.problems))
        if f.slot:
            out.append(ui.output_ui(f.slot))
    return out


def offering_columns(element: Any, known: Known) -> Any:
    """The box of a formula with the columns the page offers while `pl.col('` is typed in it (`app/src/www/formula_columns.js`); no names, no list."""
    if known.names:
        element.attrs["data-formula-columns"] = json.dumps(list(known.names))
        if not known.complete:
            element.attrs["data-formula-more"] = "1"
    return element


def control_input_of(ns_id: str, label: str, control: Control, *, rows: int):
    """The Shiny input of a form control (`form_text.Control`): what it shows is what `ScreenModel` compares the saved value with."""
    if control.widget == "textarea":
        return ui.input_text_area(ns_id, label, value=control.shown, rows=rows, width="100%")
    if control.widget == "text":
        return ui.input_text(ns_id, label, value=control.shown, width="100%")
    selected = list(control.shown) if control.multi else control.shown
    if control.widget == "selectize":
        return ui.input_selectize(ns_id, label, choices=control.choices, selected=selected, multiple=control.multi, width="100%", options={"create": control.typed})
    return ui.input_select(ns_id, label, choices=control.choices, selected=selected, multiple=control.multi, width="100%")


def _esc(value: Any) -> str:
    return html.escape(str(value))


def _table_html(df: pl.DataFrame, limit: int = HEAD_SHOWN, notes: Mapping[str, Sequence[str]] = {}) -> str:
    df = exact_times_as_text(df)
    head = "".join(f"<th>{column_note_view.header_html(c, notes.get(c, ()))}</th>" for c in df.columns)
    body = []
    for row in df.head(limit).iter_rows():
        body.append("<tr>" + "".join(f"<td>{_esc('' if v is None else v)}</td>" for v in row) + "</tr>")
    return f'<div class="spv-bp-tablewrap"><table class="spv-bp-table"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def _work_layout(helper=None):
    return ui.div(
        ui.div(ui.div(ui.span("Recipe parts", class_="spv-bp-h"), ui.tags.button("Fold", type="button", class_="spv-bp-fold",
                                                                                  onclick="this.closest('.spv-bp-screen').classList.toggle('spv-bp-left-folded');"),
                      class_="spv-bp-panelhead"), ui.output_ui("tree_view"), class_="spv-bp-left"),
        ui.div(map_ui(), ui.navset_tab(
            ui.nav_panel("Table", ui.output_ui("after_select"), ui.output_ui("table_body")),
            ui.nav_panel("Plot", ui.output_plot("plot_figure", height="380px"), ui.output_ui("plot_note"), ui.output_ui("plot_rows")),
            ui.nav_panel("Recipe text", ui.output_ui("text_files"), ui.output_ui("text_waiting"), ui.output_ui("text_mark"), ui.output_ui("text_body")),
            ui.nav_panel(words.GUIDE_TAB, ui.output_ui("guide_body")),
            *([helper.tab_ui()] if helper is not None else []),      # the Claude helper: the last tab, only when the deployment offers it (BP-S20, D-1364)
            id="centre_tab"), ui.output_ui("home_view"), ui.output_ui(into_view.OUTPUT), class_="spv-bp-centre"),
        ui.div(ui.div(ui.span("This part", class_="spv-bp-h"), ui.tags.button("Fold", type="button", class_="spv-bp-fold",
                                                                                onclick="this.closest('.spv-bp-screen').classList.toggle('spv-bp-right-folded');"),
                      class_="spv-bp-panelhead"), ui.output_ui("old_texts_box"), ui.output_ui("shared_view"), ui.output_ui("right_view"), ui.output_ui("used_box"), class_="spv-bp-right"),
        class_="spv-bp-work")


def _start_layout():
    return ui.div(
        ui.h4("Start"),
        ui.div(ui.input_action_button("start_new", "New recipe from data files", class_="spv-bp-btn spv-bp-primary")),
        ui.div(ui.input_text("import_path", "Import a recipe file (the original is not changed)", placeholder="path/to/recipe.yaml", width="100%"),
               ui.input_action_button("do_import", "Import", class_="spv-bp-btn")),
        ui.output_ui("outside_prompt"),
        ui.h4("Sessions"),
        ui.output_ui("sessions_list"),
        class_="spv-bp-start")


def _new_layout():
    return ui.div(
        ui.h4("New recipe from data files"),
        ui.input_text("new_id", "Recipe id", placeholder="amr_study", width="260px"),
        ui.input_text("new_label", "Name shown in the recipe (optional)", width="320px"),
        ui.input_file("data_files", "Your data files (tab-separated text, .tsv)", multiple=True, accept=[".tsv"]),
        ui.output_ui("new_recipe_files"),
        ui.input_action_button("cancel_new", "Cancel", class_="spv-bp-btn"),
        class_="spv-bp-start")


def _add_table_layout():
    """"Add a table from a data file" on an open recipe (D-1381): one data file, checked as for a new recipe; the table id and the id column are the user's, the proposed types can be changed."""
    return ui.div(
        ui.h4("Add a table from a data file"),
        ui.output_ui("add_table_kind_ui"),
        ui.input_file("add_table_file", "Your data file (tab-separated text, .tsv)", multiple=False, accept=[".tsv"]),
        ui.output_ui("add_table_details"),
        ui.input_action_button("add_table_close", "Cancel", class_="spv-bp-btn"),
        class_="spv-bp-addtable", id="add_table_box")


_KIND_SAYS = {KIND_DATA: "a data table", KIND_ADDITIONAL: "additional data (a look-up table)", KIND_METADATA: "the metadata"}


def when_add() -> str:
    return "output.add_table_state == 'yes'"


@module.ui
def blueprint_ui(helper=None):
    """The whole screen is mounted once and stays mounted: the three stages are conditional panels, never swapped in and out (an output that is taken out of the page and put back
    would show its last value again, `ui_implementation_contract.md`, the return to HOME)."""
    def when(name: str) -> str:
        return f"output.stage_name == '{name}'"      # the conditional panel prefixes the module's namespace itself (data-ns-prefix)

    return ui.div(
        resend_after_redraw("spv-bp-right"),                    # the boxes of the right panel (see typed_values.py)
        ui.tags.script(ui.HTML(FORMULA_COLUMNS_JS.read_text(encoding="utf-8"))),      # column names while pl.col(' is typed in a formula box (D-1790)
        field_mark.script(resolve_id("field_at")),              # the box that gets the focus: its lines are marked in the tab "Recipe text"
        drawn_script(*(resolve_id(name) for name in ("text_typed", "drawn_from", "typed_from", "file_from", "typed_boxes", "lost_boxes"))),     # what a box or a form was drawn for (drawn_for.py)
        ui.output_ui("top_bar"),
        ui.output_ui("message_line"),
        ui.output_ui("kept_view"),
        ui.output_ui("next_step"),
        ui.output_ui("export_panel"),
        ui.div(ui.output_text("stage_name"), ui.output_text("add_table_state"), style="display:none"),
        ui.panel_conditional(when_add(), _add_table_layout()),
        ui.panel_conditional(when("start"), _start_layout()),
        ui.panel_conditional(when("new"), _new_layout()),
        ui.panel_conditional(when("work"), _work_layout(helper)),
        class_="spv-bp-screen",
    )


def plot_note_ui(drawn: Drawn, *after, show=None):
    """What stands under the drawn plot: the sentences about the figure, the rows it does not draw, then what the drawing warns about, then `after`.
    `show(i)`: the click script of "Show these rows" of the i-th of `drawn.not_drawn`."""
    missing = [ui.div(line.text, ui.tags.button(show_rows_words(line.total == 1), type="button", class_="spv-bp-btn", onclick=show(i)) if show and line.head is not None else "",
                      class_="spv-bp-note", **{"data-part": "rows not drawn"}) for i, line in enumerate(drawn.not_drawn)]
    return ui.div(*(ui.div(text, class_="spv-bp-note") for text in drawn.lines), *missing, *(ui.div(text, class_="spv-bp-note") for text in drawn.warnings), *after)


def shown_rows_ui(line: NotDrawn, *after):
    """The rows of one line, as the table view of the preview shows a table: the first rows, and how many of how many."""
    return ui.div(ui.div(words.rows_shown(line.head.height, line.total), class_="spv-bp-note"), ui.HTML(_table_html(line.head)), *after,
                  **{"data-part": "rows shown"})


@module.server
def blueprint_server(input, output, session, settings: BlueprintSettings):
    store = DraftStore(settings.folder, data_folders=settings.data_folders)
    model: reactive.Value[Optional[ScreenModel]] = reactive.Value(None)
    rev = reactive.Value(0)                         # goes up after every change of the draft or of the choice (a render reads it, never sets it)
    selected = reactive.Value("")                   # the key of the node chosen in the tree
    stage = reactive.Value("start")                 # start | new | work
    message: reactive.Value[str] = reactive.Value("")
    pending: reactive.Value[Optional[Dict[str, Any]]] = reactive.Value(None)    # a change waiting for the answer to "Shared file"
    editing: reactive.Value[Optional[Held]] = reactive.Value(None)              # the step edited (None: a new step)
    adding: reactive.Value[bool] = reactive.Value(False)                        # the form of a new step is open
    show_home: reactive.Value[bool] = reactive.Value(False)
    uploads: reactive.Value[Optional[UploadedFiles]] = reactive.Value(None)
    add_up: reactive.Value[Optional[UploadedFiles]] = reactive.Value(None)       # the one file of "Add a table from a data file" (a scratch folder of its own)
    add_open: reactive.Value[bool] = reactive.Value(False)
    add_rev = reactive.Value(0)
    upload_rev = reactive.Value(0)
    text_tick: reactive.Value[int] = reactive.Value(0)        # the note above the box of the tab "Recipe text" is drawn again
    box_tick: reactive.Value[int] = reactive.Value(0)         # the box itself is drawn again: what was typed in an earlier drawing of it arrived
    outside: reactive.Value[Optional[str]] = reactive.Value(None)               # a path whose recipe includes files outside its folder (asked: copy them?)
    confirm_delete: reactive.Value[Optional[str]] = reactive.Value(None)
    export_kind: reactive.Value[str] = reactive.Value("")                       # "" | "home" | "session": which export box is open

    branch_action: reactive.Value[str] = reactive.Value("")
    place_op: reactive.Value[str] = reactive.Value("")                          # "" | "rename" | "delete": the form of a named place that is open (PLACE-RENAME-DELETE-BLUEPRINT)
    text_wanted: reactive.Value[str] = reactive.Value("")                       # the file the Recipe text tab opens at (the map's "Show in the recipe text")
    chosen_action: reactive.Value[str] = reactive.Value("")                     # the action chosen in the form of a step (the parameters below the choice follow it)

    def ns(name: str) -> str:
        return session.ns(name)

    def val(name: str, default: Any = None) -> Any:
        """The value of an input that may not exist yet (the form was not drawn): `default` then."""
        try:
            return input[name]()
        except Exception:  # noqa: BLE001 - SilentException: the control is not there
            return default

    # ------------------------------------------------------------------ helpers (they set values: only called from event handlers)
    typed = TypedValues(input)                      # what is in a box and not saved stays when the right panel is drawn again

    def box(ns_id: str, label: str, control: Control, *, rows: int, group: str):
        return control_input_of(ns_id, label, typed.control(ns_id, control, group), rows=rows)

    def text_box(box_id: str, label: str, group: str, value: str = "", **extra: Any):
        return ui.input_text(box_id, label, value=typed.shown(box_id, value, group), width="100%", **extra)

    def list_box(box_id: str, label: str, group: str, choices: Any, **extra: Any):
        multiple = bool(extra.get("multiple"))
        first = () if multiple else next(iter(choices), "")
        make = ui.input_selectize if multiple else ui.input_select
        return make(box_id, label, choices=choices, selected=typed.shown(box_id, first, group), width="100%", **extra)

    kept: reactive.Value[tuple] = reactive.Value(())      # (label, text) typed in a form and not written by a refused click: shown until the person closes it

    def keep_text(boxes: Any) -> None:
        with reactive.isolate():
            held = kept.get()
        kept.set(held + tuple(one for one in ((str(label), str(value)) for label, value in boxes or ()) if one not in held))

    def say(text: str) -> None:
        if text == CHANGED_MEANWHILE:          # a refusal never takes what was typed away with it
            with reactive.isolate():
                boxes = val("typed_boxes")
            if boxes:
                keep_text(boxes)
                text = f"{text} {words.KEPT_BELOW}"
        message.set(text)

    def changed() -> None:
        m = model.get()
        if m is not None:
            drawn_as["history"] = (m, m.redrawn())      # what the page draws and what Undo and Redo act on are one state
        rev.set(rev.get() + 1)

    def finish(result: Any, retry=None, kind: str = "step", done: tuple = ()) -> bool:
        """Show what a change gave; a Shared answer is kept and asked (design 8.2, "Shared file"). Returns True when the change was made; the boxes of the groups
        `done` were for that change and are forgotten then."""
        if isinstance(result, Done):
            if done:
                typed.forget(*done)
            pending.set(None)
            say(result.what + (" " + " ".join(result.notes) if result.notes else ""))
            changed()
            own_write()
            return True
        if isinstance(result, Shared):
            pending.set({"shared": result, "retry": retry, "kind": kind, "done": done})
            say("")
            changed()
            return False
        if isinstance(result, Refused):
            pending.set(None)
            say(result.text)
            changed()
        return False

    refused_cells = RefusedCells()     # scale and format boxes of a refused change keep what was typed
    drawn_as: Dict[str, Any] = {}      # what a control that writes showed when it was drawn (plain memory, set by renders); compared at the write

    # ------------------------------------------------------------------ what a form was drawn for (drawn_for.py): a write is made only for the form the click came from
    own: Dict[tuple, str] = {}           # (form of the right panel, its content before a write of this screen) -> its content after it: an own write is no change made by others
    shown_forms: Dict[str, tuple] = {}   # each form of the right panel as drawn: its stamp -> (model, part chosen, what it writes); plain memory, written by renders
    writing: Dict[str, Any] = {}         # the accepted click whose write is under way
    last_write: Dict[str, Any] = {}      # the form and the typed text of the last click that wrote: its repeat (a double click) writes nothing and says nothing

    def of_paths(paths: List[Any]) -> Callable[[ScreenModel], str]:
        """What a form that writes the places `paths` holds: the content of its stamp."""
        return lambda m: content_mark([value_at(m.raw(), path) for path in paths])

    def part_div(name: str, content_of: Callable[[ScreenModel], str], *content: Any, tag: Any = ui.div, **extra: Any):
        """One form of the right panel (`name` among the forms of the part chosen). Its stamp says which part and form it is, and what `content_of` finds where it writes:
        a change of another part of the same table or plot is no reason to refuse it."""
        with reactive.isolate():
            m, key = current(), selected.get()
        prefix = stamp("panel", str(m.session.folder), id(m), key, name)
        shown_forms[prefix] = (m, key, content_of)
        if name:          # inside the form around them all: what is typed anywhere in that one is listed at a click (`drawn_for.script`)
            extra["data-sub"] = "true"
        return tag(*content, **{"data-drawn": f"{prefix}:{content_of(m)}"}, **extra)

    def stands_for(kind: str) -> str:
        """The `data-drawn` value of a form of kind `kind` as it would be drawn now: the draft and the part or the step it stands for (by its identity). A change
        elsewhere in the recipe does not alter it. The forms of the right panel that compare what they write are `part_div`."""
        with reactive.isolate():
            m = current()
            if m is None:
                return ""
            what: List[Any] = [str(m.session.folder), id(m)]
            content = ""
            if kind == "add":          # the form of "Add a table" stands beside the parts: its file and kind, not the part chosen
                return stamp(kind, *what, add_rev.get(), add_kind())
            what.append(selected.get())
            if kind in ("step", "params"):
                # A step form stands for its step, not for the place of the step: the same step moved up or down keeps its form (and the save checks the place itself).
                step = editing.get()
                what += [None if step is None else (step.mark, step.rank), adding.get()]
                if kind == "params":
                    what.append(chosen_action.get())
            elif kind == "branch":
                what.append(branch_action.get())
            elif kind == "place":
                what.append(place_op.get())
                sel = sel_of(m)
                if sel is not None and place_op.get() == "delete":
                    content = content_mark(m.delete_drawn(sel))      # the question shown, with who reads the place
                elif sel is not None and place_op.get() == "rename":
                    content = content_mark(m.rename_readers(sel))    # who is changed with it, as the form says
            elif kind == "shared":
                asked = pending.get()
                what.append(asked["shared"].text if asked else None)
            elif kind == "check":
                held = drawn_as.get("history")          # "I checked it" is about the whole recipe
                what.append(held[1] if held and held[0] is m else None)
        return f"{stamp(kind, *what)}:{content}"

    def form_div(kind: str, *content: Any, **extra: Any):
        return ui.div(*content, **{"data-drawn": stands_for(kind)}, **extra)

    def drawn_now(sent: str, kind: str) -> bool:
        """True when `sent` stands for a form as it would be drawn now. A form of the right panel also when only writes made from this screen changed what it writes."""
        if kind != "panel":
            return sent == stands_for(kind)
        prefix, _, seen = sent.rpartition(":")
        entry, m = shown_forms.get(prefix), current()
        with reactive.isolate():
            key = selected.get()
        if entry is None or m is None or entry[0] is not m or entry[1] != key:
            return False
        now = entry[2](m)
        passed = set()
        while seen != now:
            if seen in passed or (prefix, seen) not in own:
                return False
            passed.add(seen)
            seen = own[(prefix, seen)]
        return True

    def boxes_sent() -> tuple:
        with reactive.isolate():
            return tuple(tuple(one) for one in val("typed_boxes") or ())

    def start_writing(m: ScreenModel, sent: str) -> None:
        before = {prefix: entry[2](m) for prefix, entry in shown_forms.items() if entry[0] is m}
        writing.update(m=m, before=before, sent=sent, boxes=boxes_sent())

    def own_write() -> None:
        if not writing:
            return
        held = dict(writing)
        writing.clear()
        m = current()
        if m is not held["m"]:
            return
        for prefix, before in held["before"].items():
            after = shown_forms[prefix][2](m)
            if after != before:
                own[(prefix, before)] = after
        last_write.update(sent=held["sent"], boxes=held["boxes"])

    def chosen_part_gone(m: ScreenModel, kind: str) -> bool:
        """True when the form of a click is about the part chosen and the recipe no longer has that part ("add", "check" and "shared" are about something else)."""
        with reactive.isolate():
            key = selected.get()
        return kind not in ("add", "check", "shared") and bool(key) and m.selection(key) is None

    def from_another_form(kind: str, sent: str = "drawn_from") -> bool:
        """True when nothing is to be written for this click (or file): the form it came from is not the one that stands for what would be written now, or its part was
        changed by somebody else since it was drawn. It is then said, and what was typed is kept (`say`)."""
        writing.clear()
        m = current()
        value = val(sent, "")
        if m is not None:
            m.session.reread()                  # another window of the app may have written the draft
            if drawn_now(value, kind) and not chosen_part_gone(m, kind):
                start_writing(m, value)
                return False
        if kind in ("shared", "branch", "place") and (value, boxes_sent()) == (last_write.get("sent"), last_write.get("boxes")):
            return True                         # the click that made the change, sent twice
        say(CHANGED_MEANWHILE)
        changed()
        return True

    @reactive.effect
    @reactive.event(input.typed_from)
    def _typed_in_a_replaced_form():
        value = str(input.typed_from())
        if not drawn_now(value, kind_of(value)):
            typed.say_not_saved()

    @reactive.effect
    @reactive.event(input.lost_boxes)
    def _lost_while_drawn():
        """Text typed while its box was drawn again with a value somebody else had written: the browser cannot put it back, so it is kept here."""
        keep_text(input.lost_boxes())
        typed.say_not_saved()

    @render.ui
    def kept_view():
        held = kept.get()
        if not held:
            return ui.div()
        return ui.div(ui.div(words.KEPT_TITLE, class_="spv-bp-h"),
                      *[ui.div(ui.strong(f"{label}: "), ui.div(value, class_="spv-bp-pre"), class_="spv-bp-nodenote") for label, value in held],
                      ui.input_action_button("kept_close", words.KEPT_CLOSE, class_="spv-bp-btn"), class_="spv-bp-note", id=ns("kept_text"), role="status")

    @reactive.effect
    @reactive.event(input.kept_close)
    def _kept_close():
        kept.set(())

    def close_step_form() -> None:
        adding.set(False)
        editing.set(None)
        chosen_action.set("")

    def step_index() -> Optional[int]:
        held = editing.get()
        return None if held is None else held.index

    def open_session(sess, notes=()) -> None:
        m = ScreenModel(sess, settings)
        kept.set(())
        typed.drop()
        refused_cells.clear()
        shown_forms.clear()
        own.clear()
        panels.layer.set(None)                      # a form of the draft left does not belong to this one
        model.set(m)
        selected.set(m.first_key())
        adding.set(False)
        editing.set(None)
        pending.set(None)
        show_home.set(False)
        export_kind.set("")
        stage.set("work")
        say(" ".join(notes))
        changed()

    def current() -> Optional[ScreenModel]:
        return model.get()

    def sel_of(m: ScreenModel) -> Optional[Selection]:
        key = selected.get()
        return m.selection(key) if key else None

    if settings.helper is not None:       # the Claude helper's tab (BP-S20): its outputs and handlers are registered here, in this module's namespace
        settings.helper.mount(input, output, session, ScreenHooks(current, rev, changed, say, settings.folder))

    # ------------------------------------------------------------------ top bar and messages
    # The FRAME of the screen (title bar, the start view's sessions) is drawn in advance (`suspend_when_hidden=False`): Shiny draws an output in a closed user space only
    # when it is shown, and that waits for the server, which is busy while a recipe opens (HOME). The outputs that read the recipe or its data are not drawn in advance.
    @output(suspend_when_hidden=False)
    @render.ui
    def top_bar():
        rev.get()
        m = model.get()
        if m is None or stage.get() == "start":
            return ui.div(ui.div(ui.span("BLUEPRINT", class_="spv-bp-title"),
                                 ui.span("Make a recipe: start from your data files, or import a recipe file.", class_="spv-bp-sub"), class_="spv-bp-titles"), class_="spv-bp-bar")
        return ui.div(
            ui.div(ui.div(ui.span("BLUEPRINT", class_="spv-bp-title"),
                          ui.span(f"Session: {m.session.name} (draft of {m.session.recipe_id}.yaml)", class_="spv-bp-sub"), class_="spv-bp-titles"),
                   ui.input_action_button("undo", "Undo", class_="spv-bp-btn", disabled=None if m.can_undo() else True),
                   ui.input_action_button("redo", "Redo", class_="spv-bp-btn", disabled=None if m.can_redo() else True),
                   ui.input_action_button("add_table_open", "Add a table from a data file", class_="spv-bp-btn"),
                   ui.input_action_button("new_recipe", "New recipe", class_="spv-bp-btn"),
                   ui.input_action_button("import_recipe", "Import recipe", class_="spv-bp-btn"),
                   ui.input_action_button("sessions", "Sessions", class_="spv-bp-btn"),
                   ui.input_action_button("export_home_open", "Export for HOME", class_="spv-bp-btn"),
                   ui.input_action_button("export_session_open", "Export session", class_="spv-bp-btn"),
                   class_="spv-bp-row"),
            # items 638, 639: the line of the recipe in use. "?Recipe" opens the tab "Recipe text", "?Recipe guide" the tab "Guide"
            ui.div(ui.input_action_button("show_recipe", "?Recipe", class_="spv-bp-btn", title="Read the recipe of this draft (the tab Recipe text)"),
                   ui.input_action_button("show_guide", "?Recipe guide", class_="spv-bp-btn", title="Read the guide of this draft's recipe (the tab Guide)"), class_="spv-bp-row"),
            ui.div(ui.span(m.check_sentence(), class_="spv-bp-check", id=ns("check_line")),
                   ui.input_action_button("see_why", "See why", class_="spv-bp-btn"), class_="spv-bp-row"),
            class_="spv-bp-bar")

    # ------------------------------------------------------------------ export for HOME and export of the session (design 6.2, 6.4, 8.1, 8.2)
    @render.ui
    def export_home_note():
        """The words of the Export for HOME box, apart from it: they follow the recipe, and the box (with the folder the user types) is not drawn again for that."""
        rev.get()
        m = model.get()
        if m is None:
            return ui.div()
        files = m.export_data_files()
        return ui.div(f"Export for HOME. {m.export_id_words(date.today())} The recipe is exported only when every table has example data, every table is built and every "
                      "figure drawn (building, saving and Export session are never stopped). BLUEPRINT writes a new folder and never into HOME's recipe folder; you move it there yourself.",
                      ui.div("The data files are left out: none is copied." if val("export_no_data", False) else "Data files that will be copied: " + (", ".join(files) if files else "none") + ".",
                             class_="spv-bp-nodenote"), class_="spv-bp-note")

    export_ran: reactive.Value[bool] = reactive.Value(False)     # the export box shows the run of the last press

    @render.ui
    def export_report():
        rev.get()
        m = model.get()
        report = m.run_report() if m is not None and export_ran.get() else None
        if report is None:
            return ui.div()
        return ui.div(ui.strong(report.summary), *_run_lines(report.lines), class_="spv-bp-note" + ("" if report.complete else " spv-bp-bad"), id=ns("export_run"), role="alert")

    @render.ui
    def export_panel():
        # Not `rev`: a redraw of the box can overwrite what is being typed. Each box has its own folder input, so one never takes the other's folder.
        kind = export_kind.get()
        m = model.get()
        if not kind or m is None:
            return ui.div()
        target_id = "export_home_target" if kind == "home" else "export_session_target"
        with reactive.isolate():                       # a click must not draw the box again (R4); the folder the user wrote is kept
            folder = val(target_id, "") or str(m.default_export_folder())
        if kind == "home":
            return ui.div(
                ui.output_ui("export_home_note"),
                ui.input_text("export_home_target", "Write the folder into", value=folder, width="100%"),
                ui.input_checkbox("export_no_data", "Do not include the data files (for example private data)", value=False),
                ui.input_action_button("export_home_do", "Export for HOME", class_="spv-bp-btn spv-bp-primary"),
                ui.input_action_button("export_close", "Close", class_="spv-bp-btn"), ui.output_ui("export_report"), class_="spv-bp-export", id=ns("export_box"))
        return ui.div(
            ui.div("Export session. One zip file with the card, the recipe files, the example data and the journal. It holds no key and no path of the computer that runs the app. "
                   "It keeps unfinished work too.", class_="spv-bp-note"),
            ui.input_text("export_session_target", "Write the zip file into", value=folder, width="100%"),
            ui.input_checkbox("export_with_data", "Include the copies of the data files", value=False),
            ui.input_action_button("export_session_do", "Export session", class_="spv-bp-btn spv-bp-primary"),
            ui.input_action_button("export_close", "Close", class_="spv-bp-btn"), class_="spv-bp-export", id=ns("export_box"))

    @reactive.effect
    @reactive.event(input.export_home_open)
    def _export_home_open():
        export_ran.set(False)
        export_kind.set("home")
        changed()

    @reactive.effect
    @reactive.event(input.export_session_open)
    def _export_session_open():
        export_kind.set("session")
        changed()

    @reactive.effect
    @reactive.event(input.export_close)
    def _export_close():
        export_kind.set("")
        changed()

    @reactive.effect
    @reactive.event(input.export_home_do)
    def _export_home_do():
        m = model.get()
        target = (val("export_home_target", "") or "").strip()
        if m is None or not target:
            say("Write the folder to export into.")
            changed()
            return
        with _run_progress() as progress:
            _done, words = m.export_for_home(Path(target).expanduser(), date.today(), with_data=not val("export_no_data", False), progress=progress)
        export_ran.set(True)
        say(words)
        changed()

    @reactive.effect
    @reactive.event(input.export_session_do)
    def _export_session_do():
        m = model.get()
        target = (val("export_session_target", "") or "").strip()
        if m is None or not target:
            say("Write the folder to export into.")
            changed()
            return
        zip_path = Path(target).expanduser() / f"{m.session.name}_{date.today().isoformat()}.zip"
        try:
            written = store.export_session(m.session.id, zip_path, include_data=bool(val("export_with_data", False)))
            say(f"Session exported to {written}. It holds no key and no path of the computer that runs the app.")
        except (SessionRefused, OSError) as error:
            say(str(error))
        changed()

    @render.ui
    def message_line():
        rev.get()
        text = message.get()
        return ui.div(text, class_="spv-bp-message", role="status", id=ns("message_text")) if text else ui.div()

    @render.ui
    def next_step():
        """What the open recipe still needs that the user must do next: it stays while it is true, whatever the message line says meanwhile."""
        rev.get()
        m = model.get()
        if m is None or stage.get() != "work" or not m.metadata_needs_join():
            return ui.div()
        return ui.div(words.METADATA_JOIN_LINE, class_="spv-bp-note", id=ns("next_step_text"))

    def current_stage() -> str:
        return stage.get() if (stage.get() != "work" or model.get() is not None) else "start"

    @output(suspend_when_hidden=False)
    @render.text
    def stage_name():
        return current_stage()

    # ------------------------------------------------------------------ start: sessions and import
    @render.ui
    def outside_prompt():
        rev.get()
        if not outside.get():
            return ui.div()
        return ui.div("The recipe includes files outside its own folder. Copy them into the draft?",
                      ui.input_action_button("import_copy", "Copy them into the draft", class_="spv-bp-btn"),
                      ui.input_action_button("import_cancel", "Cancel", class_="spv-bp-btn"), class_="spv-bp-note")

    @output(suspend_when_hidden=False)      # part of the frame, see `top_bar`
    @render.ui
    def sessions_list():
        if current_stage() != "start":      # drawn in advance also while hidden: listing checks every session's journal, so not at each edit of an open one
            return ui.div()
        rev.get()
        entries = store.list()
        rows = []
        for e in entries:
            if e.problem:
                rows.append(ui.div(ui.span(f"{e.name}: cannot be opened. {e.problem}"), class_="spv-bp-row"))
                continue
            ask = confirm_delete.get() == e.id
            rows.append(ui.div(
                ui.span(f"{e.name} ({e.recipe_id}, changed {e.last_change[:16]})"),
                ui.tags.button("Open", type="button", class_="spv-bp-btn", onclick=_click(ns("open_session"), e.id)),
                (ui.tags.button(f"Delete {e.name} and everything in it? Yes", type="button", class_="spv-bp-btn spv-bp-danger", onclick=_click(ns("delete_yes"), e.id))
                 if ask else ui.tags.button("Delete", type="button", class_="spv-bp-btn", onclick=_click(ns("delete_ask"), e.id))),
                class_="spv-bp-row"))
        return ui.div(*(rows or [ui.div("No session yet.", class_="spv-bp-note")]))

    @reactive.effect
    @reactive.event(input.open_session)
    def _open():
        try:
            open_session(store.open(str(input.open_session())))
        except SessionRefused as error:
            say(error.reason if hasattr(error, "reason") else str(error))
            changed()

    @reactive.effect
    @reactive.event(input.delete_ask)
    def _delete_ask():
        confirm_delete.set(str(input.delete_ask()))
        changed()

    @reactive.effect
    @reactive.event(input.delete_yes)
    def _delete_yes():
        sid = str(input.delete_yes())
        try:
            store.delete(sid)
            say("Session deleted.")
        except SessionRefused as error:
            say(str(error))
        confirm_delete.set(None)
        m = model.get()
        if m is not None and m.session.id == sid:
            model.set(None)
            stage.set("start")
        changed()

    @reactive.effect
    @reactive.event(input.sessions)
    def _sessions():
        stage.set("start")
        changed()

    def _import(copy_outside: bool) -> None:
        path = (outside.get() if copy_outside and outside.get() else (val("import_path", "") or "")).strip()
        if not path:
            say("Write the path of the recipe file to import.")
            changed()
            return
        try:
            result = store.import_recipe(path, copy_outside=copy_outside)
        except OutsideIncludes:
            outside.set(path)
            say("")
            changed()
            return
        except SessionRefused as error:
            say(str(error))
            changed()
            return
        outside.set(None)
        text = f"Imported {result.session.recipe_id}.yaml into a new session. The original file is not changed. " + " ".join(result.notes)
        open_session(result.session, (text, f"Check: {ScreenModel(result.session, settings).check_line()}."))

    @reactive.effect
    @reactive.event(input.do_import)
    def _do_import():
        _import(False)

    @reactive.effect
    @reactive.event(input.import_recipe)
    def _import_open():
        stage.set("start")
        changed()

    @reactive.effect
    @reactive.event(input.import_copy)
    def _import_copy():
        _import(True)

    @reactive.effect
    @reactive.event(input.import_cancel)
    def _import_cancel():
        outside.set(None)
        say("Import cancelled. Nothing was written.")
        changed()

    # ------------------------------------------------------------------ new recipe from data files (design 14.2)
    def _new_open():
        up = uploads.get()
        if up is not None:
            up.close()
        uploads.set(UploadedFiles(test_lab_offered=settings.test_lab_offered))
        card_keys.clear()
        card_choices.clear()
        upload_rev.set(upload_rev.get() + 1)
        ui.update_text("new_id", value="")
        ui.update_text("new_label", value="")
        stage.set("new")
        say("New recipe. Give it a short id (letters, digits, _ or -). The file will be <id>.yaml in this BLUEPRINT session. Nothing in HOME changes. Next: add your data files.")
        changed()

    @reactive.effect
    @reactive.event(input.new_recipe)
    def _new_from_bar():
        _new_open()

    @reactive.effect
    @reactive.event(input.start_new)
    def _new_from_start():
        _new_open()

    @reactive.effect
    @reactive.event(input.data_files)
    def _files_given():
        up = uploads.get()
        files = input.data_files()
        if up is None or not files:
            return
        keep_choices(up)      # before the cards are drawn again: what the user chose for the files already there
        taken, refused = up.add_pick([(f["name"], f["datapath"]) for f in files])
        say(words.files_taken(taken, refused))      # ONE line for THIS upload: the refusal of an earlier upload is replaced, not left beside the files that now take (Eve's report 349)
        upload_rev.set(upload_rev.get() + 1)
        changed()

    @reactive.calc
    def read_infos() -> List[TableInfo]:
        upload_rev.get()
        up = uploads.get()
        if up is None or not up.names:
            return []
        try:
            return up.read()
        except Exception as error:  # noqa: BLE001 - the file is the user's: the reason is shown, nothing else changes
            return [str(error)]  # type: ignore[list-item]

    card_keys: Dict[str, str] = {}              # file name -> the part of its cards' input ids (cleared with each new recipe)
    card_choices: Dict[str, CardChoice] = {}    # file name -> what the user chose on its card, so that a redraw shows it again (R4)

    def key_of_file(name: str) -> str:
        if name not in card_keys:
            card_keys[name] = card_key(name, tuple(card_keys.values()))
        return card_keys[name]

    def keep_choices(up: UploadedFiles) -> None:
        for name in up.names:
            k = card_keys.get(name)
            if k is None:
                continue
            old = card_choices.get(name, CardChoice(""))
            card_choices[name] = CardChoice(str(val(f"tid_{k}", old.table_id)), str(val(f"idcol_{k}", old.id_column)), str(val(f"kind_{k}", old.kind)))

    def table_id_of(info: TableInfo) -> str:
        return str(val(f"tid_{key_of_file(info.file.name)}", "") or info.table_id).strip()

    def _key(name: str) -> str:
        return "".join(c if c.isalnum() else "_" for c in name)

    @render.ui
    def new_recipe_files():
        infos = read_infos()
        parts: List[Any] = []
        if infos and isinstance(infos[0], str):
            parts.append(ui.div(f"A file could not be read: {infos[0]}", class_="spv-bp-note spv-bp-bad"))
            infos = []
        if infos:
            parts.append(ui.div(words.NEW_RECIPE_ASKS, class_="spv-bp-note"))
        for info in infos:
            k = key_of_file(info.file.name)
            was = card_choices.get(info.file.name, CardChoice(info.table_id))
            idcols = id_column_choices([c.header for c in info.columns], was.kind)
            parts.append(ui.div(
                ui.div(ui.strong(info.file.name), f" ({info.rows} rows)", class_="spv-bp-h"),
                ui.input_text(f"tid_{k}", "Table id", value=was.table_id, width="220px"),
                ui.output_ui(f"clash_{k}"),
                ui.input_select(f"idcol_{k}", "Column that holds the id of each row", choices=idcols, selected=was.id_column if was.id_column in idcols else "", width="320px"),
                ui.output_ui(f"idnote_{k}"),
                ui.output_ui(f"noid_{k}"),
                ui.input_select(f"kind_{k}", "What kind of table is it?", choices={"": words.KIND_NOT_CHOSEN} | words.KIND_CHOICES,
                                selected=was.kind if was.kind in words.KIND_CHOICES else "", width="320px"),
                ui.input_action_button(f"preview_{k}", words.PREVIEW_BUTTON, class_="spv-bp-btn"),
                class_="spv-bp-filecard"))
        if infos:
            parts.append(ui.div(words.NO_JOIN_YET, class_="spv-bp-note"))
            parts.append(ui.input_action_button("create_session", "Create the recipe", class_="spv-bp-btn spv-bp-primary"))
        return ui.div(*parts)

    clash_outputs: set = set()

    @reactive.calc
    def card_clashes() -> Dict[str, str]:
        infos = [i for i in read_infos() if not isinstance(i, str)]
        return id_clashes([(i.file.name, table_id_of(i), str(val(f"kind_{key_of_file(i.file.name)}", ""))) for i in infos])

    def _clash_output(k: str) -> None:
        """The note under the table id of one card: an output of its own, so that typing never draws the cards again (R4)."""
        @output(id=f"clash_{k}")
        @render.ui
        def _clash():
            upload_rev.get()
            name = next((n for n, key in card_keys.items() if key == k), "")
            text = card_clashes().get(name, "")
            return ui.div(text, class_="spv-bp-note spv-bp-bad", role="alert") if text else ui.div()

        @output(id=f"idnote_{k}")
        @render.ui
        def _id_note():
            return ui.div(words.METADATA_NEEDS_ID, class_="spv-bp-note") if val(f"kind_{k}", "") == KIND_METADATA else ui.div()

        @reactive.effect
        @reactive.event(lambda: val(f"kind_{k}", ""))
        def _id_choices():
            """The list of id columns of one card follows the kind of its table; a choice that the kind does not offer goes back to "Choose..."."""
            info = next((i for i in read_infos() if not isinstance(i, str) and card_keys.get(i.file.name) == k), None)
            if info is None:
                return
            choices = id_column_choices([c.header for c in info.columns], str(val(f"kind_{k}", "")))
            chosen = str(val(f"idcol_{k}", ""))
            ui.update_select(f"idcol_{k}", choices=choices, selected=chosen if chosen in choices else "")

    def _no_id_output(k: str) -> None:
        """The warning under the id column of one card: an output of its own, as the note under the table id is."""
        @output(id=f"noid_{k}")
        @render.ui
        def _no_id():
            upload_rev.get()
            chosen = str(val(f"idcol_{k}", ""))
            info = next((i for i in read_infos() if not isinstance(i, str) and key_of_file(i.file.name) == k), None)
            text = empty_id_warning(info, chosen) if info is not None else ""
            return ui.div(text, class_="spv-bp-note spv-bp-bad", role="alert") if text else ui.div()

    @reactive.effect
    def _clash_outputs():
        for info in [i for i in read_infos() if not isinstance(i, str)]:
            k = key_of_file(info.file.name)
            if k not in clash_outputs:
                clash_outputs.add(k)
                _clash_output(k)
                _no_id_output(k)

    previews_seen: Dict[str, int] = {}

    @reactive.effect
    def _preview_popup():
        """A click on "Preview" of a file opens the popup of that file: the first rows as read and the proposed type of each column (nothing is changed by it)."""
        for info in [i for i in read_infos() if not isinstance(i, str)]:
            k = key_of_file(info.file.name)
            clicks = val(f"preview_{k}", 0) or 0
            if not clicks:
                previews_seen.pop(k, None)      # the button was drawn again (the files changed): its count starts from 0, so the next click is a new one
            elif clicks != previews_seen.get(k):
                previews_seen[k] = clicks
                with reactive.isolate():
                    chosen, kind, table_id = str(val(f"idcol_{k}", "")), str(val(f"kind_{k}", "")), table_id_of(info)
                ui.modal_show(_preview_modal(preview_of(info, id_column=None if kind == KIND_ADDITIONAL else chosen, table_id=table_id)))

    def _preview_modal(pv):
        head = ui.tags.thead(ui.tags.tr(*[ui.tags.th(h, ui.tags.br(), ui.tags.span(t, class_="spv-bp-note")) for h, t in zip(pv.headers, pv.types)]))
        body = ui.tags.tbody(*[ui.tags.tr(*[ui.tags.td(v) for v in row]) for row in pv.first_rows])
        notes = [f"{h}: {n}" for h, n in zip(pv.headers, pv.notes) if n]
        return dialogs.modal(ui.div(ui.div(words.preview_line(len(pv.first_rows), pv.rows), class_="spv-bp-note"),
                               ui.div(ui.tags.table(head, body, class_="spv-bp-table"), class_="spv-bp-tablewrap"),
                               *([ui.div(ui.strong("Notes on the proposed types"), ui.tags.ul(*[ui.tags.li(n) for n in notes]), class_="spv-bp-note")] if notes else []),
                               id="new_recipe_preview"),
                        title=words.preview_title(pv.table_id), easy_close=True, size="xl", footer=ui.modal_button("Close"))

    def _types():
        m = current()
        if m is not None:
            return m.type_names()
        from utils.polars_types import text_dtype_names
        return tuple(text_dtype_names())

    @reactive.effect
    @reactive.event(input.cancel_new)
    def _cancel_new():
        up = uploads.get()
        if up is not None:
            up.close()
        uploads.set(None)
        stage.set("work" if model.get() is not None else "start")
        say("")
        changed()

    @reactive.effect
    @reactive.event(input.create_session)
    def _create():
        up = uploads.get()
        infos = [i for i in read_infos() if not isinstance(i, str)]
        if up is None or not infos:
            say("Add your data files first.")
            changed()
            return
        recipe_id = str(val("new_id", "") or "").strip()
        tables = []
        for info in infos:
            k = key_of_file(info.file.name)
            chosen = val(f"idcol_{k}", "")
            kind = str(val(f"kind_{k}", "") or "")
            if kind == KIND_METADATA and chosen not in {c.header for c in info.columns}:      # also "no id column" left from before the kind was chosen
                say(f"{words.METADATA_NEEDS_ID} Choose it for {info.file.name}. Nothing was written.")
                changed()
                return
            if not chosen:
                say(f"Say which column of {table_id_of(info)} holds the id of each row, or that the table has none. Nothing was written.")
                changed()
                return
            if kind not in words.KIND_CHOICES:
                say(words.kind_not_chosen(info.file.name))
                changed()
                return
            tables.append(TableChoice(info.file, None if chosen == "__none__" else chosen, table_id=table_id_of(info), kind=kind))
        try:
            created: Created = create_session(store, recipe_id, str(val("new_label", "") or "").strip() or None, tables)
        except (ScaffoldRefused, SessionRefused) as error:
            say(getattr(error, "reason", None) or str(error))
            changed()
            return
        up.close()
        uploads.set(None)
        open_session(created.session, tuple(x for x in (words.created_line(len(tables), any(t.kind == KIND_METADATA for t in tables)),) if x) + tuple(created.notes))

    # ------------------------------------------------------------------ add a table to the open recipe (D-1381)
    @output(suspend_when_hidden=False)
    @render.text
    def add_table_state():
        return "yes" if add_open.get() and stage.get() == "work" else "no"

    def _add_close(text: str = "") -> None:
        up = add_up.get()
        if up is not None:
            up.close()
        add_up.set(None)
        add_open.set(False)
        say(text)
        changed()

    @reactive.effect
    @reactive.event(input.add_table_open)
    def _add_open():
        up = add_up.get()
        if up is not None:
            up.close()
        add_up.set(UploadedFiles(test_lab_offered=settings.test_lab_offered))
        add_rev.set(add_rev.get() + 1)
        add_open.set(True)
        export_kind.set("")
        say("Add a table. Choose one data file. It is checked as a new recipe's files are. Nothing changes in the recipe until you add it.")
        changed()

    @reactive.effect
    @reactive.event(input.add_table_close)
    def _add_cancel():
        _add_close("")

    @reactive.effect
    @reactive.event(input.add_table_file)
    def _add_file_given():
        up = add_up.get()
        files = input.add_table_file()
        if up is None or not files:
            return
        f = files[0]
        too_large = size_refusal(f["datapath"], f["name"])
        if too_large:
            say(too_large)
            return
        before = list(up.names)
        try:
            with open(f["datapath"], "rb") as handle:
                up.add(f["name"], handle.read())
            for name in before:                 # the new file replaces the old one only when it was accepted
                if name != Path(f["name"]).name:
                    up.remove(name)
            say("")      # the refusal of an earlier file is not left beside the file that now takes
        except (OSError, ScaffoldRefused) as error:
            say(str(error))
        add_rev.set(add_rev.get() + 1)
        changed()

    @reactive.calc
    def add_info() -> Any:
        add_rev.get()
        up = add_up.get()
        if up is None or not up.names:
            return None
        try:
            return up.read()[0]
        except Exception as error:  # noqa: BLE001 - the file is the user's: the reason is shown (one plain line), nothing is written
            return str(error)

    def add_kind() -> str:
        """The kind of table chosen (D-1404). The metadata is not offered when the recipe has one, so a stale choice falls back to a data table."""
        kind = str(val("add_table_kind", KIND_DATA) or KIND_DATA)
        m = current()
        if kind == KIND_METADATA and m is not None and m.has_metadata():
            return KIND_DATA
        return kind if kind in (KIND_DATA, KIND_ADDITIONAL, KIND_METADATA) else KIND_DATA

    @render.ui
    def add_table_kind_ui():
        rev.get()
        m = current()
        choices = {KIND_DATA: "A data table", KIND_ADDITIONAL: "Additional data (a look-up table)"}
        counted = entity_words(m.raw() if m is not None else None).plural        # the word of the open recipe
        note = f"The metadata describes the {counted} of the other tables: join it with a left join from a data table in tier 1, and the recipe needs another table."
        if m is not None and m.has_metadata():
            note = "This recipe already has a metadata table: a recipe has only one, so the metadata is not offered."
        else:
            choices[KIND_METADATA] = "The metadata"
        chosen = isolate_kind(choices)
        return ui.div(ui.input_radio_buttons("add_table_kind", "What kind of table is it?", choices=choices, selected=chosen, inline=False),
                      ui.div(note, class_="spv-bp-note spv-bp-kind-note"))

    def isolate_kind(choices: Dict[str, str]) -> str:
        with reactive.isolate():
            kind = str(val("add_table_kind", KIND_DATA) or KIND_DATA)
        return kind if kind in choices else KIND_DATA

    @render.ui
    def add_table_details():
        kind = add_kind()
        info = add_info()
        if info is None:
            return ui.div()
        if isinstance(info, str):
            return ui.div(f"This file cannot be added: {info}. Nothing was written.", class_="spv-bp-note spv-bp-bad")
        cols = [ui.tags.tr(ui.tags.td(c.header), ui.tags.td(ui.input_select(f"atype_{_key(c.header)}", None, choices=list(_types()), selected=c.type, width="150px")),
                           ui.tags.td(column_note(c, info.rows)))
                for c in info.columns]
        return form_div(
            "add",
            ui.div(ui.strong(info.file.name), f" ({info.rows} rows)", class_="spv-bp-h"),
            (ui.div("The recipe calls this table 'metadata_schema'.", class_="spv-bp-note") if kind == KIND_METADATA
             else ui.input_text("add_table_id", "Table id", value=info.table_id, width="220px")),
            (ui.div("Additional data takes no part in the completion of the ids: no id column is asked.", class_="spv-bp-note") if kind == KIND_ADDITIONAL
             else ui.input_select("add_table_idcol", "Column that holds the id of each row", choices=id_column_choices([c.header for c in info.columns], kind),
                                  width="320px")),
            ui.div(words.METADATA_NEEDS_ID, class_="spv-bp-note") if kind == KIND_METADATA else ui.div(),
            ui.tags.table(ui.tags.thead(ui.tags.tr(ui.tags.th("Column"), ui.tags.th("Type"), ui.tags.th("Note"))), ui.tags.tbody(*cols), class_="spv-bp-table"),
            ui.div(f"The table is added as {_KIND_SAYS[kind]} with an empty tier 1. Join it to the others afterwards. The data file is copied into this session and is not part of undo.", class_="spv-bp-note"),
            ui.input_action_button("add_table_do", "Add the table", class_="spv-bp-btn spv-bp-primary"),
            class_="spv-bp-filecard")

    @reactive.effect
    @reactive.event(input.add_table_do)
    def _add_do():
        m = current()
        info = add_info()
        if m is not None and info is not None and from_another_form("add"):
            return
        if m is None or info is None or isinstance(info, str):
            say("Choose a data file first.")
            changed()
            return
        kind = add_kind()
        chosen = words.NO_ID_CHOICE if kind == KIND_ADDITIONAL else val("add_table_idcol", "")
        if kind == KIND_METADATA and chosen not in {c.header for c in info.columns}:
            say(f"{words.METADATA_NEEDS_ID} Choose it for {info.file.name}. Nothing was written.")
            changed()
            return
        if not chosen:
            say(f"Say which column of {info.file.name} holds the id of each row, or that the table has none. Nothing was written.")
            changed()
            return
        overrides = {c.header: val(f"atype_{_key(c.header)}", c.type) for c in info.columns if val(f"atype_{_key(c.header)}", c.type) != c.type}
        given = None if kind == KIND_METADATA else str(val("add_table_id", "") or "").strip() or None
        choice = TableChoice(info.file, None if chosen == "__none__" else chosen, table_id=given, types=overrides)
        result = m.add_table(choice, kind)
        if isinstance(result, Done):
            add_up.get().close()
            add_up.set(None)
            add_open.set(False)
        finish(result)

    # ------------------------------------------------------------------ the tree
    @render.ui
    def tree_view():
        rev.get()
        m = model.get()
        if m is None:
            return ui.div()
        chosen = selected.get()
        lines = []
        for node in m.tree():
            cls = "spv-bp-node" + (" spv-bp-chosen" if node.key == chosen else "") + (" spv-bp-heading" if node.kind == "heading" else "")
            label = [ui.span(node.label)]
            if node.note:
                label.append(ui.span(f" ({node.note})", class_="spv-bp-nodenote"))
            if node.problems:
                label.append(ui.span(f" ! ({node.problems} to look at)", class_="spv-bp-problem"))
            if node.infos:
                label.append(ui.span(f" i ({node.infos} to read)", class_="spv-bp-info"))
            if node.kind == "heading":
                lines.append(ui.div(*label, class_=cls, style=f"padding-left:{node.depth * 10}px"))
            else:
                lines.append(ui.tags.button(*label, type="button", class_=cls, style=f"padding-left:{node.depth * 10}px",
                                            onclick=_click(ns("pick"), node.key), **{"aria-current": "true" if node.key == chosen else "false"}))
        return ui.div(*lines, class_="spv-bp-tree")

    def pick(key: str) -> None:
        """Choose a node of the tree: a click on its line, or a click on its dot on the map (one selection, two ways, design 3). A click on the place already
        shown changes nothing: what is open and typed stays."""
        with reactive.isolate():
            if key == selected.get():
                return
        typed.drop()
        refused_cells.clear()
        selected.set(key)
        adding.set(False)
        editing.set(None)
        place_op.set("")
        pending.set(None)
        say("")
        changed()

    @reactive.effect
    @reactive.event(input.pick)
    def _pick():
        pick(str(input.pick()))

    def open_place_op(op: str) -> None:
        """The map's menu asks for the rename or delete form of the selected named place; the form itself is in the right panel."""
        place_op.set(op if op in ("rename", "delete") else "")
        typed.drop("step", "comment", "place")
        adding.set(False)
        editing.set(None)
        pending.set(None)
        say("")
        changed()

    bring = into_view.mount(input, output, session)      # the tabs lie below the map: what opens one brings it into view

    def show_text_tab() -> None:
        bring(f"#{ns('text_body')} :is(.{TEXT_CLASS}, textarea)")      # read-only text or the editable box

    map_asked: reactive.Value[int] = reactive.Value(0)      # a press of the map's "Show in the recipe text": the list is drawn again with the file it asks for

    def show_map_text() -> None:
        with reactive.isolate():
            count = map_asked.get()
        map_asked.set(count + 1)
        show_text_tab()

    map_server(input, output, session, model=model, rev=rev, selected=selected, pick=pick, text_wanted=text_wanted, place_act=open_place_op, text_opened=show_map_text)

    # ------------------------------------------------------------------ the lines of the box a person works in (D-1154, field_mark.py)
    worked_in: reactive.Value[Optional[tuple]] = reactive.Value(None)      # (model, chosen part, path, the list item the path goes through as it was)

    def written_elsewhere(m: ScreenModel) -> bool:
        """True when the draft was changed since the page was drawn (another window): the boxes of the page may then stand for other lines, so no mark is shown."""
        held = drawn_as.get("history")
        return held is not None and held[0] is m and held[1] != m.history()

    def found_lines(m: ScreenModel, path: tuple):
        m.session.reread()                          # another window of the app may have written the draft
        return field_mark.find(m.session.recipe_file, m.session.recipe_folder, path)

    @reactive.effect
    @reactive.event(input.field_at)
    def _field_at():
        m, got = current(), field_mark.read(input.field_at())
        if m is None or got is None or got[0] != selected.get():
            return
        held = (m, got[0], got[1], field_mark.list_item_mark(m.raw(), got[1]), m.history())
        if held != worked_in.get():
            worked_in.set(held)
        if written_elsewhere(m):
            return
        try:
            name = found_lines(m, got[1]).name
        except EditRefused:
            return                                  # the line above the text says why
        text_wanted.set(name)                       # the tab shows the file that holds the value, when it is drawn and when it is there already
        ui.update_select("text_file", selected=name)

    @reactive.calc
    def mark_now():
        """(the found lines, None) or (None, why they cannot be found) or (None, None): no box, another part chosen, another step or layer stands where it was, or
        the draft was changed elsewhere since the page was drawn."""
        rev.get()
        val("text_file")          # another file shown is drawn from the files as they are now: the lines are looked up again
        m, held = model.get(), worked_in.get()
        if m is None or held is None or held[0] is not m or held[1] != selected.get():
            return None, None
        if written_elsewhere(m) or field_mark.list_item_mark(m.raw(), held[2]) != held[3]:
            return None, None
        try:
            return found_lines(m, held[2]), None
        except EditRefused as refusal:
            return None, refusal.reason

    @render.ui
    def text_waiting():
        """The files other than the one shown whose box holds text that is not applied."""
        text_tick.get()
        rev.get()
        m, shown = model.get(), val("text_file")
        if m is None:
            return ui.div()
        names = [n for n, _ in m.files() if n != shown and text_drafts.holds(_text_key(m, n))]
        return ui.div(words.TEXT_WAITING.format(names=", ".join(names)), class_="spv-bp-nodenote", role="status", id=ns("text_waits")) if names else ui.div()

    @render.ui
    def text_mark():
        text_tick.get()
        found, why = mark_now()
        m, name = model.get(), val("text_file")
        if why:
            return ui.div(words.MARK_NOT_POSSIBLE.format(why=why), class_="spv-bp-nodenote", role="status")
        if found is None or m is None:
            return ui.div()
        out: List[Any] = [ui.div(field_mark.sentence(found), class_="spv-bp-note", id=ns("mark_words"), role="status")]
        if name != found.name:
            out.append(ui.div(words.MARK_OTHER_FILE.format(name=found.name), class_="spv-bp-nodenote"))
        if settings.edit_text_enabled and not found.name.endswith(".data.yaml"):
            # a text box cannot mark its own lines: they are shown above it, and the box (with what is typed in it) is not touched
            if text_drafts.holds(_text_key(m, found.name)):
                out.append(ui.div(words.MARK_TYPED, class_="spv-bp-nodenote"))
            lines = as_yaml_lines(dict(m.files()).get(found.name, "")).split("\n")
            start = max(found.first - 1 - MARK_CONTEXT, 0)
            excerpt = "\n".join(lines[start:found.last + MARK_CONTEXT])
            out.append(recipe_text_ui(excerpt, id=ns("mark_excerpt"), class_="spv-bp-pre spv-bp-excerpt", marked=(found.first - start, found.last - start)))
            out.append(into_mark(ns("mark_excerpt")))
        return ui.div(*out)

    def into_mark(box_id: str):
        """Scrolls the box of a text, and only that box (the page stays where the person works), to its marked lines."""
        return ui.tags.script(f"setTimeout(function () {{ var box = document.getElementById({json.dumps(box_id)}), mark = box && box.querySelector('.{MARKED_CLASS}');"
                              " if (mark) box.scrollTop += mark.getBoundingClientRect().top - box.getBoundingClientRect().top - 40; }, 50);")

    # ------------------------------------------------------------------ undo, redo, see why
    @reactive.effect
    @reactive.event(input.undo)
    def _undo():
        writing.clear()
        m = current()
        if m is not None:
            held = drawn_as.get("history")
            finish(m.undo(held[1] if held and held[0] is m else -1))

    @reactive.effect
    @reactive.event(input.redo)
    def _redo():
        writing.clear()
        m = current()
        if m is not None:
            held = drawn_as.get("history")
            finish(m.redo(held[1] if held and held[0] is m else -1))

    @reactive.effect
    @reactive.event(input.see_why)
    def _see_why():
        show_home.set(not show_home.get())
        m = current()
        if m is not None and show_home.get():
            with _run_progress() as progress:
                m.check_opening(progress)
        changed()

    @contextmanager
    def _run_progress():
        """The progress bar of a complete run: what it is given counts tables and figures."""
        with ui.Progress(min=0, max=1) as bar:
            bar.set(message="Building the tables and drawing the figures as HOME does")

            def progress(tables_done, tables_total, plots_done, plots_total):
                bar.set((tables_done + plots_done) / max(tables_total + plots_total, 1),
                        message=f"Working as HOME does: tables {tables_done} of {tables_total}, figures {plots_done} of {plots_total}")

            yield progress

    def _run_lines(lines) -> List[Any]:
        """The lines of a complete run: one with a place opens it, as a line of the Alerts panel does."""
        return [ui.div(ui.tags.button(line.text, type="button", class_="spv-alert-link", onclick=_click(ns("alert_pick"), line.key)) if line.key else line.text,
                       class_="spv-bp-nodenote") for line in lines]

    @render.ui
    def home_view():
        rev.get()
        m = model.get()
        if m is None or not show_home.get():
            return ui.div()
        sentence, lines = m.opening_words()
        report = m.run_report()
        return ui.div(ui.strong("What HOME would say: "), m.home_says().text,
                      *(ui.div(line, class_="spv-bp-nodenote", **{"data-part": "ids not in the metadata"}) for line in m.metadata_id_lines()),
                      ui.div(sentence, id=ns("home_figures")),
                      *(_run_lines(report.lines) if report is not None else [ui.div(line, class_="spv-bp-nodenote") for line in lines]),
                      class_="spv-bp-note", id=ns("home_says"))

    # ------------------------------------------------------------------ the centre: table, plot, recipe text, problems
    @reactive.calc
    def shown_sel() -> Optional[Selection]:
        rev.get()
        m = model.get()
        return sel_of(m) if m is not None else None

    @render.ui
    def table_view():
        return ui.div(ui.output_ui("after_select"), ui.output_ui("table_body"))

    @render.ui
    def after_select():
        rev.get()
        m = model.get()
        sel = shown_sel()
        steps = m.steps(sel) if (m is not None and sel is not None and sel.kind == "tier") else []
        if not steps:
            return ui.div()
        return ui.input_select("show_after", "Show the table after step", choices={str(i): f"{i}" for i in range(0, len(steps) + 1)}, selected=str(len(steps)), width="200px")

    @render.ui
    def table_body():
        rev.get()
        m = model.get()
        sel = shown_sel()
        if m is None or sel is None:
            return ui.div("Choose a table, a join or a tier in the list on the left.", class_="spv-bp-note")
        if sel.kind not in ("table", "fields", "join", "tier", "plot"):
            return ui.div("Choose a table, a join or a tier to see its table.", class_="spv-bp-note")
        out: List[Any] = []
        steps = m.steps(sel) if sel.kind == "tier" else []
        after = None
        chosen_after = val("show_after")
        if sel.kind == "tier" and steps and chosen_after not in (None, "") and int(chosen_after) <= len(steps):
            after = int(chosen_after)
        result = m.preview(sel, after)
        if result is None:
            return ui.div("There is no table to show here.", class_="spv-bp-note")
        if isinstance(result, PreviewFailed):
            out.append(ui.div(result.text, ui.div(result.tip, class_="spv-bp-nodenote") if result.tip else "", class_="spv-bp-note spv-bp-bad", id=ns("preview_failed")))
            if result.before is not None:
                out.append(ui.div(f"Shown: the table before it ({result.before.rows} rows).", class_="spv-bp-note"))
                out.append(ui.HTML(_table_html(result.before.head)))
            return ui.div(*out)
        assert isinstance(result, Preview)
        notes = m.column_notes_at(f"T{result.place.tier}:{result.place.name}", sel=sel, after=after)
        out.append(ui.div(f"{result.place.name}, tier {result.place.tier}: {result.rows} rows, {len(result.columns)} columns.", class_="spv-bp-note", id=ns("table_line")))
        if sel.kind == "fields":
            line = m.not_imported_line(sel)
            if line:
                out.append(ui.div(line, class_="spv-bp-note"))
        out.append(ui.HTML(_table_html(result.head, notes=notes)))
        counts = m.step_rows(sel) if sel.kind == "tier" and steps else None
        if counts is not None:
            out.extend(ui.div(line, class_="spv-bp-nodenote") for line in step_count_lines(counts))
        return ui.div(*out)

    def follow_screen_size() -> None:
        """Draw again when `render.plot` will: it gives the figure the size and the dpi of the screen and takes the dpi it finds on a figure as the one the author wanted, so a figure handed
        to it twice grows at every resize on a screen with a scale factor. These are the values it reads; one that is not sent yet is waited for, not asked for."""
        inputs = session.root_scope().input
        output = session.ns("plot_figure")
        for name in (".clientdata_pixelratio", f".clientdata_output_{output}_width", f".clientdata_output_{output}_height"):
            try:
                inputs[ResolvedId(name)]()
            except SilentException:
                pass

    @reactive.calc
    def drawn_plot():
        """The chosen plot drawn ONCE per drawing of the screen, for the figure and for its warnings; None when no plot is chosen."""
        rev.get()
        m = model.get()
        pid = _plot_id(shown_sel())
        if m is None or pid is None:
            return None
        follow_screen_size()
        return m.draw(pid, before_draw=lambda name, rows: announce_drawing(session, "plot_figure", name, rows))

    @render.plot
    def plot_figure():
        drawn = drawn_plot()
        return drawn.figure if isinstance(drawn, Drawn) else None

    def _plot_id(sel: Optional[Selection]) -> Optional[str]:
        if sel is None:
            return None
        if sel.kind == "plot":
            return sel.ident
        return None

    @render.ui
    def plot_note():
        rev.get()
        m = model.get()
        if m is None:
            return ui.div()
        drawn = drawn_plot()
        if drawn is None:
            return ui.div("Choose a plot, or a named T3, in the list on the left." if m.has_plot() else m.NO_PLOT_WORDS, class_="spv-bp-note")
        if isinstance(drawn, PreviewFailed):
            lines = [ui.div(drawn.text, class_="spv-bp-note spv-bp-bad")]
            if m.gives_names(_plot_id(shown_sel())):
                lines.append(_name_note(words.NAMES_NOT_COMPARED))
            return ui.div(*lines)
        key = (rev.get(), drawn.plot_id)
        return plot_note_ui(drawn, *(_name_note(f"{a.layer}: {a.text}") for a in drawn.name_advices),
                            show=lambda i: _click(ns("rows_show"), [*key, i]))

    rows_open: reactive.Value[Optional[tuple]] = reactive.Value(None)     # (the drawing's `rev`, the plot, the line) whose rows are shown

    @reactive.effect
    @reactive.event(input.rows_show)
    def _rows_show():
        rows_open.set(tuple(input.rows_show()))

    @reactive.effect
    @reactive.event(input.rows_close)
    def _rows_close():
        rows_open.set(None)

    @render.ui
    def plot_rows():
        """The rows of the line asked for. A change of the draft or of the choice (`rev`) closes them: rows of an earlier drawing are never shown."""
        now, asked, drawn = rev.get(), rows_open.get(), drawn_plot()
        if asked is None or not isinstance(drawn, Drawn) or tuple(asked[:2]) != (now, drawn.plot_id):
            return ui.div()
        return shown_rows_ui(drawn.not_drawn[asked[2]], ui.input_action_button("rows_close", words.close_rows(drawn.not_drawn[asked[2]].total == 1), class_="spv-bp-btn"))

    def _name_note(text: str):
        """An advice of information (mark "i", D-1405) on the names a scale is given; never part of what HOME says."""
        return ui.div(ui.span("i ", class_="spv-bp-info"), text, class_="spv-bp-note", **{"data-part": "name advice"})

    @render.ui
    def layer_advices():
        """The same advices where the layers are edited (the plot's own form)."""
        rev.get()
        drawn = drawn_plot()
        return ui.div(*(_name_note(f"{a.layer}: {a.text}") for a in drawn.name_advices) if isinstance(drawn, Drawn) else ())

    @reactive.effect
    @reactive.event(input.show_recipe)
    def _show_recipe():
        ui.update_navs("centre_tab", selected="Recipe text")
        show_text_tab()


    @reactive.effect
    @reactive.event(input.text_file)
    def _keep_text_file():
        text_wanted.set(input.text_file())

    @render.ui
    def text_files():
        rev.get()
        m = model.get()
        if m is None:
            return ui.div()
        names = [n for n, _ in m.files()]
        map_asked.get()
        with reactive.isolate():      # the user's own choice of a file is kept, and is no reason to draw the list again (the list would lose the focus)
            wanted = text_wanted.get()
        return ui.input_select("text_file", "File", choices=names, selected=wanted if wanted in names else (names[0] if names else None), width="320px")

    @render.ui
    def text_body():
        rev.get()
        box_tick.get()
        m = model.get()
        name = val("text_file")
        if m is None or not name:
            text_boxes.none_shown()
            return ui.div()
        text = dict(m.files()).get(name, "")
        if settings.edit_text_enabled and not name.endswith(".data.yaml"):
            value, base = text_drafts.shown(_text_key(m, name), text)
            number = text_boxes.new_drawing(m, name, base)
            area = ui.tags.textarea(value, class_="form-control", rows=22, spellcheck="false", style="width:100%",
                                    **{"data-box": str(number), "aria-label": f"Text of {name}"})       # no id: it is not a Shiny input, it sends its text itself
            apply = ui.tags.button("Apply this text", type="button", id=ns("text_apply"), class_="btn btn-default spv-bp-btn spv-bp-primary",
                                   onclick="var a = this.closest('.spv-bp-textbox').querySelector('textarea');"
                                           f"Shiny.setInputValue('{ns('text_apply')}', {{box: Number(a.dataset.box), text: a.value}}, {{priority: 'event'}});")
            return ui.div(ui.output_ui("text_stale"), ui.div(area, class_="form-group shiny-input-container", style="width:100%"), apply,
                          class_="spv-bp-textbox", **{"data-file": name})
        text_boxes.none_shown()
        found = mark_now()[0]      # read here only: the box for typing is never drawn again for a mark
        marked = (found.first, found.last) if found is not None and found.name == name else None
        return ui.div(recipe_text_ui(text, id=ns("recipe_text"), class_="spv-bp-pre", marked=marked), into_mark(ns("recipe_text")) if marked else None,
                      ui.div("The recipe text is read-only here." if not settings.edit_text_enabled else "This file is changed by uploading a data file.", class_="spv-bp-nodenote"))

    text_drafts = TextDrafts()                  # typed and not applied, per file of a draft
    text_boxes = TextBoxes()                    # the drawings of the box: which draft, file and text each one shows
    text_reasons: Dict[Any, str] = {}           # why "Apply this text" was refused, while what was typed is held
    text_applied: Dict[int, tuple] = {}         # number of a drawn box -> (the text applied from it, the file's text after)

    def _text_key(m: ScreenModel, name: str) -> tuple:
        return (str(m.session.folder), name)

    def _text_note_changed() -> None:
        with reactive.isolate():
            text_tick.set(text_tick.get() + 1)

    @reactive.effect
    @reactive.event(input.text_typed)
    def _keep_typed_text():
        """What is typed in a box, filed for the file of THAT box. It can arrive after another box was drawn (the browser still showed the old one): it is then kept
        for its file and said, never taken for the box drawn since."""
        got = input.text_typed()
        box = text_boxes.get(got["box"])
        if box is None:
            say(words.TEXT_UNKNOWN_BOX)
            return
        m, name, base = box
        base = text_applied.get(got["box"], (None, base))[1]      # typed in a box whose text was applied since: the file it stands on is the one that Apply wrote
        key = _text_key(m, name)
        before = text_drafts.holds(key)
        text_drafts.typed(key, base, got["text"])
        if got["box"] == text_boxes.shown and m is current():
            if text_drafts.holds(key) != before:
                text_reasons.pop(key, None)
                _text_note_changed()
            return
        if got["text"].replace("\r\n", "\n") == dict(m.files()).get(name, "").replace("\r\n", "\n"):
            text_drafts.forget(key)          # what was typed is what the file holds
        if text_drafts.holds(key) != before:
            _text_note_changed()             # the line that names the files with waiting text
        if not text_drafts.holds(key):
            return
        say(words.TEXT_LATE.format(name=name))
        newest = text_boxes.get(text_boxes.shown)
        if newest is not None and newest[0] is m and newest[1] == name:
            box_tick.set(box_tick.get() + 1)         # the same file drawn again: the box shows what was typed

    @reactive.effect
    @reactive.event(input.text_apply)
    def _text_apply():
        """Apply the text the button stood beside, to the file of its box only, and only while that file is the one chosen."""
        writing.clear()
        got = input.text_apply()
        box, m = text_boxes.get(got["box"]), current()
        if box is None or m is None:
            finish(Refused(CHANGED_MEANWHILE))
            return
        owner, name, base = box
        typed_text = got["text"]
        key = _text_key(owner, name)
        if got["box"] in text_applied:
            sent, written = text_applied[got["box"]]
            base = written
            if owner is m and sent == typed_text and dict(m.files()).get(name) == written:
                return                  # "Apply this text" sent twice: the change is made, and its line stays
        if owner is not m or name != val("text_file", ""):
            text_drafts.typed(key, base, typed_text)
            kept = " " + words.TEXT_STILL_KEPT.format(name=name) if text_drafts.holds(key) else ""
            finish(Refused(words.TEXT_NOT_SHOWN.format(name=name) + kept))
            return
        result = m.replace_file(name, typed_text, base)
        if isinstance(result, Refused):
            say("")
            text_drafts.typed(key, base, typed_text)
            text_reasons[key] = result.text
            _text_note_changed()      # nothing else is drawn again: what was typed stays in the box
            return
        text_drafts.forget(key)
        text_reasons.pop(key, None)
        text_applied[got["box"]] = (typed_text, dict(m.files()).get(name, ""))
        finish(result)

    @render.ui
    def text_stale():
        text_tick.get()
        rev.get()
        m, name = model.get(), val("text_file")
        if m is None or not name:
            return ui.div()
        key = _text_key(m, name)
        if not text_drafts.holds(key):
            return ui.div()
        current_text = dict(m.files()).get(name, "")
        reason = text_reasons.get(key) or (words.TEXT_CHANGED if text_drafts.shown(key, current_text)[1] != current_text else "")
        return ui.div(ui.div(reason, class_="spv-bp-note spv-bp-bad", role="alert") if reason else None,
                      ui.tags.button(words.TEXT_RELOAD, type="button", id=ns("text_reload"), class_="btn btn-default spv-bp-btn", onclick=_click(ns("text_reload"), list(key))))

    @reactive.effect
    @reactive.event(input.text_reload)
    def _text_reload():
        key = tuple(input.text_reload())       # the file the button was drawn for, whatever is shown by now
        text_drafts.forget(key)
        text_reasons.pop(key, None)
        changed()

    alerted: Dict[str, Any] = {"lines": None}      # plain memory of the effect below, never read by a render

    @reactive.effect
    def _alerts():
        """The problems the check finds go to BLUEPRINT's own Alerts panel (D-1383, D-1394, D-1412), and only the present ones stay there (D-1395): the effect reads, and writes only when the set of lines changed (R3)."""
        rev.get()
        m = model.get()
        if settings.alerts is None:
            return
        lines = [] if m is None else m.alert_lines()
        if alerted["lines"] != lines:
            alerted["lines"] = lines
            settings.alerts(lines)

    @reactive.effect
    @reactive.event(input.alert_pick)
    def _alert_pick():
        """A click on a BLUEPRINT line of BLUEPRINT's Alerts panel opens the place that fixes it: the same `pick` as a tree click (D-1407). A key the tree no longer has (the line is older than the
        draft) changes nothing."""
        m = model.get()
        key, _, step = str(input.alert_pick()).partition(STEP_MARK)
        if m is None or not key or m.selection(key) is None:
            return
        pick(key)
        if step:
            open_step(m, int(step))

    def open_step(m: ScreenModel, index: int) -> None:
        """Open the form of step `index` of the place chosen, where its problem is shown at its box; a step whose action is not offered here has no form (it is shown in the list), and a
        form already open on that step keeps what is typed in it."""
        with reactive.isolate():
            sel = sel_of(m)
            if sel is None or sel.kind != "tier":
                return
            steps = m.steps(sel)
            if not 0 <= index < len(steps) or steps[index].get("action") not in m.actions_here(sel):
                return
            held = editing.get()
            if held is not None and held.key == sel.key and held.index == index:
                return
        typed.drop("step", "comment")
        adding.set(False)
        chosen_action.set(str(steps[index]["action"]))
        editing.set(Held.of(sel.key, steps, index))
        changed()

    guide_tab.mount(input, output, session, current=current, rev=rev, bring=bring, changed=changed)      # the tab "Guide" and the ways to it (item 634)

    # ------------------------------------------------------------------ the right panel: the form of the part chosen
    @render.ui
    def shared_view():
        rev.get()
        p = pending.get()
        if not p:
            return ui.div()
        s: Shared = p["shared"]
        buttons = [ui.input_action_button("shared_both", "Add to both" if p.get("kind", "step") == "step" else "Change both", class_="spv-bp-btn spv-bp-primary")]
        if s.own_copy_for is not None:
            buttons.append(ui.input_action_button("shared_own", "Give this place its own copy first", class_="spv-bp-btn"))
        buttons.append(ui.input_action_button("shared_cancel", "Cancel", class_="spv-bp-btn"))
        return form_div("shared", ui.div(s.text, id=ns("shared_text")), ui.div(*buttons, class_="spv-bp-row"), class_="spv-bp-shared", role="alert")

    @reactive.effect
    @reactive.event(input.shared_both)
    def _shared_both():
        p = pending.get()
        if from_another_form("shared"):
            return
        if p and p.get("retry"):
            finish(p["retry"](True))

    @reactive.effect
    @reactive.event(input.shared_own)
    def _shared_own():
        m, p = current(), pending.get()
        if m is None or from_another_form("shared") or not p:
            return
        s: Shared = p["shared"]
        result = m.split_include(s.own_copy_for, s.new_file)
        if isinstance(result, Done) and p.get("retry"):
            finish(p["retry"](False))
        else:
            finish(result)

    @reactive.effect
    @reactive.event(input.shared_cancel)
    def _shared_cancel():
        pending.set(None)
        refused_cells.clear()
        say("Cancelled. Nothing was changed.")
        changed()

    @render.ui
    def right_view():
        rev.get()
        m = model.get()
        sel = shown_sel()
        if m is None or sel is None:
            return ui.div("Choose a part of the recipe on the left.", class_="spv-bp-note")
        shown_forms.clear()          # the forms drawn now replace those of the drawing before
        build = tier_panel if sel.kind == "tier" else fields_panel if sel.kind == "fields" else element_panel
        return part_div("", lambda _m: "", build(m, sel))      # around them all; every form that writes has its own inside

    @reactive.effect(priority=10)                   # before the panel is drawn again
    @reactive.event(rev)
    def _forms_stay_on_their_element():
        """Whatever wrote the draft: an open step or layer form stays on ITS step or layer (it follows one that only moved), or closes."""
        m = model.get()
        held = editing.get()
        if m is None or (held is None and panels.layer.get() is None):
            return
        m.session.reread()                          # another window of the app may have written the draft
        sel = sel_of(m)
        panels.settle(m, sel)
        if held is None:
            return
        index = held.found(m.steps(sel)) if sel is not None and sel.key == held.key else None
        if index is None:
            typed.drop("step", "comment")
            close_step_form()
        elif index != held.index:
            editing.set(Held.of(held.key, m.steps(sel), index))

    show_column = used_panel.mount(input, output, session, current=current, shown_sel=shown_sel, rev=rev, changed=changed, say=say, ns=ns, form_of=form_div, from_another_form=from_another_form)

    # --- tier: the steps, the action choice and its form
    def tier_panel(m: ScreenModel, sel: Selection):
        steps = m.steps(sel)
        out: List[Any] = [ui.h5(sel.label)]
        for line in m.tier_words(sel):
            out.append(ui.div(line, class_="spv-bp-note"))
        if sel.holder in ("named_t2", "named_t3"):
            out.append(element_panel(m, sel, heading=False))          # the name, the reason and the engine of the place; `from` is shown fixed for a named T2
            out.append(place_view(m, sel))
        def act(label: str, what: str, i: int, step: dict, beside: Optional[str] = None, **extra: Any) -> Any:
            payload = {"act": what, "i": i, "mark": mark(step), "beside": beside}
            return ui.tags.button(label, type="button", class_="spv-bp-btn", onclick=_click(ns("step_act"), payload), **extra)

        items = []
        for i, step in enumerate(steps):
            asked, told = help_parts("action", str(step.get("action", "?")), ns(f"help_step_{i}"), words.HELP_STEP.format(number=i + 1))
            # no stamp of its own: each button carries the mark of its step (Up and Down also that of the step it changes places with)
            items.append(ui.div(ui.span(f"{i + 1}  {step.get('action', '?')}", class_="spv-bp-step"), asked,
                                act("Edit", "edit", i, step),
                                act("Up", "up", i, step, beside=mark_at(steps, i - 1), disabled=None if i else True),
                                act("Down", "down", i, step, beside=mark_at(steps, i + 1), disabled=None if i < len(steps) - 1 else True),
                                act("Delete", "delete", i, step),
                                told, class_="spv-bp-row"))
        out.append(ui.div(*(items or [ui.div("No step yet.", class_="spv-bp-note")]), class_="spv-bp-steps"))
        if adding.get() or editing.get() is not None:
            out.append(step_form_view(m, sel))
        else:
            out.append(ui.input_action_button("add_open", "+ Add a step here", class_="spv-bp-btn spv-bp-primary"))
        offers = m.branch_offers(sel)
        if offers:
            out.append(branch_view(m, sel, offers))
        return ui.div(*out)

    @reactive.effect
    @reactive.event(input.add_open)
    def _add_open():
        typed.drop("step", "comment")
        adding.set(True)
        editing.set(None)
        chosen_action.set("")
        changed()

    @reactive.effect
    @reactive.event(input.step_cancel)
    def _step_cancel():
        typed.forget("step", "comment")
        adding.set(False)
        editing.set(None)
        changed()

    @reactive.effect
    @reactive.event(input.step_act)
    def _step_act():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        act = input.step_act()
        i = int(act["i"])
        what = act["act"]

        to = {"up": i - 1, "down": i + 1}.get(what)

        def on_that_step(write) -> Any:
            m.session.reread()
            return write() if unmoved(m.steps(sel), i, act["mark"], to, act.get("beside")) else Refused(CHANGED_MEANWHILE)

        if what == "edit":
            def edit() -> Done:
                typed.drop("step", "comment")
                steps = m.steps(sel)
                editing.set(Held.of(sel.key, steps, i))
                adding.set(False)
                chosen_action.set(str(steps[i].get("action", "")))
                return Done("")
            result = on_that_step(edit)
            if isinstance(result, Refused):
                say(result.text)
            changed()
        elif what == "delete":
            finish(on_that_step(lambda: m.delete_step(sel, i)), lambda both: on_that_step(lambda: m.delete_step(sel, i, change_shared=both)))
        elif to is not None:
            finish(on_that_step(lambda: m.move_step(sel, i, to)), lambda both: on_that_step(lambda: m.move_step(sel, i, to, change_shared=both)))

    def step_form_view(m: ScreenModel, sel: Selection):
        """The choice of the action (mounted here: this output reads no input) and the output below it that draws the parameters of the action chosen (R4)."""
        index = step_index()
        steps = m.steps(sel)
        existing = steps[index] if index is not None and index < len(steps) else None
        actions = m.actions_here(sel)
        initial = chosen_action.get() if chosen_action.get() in actions else ""
        choice = ui.input_select("step_action", "Action", choices={"": "Choose an action..."} | {a: m.action_label(a) for a in actions}, selected=initial, width="100%")
        at = len(steps) if index is None else index
        return form_div("step", ui.h6(f"Change step {index + 1}" if existing else "A new step"),
                      tagged(choice, sel.key, (*sel.steps_path, at)), ui.output_ui("step_action_help"),
                      ui.output_ui("step_params"), class_="spv-bp-form")

    @render.ui
    def step_action_help():
        action = chosen_action.get()
        if not action:
            return ui.div()
        index = step_index()
        place = words.HELP_STEP_NEW if index is None else words.HELP_STEP_CHANGED.format(number=index + 1)
        asked, told = help_parts("action", action, ns("help_step_chosen"), place)
        return ui.div(asked, told, class_="spv-bp-row")

    @render.ui
    def step_params():
        rev.get()
        action = chosen_action.get()
        m = model.get()
        sel = shown_sel()
        if m is None or sel is None or sel.kind != "tier":
            return ui.div()
        if not action:
            return ui.div(ui.input_action_button("step_cancel", "Cancel", class_="spv-bp-btn"))
        index = step_index()
        steps = m.steps(sel)
        existing = steps[index] if index is not None and index < len(steps) else None
        if existing is not None and existing.get("action") != action:
            existing = None
        out = step_fields(m, sel, action, index, box)
        form, _, controls = m.step_controls(sel, action, index)
        if action in JOIN_ACTIONS and not any(f.slot == "join_ids" and f.key in controls for f in form.fields):
            out.append(ui.output_ui("join_ids"))      # a join with no such box: at the end of the form
        out.append(ui.div(ui.input_action_button("step_save", "Save this step" if existing else "Add", class_="spv-bp-btn spv-bp-primary"),
                          ui.input_action_button("step_cancel", "Cancel", class_="spv-bp-btn"), class_="spv-bp-row"))
        return form_div("params", *out)

    @reactive.effect
    @reactive.event(input.sp_right_ingredient)
    def _right_table_chosen():
        # the columns of the table that is joined in: offered in the boxes that read it (`right_on`, `by_right`); what is chosen in them stays (R4: the boxes are not drawn again)
        m = model.get()
        sel = sel_of(m) if m else None
        action = chosen_action.get()
        if m is None or sel is None or sel.kind != "tier" or not action:
            return
        chosen = str(input.sp_right_ingredient() or "")
        form, _, controls = m.step_controls(sel, action, step_index())
        for f in form.fields:
            if f.key in RIGHT_TABLE_PARAMS and controls[f.key].widget == "selectize":
                known = m.right_columns(sel, chosen or None)
                held = val(f"sp_{f.key}", controls[f.key].shown)
                held = [held] if isinstance(held, str) else list(held or ())
                offered = param_control(f.widget, f.multi, held if f.multi else (held[0] if held else None), columns=known.names, complete=known.complete)
                if offered.widget == "selectize":
                    ui.update_selectize(f"sp_{f.key}", choices=offered.choices, selected=held)

    # --- how many ids match while a join is designed (D-1791). The boxes read change at each choice; the count is made only when the tables or the keys differ (`join_shown`)
    join_shown: reactive.Value[Optional[tuple]] = reactive.Value(None)

    @reactive.effect
    def _join_choice():
        rev.get()
        action = chosen_action.get()
        m = model.get()
        sel = shown_sel()
        if m is None or sel is None or sel.kind != "tier" or action not in JOIN_ACTIONS:
            join_shown.set(None)
            return
        got = {key: val(f"sp_{key}", MISSING) for key in JOIN_KEY_BOXES}
        index = step_index()
        with reactive.isolate():
            step = m.step_from_form(sel, action, index, {k: v for k, v in got.items() if v is not MISSING})
        chosen = (sel.key, index, rev.get(), action, step.get("right_ingredient"), repr(join_keys.key_columns(step)), bool(step.get("nulls_equal")))
        with reactive.isolate():
            held = join_shown.get()
        if held is None or held[0] != chosen:
            join_shown.set((chosen, step))

    @render.ui
    def join_ids():
        held = join_shown.get()
        if held is None:
            return ui.div()
        with reactive.isolate():
            m = model.get()
            sel = shown_sel()
            index = step_index()
        if m is None or sel is None or sel.key != held[0][0]:
            return ui.div()
        return ui.div(*[ui.div(line, class_="spv-bp-nodenote") for line in m.join_id_lines(sel, index, held[1])], class_="spv-bp-note", **{"data-part": "join ids", "aria-live": "polite"})

    @reactive.effect
    @reactive.event(input.step_action)
    def _action_changed():
        action = str(input.step_action() or "")
        sent = val("drawn_from", "")
        if kind_of(sent) == "step" and not drawn_now(sent, "step"):
            return                                              # chosen in the form of another step than the one open now
        if action != chosen_action.get():                       # the box drawn again tells the same action again: no change
            typed.drop("step")                                   # the parameters of another action; the comment stays
            chosen_action.set(action)

    @reactive.effect
    @reactive.event(input.step_save)
    def _step_save():
        m = current()
        if m is None:
            return
        sel = sel_of(m)
        if sel is not None and step_saved.get("m") is m and step_saved.get("sent") == val("drawn_from", "") and step_saved.get("key") == sel.key:
            _save_again(m, sel)
            return
        if from_another_form("params"):
            return
        sel = sel_of(m)
        if sel is None:
            return
        action = chosen_action.get()
        if not action:
            say("Choose an action first.")
            changed()
            return
        held = editing.get()
        m.session.reread()
        if held is not None and (sel.key != held.key or held.found(m.steps(sel)) != held.index):
            say(CHANGED_MEANWHILE)          # the effect on `rev` closes or moves the form
            changed()
            return
        index = None if held is None else held.index
        keys = m.step_controls(sel, action, index)[2]
        got = {key: val(f"sp_{key}", MISSING) for key in keys}
        step = m.step_from_form(sel, action, index, {k: v for k, v in got.items() if v is not MISSING})

        def save(both: bool) -> Any:
            m.session.reread()
            if held is not None and held.found(m.steps(sel)) != index:
                return Refused(CHANGED_MEANWHILE)
            result = m.add_step(sel, step, change_shared=both) if index is None else m.replace_step(sel, index, step, change_shared=both)
            if isinstance(result, Done):
                typed.forget("step", "comment")          # saved
                close_step_form()
                steps = m.steps(sel)
                place = len(steps) - 1 if index is None else index
                step_saved.update(m=m, sent=sent, key=sel.key, action=action, step=Held.of(sel.key, steps, place), got=got)
            return result
        sent = val("drawn_from", "")
        finish(save(False), save)

    step_saved: Dict[str, Any] = {}      # the step form that was closed by its own Save: the step it wrote, and what it sent

    @reactive.effect
    def _a_step_form_is_opened():
        if adding.get() or editing.get() is not None:
            step_saved.clear()               # a form opened now can have the stamp of the closed one (two new steps of one action): it is a form of its own

    def _save_again(m: ScreenModel, sel: Selection) -> None:
        """Save pressed again in a step form that its own first Save closed (the browser still showed it): the new values go into the step that Save wrote. The same
        values again (a double click) do nothing."""
        action, held = step_saved["action"], step_saved["step"]
        m.session.reread()
        index = held.found(m.steps(sel)) if held is not None else None
        if index is None:
            say(CHANGED_MEANWHILE)
            changed()
            return
        keys = m.step_controls(sel, action, index)[2]
        got = {key: val(f"sp_{key}", MISSING) for key in keys}
        got = {k: v for k, v in got.items() if v is not MISSING}
        if all(step_saved["got"].get(k, v) == v for k, v in got.items()):
            return
        step = m.step_from_form(sel, action, index, got)
        writing.clear()
        start_writing(m, step_saved["sent"])

        def save(both: bool) -> Any:
            m.session.reread()
            if held.found(m.steps(sel)) != index:
                return Refused(CHANGED_MEANWHILE)
            result = m.replace_step(sel, index, step, change_shared=both)
            if isinstance(result, Done):
                step_saved.update(step=Held.of(sel.key, m.steps(sel), index), got=got)
            return result
        finish(save(False), save)

    # --- rename and delete a named place (one edit, one undo; PROVISIONAL words)
    def place_view(m: ScreenModel, sel: Selection):
        op = place_op.get()
        rows: List[Any] = [ui.div("The place itself", class_="spv-bp-h")]
        if op == "rename":
            readers = m.rename_readers(sel)
            who = f" Read by {'; '.join(readers)}: they are changed with it." if readers else " Nothing reads it."
            rows += [ui.div("The id is the name that `from:` uses (not the name shown, which you change above). Every place that reads this one is changed with it, in the same edit; one Undo brings all back." + who,
                            class_="spv-bp-nodenote"),
                     tagged(text_box("place_new_id", "New id (letters, digits, _ or -; one list with the tables and the joins)", "place", sel.ident or ""), sel.key, sel.path),
                     ui.div(ui.input_action_button("place_rename_do", "Rename", class_="spv-bp-btn spv-bp-primary"),
                            ui.input_action_button("place_op_cancel", "Cancel", class_="spv-bp-btn"), class_="spv-bp-row")]
        elif op == "delete":
            question = m.delete_question(sel)
            if question is None:
                rows.append(ui.div("This place cannot be deleted here.", class_="spv-bp-note"))
            else:
                drawn_as["delete"] = (m, sel.key, m.delete_drawn(sel))
                rows.append(ui.div(question.text, class_="spv-bp-note", id=ns("place_delete_text"), role="alert"))
                buttons: List[Any] = []
                if not question.readers:
                    buttons.append(ui.input_action_button("place_delete_do", "Delete", class_="spv-bp-btn spv-bp-danger"))
                elif question.can_rewire:
                    buttons.append(ui.input_action_button("place_delete_rewire", question.rewire_label, class_="spv-bp-btn spv-bp-danger"))
                buttons.append(ui.input_action_button("place_op_cancel", "Cancel" if question.readers else "Do not delete", class_="spv-bp-btn"))
                rows.append(ui.div(*buttons, class_="spv-bp-row"))
        else:
            rows.append(ui.div(ui.input_action_button("place_rename_open", "Rename this place", class_="spv-bp-btn"),
                               ui.input_action_button("place_delete_open", "Delete this place", class_="spv-bp-btn"), class_="spv-bp-row"))
        return form_div("place", *rows, class_="spv-bp-form")

    @reactive.effect
    @reactive.event(input.place_rename_open)
    def _place_rename_open():
        open_place_op("rename")

    @reactive.effect
    @reactive.event(input.place_delete_open)
    def _place_delete_open():
        open_place_op("delete")

    @reactive.effect
    @reactive.event(input.place_op_cancel)
    def _place_op_cancel():
        place_op.set("")
        typed.forget("place")
        say("Cancelled. Nothing was changed.")
        changed()

    @reactive.effect
    @reactive.event(input.place_rename_do)
    def _place_rename_do():
        m = current()
        if m is None or from_another_form("place"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        new_id = str(val("place_new_id", "") or "").strip()

        def do(both: bool):
            result = m.rename_place(sel, new_id, change_shared=both)
            if isinstance(result, Done):
                typed.forget("place")
                pick(m.key_after_rename(sel, new_id))   # the same path as a click: no form of the old selection stays open
            return result
        finish(do(False), do, kind="change")

    def _delete(rewire: bool) -> None:
        m = current()
        if m is None or from_another_form("place"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        held = drawn_as.get("delete")
        if held is None or held[0] is not m or held[1] != sel.key:
            finish(Refused(CHANGED_MEANWHILE))
            return

        def do(both: bool):
            key = m.key_after_delete(sel)
            result = m.delete_place(sel, rewire=rewire, change_shared=both, drawn=held[2])
            if isinstance(result, Done):
                pick(key)   # the same path as a click: no form of the old selection stays open
            return result
        finish(do(False), do, kind="change")

    @reactive.effect
    @reactive.event(input.place_delete_do)
    def _place_delete_do():
        _delete(False)

    @reactive.effect
    @reactive.event(input.place_delete_rewire)
    def _place_delete_rewire():
        _delete(True)

    # --- branch from the end of a tier (one edit, one undo)
    def branch_view(m: ScreenModel, sel: Selection, offers: Dict[str, Optional[str]]):
        rows = [ui.div("Start from this plot" if sel.kind == "plot" else "Branch from the end of this tier", class_="spv-bp-h")]
        for action, why in offers.items():
            label = BRANCH_LABELS.get(action, action)
            if why is None:
                rows.append(ui.tags.button(label, type="button", class_="spv-bp-btn", onclick=_click(ns("branch_open"), action)))
            else:
                rows.append(ui.div(f"{label}: {why}", class_="spv-bp-nodenote"))
        if branch_action.get():
            rows.append(branch_form(m, branch_action.get()))
        return ui.div(*rows, class_="spv-bp-form")

    def branch_form(m: ScreenModel, action: str):
        out: List[Any] = []
        if action in ("new_plot", "copy_plot"):
            out += [text_box("br_id", "Plot id (letters, digits, _ or -)", "branch"), text_box("br_label", "Name of the plot", "branch")]
            groups = m.groups()
            out.append(list_box("br_group", "Group", "branch", {g: label for g, label in groups} | {"__new__": "A new group"}) if groups
                       else text_box("br_group_new", "Id of the first group", "branch", "plots"))
        elif action in ("new_t2", "new_t3"):
            sel = sel_of(m)
            kind = "T2" if action == "new_t2" else "T3"
            reads = "the tier 1 of its table" if action == "new_t2" else "the named T2 you branch from"
            actions = m.first_step_actions(sel, action) if sel is not None else ()
            out += [ui.div(f"A named {kind} is a place of its own in the table. It reads {reads} and needs a name and a first step (a place with no step is an error).", class_="spv-bp-nodenote"),
                    text_box("br_id", f"Id of the named {kind} (letters, digits, _ or -; one name space with the tables and the joins)", "branch"),
                    text_box("br_label", "Name (shown wherever the place is picked)", "branch"),
                    list_box("br_action", "First step", "branch", {"": "Choose an action..."} | {a: m.action_label(a) for a in actions}),
                    text_box("br_why", "Why (write it when the steps of this place repeat those of another place, for example one named T3 for each plot)", "branch"),
                    ui.div("The parameters of the step are written next, in the form of the new place; the check says what is still missing.", class_="spv-bp-nodenote")]
        elif action == "new_join":
            sel = sel_of(m)
            base = sel.ident if sel is not None else ""
            out += [ui.div(f"A join reads two or more tables (from: [{base}, ...]). The table you branch from, {base}, is the base: another order gives other rows. For the steps of one table, make a named T2.", class_="spv-bp-nodenote"),
                    text_box("br_id", "Join id (letters, digits, _ or -; one name space with the tables and the named places)", "branch"),
                    text_box("br_label", "Name of the join", "branch"),
                    list_box("br_with", "Join with these tables, in this order", "branch", {t: t for t in (m.join_candidates(sel) if sel is not None else ())}, multiple=True)]
        out.append(ui.div(ui.input_action_button("branch_do", "Add the branch", class_="spv-bp-btn spv-bp-primary"),
                          ui.input_action_button("branch_cancel", "Cancel", class_="spv-bp-btn"), class_="spv-bp-row"))
        return form_div("branch", *out)

    @reactive.effect
    @reactive.event(input.branch_open)
    def _branch_open():
        typed.drop("branch")
        branch_action.set(str(input.branch_open()))
        changed()

    @reactive.effect
    @reactive.event(input.branch_cancel)
    def _branch_cancel():
        typed.forget("branch")
        branch_action.set("")
        changed()

    @reactive.effect
    @reactive.event(input.branch_do)
    def _branch_do():
        m = current()
        if m is None or from_another_form("branch"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        action = branch_action.get()
        new_id = str(val("br_id", "") or "").strip()
        label = str(val("br_label", "") or "").strip() or new_id
        params: Dict[str, Any] = {"new_id": new_id}
        if action in ("new_plot", "copy_plot"):
            group = val("br_group") or str(val("br_group_new", "") or "plots")
            if group == "__new__":
                group = (new_id or "plots") + "_group"
            params.update(group=group, group_label=label, label=label)
        elif action in ("new_t2", "new_t3"):
            first = str(val("br_action", "") or "")
            params.update(label=str(val("br_label", "") or "").strip(), steps=[{"action": first}] if first else [], why=str(val("br_why", "") or "").strip() or None)
        elif action == "new_join":
            params.update(others=list(val("br_with", []) or []), label=label)
        result = m.branch(sel, action, **params)
        if finish(result, done=("branch",)):
            branch_action.set("")

    def _type_select(dom_id: str, name: str, types, current_type: str):
        """A plain select whose change is sent with the field's name (the list of fields changes, so one input per field is not used)."""
        script = f"Shiny.setInputValue({json.dumps(ns('type_change'))}, {{name: {json.dumps(name)}, value: this.value}}, {{priority: 'event'}});"
        options = [ui.tags.option(t, value=t, selected="selected" if t == current_type else None) for t in types]
        return ui.tags.select(*options, id=ns(dom_id), class_="form-select spv-bp-typesel", onchange=script, **{"aria-label": f"Type of {name}"})

    def _format_input(sel_key: str, name: str, type_name: str, current_format):
        """The `format` of a date or a time column (item 409: required, never guessed). Shown also when a column of another type still has one, so it can be cleared."""
        if type_name not in FORMAT_EXAMPLES and current_format is None:
            return None
        script = f"Shiny.setInputValue({json.dumps(ns('format_change'))}, {{name: {json.dumps(name)}, value: this.value}}, {{priority: 'event'}});"
        example = " or ".join(FORMAT_EXAMPLES.get(type_name, ()))
        return ui.tags.input(type="text", value=refused_cells.shown((sel_key, name, "format"), "" if current_format is None else str(current_format)), placeholder=f"format, for example {example}" if example else "format",
                             class_="form-control spv-bp-typesel", onchange=script, **{"aria-label": f"Format of {name}"})

    def _scale_input(sel_key: str, name: str, type_name: str, current_scale, in_data):
        """The `scale` of a Decimal column (item 417: required, never chosen by the app). Shown also when another type still has one, so it can be cleared."""
        if type_name != "Decimal" and current_scale is None:
            return None
        script = f"Shiny.setInputValue({json.dumps(ns('scale_change'))}, {{name: {json.dumps(name)}, value: this.value}}, {{priority: 'event'}});"
        hint = "digits after the point (scale)" if in_data is None else f"scale: the data file has up to {in_data} digits after the point"
        return ui.tags.input(type="text", inputmode="numeric", value=refused_cells.shown((sel_key, name, "scale"), "" if current_scale is None else str(current_scale)), placeholder=hint,
                             class_="form-control spv-bp-typesel", onchange=script, **{"aria-label": f"Scale of {name}", "title": hint})

    # --- fields of a table (design 2.5)
    def _field_path(sel: Selection, name: str) -> tuple:
        return sel.path + ("input_fields", name)

    def on_that_field(m: ScreenModel, sel: Selection, name: str, write) -> bool:
        """A control of a row of the list of fields writes only while the field is as the row showed it."""
        unchanged = panels.guard(m, sel, f"row:{name}", lambda: [_field_path(sel, name)])

        def run(both: bool) -> Any:
            return write(both) if unchanged() else Refused(CHANGED_MEANWHILE)
        return finish(run(False), run)

    def fields_panel(m: ScreenModel, sel: Selection):
        rows = m.fields_of(sel)
        out: List[Any] = [ui.h5(sel.label)]
        if m.can_propose_fields(sel):
            out.append(ui.div("This table has no input field yet. The app can propose one per column of its data file, with the type the rule gives (text where a number would change a value). You correct them here.", class_="spv-bp-note"))
            out.append(part_div("propose", lambda m: content_mark((value_at(m.raw(), sel.path + ("input_fields",)), m.listed_data(sel.ident))),
                                ui.input_action_button("propose", "Propose the fields from the data file", class_="spv-bp-btn spv-bp-primary")))
        elif not rows:
            out.append(ui.div(f"Table {sel.ident} has no input field and no data file in this session. Upload one, or name it in the example data.", class_="spv-bp-note"))
        notes = m.column_notes_at(f"DS:{sel.ident}")
        body = []
        for r in rows:
            k = _key(r["name"])
            panels.remember(m, sel, f"row:{r['name']}", [_field_path(sel, r["name"])])
            uses, places, complete = used_lists.column_count(m, sel, r["name"])
            used = used_lists.counted(uses, places) + ("" if complete else " or more")
            path = _field_path(sel, r["name"])
            body.append(part_div(f"row:{r['name']}", of_paths([path]), ui.tags.td(column_note_view.header(r["name"], notes.get(r["name"], ())), "  (id of each row)" if r["is_entity_id"] else "", ui.br(),
                                              ui.tags.button(used, type="button", class_="spv-bp-btn", onclick=_click(ns("used_field"), r["name"]))),
                                   ui.tags.td(*[tagged(control, sel.key, (*path, key)) for key, control in (
                                       ("type", _type_select(f"ft_{k}", r["name"], m.type_names(), r["type"])),
                                       ("format", _format_input(sel.key, r["name"], r["type"], r["format"])),
                                       ("scale", _scale_input(sel.key, r["name"], r["type"], r["scale"], m.data_decimals(sel, r["name"]) if r["type"] == "Decimal" else None)))
                                       if control is not None]),
                                   ui.tags.td(ui.tags.button("All keys", type="button", class_="spv-bp-btn", onclick=_click(ns("field_open"), r["name"])),
                                              ui.tags.button("Delete", type="button", class_="spv-bp-btn", onclick=_click(ns("field_act"), {"act": "delete", "name": r["name"]}))), tag=ui.tags.tr))
        if rows:
            out.append(ui.tags.table(ui.tags.thead(ui.tags.tr(ui.tags.th("Field"), ui.tags.th("Type"), ui.tags.th(""))), ui.tags.tbody(*body), class_="spv-bp-table", id=ns("fields_table")))
            out.append(ui.div("A field that is deleted is not imported by HOME. A change of a type changes how HOME reads that column.", class_="spv-bp-nodenote"))
        out.extend(panels.field_view(m, sel))
        drawn_as["data"] = (m, sel.ident, m.listed_data(sel.ident))
        out.append(part_div("file", lambda m: content_mark(m.listed_data(sel.ident)),
                            ui.input_file("table_file", f"Data file for table {sel.ident} (copied into this session)", accept=[".tsv"])))
        return ui.div(*out)

    @reactive.effect
    @reactive.event(input.propose)
    def _propose():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)
        if sel is not None:
            finish(m.propose_fields(sel))

    @reactive.effect
    @reactive.event(input.used_field)
    def _used_field():
        show_column(str(input.used_field()))

    @reactive.effect
    @reactive.event(input.field_act)
    def _field_act():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        act = input.field_act()
        name = act["name"]
        on_that_field(m, sel, name, lambda both: m.delete_field(sel, name, change_shared=both))

    @reactive.effect
    @reactive.event(input.type_change)
    def _type_change():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        act = input.type_change()
        name, value = act["name"], act["value"]
        on_that_field(m, sel, name, lambda both: m.set_field_type(sel, name, value, change_shared=both))

    @reactive.effect
    @reactive.event(input.format_change)
    def _format_change():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        act = input.format_change()
        name, value = act["name"], act["value"]
        saved = next((r["format"] for r in m.fields_of(sel) if r["name"] == name), None)
        if not on_that_field(m, sel, name, lambda both: m.set_field_format(sel, name, value, change_shared=both)):
            refused_cells.keep((sel.key, name, "format"), "" if saved is None else str(saved), value)

    @reactive.effect
    @reactive.event(input.scale_change)
    def _scale_change():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        act = input.scale_change()
        name, value = act["name"], act["value"]
        saved = next((r["scale"] for r in m.fields_of(sel) if r["name"] == name), None)
        if not on_that_field(m, sel, name, lambda both: m.set_field_scale(sel, name, value, change_shared=both)):
            refused_cells.keep((sel.key, name, "scale"), "" if saved is None else str(saved), value)

    @reactive.effect
    @reactive.event(input.table_file)
    def _table_file():
        m = current()
        files = input.table_file()
        if m is None or not files or from_another_form("panel", "file_from"):
            return
        sel = sel_of(m)
        if sel is None:
            return
        f = files[0]
        too_large = size_refusal(f["datapath"], f["name"])
        if too_large:
            say(too_large)
            return
        with open(f["datapath"], "rb") as handle:
            data = handle.read()
        held = drawn_as.get("data")
        if held is None or held[0] is not m or held[1] != sel.ident:
            finish(Refused(CHANGED_MEANWHILE))
            return
        finish(m.add_data_file(sel.ident, f["name"], data, held[2]))

    # --- the other elements: a generated form of the keys a text field can hold
    def element_panel(m: ScreenModel, sel: Selection, heading: bool = True):
        out: List[Any] = [ui.h5(sel.label)] if heading else []
        if sel.element is None:
            return ui.div(*out, ui.div("Choose a part of a table, a join or a plot.", class_="spv-bp-note"))
        part = m.keys_part(sel)
        panels.remember(m, sel, part.ident, part.written())
        keys: List[Any] = []
        if sel.holder == "named_t2":
            keys.append(ui.div(ui.strong("from: "), str(m.element_form(sel).field("from").value), " (fixed: a named T2 reads the table it sits in)", class_="spv-bp-nodenote"))
        for row in part.rows:
            if row.control is not None:
                keys.append(tagged(box(f"ef_{row.name}", row.label, row.control, rows=3, group="elem"), sel.key, row.path))
            else:
                keys.append(ui.div(ui.strong(row.label + ": "), row.text, class_="spv-bp-nodenote"))
            if row.help:
                keys.append(ui.div(row.help, class_="spv-bp-nodenote"))
            if row.control is not None and row.control.read == "list":
                keys.append(ui.div(LIST_HELP, class_="spv-bp-nodenote"))
            for problem in row.problems:
                keys.append(problem_box(problem))
        if any(row.control is not None for row in part.rows):
            keys.append(ui.input_action_button("elem_save", "Save", class_="spv-bp-btn spv-bp-primary"))
        out.append(part_div("keys", of_paths(part.written()), *keys))
        out.extend(panels.element_views(m, sel))
        if sel.kind == "plot":
            copy_offer = {a: why for a, why in m.branch_offers(sel).items() if why is None}      # a plot has no steps: the one thing it offers is a copy of itself
            if copy_offer:
                out.append(branch_view(m, sel, copy_offer))
        return ui.div(*out)

    @reactive.effect
    @reactive.event(input.elem_save)
    def _elem_save():
        m = current()
        if m is None or from_another_form("panel"):
            return
        sel = sel_of(m)                    # after the check, which reads the draft again: a part deleted elsewhere is said there
        if sel is None:
            return
        unchanged = panels.guard(m, sel, "keys", lambda: m.keys_part(sel).written())
        if not unchanged():
            panels.refuse()
            return
        part = m.keys_part(sel)
        got = {row.name: val(f"ef_{row.name}", MISSING) for row in part.rows if row.control is not None}
        got = {name: value for name, value in got.items() if value is not MISSING}

        def save(both: bool) -> Any:
            return m.save_part(part, got, change_shared=both) if unchanged() else Refused(CHANGED_MEANWHILE)
        finish(save(False), save, done=("elem",))

    panels = FormPanels(input, ns, current=current, sel_of=sel_of, val=val, finish=finish, say=say, changed=changed, box=box, typed=typed,
                        from_another_form=from_another_form, part_div=part_div, of_paths=of_paths)
    panels.register()

    @output(id="new_layer_help")
    @render.ui
    def _new_layer_help():
        rev.get()
        sel = shown_sel()
        name = str(val(panels.box_id(sel, "layers", "new"), "") or "") if sel is not None else ""
        if not name:
            return ui.div()
        asked, told = help_parts("component", name, ns("help_layer_new"), words.HELP_LAYER_NEW)
        return ui.div(asked, told, class_="spv-bp-row")


__all__ = ["blueprint_ui", "blueprint_server"]
