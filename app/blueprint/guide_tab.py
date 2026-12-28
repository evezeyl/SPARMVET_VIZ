"""The tab "Guide" of BLUEPRINT (item 634): the guide of the draft's recipe, for reading only, as HOME shows it (`app/shared/guide_page.py`), with the file name the app looks for. The button
"?Recipe guide" opens the tab; the list "These texts still say ..." opens it at a sentence (the input `guide_at`, the key of the finding). "Read the guide again" replaces the draft's copy by the guide as it is where the
recipe came from (`DraftSession.reread_guide`); that copy is the only file written from here.

The guide is read from the draft's folder each time the tab is drawn. The sentence to frame is looked up in the list as it is now, so that the tab and the list agree after an edit.

# @deps
# provides: function:mount, function:draft_page, function:guide_tab_ui
# consumes: app/blueprint/into_view.py, app/blueprint/used_lists.py (old_texts), app/blueprint/words.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py (reread_guide), app/shared/guide_page.py, libs/utils/src/utils/recipe_guide.py (find_guide, read_guide, writer_advices, QUICK_FORM)
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_guide_tab.py, app/tests/test_blueprint_guide_tab_browser.py
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
from __future__ import annotations

from shiny import reactive, render, ui

from app.blueprint import into_view, used_lists, words
from app.shared.guide_page import GuideView, guide_page_ui, read_page
from blueprint_arch.draft_session import SessionRefused
from utils.recipe_guide import (DETAILS_HEADING, FIRST_SENTENCE, MORE_HEADING, QUICK_FORM, VERSION_LINE, find_guide, guide_name, old_file_note, read_guide, version_of,
                                writer_advices)


def draft_page(model) -> GuideView:
    """The guide page of the draft `model` (a `ScreenModel`): the guide beside the draft's recipe file, compared with the draft as it reads now."""
    session = model.session
    raw = model.raw()
    unread = "" if isinstance(raw, dict) and not model.read_problems() else words.GUIDE_UNREAD
    origin = session.recipe_origin()      # the draft holds no file with the old name; the one beside the original is told about here
    beside = old_file_note(origin) if origin else ""
    return read_page(session.recipe_id, read_guide(find_guide(session.recipe_file)), raw, unread=unread, told=[beside] if beside else [])


def _writer_note(model) -> str:
    """What to write, and where, for a draft that has no guide."""
    session = model.session
    parts = ", ".join(f'the heading "{text}"' if heading else f'the warning "{text}"' for text, heading in QUICK_FORM)
    origin = session.guide_origin()
    what = words.GUIDE_WRITE.format(name=guide_name(session.recipe_id), version=VERSION_LINE, label=version_of(model.raw()) or "(the version of the recipe)",
                                    first=FIRST_SENTENCE, parts=parts, more=MORE_HEADING, details=DETAILS_HEADING)
    return f"{what} {words.GUIDE_PUT.format(file=origin) if origin else words.GUIDE_PUT_IMPORT}"


def _copy_lines(model, missing: bool) -> list:
    """What is said about the copy of the draft: where it can be read again from, or why it cannot."""
    session = model.session
    origin = session.guide_origin()
    why = words.NO_ORIGIN_SESSION if "imported_session" in session.card else words.NO_ORIGIN_HERE
    if missing:
        return [] if origin else [f"{why[0].upper()}{why[1:]}"]
    return [words.GUIDE_COPY.format(file=origin) if origin else words.GUIDE_NO_ORIGIN.format(why=why)]


def read_again(model) -> str:
    """Read the guide again from where the recipe came from; the one line that says what happened."""
    try:
        done = model.session.reread_guide()
    except (SessionRefused, OSError) as error:
        return words.GUIDE_PROBLEM.format(problem=getattr(error, "strerror", None) or str(error))
    held = (model.session.recipe_folder / guide_name(model.session.recipe_id)).is_file()
    if done.outcome == "read":
        return words.GUIDE_READ.format(file=done.file)
    if done.outcome == "same":
        return words.GUIDE_SAME.format(file=done.file)
    if done.outcome == "gone":
        line = words.GUIDE_GONE.format(file=done.file) if held else words.GUIDE_GONE_NONE.format(file=done.file)
    else:
        line = words.GUIDE_PROBLEM.format(problem=done.problem)
    return f"{line} {words.GUIDE_KEPT}" if held else line


def guide_tab_ui(model, asked: str = "", *, button: str = "", said: str = ""):
    """(the content of the tab, whether a part of the guide is framed). `asked`: the key of the sentence asked for from the list ("" none). `button`: the id of
    "Read the guide again". `said`: what the last click on it did."""
    page = draft_page(model)
    at = next((t for t in used_lists.old_texts(model).texts if t.key == asked and t.in_guide), None) if asked else None
    lines = [words.GUIDE_HOW.format(name=page.file_name), *_copy_lines(model, page.missing)]
    offered = button and model.session.guide_origin() is not None
    return ui.div(
        *[ui.div(line, class_="spv-bp-note") for line in lines],
        ui.input_action_button(button, words.GUIDE_AGAIN, class_="spv-bp-btn") if offered else None,
        ui.div(said, class_="spv-bp-note spv-guide-said", role="status") if said else None,
        ui.div(words.GUIDE_AT.format(line=at.line, word=at.word), ui.div(at.sentence, class_="spv-bp-nodenote"), class_="spv-guide-note", role="status") if at else None,
        ui.div(words.GUIDE_AT_GONE, class_="spv-bp-note") if asked and at is None else None,
        *[ui.div(words.GUIDE_ADVICE.format(advice=advice), class_="spv-guide-note spv-guide-advice", role="note") for advice in writer_advices(page.text) if page.text],
        ui.div(words.GUIDE_AS_HOME, class_="spv-bp-h"),
        guide_page_ui(page, mark=(at.line, at.word) if at else None, writer_note=_writer_note(model) if page.missing else "")), at is not None


def mount(input, output, session, *, current, rev, bring, changed) -> None:
    """Registers the output `guide_body` and the two ways to the tab."""
    # (the key of the sentence asked for, a count of the clicks: the same sentence asked again is shown again, the draft it was asked in)
    asked = reactive.Value(("", 0, None))

    read_line = reactive.Value(("", None))       # (what the last "Read the guide again" did, the draft it was done in)

    def _go(key: str) -> None:
        with reactive.isolate():
            count = asked.get()[1]
        asked.set((key, count + 1, current()))
        ui.update_navset("centre_tab", selected=words.GUIDE_TAB)

    @reactive.effect
    @reactive.event(input.show_guide)
    def _show_guide():
        _go("")
        bring(f"#{session.ns('guide_body')} .spv-bp-note")

    @reactive.effect
    @reactive.event(input.guide_at)
    def _guide_at():
        _go(str(input.guide_at()))

    @reactive.effect
    @reactive.event(input.read_guide_again)
    def _read_again():
        m = current()
        if m is None:
            return
        read_line.set((read_again(m), m))
        changed()          # the tab and the list of old sentences read the new copy

    @output
    @render.ui
    def guide_body():
        rev.get()
        key, count, asked_in = asked.get()
        m = current()
        if m is None:
            return ui.div()
        if asked_in is not m:      # the sentence belongs to the draft it was asked in: another draft is shown with nothing asked
            key = ""
        said, said_in = read_line.get()
        content, framed = guide_tab_ui(m, key, button=session.ns("read_guide_again"), said=said if said_in is m else "")
        if not framed:
            return content
        frame = f"#{session.ns('guide_body')} .spv-guide-here"      # once for each click, not for each redraw: an edit of the recipe must not move the page under the user
        return ui.div(content, into_view.script(frame, frame, "center", once=f"guide-{int(count)}"))
