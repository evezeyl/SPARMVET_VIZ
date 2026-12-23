"""The TEST_LAB screen (slice TL9a): "Prepare and check files", from the files to the written copies (design `.claude/design/spaces/TEST_LAB.md` section 4).

A Shiny MODULE (`testlab_ui`, `testlab_server`), like BLUEPRINT's screen: every input id is namespaced, so it is mounted where the frame wants it and tested in a small app. All the doing is in
`PrepareModel` (`app/testlab/model.py`, headless, tested); this file only draws and routes clicks. Rules kept (`ui_implementation_contract.md` section 14):
* a render reads state and returns UI; it never sets a reactive value (R1): every change is made in an event handler, then the counter `rev` goes up;
* a control is not mounted by an output that reads what the control holds (R4): the file box is in the page once; the selects of a file card are drawn from the model and send their value when
  they change; the typed boxes and the ticks are read by the click that sends them, in the browser;
* the whole screen is mounted once and stays mounted: the steps are conditional panels, never swapped in and out.

Three panels, each foldable like HOME's and BLUEPRINT's: the steps (left), the part of the step (centre), the decisions with Undo and "Save my choices so far" (right).

What this slice does not draw (the top bar shows only what works): the other entries (Dummy data, Anonymise, Recipe ids, Stack batches), step 5 "Check for HOME" and the check against a recipe,
"Look for similar spellings", the reuse of a saved record.

Imports only libraries, `app/shared` and `app/testlab` (`test_import_boundary`, rules T1 to T4).

# @deps
# provides: function:testlab_ui, function:testlab_server
# consumes: app/testlab/model.py, app/testlab/words.py, app/testlab/settings.py, shiny
# consumed_by: app/src/ui.py, app/src/server.py, app/tests/testlab_screen_app.py, app/tests/test_testlab_screen_browser.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 3, 4, 14), config/ui/theme.css (section 48)
# @end_deps
"""
from __future__ import annotations

import html
import json
import re
from typing import Any, Optional

from shiny import module, reactive, render, ui

from app.testlab import words
from app.testlab.model import ZIP_NAME, FileEntry, FileRefused, ItemView, PrepareModel, NO_ID
from app.testlab.model import ENCODINGS, SEPARATORS, EXCEL_SUFFIXES, TEXT_SUFFIXES
from app.testlab.settings import TestLabSettings

LIST_SHOWN = 100          # the rows of a list that are shown; the rest is said, never silently cut
STEP_NAMES = {"files": "1 Files: convert the format", "automatic": "2 Automatic", "inside": "3 Inside values", "items": "4 Items: decide each problem", "write": "6 Write"}


def _e(value: Any) -> str:
    return html.escape(str(value))


def _md(text: str) -> str:
    """A sentence of the words with its `quoted` values shown as code (escaped first, so a value can hold no markup)."""
    return re.sub(r"`([^`]*)`", r"<code>\1</code>", _e(text))


def _goto_button(ns_id: str, label: str, target: str):
    """A button that goes to the next step (the same event as a click in the list of steps)."""
    return ui.div(ui.tags.button(label, type="button", class_="spv-tl-btn", onclick=_send(ns_id, json.dumps(target))), class_="spv-tl-row")


def _send(ns_id: str, payload: str) -> str:
    """The inline handler of a button: send a value (a JavaScript expression) to the module's input `ns_id` as an event, so that the same click twice still counts."""
    return f"Shiny.setInputValue({json.dumps(ns_id)}, {payload}, {{priority: 'event'}});"


def _rows(rows, columns) -> str:
    head = "".join(f"<th>{_e(c)}</th>" for c in columns)
    body = "".join("<tr>" + "".join(f"<td>{_e(v)}</td>" for v in r[:len(columns)]) + "</tr>" for r in rows[:LIST_SHOWN])
    more = f'<div class="spv-tl-note">and {len(rows) - LIST_SHOWN} more</div>' if len(rows) > LIST_SHOWN else ""
    return f'<div class="spv-tl-tablewrap"><table class="spv-tl-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>{more}'


@module.ui
def testlab_ui():
    """The whole screen, mounted once. The three panels and the five steps are in the page from the start; the model decides what each shows."""
    def when(step: str) -> str:
        return f"output.step_name == '{step}'"

    accept = [f"{s}" for s in TEXT_SUFFIXES + EXCEL_SUFFIXES]
    return ui.div(
        ui.output_ui("top_bar"),
        ui.output_ui("message_line"),
        ui.div(ui.output_text("step_name"), style="display:none"),
        ui.div(
            ui.div(ui.div(ui.span("Steps", class_="spv-tl-h"),
                          ui.tags.button("Fold", type="button", class_="spv-tl-fold", onclick="this.closest('.spv-tl-screen').classList.toggle('spv-tl-left-folded');"),
                          class_="spv-tl-panelhead"),
                   ui.output_ui("steps_nav"), class_="spv-tl-left"),
            ui.div(
                ui.div(ui.div(words.TOOL_TITLE, class_="spv-tl-intro-title"), ui.div(words.TOOL_INTRO, class_="spv-tl-note"),
                       *[ui.div(t, class_="spv-tl-note spv-tl-intro-step") for t in words.TOOL_STEPS],
                       ui.div(words.TOOL_PROMISE, class_="spv-tl-note"), class_="spv-tl-intro"),
                ui.panel_conditional(when("files"), ui.div(
                    ui.input_file("files", "Add files (.tsv, .txt, .csv, .xlsx, .xlsm, .xls)", multiple=True, accept=accept, button_label="Add files", placeholder="No file added"),
                    ui.output_ui("files_view"))),
                ui.panel_conditional(when("automatic"), ui.output_ui("automatic_view")),
                ui.panel_conditional(when("inside"), ui.output_ui("inside_view")),
                ui.panel_conditional(when("items"), ui.output_ui("items_view")),
                ui.panel_conditional(when("write"), ui.output_ui("write_view")),
                class_="spv-tl-centre"),
            ui.div(ui.div(ui.span("Your decisions", class_="spv-tl-h"),
                          ui.tags.button("Fold", type="button", class_="spv-tl-fold", onclick="this.closest('.spv-tl-screen').classList.toggle('spv-tl-right-folded');"),
                          class_="spv-tl-panelhead"),
                   ui.output_ui("right_view"), class_="spv-tl-right"),
            class_="spv-tl-work"),
        class_="spv-tl-screen")


@module.server
def testlab_server(input, output, session, settings: TestLabSettings):
    model = PrepareModel(settings.scratch_parent)
    session.on_ended(model.close)
    rev = reactive.Value(0)                          # goes up after every change; a render reads it, never sets it
    step = reactive.Value("files")
    message: reactive.Value[tuple[str, str]] = reactive.Value(("", ""))      # (kind "ok" or "bad", the one result line of the last action)
    confirm_unlock = reactive.Value(False)
    errors: reactive.Value[dict] = reactive.Value({})

    def ns(name: str) -> str:
        return session.ns(name)

    def say(text: str, kind: str = "ok") -> None:
        message.set((kind, text))

    def changed() -> None:
        rev.set(rev.get() + 1)

    def attempt(action, ok: Optional[str] = None) -> bool:
        """Run an action of the model; a refusal is shown as the one result line (never a stack trace). Returns True when it was made."""
        try:
            result = action()
        except FileRefused as error:
            say(str(error), "bad")
            changed()
            return False
        say(ok if ok is not None else (result if isinstance(result, str) else ""), "ok")
        changed()
        return True

    # ------------------------------------------------------------------ the files given
    @reactive.effect
    @reactive.event(input.files)
    def _files_given():
        given = input.files()
        if not given:
            return
        problems, added = [], 0
        for f in given:
            try:
                with open(f["datapath"], "rb") as handle:
                    model.add(f["name"], handle.read())
                added += 1
            except FileRefused as error:
                problems.append(str(error))
            except OSError as error:
                problems.append(f"{f['name']} could not be read: {error}")
        step.set("files")
        say((" ".join(problems) if problems else f"Added {words._n(added, 'file')}."), "bad" if problems else "ok")
        changed()

    @reactive.effect
    @reactive.event(input.remove_file)
    def _remove():
        attempt(lambda: model.remove(str(input.remove_file())), "Removed.")

    @reactive.effect
    @reactive.event(input.format)
    def _format():
        v = input.format()
        attempt(lambda: model.set_format(v["name"], v["encoding"], v["separator"]), "")

    @reactive.effect
    @reactive.event(input.use_proposal)
    def _use_proposal():
        attempt(lambda: model.use_proposal(str(input.use_proposal())), "")

    @reactive.effect
    @reactive.event(input.sheets)
    def _sheets():
        v = input.sheets()
        attempt(lambda: model.set_sheets(v["name"], v["sheets"]), "")

    @reactive.effect
    @reactive.event(input.read_files)
    def _read_files():
        try:
            model.read_files()
        except FileRefused as error:
            say(str(error), "bad")
            changed()
            return
        say("Read. Name the id column of each table, then check the files.")
        changed()

    @reactive.effect
    @reactive.event(input.id_column)
    def _id_column():
        v = input.id_column()
        attempt(lambda: model.set_id(v["label"], NO_ID if v["id"] == "__none__" else v["id"]), "")

    @reactive.effect
    @reactive.event(input.metadata)
    def _metadata():
        attempt(lambda: model.set_metadata(str(input.metadata())), "")

    @reactive.effect
    @reactive.event(input.check)
    def _check():
        if attempt(lambda: model.check(), "Checked. Nothing is written yet."):
            step.set("automatic")

    @reactive.effect
    @reactive.event(input.change_files)
    def _change_files():
        run = model.run
        if run is not None and (run.log or any(v != "pending" for v in run.kind_states().values())) and not confirm_unlock.get():
            confirm_unlock.set(True)
            return
        confirm_unlock.set(False)
        model.unlock()
        step.set("files")
        say("The files can be changed. Your decisions were dropped.")
        changed()

    @reactive.effect
    @reactive.event(input.keep_working)
    def _keep_working():
        confirm_unlock.set(False)

    @reactive.effect
    @reactive.event(input.go)
    def _go():
        target = str(input.go())
        if target == "files" or model.run is not None:
            step.set(target)

    # ------------------------------------------------------------------ the decisions
    @reactive.effect
    @reactive.event(input.accept_fixes)
    def _accept():
        attempt(lambda: model.accept_fixes(input.accept_fixes()["keys"]), "Fixes of the characters inside values recorded.")

    @reactive.effect
    @reactive.event(input.undo_fix)
    def _undo_fix():
        attempt(lambda: model.undo_fix(str(input.undo_fix())))

    @reactive.effect
    @reactive.event(input.decide)
    def _decide():
        v = input.decide()
        attempt(lambda: model.press(v["item"], v["key"], v.get("typed", "")), "Decided.")

    @reactive.effect
    @reactive.event(input.decide_bulk)
    def _decide_bulk():
        v = input.decide_bulk()
        attempt(lambda: model.press_bulk(v["kind"], v["scope"], bool(v["use"])))

    @reactive.effect
    @reactive.event(input.undo)
    def _undo():
        attempt(lambda: model.undo(int(input.undo())))

    @reactive.effect
    @reactive.event(input.next_item)
    def _next():
        if model.run is not None:
            model.go(int(input.next_item()))
            changed()

    @reactive.effect
    @reactive.event(input.write)
    def _write():
        if attempt(lambda: model.write()):
            step.set("write")

    # ------------------------------------------------------------------ the draw
    @output(suspend_when_hidden=False)
    @render.text
    def step_name():
        return step.get()

    @render.ui
    def top_bar():
        rev.get()
        locked = model.locked
        return ui.div(
            ui.div(ui.span(words.TITLE, class_="spv-tl-title"), ui.span(words.SUBTITLE, class_="spv-tl-sub"),
                   ui.span(words.ENTRY, class_="spv-tl-entry", **{"aria-current": "true"}),
                   ui.tags.button("Change the files", type="button", class_="spv-tl-btn", onclick=_send(ns("change_files"), "Date.now()")) if locked else ui.span(),
                   class_="spv-tl-row"),
            ui.div(ui.span(model.summary(), class_="spv-tl-check", id=ns("summary_line")), class_="spv-tl-row"),
            class_="spv-tl-bar")

    @render.ui
    def message_line():
        rev.get()
        kind, text = message.get()
        if not text:
            return ui.div()
        return ui.div(ui.HTML(_md(text)), class_="spv-tl-message" if kind == "ok" else "spv-tl-message spv-tl-bad", role="status")

    @render.ui
    def steps_nav():
        rev.get()
        here = step.get()
        run = model.run
        counts = {}
        if run is not None:
            count = run.open_count()
            counts = {"inside": f" ({words._n(len(run.panel), 'kind')})" if run.panel else " (none)", "items": f" ({count.items_open} open)",
                      "write": " (ready)" if model.refusal() is None else ""}
        rows = []
        for key, name in STEP_NAMES.items():
            label = name + counts.get(key, "")
            enabled = key == "files" or run is not None
            rows.append(ui.tags.button(label, type="button", class_="spv-tl-node" + (" spv-tl-chosen" if key == here else ""), disabled=None if enabled else True,
                                       onclick=_send(ns("go"), json.dumps(key)), **{"aria-current": "true" if key == here else "false"}))
            if key == "items":
                rows.append(ui.div("5 Check that HOME accepts the copies: not in this version", class_="spv-tl-nodenote"))      # PROVISIONAL: step 5 of the design is not built (TL9b)
        return ui.div(*rows, class_="spv-tl-tree")

    # -- step 1
    def _file_card(entry: FileEntry, locked: bool):
        name = entry.name
        parts = [ui.div(ui.span(name, class_="spv-tl-file"),
                        ui.tags.button("Remove", type="button", class_="spv-tl-btn", onclick=_send(ns("remove_file"), json.dumps(name))) if not locked else ui.span(),
                        class_="spv-tl-row")]
        if entry.kind == "text":
            if not locked:
                parts.append(ui.div(ui.HTML(_md(entry.proposal_text)), class_="spv-tl-note"))
                enc_opts = '<option value="">Choose the encoding</option>' + "".join(
                    f'<option value="{_e(e)}"{" selected" if entry.encoding == e else ""}>{_e(words.encoding_label(e))}</option>' for e in ENCODINGS)
                sep_opts = '<option value="">Choose the separator</option>' + "".join(
                    f'<option value="{_e(s)}"{" selected" if entry.separator == s else ""}>{_e(words.SEPARATOR_NAMES[s])}</option>' for s in SEPARATORS)
                send = _send(ns("format"), f"{{name: {json.dumps(name)}, encoding: this.closest('.spv-tl-filecard').querySelector('[data-f=enc]').value, "
                                          f"separator: this.closest('.spv-tl-filecard').querySelector('[data-f=sep]').value}}")
                parts.append(ui.div(
                    ui.HTML(f'<label class="spv-tl-lab">Encoding <select data-f="enc" class="spv-tl-select" onchange="{_e(send)}">{enc_opts}</select></label>'),
                    ui.HTML(f'<label class="spv-tl-lab">Separator <select data-f="sep" class="spv-tl-select" onchange="{_e(send)}">{sep_opts}</select></label>'),
                    ui.tags.button("Use the proposal", type="button", class_="spv-tl-btn", onclick=_send(ns("use_proposal"), json.dumps(name))),
                    class_="spv-tl-row"))
            else:
                parts.append(ui.div(f"Encoding {words.encoding_label(entry.encoding)}, separator {words.SEPARATOR_NAMES.get(entry.separator, entry.separator)}.", class_="spv-tl-note"))
            if entry.warning:
                parts.append(ui.div(entry.warning, class_="spv-tl-bad"))
        else:
            boxes = "".join(f'<label class="spv-tl-lab"><input type="checkbox" data-sheet="{_e(t.sheet)}"{" checked" if t.sheet in entry.ticked else ""}'
                            f'{" disabled" if locked else ""} onchange="{_e(_send(ns("sheets"), "{name: " + json.dumps(name) + ", sheets: Array.from(this.closest(\".spv-tl-filecard\").querySelectorAll(\"[data-sheet]\")).filter(function(b){return b.checked;}).map(function(b){return b.dataset.sheet;})}"))}"> '
                            f'{_e(t.sheet)}</label>' for t in entry.workbook.tables)
            parts.append(ui.div(ui.span("Sheets to read: ", class_="spv-tl-note"), ui.HTML(boxes), class_="spv-tl-row"))
            if entry.workbook.empty_sheets:
                parts.append(ui.div(f"Sheets with no cells, not read: {', '.join(entry.workbook.empty_sheets)}.", class_="spv-tl-note"))
        if entry.error:
            parts.append(ui.div(entry.error, class_="spv-tl-bad"))
        for t in entry.tables:
            heads = list(t.read.headers)
            opts = ('<option value="">Choose the id column</option><option value="__none__"' + (" selected" if t.id_choice == NO_ID else "") + '>This table has no id column (a look-up table)</option>'
                    + "".join(f'<option value="{_e(h)}"{" selected" if t.id_choice == h else ""}>{_e(h)}</option>' for h in heads))
            send_id = _send(ns("id_column"), f"{{label: {json.dumps(t.label)}, id: this.value}}")
            meta = f'<label class="spv-tl-lab"><input type="radio" name="{_e(ns("meta"))}"{" checked" if model.metadata_label() == t.label else ""}{" disabled" if locked else ""} ' \
                   f'onchange="{_e(_send(ns("metadata"), json.dumps(t.label)))}"> this is the metadata file</label>'
            parts.append(ui.div(
                ui.span(f"{t.label}: {words._n(len(t.read.rows), 'row')}", class_="spv-tl-note"),
                ui.HTML(f'<label class="spv-tl-lab">Id column <select class="spv-tl-select"{" disabled" if locked else ""} onchange="{_e(send_id)}">{opts}</select></label>'),
                ui.HTML(meta), class_="spv-tl-row"))
        return ui.div(*parts, class_="spv-tl-filecard")

    @render.ui
    def files_view():
        rev.get()
        locked = model.locked
        cards = [_file_card(f, locked) for f in model.files]
        if not cards:
            return ui.div(ui.div("Add the files you want to prepare. Your files are never changed: TEST_LAB works on its own copy and writes corrected copies you download.", class_="spv-tl-note"))
        out = list(cards)
        if locked:
            out.append(ui.div("The files are checked. Use \"Change the files\" (top) to change them: your decisions are dropped then.", class_="spv-tl-note"))
            if confirm_unlock.get():
                out.append(ui.div(ui.span("Changing the files drops all your decisions. ", class_="spv-tl-bad"),
                                  ui.tags.button("Yes, drop them and change the files", type="button", class_="spv-tl-btn spv-tl-danger", onclick=_send(ns("change_files"), "Date.now()")),
                                  ui.tags.button("Keep working", type="button", class_="spv-tl-btn", onclick=_send(ns("keep_working"), "Date.now()")), class_="spv-tl-row"))
            return ui.div(*out)
        why_read = model.ready_to_read()
        if not model.is_read:
            out.append(ui.div(ui.tags.button("Read the files", type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why_read is None else True,
                                             onclick=_send(ns("read_files"), "Date.now()")), ui.span(why_read or "Nothing has been read yet.", class_="spv-tl-note"), class_="spv-tl-row"))
        else:
            why_check = model.ready_to_check()
            out.append(ui.div(ui.tags.button("Check the files", type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why_check is None else True,
                                             onclick=_send(ns("check"), "Date.now()")), ui.span(why_check or "The set check finds what is automatic, what is inside values and what you decide.", class_="spv-tl-note"),
                              class_="spv-tl-row"))
        return ui.div(*out)

    # -- step 2
    @render.ui
    def automatic_view():
        rev.get()
        if model.run is None:
            return ui.div()
        parts = [ui.div(model.automatic_text(), class_="spv-tl-step")]
        for c in model.automatic():
            if not c.count:
                parts.append(ui.div(c.text, class_="spv-tl-nodenote"))
                continue
            columns = ("File", "Line", "Column", "Before", "After") if c.key in ("end_spaces", "empty", "bom") else ("File", "Line", "Column", "Before", "After", "Rule")
            parts.append(ui.HTML(f"<details class='spv-tl-details'><summary>{_e(c.text)}</summary>{_rows(c.rows, columns)}</details>"))
        parts.append(_goto_button(ns("go"), "Next: inside values", "inside"))
        return ui.div(*parts)

    # -- step 3
    @render.ui
    def inside_view():
        rev.get()
        if model.run is None:
            return ui.div()
        lines = model.inside_lines()
        if not lines:
            return ui.div(ui.div(words.INSIDE_NONE, class_="spv-tl-note"), _goto_button(ns("go"), "Next: items to decide", "items"))
        pending = [l for l in lines if l.state == "pending"]
        parts = [ui.div(words.INSIDE_INTRO, class_="spv-tl-step")]
        for l in lines:
            if l.state == "pending":
                check = f'<input type="checkbox" data-key="{_e(l.key)}"{" checked" if l.ticked else ""}> '
                head = f'<label class="spv-tl-lab">{check}{_e(l.text)}</label>'
            else:
                state = "fixed" if l.state == "accepted" else "kept as written"
                head = f'<span class="spv-tl-lab">{_e(l.text)}: <b>{state}</b></span>'
            note = f'<div class="spv-tl-nodenote">{_e(l.note)}</div>' if l.note else ""
            undo = (f'<button type="button" class="spv-tl-btn" onclick="{_e(_send(ns("undo_fix"), json.dumps(l.key)))}">Undo</button>' if l.state != "pending" else "")
            parts.append(ui.HTML(f'<div class="spv-tl-kind">{head} {undo}{note}<details class="spv-tl-details"><summary>The cells ({len(l.cells)})</summary>'
                                 f'{_rows(l.cells, ("File", "Line", "Column", "Before", "After"))}</details></div>'))
        if pending:
            parts.append(ui.div(ui.span(words.INSIDE_UNTICK, class_="spv-tl-note"),
                                ui.tags.button(words.INSIDE_BUTTON, type="button", class_="spv-tl-btn spv-tl-primary",
                                               onclick=_send(ns("accept_fixes"), "{keys: Array.from(this.closest('.spv-tl-centre').querySelectorAll('[data-key]')).filter(function(b){return b.checked;}).map(function(b){return b.dataset.key;})}")),
                                class_="spv-tl-row"))
        parts.append(_goto_button(ns("go"), "Next: items to decide", "items"))
        return ui.div(*parts, class_="spv-tl-inside")

    # -- step 4
    def _item_html(v: ItemView) -> list:
        parts = [ui.div(f"Item {v.number}: {v.title}", class_="spv-tl-step"),
                 ui.div(f"{v.decided_total} of {v.total} decided. {v.open_total} still open.", class_="spv-tl-nodenote")]
        parts += [ui.div(ui.HTML(_md(line)), class_="spv-tl-note spv-tl-sentence") for line in v.lines]
        if v.note:
            parts.append(ui.div(ui.HTML(_md(v.note)), class_="spv-tl-note"))
        item = json.dumps(v.item_id)
        typed_js = "this.closest('.spv-tl-item').querySelector('.spv-tl-typed')"
        buttons = []
        for b in v.buttons:
            extra = f", typed: {typed_js}.value" if b.kind == "typed" else ""
            buttons.append(ui.tags.button(b.label, type="button", class_="spv-tl-btn spv-tl-choice", onclick=_send(ns("decide"), f"{{item: {item}, key: {json.dumps(b.key)}{extra}}}")))
        if v.typed_label:
            buttons.insert(0, ui.HTML(f'<input type="text" class="spv-tl-typed" placeholder="{_e(v.typed_label)}" aria-label="{_e(v.typed_label)}">'))
        parts.append(ui.div(*buttons, class_="spv-tl-row"))
        if v.bulk:
            b = v.bulk
            lines = "".join(f"<li>{_md(l)}</li>" for l in b.lines)
            parts.append(ui.HTML(
                f'<details class="spv-tl-details spv-tl-bulk"><summary>Apply to every item of this kind ({b.count})</summary><ul>{lines}</ul>'
                f'<button type="button" class="spv-tl-btn" onclick="{_e(_send(ns("decide_bulk"), "{kind: " + json.dumps(b.kind) + ", scope: " + json.dumps(b.scope) + ", use: true}"))}">{_e(b.use_label)}</button> '
                f'<button type="button" class="spv-tl-btn" onclick="{_e(_send(ns("decide_bulk"), "{kind: " + json.dumps(b.kind) + ", scope: " + json.dumps(b.scope) + ", use: false}"))}">{_e(b.keep_label)}</button></details>'))
        if v.open_total > 1:
            parts.append(ui.div(ui.tags.button("Previous item", type="button", class_="spv-tl-btn", onclick=_send(ns("next_item"), "-1")),
                                ui.tags.button("Next item", type="button", class_="spv-tl-btn", onclick=_send(ns("next_item"), "1")), class_="spv-tl-row"))
        return parts

    @render.ui
    def items_view():
        rev.get()
        if model.run is None:
            return ui.div()
        v = model.item_view()
        if v is None:
            count = model.run.open_count()
            made = len(model.run.active_decisions())
            if count.kinds_pending:
                return ui.div("No item is open. The fixes of the characters inside values are not accepted yet: see step 3.", class_="spv-tl-note")
            if made == 0:
                return ui.div(ui.div("Nothing to decide: no item was found in these files.", class_="spv-tl-note"), _goto_button(ns("go"), "Next: write", "write"))
            return ui.div(ui.div(f"Nothing is open: {words._n(made, 'decision')} made.", class_="spv-tl-note"), _goto_button(ns("go"), "Next: write", "write"))
        return ui.div(*_item_html(v), class_="spv-tl-item")

    # -- step 5 (Write)
    @render.ui
    def write_view():
        rev.get()
        if model.run is None:
            return ui.div()
        why = model.refusal()
        parts = [ui.div(model.write_plan(), class_="spv-tl-step")]
        done = model.written()
        if why:
            parts.append(ui.div(why, class_="spv-tl-bad"))
        parts.append(ui.div(ui.tags.button("Write the corrected copies", type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why is None else True,
                                           onclick=_send(ns("write"), "Date.now()")), class_="spv-tl-row"))
        if done is not None:
            text, changes, ids, files = done
            rows = "".join(f"<tr><td>{_e(n)}</td><td>{size} bytes</td></tr>" for n, size in files)
            parts.append(ui.HTML(f'<div class="spv-tl-tablewrap"><table class="spv-tl-table"><thead><tr><th>Written file</th><th>Length</th></tr></thead><tbody>{rows}</tbody></table></div>'))
            parts.append(ui.div(ui.span(f"{words._n(changes, 'change')} in the change table, {words._n(ids, 'id')} in the id change table.", class_="spv-tl-note"), class_="spv-tl-row"))
            parts.append(ui.div(ui.download_button("copies", "Download the corrected copies (.zip)", class_="spv-tl-btn spv-tl-primary"), class_="spv-tl-row"))
        return ui.div(*parts)

    @render.download(filename=ZIP_NAME)
    def copies():
        yield model.zip_bytes()

    # -- the right panel
    @render.ui
    def right_view():
        rev.get()
        if model.run is None:
            return ui.div("Decisions appear here after the files are checked.", class_="spv-tl-note")
        decisions = model.decisions()
        parts = [ui.div(f"{words._n(len(decisions), 'decision')} so far", class_="spv-tl-nodenote")]
        for d in decisions:
            parts.append(ui.div(ui.span(ui.HTML(_md(f"{d.number}. {d.text}")), class_="spv-tl-note"),
                                ui.tags.button("Undo", type="button", class_="spv-tl-btn", onclick=_send(ns("undo"), str(d.number))), class_="spv-tl-decision"))
        parts.append(ui.div(ui.download_button("record", "Save my choices so far", class_="spv-tl-btn"), class_="spv-tl-row"))
        return ui.div(*parts)

    @render.download(filename="decisions.yaml")
    def record():
        yield model.record_bytes()
