"""The tab "Guide" of BLUEPRINT (item 634): the guide of the draft's recipe, for reading only, as HOME shows it (`app/shared/guide_page.py`), with the file name the app looks for. The button
"?Recipe guide" opens the tab; the list "These texts still say ..." opens it at a sentence (the input `guide_at`, the key of the finding). Nothing here writes a file.

The guide is read from the draft's folder each time the tab is drawn. The sentence to frame is looked up in the list as it is now, so that the tab and the list agree after an edit.

# @deps
# provides: function:mount, function:draft_page, function:guide_tab_ui
# consumes: app/blueprint/used_lists.py (old_texts), app/blueprint/words.py, app/shared/guide_page.py, libs/utils/src/utils/recipe_guide.py (find_guide, read_guide)
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_guide_tab.py, app/tests/test_blueprint_guide_tab_browser.py
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
from __future__ import annotations

from shiny import reactive, render, req, ui

from app.blueprint import used_lists, words
from app.shared.guide_page import GuideView, guide_page_ui, read_page
from utils.recipe_guide import find_guide, read_guide


def draft_page(model) -> GuideView:
    """The guide page of the draft `model` (a `ScreenModel`): the guide beside the draft's recipe file, compared with the draft as it reads now."""
    session = model.session
    raw = model.raw()
    unread = "" if isinstance(raw, dict) and not model.read_problems() else words.GUIDE_UNREAD
    return read_page(session.recipe_id, read_guide(find_guide(session.recipe_file)), raw, unread=unread)


def guide_tab_ui(model, asked: str = ""):
    """(the content of the tab, whether a part of the guide is framed). `asked`: the key of the sentence asked for from the list ("" none)."""
    page = draft_page(model)
    at = next((t for t in used_lists.old_texts(model).texts if t.key == asked and t.in_guide), None) if asked else None
    lines = [words.GUIDE_HOW.format(name=page.file_name), words.GUIDE_ADD.format(name=page.file_name) if page.missing else words.GUIDE_COPY]
    return ui.div(
        *[ui.div(line, class_="spv-bp-note") for line in lines],
        ui.div(words.GUIDE_AT.format(line=at.line, word=at.word), ui.div(at.sentence, class_="spv-bp-nodenote"), class_="spv-guide-note", role="status") if at else None,
        ui.div(words.GUIDE_AT_GONE, class_="spv-bp-note") if asked and at is None else None,
        ui.div(words.GUIDE_AS_HOME, class_="spv-bp-h"),
        guide_page_ui(page, mark=(at.line, at.word) if at else None)), at is not None


def mount(input, output, session, *, current, rev) -> None:
    """Registers the output `guide_body` and the two ways to the tab."""
    asked = reactive.Value(("", 0))      # (the key of the sentence asked for, a count of the clicks: the same sentence asked again is shown again)

    def _go(key: str) -> None:
        with reactive.isolate():
            count = asked.get()[1]
        asked.set((key, count + 1))
        ui.update_navset("centre_tab", selected=words.GUIDE_TAB)

    @reactive.effect
    @reactive.event(input.show_guide)
    def _show_guide():
        _go("")

    @reactive.effect
    @reactive.event(input.guide_at)
    def _guide_at():
        _go(str(input.guide_at()))

    # Drawn while "Guide" is the open tab, wherever the page is scrolled: the browser reports an output below the fold as hidden, and may go on reporting it so after the tab is opened again,
    # so a draw that waits for "visible" would leave an old page, or never come (found in the browser test)
    @output(suspend_when_hidden=False)
    @render.ui
    def guide_body():
        req(input.centre_tab() == words.GUIDE_TAB, cancel_output=True)
        rev.get()
        key, count = asked.get()
        m = current()
        if m is None:
            return ui.div()
        content, framed = guide_tab_ui(m, key)
        if not count:      # opened by its header: the page stays where the user has it
            return content
        # The tab is below the map, so a click brings the framed sentence, else the top of the tab, into view. Once for each click, not for each redraw: an edit of the recipe must not
        # move the page under the user. `count` is a number of this session; nothing of the guide is in the script
        target, block = (f"#{session.ns('guide_body')} .spv-guide-here", "center") if framed else (f"#{session.ns('guide_body')} .spv-bp-note", "start")
        return ui.div(content, ui.tags.script(
            f"if (window.spvGuideSeen !== {int(count)}) {{ window.spvGuideSeen = {int(count)}; "
            f"(function look(left) {{ var e = document.querySelector('{target}'); "      # the tab may still be opening
            f"if (e && e.getClientRects().length) e.scrollIntoView({{block: '{block}'}}); else if (left) setTimeout(function () {{ look(left - 1); }}, 50); }})(40); }}"))
