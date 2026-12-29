"""The TEST_LAB screen (slice TL9a): "Prepare and check files", from the files to the written copies (design `.claude/design/spaces/TEST_LAB.md` section 4).

A Shiny MODULE (`testlab_ui`, `testlab_server`), like BLUEPRINT's screen: every input id is namespaced, so it is mounted where the frame wants it and tested in a small app. All the doing is in
`PrepareModel` (`app/testlab/model.py`, headless, tested); this file only draws and routes clicks. Rules kept (`ui_implementation_contract.md` section 14):
* a render reads state and returns UI; it never sets a reactive value (R1): every change is made in an event handler, then the counter `rev` goes up;
* a control is not mounted by an output that reads what the control holds (R4): the file box is in the page once; the selects of a file card are drawn from the model and send their value when
  they change; the typed boxes and the ticks are read by the click that sends them, in the browser;
* the whole screen is mounted once and stays mounted: the steps are conditional panels, never swapped in and out.

The three panels are the frame's own (the same left and right panels and widths as every user space; slice TL9b, Eve 2026-12-20): LEFT an accordion menu with one section per tool ("Prepare and check files",
which opens to its steps, then Dummy data and Anonymise), CENTRE only the tool that is open, RIGHT only the decisions with Undo and "Save my choices so far". Each piece is a module UI of the same
module id (`testlab_menu_ui`, `testlab_ui`, `testlab_right_ui`), served by the one `testlab_server`. Each tool can be used alone, in any order; choosing a tool loses nothing of another.

What this slice does not draw (the top bar shows only what works): the other entries (Dummy data, Anonymise, Recipe ids, Stack batches), step 5 "Check that HOME accepts the copies" and the check against a recipe,
"Look for similar spellings", the reuse of a saved record.

Imports only libraries, `app/shared` and `app/testlab` (`test_import_boundary`, rules T1 to T4).

# @deps
# provides: function:testlab_ui, function:testlab_menu_ui, function:testlab_right_ui, function:other_tools_ui, constant:RIGHT_SLOT, function:testlab_server
# consumes: app/testlab/model.py, app/testlab/words.py, app/testlab/settings.py, shiny
# consumed_by: app/src/ui.py, app/src/server.py, app/tests/testlab_screen_app.py, app/tests/test_testlab_screen_browser.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 3, 4, 14), config/ui/theme.css (section 48)
# @end_deps
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Optional

from shiny import module, reactive, render, ui

from app.shared.file_check import size_refusal
from app.testlab import words
from app.testlab import first_lines
from app.testlab.choices import choices_of
from app.testlab.model import LIBRARY_REFUSALS, ZIP_NAME, FileEntry, FileRefused, ItemView, NeedsConfirm, PrepareModel, StaleItem, NO_ID
from app.testlab.model import ENCODINGS, SEPARATORS, EXCEL_SUFFIXES, TEXT_SUFFIXES
from app.testlab.settings import TestLabSettings

LIST_SHOWN = 100          # the rows of a list that are shown; the rest is said, never silently cut
STEP_NAMES = words.STEP_NAMES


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


def _send_once(ns_id: str, payload: str) -> str:
    """`_send` for the buttons that decide: only the FIRST click of a double click is sent (the click event's `detail` is above 1 for the second), so that one double click decides at most
    one item and never a question or the next item. A press with the keyboard (Enter, Space) has `detail` 0 and is sent."""
    return "if (event.detail > 1) { return; } " + _send(ns_id, payload)


# shows the line `.spv-tl-checking` from the click until the server is idle again (an Undo that checks the later decisions again can take seconds)
_CHECKING = ("var h=document.documentElement;h.classList.add('spv-tl-checking-on');"
             "window.jQuery(document).one('shiny:idle',function(){h.classList.remove('spv-tl-checking-on');});")


def _undo_click(number: int, ns_id: str, later: bool) -> str:
    """The handler of the Undo of a decision. `later`: there are decisions after it, which are checked again."""
    once = _send_once(ns_id, str(number))
    return once.replace(_send(ns_id, str(number)), _CHECKING + _send(ns_id, str(number))) if later else once


def _rows(rows, columns) -> str:
    head = "".join(f"<th>{_e(c)}</th>" for c in columns)
    body = "".join("<tr>" + "".join(f"<td>{_e(v)}</td>" for v in r[:len(columns)]) + "</tr>" for r in rows[:LIST_SHOWN])
    more = f'<div class="spv-tl-note">and {len(rows) - LIST_SHOWN} more</div>' if len(rows) > LIST_SHOWN else ""
    return f'<div class="spv-tl-tablewrap"><table class="spv-tl-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>{more}'


def tool_banner(grey: str, *, below=()):
    """The top banner of the central panel of EVERY tool (items 343, 347 and 385): line 1 is "TEST LAB" alone, line 2 is grey and names the tool and what it does.
    `below`: more lines of the same banner (the summary of "Prepare and check files"). One shape for all tools, so one test reads it."""
    return ui.div(ui.div(ui.span(words.TITLE, class_="spv-tl-title"), class_="spv-tl-row spv-tl-titleline"),
                  ui.div(ui.span(grey, class_="spv-tl-sub"), class_="spv-tl-row spv-tl-greyline"), *below, class_="spv-tl-bar")


def _set(ns_id: str, payload: str) -> str:
    """The inline handler of a choice that is a state, not an event (the open tool): the page keeps the value, so a conditional panel can follow it."""
    return f"Shiny.setInputValue({json.dumps(ns_id)}, {payload});"


@module.ui
def testlab_menu_ui():
    """The LEFT panel of the frame: one section per tool, drawn by the output `menu` (the open tool shows its content: the steps of "Prepare and check files", a line for each other tool)."""
    return ui.div(ui.output_ui("menu"), class_="spv-tl-menu")


@module.ui
def testlab_right_ui():
    """The RIGHT panel of the frame: the decisions of the tool that is open, with Undo (the output `right_view`). HOME's file for the sidebar mounts the same slot by its page id `tl-right_view`
    (`RIGHT_SLOT`)."""
    return ui.output_ui("right_view")


RIGHT_SLOT = "tl-right_view"          # the page id of the right panel's slot (the module id `tl` and `right_view`), named by the sidebar of the frame (`home_theater.py`); a test keeps them equal


@module.ui
def testlab_ui():
    """The CENTRE of the frame, tool "Prepare and check files": the files box and the five steps. It is in the page from the start and shown while this tool is open (a conditional panel on the
    tool, so what the user did stays when she goes to another tool and comes back). Left and right panels are `testlab_menu_ui` and `testlab_right_ui`."""
    def when(step: str) -> str:
        return f"output.step_name == '{step}'"

    accept = [f"{s}" for s in TEXT_SUFFIXES + EXCEL_SUFFIXES]
    return ui.panel_conditional(
        "!input.tool || input.tool == 'prepare'",
        ui.div(
            ui.output_ui("top_bar"),
            ui.output_ui("message_line"),
            ui.div(ui.output_text("step_name"), style="display:none"),
            ui.div(
                ui.div(ui.div(words.TOOL_TITLE, class_="spv-tl-intro-title"), ui.div(words.TOOL_INTRO, class_="spv-tl-note"),
                       *[ui.div(t, class_="spv-tl-note spv-tl-intro-step") for t in words.TOOL_STEPS],
                       ui.div(words.TOOL_PROMISE, class_="spv-tl-note"), ui.div(words.UNDO_HELP, class_="spv-tl-note"), class_="spv-tl-intro"),
                ui.panel_conditional(f"{when('files')} || {when('items')}", ui.output_ui("similar_box")),
                ui.panel_conditional(when("files"), ui.div(
                    ui.input_file("files", words.FILE_BOX, multiple=True, accept=accept, button_label=words.FILE_BUTTON, placeholder=words.FILE_PLACEHOLDER),
                    ui.output_ui("files_view"))),
                ui.panel_conditional(when("automatic"), ui.output_ui("automatic_view")),
                ui.panel_conditional(when("inside"), ui.output_ui("inside_view")),
                ui.panel_conditional(when("items"), ui.div(ui.output_ui("items_view"), ui.output_ui("missing_view"))),
                ui.panel_conditional(when("write"), ui.output_ui("write_view")),
                class_="spv-tl-centre"),
            class_="spv-tl-screen"))


def other_tools_ui() -> list:
    """The CENTRE of the frame for the other tools (Dummy data, Anonymise): one conditional panel each, shown while that tool is open in the menu. The outputs are the
    ones their handlers fill (`test_lab_handlers.py`); they are in the page once, so what a user typed in a tool stays when she goes to another tool and comes back."""
    return [ui.panel_conditional(f"input['tl-tool'] == '{key}'",
                                 ui.div(tool_banner(words.banner_line(name, note)), ui.div(ui.output_ui(output_id), class_="spv-tl-centre"), class_="spv-tl-stack"))
            for key, name, note, output_id in words.OTHER_TOOLS]


@module.server
def testlab_server(input, output, session, settings: TestLabSettings):
    model = PrepareModel(settings.scratch_parent, scratch_prefix=settings.scratch_prefix, name_budget=settings.name_budget)
    session.on_ended(model.close)
    rev = reactive.Value(0)                          # goes up after every change; a render reads it, never sets it
    step = reactive.Value("files")
    tool = reactive.Value(words.TOOL_PREPARE)         # the open tool: only the page's menu sets it (the effect below); nothing is lost by changing it
    message: reactive.Value[tuple[str, str]] = reactive.Value(("", ""))      # (kind "ok" or "bad", the one result line of the last action)
    confirm_unlock = reactive.Value(False)
    errors: reactive.Value[dict] = reactive.Value({})

    def ns(name: str) -> str:
        return session.ns(name)

    root_input = session.root_scope().input

    def _root_value(name: str):
        """The value of a control of another tool (they are not in this module), or None when it has none yet."""
        try:
            return root_input[name]()
        except Exception:
            return None

    reopened = reactive.Value("")          # the step an Undo opened a choice in; every later result line ends it

    def say(text: str, kind: str = "ok") -> None:
        message.set((kind, text))
        reopened.set("")

    def changed() -> None:
        rev.set(rev.get() + 1)

    def attempt(action, ok: Optional[str] = None, *, keep: bool = False, redraw_refused: bool = True) -> bool:
        """Run an action of the model and show its result as the one result line. Returns True when it was made.

        Whatever the model or the libraries refuse is ONE plain line, never a stack trace and never the end of the session (Shiny closes a session on an unhandled error of an effect).
        A press of something that is no longer there (a second click) changes nothing, says nothing and only draws the page again from the model. `keep`: a success leaves the line as it is.
        `redraw_refused=False` (the buttons of an item): a refusal or a question changes nothing, so the item is NOT drawn again; the text the user typed in its box stays, which she needs
        to press the same button a second time (R4: a control is not redrawn by what it sends)."""
        try:
            result = action()
        except StaleItem:
            changed()
            return False
        except NeedsConfirm:
            say("", "ok")                       # the question is drawn from the model (`items_view`), with controls of its own; no second line
            changed()
            return False
        except (FileRefused,) + LIBRARY_REFUSALS as error:
            say(str(error), "bad")
            if redraw_refused:
                changed()
            return False
        if not keep:
            say(ok if ok is not None else (result if isinstance(result, str) else ""), "ok")
        changed()
        return True

    def undoing(action) -> None:
        """An Undo: run it, and when it opens a choice again say in which step (item 385)."""
        before = model.open_choices() if model.run is not None else None
        if attempt(action) and before is not None:
            reopened.set(model.reopened_step(before))

    def on_card(v, action, ok: Optional[str] = None) -> None:
        """What was pressed on the card of a file, drawn for one upload (`v["mark"]`): nothing is done when that upload is not the one the model holds."""
        def act():
            model.still_shown(v["mark"])
            return action()
        attempt(act, ok)

    # ------------------------------------------------------------------ the files given
    @reactive.effect
    @reactive.event(input.files)
    def _files_given():
        given = input.files()
        if not given:
            return
        problems, added, replaced = [], 0, []
        names = [Path(f["name"]).name for f in given]
        twice = sorted({n for n in names if names.count(n) > 1})
        problems += [words.same_name_in_one_pick(n) for n in twice]
        for f, name in zip(given, names):
            if name in twice:
                continue
            too_large = size_refusal(f["datapath"], name)
            if too_large:
                problems.append(too_large)
                continue
            try:
                there = name in {x.name for x in model.files}
                with open(f["datapath"], "rb") as handle:
                    entry = model.add(f["name"], handle.read())
                if there:
                    replaced.append(words.replaced(entry.name, entry.replaced_gone, entry.replaced_had_choices))
                else:
                    added += 1
            except (FileRefused,) + LIBRARY_REFUSALS as error:
                problems.append(str(error))
            except OSError as error:
                problems.append(words.could_not_read(f["name"], str(error)))
        step.set("files")
        done = ([words.added(added)] if added else []) + replaced
        say(" ".join(done + problems), "bad" if problems else "ok")
        changed()

    @reactive.effect
    @reactive.event(input.tool)
    def _tool_chosen():
        chosen = str(input.tool())
        if chosen in {words.TOOL_PREPARE} | {t[0] for t in words.OTHER_TOOLS} and chosen != tool.get():
            tool.set(chosen)

    @reactive.effect
    @reactive.event(input.remove_file)
    def _remove():
        v = input.remove_file()
        on_card(v, lambda: model.remove(v["name"]), words.REMOVED)

    @reactive.effect
    @reactive.event(input.format)
    def _format():
        v = input.format()
        on_card(v, lambda: model.set_format(v["name"], v["encoding"], v["separator"]), "")

    @reactive.effect
    @reactive.event(input.use_proposal)
    def _use_proposal():
        v = input.use_proposal()
        on_card(v, lambda: model.use_proposal(v["name"]), "")

    @reactive.effect
    @reactive.event(input.sheets)
    def _sheets():
        v = input.sheets()
        on_card(v, lambda: model.set_sheets(v["name"], v["sheets"]), "")

    @reactive.effect
    @reactive.event(input.read_files)
    def _read_files():
        attempt(model.read_files, words.READ_DONE)

    @reactive.effect
    @reactive.event(input.id_column)
    def _id_column():
        v = input.id_column()
        on_card(v, lambda: model.set_id(v["label"], NO_ID if v["id"] == "__none__" else v["id"]), "")

    @reactive.effect
    @reactive.event(input.affix)
    def _affix():
        v = input.affix()
        on_card(v, lambda: model.take_affix(v["table"], v["side"], v["text"], bool(v["taken"])), "")

    @reactive.effect
    @reactive.event(input.metadata)
    def _metadata():
        v = input.metadata()
        on_card(v, lambda: model.set_metadata(v["label"]), "")

    @reactive.effect
    @reactive.event(input.check)
    def _check():
        if attempt(lambda: model.check(), words.CHECKED):
            step.set("automatic")

    @reactive.effect
    @reactive.event(input.similar)
    def _similar_value():
        attempt(lambda: model.set_similar_threshold(input.similar()))

    @reactive.effect
    @reactive.event(input.numbers_check)
    def _numbers_check():
        attempt(lambda: model.set_numbers_check(input.numbers_check()))

    @reactive.effect
    @reactive.event(input.change_files)
    def _change_files():
        run = model.run
        if run is not None and (run.log or any(v != "pending" for v in run.kind_states().values())) and not confirm_unlock.get():
            confirm_unlock.set(True)
            return
        confirm_unlock.set(False)
        if attempt(model.unlock, words.FILES_CAN_CHANGE):
            step.set("files")

    @reactive.effect
    @reactive.event(input.keep_working)
    def _keep_working():
        confirm_unlock.set(False)

    @reactive.effect
    @reactive.event(input.go)
    def _go():
        target = str(input.go())
        model.cancel_question()
        if target == "files" or model.run is not None:
            step.set(target)

    # ------------------------------------------------------------------ the decisions
    @reactive.effect
    @reactive.event(input.accept_fixes)
    def _accept():
        attempt(lambda: model.accept_fixes(input.accept_fixes()["keys"]), words.FIXES_RECORDED)

    @reactive.effect
    @reactive.event(input.undo_fix)
    def _undo_fix():
        undoing(lambda: model.undo_fix(str(input.undo_fix())))

    @reactive.effect
    @reactive.event(input.decide)
    def _decide():
        v = input.decide()
        attempt(lambda: model.press(v["item"], v["key"], v.get("typed", ""), v.get("reason", "")), redraw_refused=False)

    @reactive.effect
    @reactive.event(input.decide_bulk)
    def _decide_bulk():
        v = input.decide_bulk()
        attempt(lambda: model.press_bulk(v["kind"], v["scope"], bool(v["use"])), redraw_refused=False)

    @reactive.effect
    @reactive.event(input.confirm_question)
    def _confirm_question():
        if model.asked_to_undo():
            undoing(model.confirm_question)
        else:
            attempt(model.confirm_question)

    @reactive.effect
    @reactive.event(input.cancel_question)
    def _cancel_question():
        attempt(model.cancel_question)

    @reactive.effect
    @reactive.event(input.undo)
    def _undo():
        undoing(lambda: model.undo(int(input.undo())))

    @reactive.effect
    @reactive.event(input.next_item)
    def _next():
        attempt(lambda: model.go(int(input.next_item())), keep=True)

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

    # The FRAME of the screen (menu, top bar, controls, the files box's text) is drawn in advance (`suspend_when_hidden=False`): Shiny draws an output in a closed user space
    # only when it is shown, and that waits for the server, which is busy while a recipe opens (HOME). The outputs of the later steps are not drawn in advance.
    @output(suspend_when_hidden=False)
    @render.ui
    def top_bar():
        rev.get()
        locked = model.locked
        change = ui.tags.button(words.CHANGE_FILES, type="button", class_="spv-tl-btn", onclick=_send(ns("change_files"), "Date.now()")) if locked else ui.span()
        return tool_banner(words.PREPARE_LINE, below=(ui.div(ui.span(model.summary(), class_="spv-tl-check", id=ns("summary_line")), change, class_="spv-tl-row"),))

    @render.ui
    def message_line():
        rev.get()
        kind, text = message.get()
        if not text:
            return ui.div()
        again = reopened.get()
        parts = [ui.HTML(_md(text))]
        if again and again != step.get():          # on that step already, there is nothing to point at
            parts += [" " + words.reopened(STEP_NAMES[again]) + " ",
                      ui.tags.button(words.REOPENED_BUTTON, type="button", class_="spv-tl-btn", onclick=_send(ns("go"), json.dumps(again)))]
        return ui.div(*parts, class_={"ok": "spv-tl-message", "ask": "spv-tl-message spv-tl-ask"}.get(kind, "spv-tl-message spv-tl-bad"), role="status")

    def _section(key: str, title: str, body, here: str):
        """One section of the menu (Bootstrap's accordion look, drawn by the server: one is open, the open tool; a click sends the tool)."""
        is_open = key == here
        body_id = ns(f"section_{key}")
        return ui.div(
            ui.tags.h2(ui.tags.button(title, type="button", class_="accordion-button" + ("" if is_open else " collapsed"), onclick=_set(ns("tool"), json.dumps(key)),
                                      **{"aria-expanded": "true" if is_open else "false", "aria-controls": body_id}), class_="accordion-header"),
            ui.div(ui.div(body, class_="accordion-body p-2"), id=body_id, class_="accordion-collapse collapse" + (" show" if is_open else "")),
            class_="accordion-item")

    @output(suspend_when_hidden=False)      # part of the frame, see `top_bar`
    @render.ui
    def menu():
        rev.get()
        here = tool.get()
        step_here = step.get()
        run = model.run
        counts = {}
        if run is not None:
            count = run.open_count()
            counts = {"inside": f" ({words._n(len(run.panel), 'kind')})" if run.panel else words.STEP_NONE, "items": words.step_open(count.items_open),
                      "write": words.STEP_READY if model.refusal() is None else ""}
        rows = []
        for key, name in STEP_NAMES.items():
            label = name + counts.get(key, "")
            enabled = key == "files" or run is not None
            rows.append(ui.tags.button(label, type="button", class_="spv-tl-node" + (" spv-tl-chosen" if key == step_here else ""), disabled=None if enabled else True,
                                       onclick=_send(ns("go"), json.dumps(key)), **{"aria-current": "true" if key == step_here else "false"}))
            if key == "items":
                rows.append(ui.div(words.STEP5_NOTE, class_="spv-tl-nodenote"))      # PROVISIONAL: step 5 of the design is not built (TL9b)
        steps = ui.div(*rows, class_="spv-tl-tree", id=ns("steps_nav"))
        sections = [_section(words.TOOL_PREPARE, words.ENTRY, steps, here)]
        sections += [_section(key, name, ui.div(note, class_="spv-tl-nodenote"), here) for key, name, note, _out in words.OTHER_TOOLS]
        return ui.div(*sections, class_="accordion accordion-flush", role="navigation", **{"aria-label": words.MENU_LABEL})

    # -- step 1
    def _file_card(entry: FileEntry, locked: bool):
        name = entry.name
        this_file = f"{{name: {json.dumps(name)}, mark: {json.dumps(entry.mark)}}}"
        parts = [ui.div(ui.span(name, class_="spv-tl-file"),
                        ui.tags.button(words.REMOVE, type="button", class_="spv-tl-btn", onclick=_send(ns("remove_file"), this_file)) if not locked else ui.span(),
                        class_="spv-tl-row")]
        if entry.kind == "text":
            if not locked:
                parts.append(ui.div(words.detected_line(entry.proposed_encoding, entry.proposed_separator), class_="spv-tl-note spv-tl-detected"))
                parts.append(ui.div(ui.HTML(_md(entry.proposal_text)), ui.div(entry.separator_why), class_="spv-tl-note spv-tl-why"))
                parts.append(ui.div(words.proposed_line(entry.proposed_encoding, entry.proposed_separator), class_="spv-tl-note spv-tl-proposed"))
                enc_opts = f'<option value="">{_e(words.CHOOSE_ENCODING)}</option>' + "".join(
                    f'<option value="{_e(e)}"{" selected" if entry.encoding == e else ""}>{_e(words.encoding_label(e))}</option>' for e in ENCODINGS)
                sep_opts = f'<option value="">{_e(words.CHOOSE_SEPARATOR)}</option>' + "".join(
                    f'<option value="{_e(s)}"{" selected" if entry.separator == s else ""}>{_e(words.SEPARATOR_NAMES[s])}</option>' for s in SEPARATORS)
                send = _send(ns("format"), f"{{name: {json.dumps(name)}, mark: {json.dumps(entry.mark)}, encoding: this.closest('.spv-tl-filecard').querySelector('[data-f=enc]').value, "
                                          f"separator: this.closest('.spv-tl-filecard').querySelector('[data-f=sep]').value}}")
                parts.append(ui.div(
                    ui.HTML(f'<label class="spv-tl-lab">Encoding <select data-f="enc" class="spv-tl-select" onchange="{_e(send)}">{enc_opts}</select></label>'),
                    ui.HTML(f'<label class="spv-tl-lab">Separator <select data-f="sep" class="spv-tl-select" onchange="{_e(send)}">{sep_opts}</select></label>'),
                    ui.tags.button(words.USE_PROPOSAL, type="button", class_="spv-tl-btn", onclick=_send(ns("use_proposal"), this_file)),
                    class_="spv-tl-row"))
            else:
                parts.append(ui.div(words.encoding_line(entry.encoding, entry.separator), class_="spv-tl-note"))
            if entry.warning:
                parts.append(ui.div(entry.warning, class_="spv-tl-bad"))
            # read now, with what is named (else what is proposed): never an old preview beside a new choice
            parts.append(first_lines.from_file(entry.path, name, entry.encoding or entry.proposed_encoding, entry.separator or entry.proposed_separator, open_=True,
                                               proposed=not (entry.encoding and entry.separator)))
        else:
            boxes = "".join(f'<label class="spv-tl-lab"><input type="checkbox" data-sheet="{_e(t.sheet)}"{" checked" if t.sheet in entry.ticked else ""}'
                            f'{" disabled" if locked else ""} onchange="{_e(_send(ns("sheets"), "{name: " + json.dumps(name) + ", mark: " + json.dumps(entry.mark) + ", sheets: Array.from(this.closest(\".spv-tl-filecard\").querySelectorAll(\"[data-sheet]\")).filter(function(b){return b.checked;}).map(function(b){return b.dataset.sheet;})}"))}"> '
                            f'{_e(t.sheet)}</label>' for t in entry.workbook.tables)
            parts.append(ui.div(ui.span(words.SHEETS_TO_READ, class_="spv-tl-note"), ui.HTML(boxes), class_="spv-tl-row"))
            parts.append(ui.div(model.sheet_summary(name), class_="spv-tl-note"))
            for t in entry.workbook.tables:
                if t.sheet in entry.ticked:
                    parts.append(first_lines.box(f"{name} ({t.sheet})", t.headers, t.rows, excel=True))
            if entry.workbook.empty_sheets:
                parts.append(ui.div(words.empty_sheets(entry.workbook.empty_sheets), class_="spv-tl-note"))
        if entry.error:
            parts.append(ui.div(entry.error, class_="spv-tl-bad"))
        for t in entry.tables:
            heads = list(t.read.headers)
            opts = (f'<option value="">{_e(words.CHOOSE_ID)}</option><option value="__none__"' + (" selected" if t.id_choice == NO_ID else "") + f'>{_e(words.NO_ID_OPTION)}</option>'
                    + "".join(f'<option value="{_e(h)}"{" selected" if t.id_choice == h else ""}>{_e(h)}</option>' for h in heads))
            send_id = _send(ns("id_column"), f"{{label: {json.dumps(t.label)}, mark: {json.dumps(entry.mark)}, id: this.value}}")
            meta = f'<label class="spv-tl-lab"><input type="radio" name="{_e(ns("meta"))}"{" checked" if model.metadata_label() == t.label else ""}{" disabled" if locked else ""} ' \
                   f'onchange="{_e(_send(ns("metadata"), f"{{label: {json.dumps(t.label)}, mark: {json.dumps(entry.mark)}}}"))}"> {_e(words.METADATA_FILE)}</label>'
            parts.append(ui.div(
                ui.span(words.table_rows(t.label, len(t.read.rows)), class_="spv-tl-note"),
                ui.HTML(f'<label class="spv-tl-lab">{_e(words.ID_COLUMN)} <select class="spv-tl-select"{" disabled" if locked else ""} onchange="{_e(send_id)}">{opts}</select></label>'),
                ui.HTML(meta), class_="spv-tl-row"))
        return ui.div(*parts, class_="spv-tl-filecard")

    def _affix_card(v):
        p = v.proposal
        if p.blocked:
            return ui.div(ui.div(ui.HTML(_md(words.affix_blocked(p))), class_="spv-tl-note"))
        key = f"table: {json.dumps(p.table)}, mark: {json.dumps(model.mark_of(p.table))}, side: {json.dumps(p.side)}, text: {json.dumps(p.text)}"
        button = (ui.tags.button(words.AFFIX_DROP, type="button", class_="spv-tl-btn", onclick=_send(ns("affix"), f"{{{key}, taken: false}}")) if v.taken else
                  ui.tags.button(words.AFFIX_TAKE, type="button", class_="spv-tl-btn", onclick=_send(ns("affix"), f"{{{key}, taken: true}}")))
        parts = [ui.div(words.affix_line(p.table, p.side, p.text, p.count, p.total, p.examples, p.gain), class_="spv-tl-note")]
        if v.taken:
            parts.append(ui.div(words.affix_taken(p.table, p.side, p.text, p.count), class_="spv-tl-note"))
        return ui.div(*parts, ui.div(button, class_="spv-tl-row"))

    @output(suspend_when_hidden=False)      # part of the frame, see `top_bar`
    @render.ui
    def similar_box():
        low, high, step_size = words.SIMILAR_RANGE
        value = model.similar_threshold
        # `input` moves the number beside the slider while it is dragged; `change` (the release) is the only event that is sent, so the set is checked once
        send = _CHECKING + _send(ns("similar"), "this.value")
        numbers = _CHECKING + _send(ns("numbers_check"), "this.checked")
        return ui.HTML(f'<div class="spv-tl-similar"><label class="spv-tl-lab" for="{_e(ns("similar_range"))}">{_e(words.SIMILAR_LABEL)}</label> '
                       f'<input type="range" id="{_e(ns("similar_range"))}" min="{low}" max="{high}" step="{step_size}" value="{value}" '
                       f'oninput="this.nextElementSibling.textContent=Number(this.value).toFixed(2);" onchange="{_e(send)}">'
                       f'<output class="spv-tl-lab">{value:.2f}</output><div class="spv-tl-note">{_e(words.SIMILAR_HELP)}</div>'
                       f'<label class="spv-tl-lab"><input type="checkbox" id="{_e(ns("numbers_box"))}"{" checked" if model.numbers_check else ""} '
                       f'onchange="{_e(numbers)}"> {_e(words.NUMBERS_CHECK_LABEL)}</label><div class="spv-tl-note">{_e(words.NUMBERS_LIMITS)}</div></div>')

    @output(suspend_when_hidden=False)      # part of the frame, see `top_bar`
    @render.ui
    def files_view():
        rev.get()
        locked = model.locked
        cards = [_file_card(f, locked) for f in model.files]
        if not cards:
            return ui.div(ui.div(words.NO_FILES_NOTE, class_="spv-tl-note"))
        out = list(cards)
        total, *warning = model.size_notes()
        out.append(ui.div(total, class_="spv-tl-note"))
        out += [ui.div(w, class_="spv-tl-message spv-tl-bad", role="alert") for w in warning]
        if locked:
            out.append(ui.div(words.FILES_LOCKED_SCREEN, class_="spv-tl-note"))
            if confirm_unlock.get():
                out.append(ui.div(ui.span(words.DROP_ASK, class_="spv-tl-bad"),
                                  ui.tags.button(words.DROP_YES, type="button", class_="spv-tl-btn spv-tl-danger", onclick=_send(ns("change_files"), "Date.now()")),
                                  ui.tags.button(words.KEEP_WORKING, type="button", class_="spv-tl-btn", onclick=_send(ns("keep_working"), "Date.now()")), class_="spv-tl-row"))
            return ui.div(*out)
        why_read = model.ready_to_read()
        if not model.is_read:
            out.append(ui.div(ui.tags.button(words.READ_BUTTON, type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why_read is None else True,
                                             onclick=_send(ns("read_files"), "Date.now()")), ui.span(why_read or words.INSIDE_FIRST_NOTE, class_="spv-tl-note"), class_="spv-tl-row"))
        else:
            proposals = model.affix_proposals()
            if proposals:
                out.append(ui.div(ui.div(words.AFFIX_HEAD, class_="spv-tl-step"), ui.div(words.AFFIX_INTRO, class_="spv-tl-note"),
                                  *[_affix_card(v) for v in proposals], class_="spv-tl-filecard"))
            why_check = model.ready_to_check()
            why_check = model.ready_to_check()
            out.append(ui.div(ui.tags.button(words.CHECK_BUTTON, type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why_check is None else True,
                                             onclick=_send(ns("check"), "Date.now()")), ui.span(why_check or words.CHECK_NOTE, class_="spv-tl-note"),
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
        parts.append(_goto_button(ns("go"), words.STEP_BUTTON_AUTOMATIC, "inside"))
        return ui.div(*parts)

    # -- step 3
    @render.ui
    def inside_view():
        rev.get()
        if model.run is None:
            return ui.div()
        lines = model.inside_lines()
        if not lines:
            return ui.div(ui.div(words.INSIDE_NONE, class_="spv-tl-note"), _goto_button(ns("go"), words.STEP_BUTTON_ITEMS, "items"))
        pending = [l for l in lines if l.state == "pending"]
        parts = [ui.div(words.INSIDE_INTRO, class_="spv-tl-step")]
        for l in lines:
            if l.state == "pending":
                check = f'<input type="checkbox" data-key="{_e(l.key)}"{" checked" if l.ticked else ""}> '
                head = f'<label class="spv-tl-lab">{check}{_e(l.text)}</label>'
            else:
                state = words.STATE_FIXED if l.state == "accepted" else words.STATE_KEPT
                head = f'<span class="spv-tl-lab">{_e(l.text)}: <b>{state}</b></span>'
            note = f'<div class="spv-tl-nodenote">{_e(l.note)}</div>' if l.note else ""
            back = (_CHECKING if model.decisions() else "") + _send(ns("undo_fix"), json.dumps(l.key))
            undo = f'<button type="button" class="spv-tl-btn" onclick="{_e(back)}">{_e(words.UNDO)}</button>' if l.state != "pending" else ''
            parts.append(ui.HTML(f'<div class="spv-tl-kind">{head} {undo}{note}<details class="spv-tl-details"><summary>The cells ({len(l.cells)})</summary>'
                                 f'{_rows(l.cells, ("File", "Line", "Column", "Before", "After"))}</details></div>'))
        if pending:
            parts.append(ui.div(ui.span(words.INSIDE_UNTICK, class_="spv-tl-note"),
                                ui.tags.button(words.INSIDE_BUTTON, type="button", class_="spv-tl-btn spv-tl-primary",
                                               onclick=_send(ns("accept_fixes"), "{keys: Array.from(this.closest('.spv-tl-centre').querySelectorAll('[data-key]')).filter(function(b){return b.checked;}).map(function(b){return b.dataset.key;})}")),
                                class_="spv-tl-row"))
        asked = model.question()
        parts += _ask_html(asked if asked and not asked.item_id else None)
        parts.append(_goto_button(ns("go"), words.STEP_BUTTON_ITEMS, "items"))
        return ui.div(*parts, class_="spv-tl-inside")

    # -- step 4
    def _item_html(v: ItemView) -> list:
        parts = [ui.div(words.item_heading(v.position, v.open_total, v.title), class_="spv-tl-step"),
                 ui.div(words.counts_line(v.open_total, v.decisions), class_="spv-tl-nodenote")]
        parts += [ui.div(ui.HTML(_md(line)), class_="spv-tl-note spv-tl-sentence") for line in v.lines]
        if v.note:
            parts.append(ui.div(ui.HTML(_md(v.note)), class_="spv-tl-note"))
        if v.scope:
            said = "".join(f"<li>{_md(line)}</li>" for line in v.effects)
            parts.append(ui.HTML(f'<div class="spv-tl-note spv-tl-scope"><div>{_md(v.scope)}</div><ul>{said}</ul></div>'))
        item = json.dumps(v.item_id)
        typed_js = "this.closest('.spv-tl-item').querySelector('.spv-tl-typed')"
        buttons = []
        for b in v.buttons:
            extra = f", typed: {typed_js}.value" if b.kind == "typed" else ""
            if v.reason_label:
                extra += ", reason: this.closest('.spv-tl-item').querySelector('.spv-tl-reason').value"
            buttons.append(ui.tags.button(b.label, type="button", class_="spv-tl-btn spv-tl-choice", onclick=_send_once(ns("decide"), f"{{item: {item}, key: {json.dumps(b.key)}{extra}}}")))
        if v.typed_label:
            buttons.insert(0, ui.HTML(f'<input type="text" class="spv-tl-typed" placeholder="{_e(v.typed_label)}" aria-label="{_e(v.typed_label)}" value="{_e(v.typed_value)}">'))
        if v.reason_label:
            parts.append(ui.HTML(f'<input type="text" class="spv-tl-reason" placeholder="{_e(v.reason_label)}" aria-label="{_e(v.reason_label)}">'))
        parts.append(ui.div(*buttons, class_="spv-tl-row"))
        if v.bulk:
            b = v.bulk
            lines = "".join(f"<li>{_md(l)}</li>" for l in b.lines)
            lines_said = "".join(f"<div class=\"spv-tl-nodenote\">{_md(e)}</div>" for e in (b.use_effect, b.keep_effect))
            parts.append(ui.HTML(
                f'<details class="spv-tl-details spv-tl-bulk"><summary>{_e(words.bulk_summary(b.title, b.count))}</summary><ul>{lines}</ul>{lines_said}'
                f'<button type="button" class="spv-tl-btn" onclick="{_e(_send_once(ns("decide_bulk"), "{kind: " + json.dumps(b.kind) + ", scope: " + json.dumps(b.scope) + ", use: true}"))}">{_e(b.use_label)}</button> '
                f'<button type="button" class="spv-tl-btn" onclick="{_e(_send_once(ns("decide_bulk"), "{kind: " + json.dumps(b.kind) + ", scope: " + json.dumps(b.scope) + ", use: false}"))}">{_e(b.keep_label)}</button></details>'))
        if v.open_total > 1:
            parts.append(ui.div(ui.tags.button(words.PREVIOUS_ITEM, type="button", class_="spv-tl-btn", onclick=_send(ns("next_item"), "-1")),
                                ui.tags.button(words.NEXT_ITEM, type="button", class_="spv-tl-btn", onclick=_send(ns("next_item"), "1")), class_="spv-tl-row"))
        return parts

    def _ask_html(asked) -> list:
        """The open question (a press that would make samples one, or a fix of characters that would touch decisions), with its two buttons; [] when there is none."""
        ask = ([ui.div(ui.HTML(_md(asked.text)), ui.tags.ul(*[ui.tags.li(ui.HTML(_md(d))) for d in asked.details]) if asked.details else ui.span(),
                       ui.div(ui.tags.button(asked.confirm_label, type="button", class_="spv-tl-btn spv-tl-danger", onclick=_send_once(ns("confirm_question"), "Date.now()")),
                              ui.tags.button(asked.back_label, type="button", class_="spv-tl-btn spv-tl-primary", onclick=_send_once(ns("cancel_question"), "Date.now()")), class_="spv-tl-row"),
                       class_="spv-tl-message spv-tl-ask", role="alertdialog")] if asked else [])
        return ask

    @render.ui
    def items_view():
        rev.get()
        if model.run is None:
            return ui.div()
        stop = model.similar_stop()
        if stop:      # the check of similar spellings could not be made: nothing is decided here and nothing is written (item 339)
            return ui.div(ui.div(stop, class_="spv-tl-message spv-tl-bad", role="alert"))
        v = model.item_view()
        similar = []
        if v is None:
            count = model.run.open_count()
            made = len(model.run.active_decisions())
            if count.kinds_pending:
                return ui.div(*similar, ui.div(words.NO_ITEM_KINDS_PENDING, class_="spv-tl-note"))
            if made == 0:
                return ui.div(*similar, ui.div(words.NOTHING_TO_DECIDE, class_="spv-tl-note"), _goto_button(ns("go"), words.STEP_BUTTON_WRITE, "write"))
            return ui.div(*similar, ui.div(words.nothing_open(made), class_="spv-tl-note"), _goto_button(ns("go"), words.STEP_BUTTON_WRITE, "write"))
        asked = model.question()
        if asked and not asked.item_id:      # a question about the fixes of characters is drawn with them (step 3)
            asked = None
        ask = _ask_html(asked)
        return ui.div(*similar, *_item_html(v), *ask, class_="spv-tl-item")

    @render.ui
    def missing_view():
        rev.get()
        if model.run is None or model.similar_stop():
            return ui.div()
        tables = model.missing_ids()
        if not tables:
            return ui.div()
        parts = [f'<div class="spv-tl-lab">{_e(words.MISSING_HEAD)}</div><div class="spv-tl-note">{_e(words.MISSING_NOTE)}</div>']
        if not any(ids for _table, ids in tables):
            parts.append(f'<div class="spv-tl-note">{_e(words.MISSING_NONE)}</div>')
        parts += [f'<div class="spv-tl-note spv-tl-share">{_e(line)}</div>' for line in model.id_shares()]
        for table, ids in tables:
            if not ids:
                continue
            rows = "".join(f"<li>{_e(value)} (in {_e(', '.join(holders))})</li>" for value, holders in ids[:words.MISSING_SHOWN])
            if len(ids) > words.MISSING_SHOWN:
                rows += f"<li>{_e(words.missing_more(len(ids) - words.MISSING_SHOWN))}</li>"
            parts.append(f'<details class="spv-tl-details"><summary>{_e(words.missing_file(table, len(ids)))}</summary><ul>{rows}</ul></details>')
        return ui.HTML(f'<div class="spv-tl-missing">{"".join(parts)}</div>')

    # -- step 5 (Write)
    @render.ui
    def write_view():
        rev.get()
        if model.run is None:
            return ui.div()
        why = model.refusal()
        parts = [ui.div(model.write_plan(), class_="spv-tl-step")]
        parts.append(ui.div(words.WRITE_EXPLAIN, class_="spv-tl-note"))
        done = model.written()
        if why:
            parts.append(ui.div(why, class_="spv-tl-bad"))
        parts.append(ui.div(ui.tags.button(words.WRITE_BUTTON, type="button", class_="spv-tl-btn spv-tl-primary", disabled=None if why is None else True,
                                           onclick=_send(ns("write"), "Date.now()")), class_="spv-tl-row"))
        if done is not None:
            text, changes, ids, files = done
            rows = "".join(f"<tr><td>{_e(n)}</td><td>{size} bytes</td></tr>" for n, size in files)
            parts.append(ui.HTML(f'<div class="spv-tl-tablewrap"><table class="spv-tl-table"><thead><tr><th>Written file</th><th>Length</th></tr></thead><tbody>{rows}</tbody></table></div>'))
            parts.append(ui.div(ui.span(words.change_counts(changes, ids), class_="spv-tl-note"), class_="spv-tl-row"))
            parts.append(ui.div(ui.download_button("copies", words.DOWNLOAD_COPIES, class_="spv-tl-btn spv-tl-primary"), class_="spv-tl-row"))
        return ui.div(*parts)

    @render.download(filename=ZIP_NAME)
    def copies():
        return iter([model.zip_bytes()])      # WHY not a generator: a refusal must come before the answer starts, else an empty file is saved

    # -- the right panel
    @render.ui
    def right_view():
        rev.get()
        if tool.get() != words.TOOL_PREPARE:
            # the other tools keep their controls at the root of the page; what the user chose there is read from it (a render reads, it never sets: R1)
            made = choices_of(tool.get(), _root_value)
            if not made:
                return ui.div(ui.div(words.RIGHT_NO_CHOICE, class_="spv-tl-note"), class_="spv-tl-rightcard")
            return ui.div(ui.div(words.RIGHT_CHOICES_HEAD, class_="spv-tl-nodenote"), *[ui.div(c, class_="spv-tl-note spv-tl-choicemade") for c in made], class_="spv-tl-rightcard")
        if model.run is None:
            return ui.div(ui.div(words.RIGHT_EMPTY, class_="spv-tl-note"), class_="spv-tl-rightcard")
        decisions = model.decisions()
        parts = [ui.div(words.decisions_so_far(model.counts().decisions), class_="spv-tl-nodenote")]
        if decisions:
            parts.append(ui.div(words.CHECKING_LATER, class_="spv-tl-checking", role="status"))
        for d in decisions:
            inner = [ui.div(ui.span(ui.HTML(_md(f"{d.ordinal}. {d.text}")), class_="spv-tl-note"),
                            ui.tags.button(words.UNDO, type="button", class_="spv-tl-btn", onclick=_undo_click(d.number, ns("undo"), d is not decisions[-1])), class_="spv-tl-decision")]
            if d.settled and (d.settled.gone or d.settled.new):
                st = d.settled
                items = "".join(f"<li>{_md(what)}: {_e(why)}</li>" for what, why in st.gone) + "".join(f"<li>New: {_md(n)}</li>" for n in st.new)
                head = _e(words.settled_summary(len(st.gone), len(st.new), listed_on_the_right=False))
                if len(st.gone) + len(st.new) <= 2:
                    inner.append(ui.HTML(f'<div class="spv-tl-settled"><div>{head}</div><ul>{items}</ul></div>'))
                else:
                    inner.append(ui.HTML(f'<details class="spv-tl-details spv-tl-settled"><summary>{head}</summary><ul>{items}</ul></details>'))
            parts.append(ui.div(*inner, class_="spv-tl-decisionwrap"))
        parts.append(ui.div(ui.download_button("record", words.SAVE_CHOICES, class_="spv-tl-btn"), class_="spv-tl-row"))
        return ui.div(*parts, class_="spv-tl-rightcard")

    @render.download(filename="decisions.yaml")
    def record():
        yield model.record_bytes()
