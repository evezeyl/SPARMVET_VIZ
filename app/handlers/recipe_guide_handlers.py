"""The recipe and its guide on the page of HOME: the line of two buttons "?Recipe" and "?Recipe guide", the page of each in the right panel, "Open larger" as a movable window that does not block the page (D-1635, D-1655, D-0084, items 321, 638, 639).

@deps
provides: function:guide_window_ui, output:recipe_guide_window_ui, function:define_recipe_guide_server, function:guide_card_ui, constant:ACCORDION_ID, input:recipe_guide_fold, function:recipe_line_ui, function:recipe_buttons_ui, function:recipe_page_ui, function:guide_page_ui, output:recipe_line_ui, output:recipe_line_folded_ui, output:recipe_guide_status_folded_ui, output:recipe_window_name, constant:TEXT_BUTTON_ID, function:without_relative_links, output:recipe_guide_status_ui, output:recipe_guide_panel_ui, output:recipe_guide_link_ui, constant:PANEL_LINK_ID, constant:BUTTON_ID
consumes: app/modules/recipe_guide_view.py (page_view, recipe_shown, status_line, GuideView, RecipeShown), app/shared/recipe_text_view.py, app/shared/safe_markdown.py (the one way text of a guide becomes markup), app/modules/gallery_listing.py (external_links_new_tab), app/modules/frame_widths.py (HOME, GUIDE_MODAL_SIZE), app/modules/recipe_start.py (recipe_choice)
consumed_by: app/handlers/home_theater.py, app/src/ui.py (the slot recipe_guide_panel_ui and the window guide_window_ui), app/src/www/guide_window.js (opens, moves and closes the window), app/tests/test_recipe_guide_window_browser.py, app/tests/test_recipe_guide_view.py, app/tests/test_recipe_guide_browser.py, app/tests/test_recipe_text_page.py, app/tests/test_recipe_line_browser.py
doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/home_guardrails.md
@end_deps

The line of the two buttons stands above the Info panel of the left panel, and again at the top of the centre column, where the style sheet shows it only while the left panel is folded
(`theme.css` section 51). The line exists only while a recipe is chosen. The lines and the pages are outputs of their own that only read (contract section 14, R1, R4). They follow the
chosen recipe in both modes. One state says what stands in the right panel: nothing, the guide, or the recipe. In a setup with no right panel a button opens the pop-up (a modal, since there is no panel to read beside).
The guide is the author's text, the notices of the app about it, and the places and steps read from the recipe itself (D-1637). A guide is text from somebody else: it reaches the page only through `safe_markdown`.
The recipe is shown as text (`recipe_text_view`). PROVISIONAL: every sentence and the layout.
"""
from __future__ import annotations

import re

from shiny import reactive, render, ui

from app.modules import frame_widths, recipe_guide_view
from app.modules.gallery_listing import external_links_new_tab
from app.modules.recipe_start import recipe_choice
from app.shared.recipe_text_view import recipe_text_ui
from app.shared.safe_markdown import plain_markdown_html

_ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.IGNORECASE | re.DOTALL)
_HAS_HREF = re.compile(r"\bhref\s*=", re.IGNORECASE)
_KEPT_HREF = re.compile(r"""\bhref\s*=\s*["']?\s*(?:(?:https?:)?//|#|mailto:)""", re.IGNORECASE)
BUTTON_ID = "btn_recipe_guide"
TEXT_BUTTON_ID = "btn_recipe_text"
PANEL_LINK_ID = "btn_recipe_guide_panel"      # "Read the recipe guide" above the recipe steps of the right panel (item 638)
FOLDED = "_folded"      # the second line, at the top of the centre column, shown while the left panel is folded
NO_RECIPE = "Choose a recipe first."
GUIDE = "guide"      # what stands in the right panel: GUIDE, RECIPE, or "" (nothing)
RECIPE = "recipe"
_TITLES = {GUIDE: "Recipe guide", RECIPE: "Recipe"}


def without_relative_links(html: str) -> str:
    """A link of a guide that is not a web address, a mail address or a place in the page leads nowhere in the app (the guide is one text in a page, not a folder of files): it is shown as its text, with no link."""
    return _ANCHOR.sub(lambda m: m.group(0) if not _HAS_HREF.search(m.group(1)) or _KEPT_HREF.search(m.group(1)) else m.group(2), html)


def recipe_buttons_ui(suffix: str = ""):
    """The two buttons side by side (item 639): the recipe to read, and its guide."""
    return ui.div(
        ui.input_action_button(TEXT_BUTTON_ID + suffix, "?Recipe", class_="spv-guide-btn", title="Read the recipe itself: its tables, steps and plots"),
        ui.input_action_button(BUTTON_ID + suffix, "?Recipe guide", class_="spv-guide-btn", title="The guide of this recipe: what it does, and where to put your own filter"),
        class_="spv-recipe-buttons")


def recipe_line_ui(suffix: str = ""):
    """The line of one place: the buttons, and under them the line that says when there is no guide or there is something to read first."""
    return ui.div(recipe_buttons_ui(suffix), ui.output_ui(f"recipe_guide_status{suffix}_ui"), class_="spv-guide-entry")


def _place_ui(place):
    reads = f"reads {', '.join(place.reads)}" if place.reads else ""
    return ui.tags.li(
        ui.tags.span(place.title, class_="spv-guide-place"),
        ui.tags.span(f" ({'figure, ' if place.is_plot else ''}{reads})" if reads else "", class_="spv-guide-muted"),
        ui.div(f"Why: {place.why}") if place.why else None,
        ui.tags.ol(*[ui.tags.li(words, ui.div(f"Why this step: {comment}", class_="spv-guide-muted") if comment else None) for words, comment in place.steps]) if place.steps else None)


def guide_page_ui(view):
    """The page of one guide, the same in the right panel and in the pop-up: the notices, the author's text, the places and steps of the recipe (open when the author wrote nothing)."""
    if view is None:
        return ui.p(NO_RECIPE, class_="spv-guide-muted")
    return ui.div(
        *[ui.div(line, class_="spv-guide-note", role="note") for line in view.notices],
        ui.div(recipe_guide_view.WHY_A_GUIDE, class_="spv-guide-note", role="note") if view.missing else None,
        ui.div(ui.HTML(without_relative_links(external_links_new_tab(plain_markdown_html(view.text)))), class_="spv-guide-text") if view.text else None,
        ui.tags.details(
            ui.tags.summary("The places and steps, read from the recipe"),
            ui.tags.ul(*[_place_ui(place) for place in view.outline], class_="spv-guide-places"),
            open=True if not view.text else None,
            class_="spv-guide-outline") if view.outline else None,
        ui.div(view.outline_problem, class_="spv-guide-note") if view.outline_problem else None,
        class_="spv-guide-page")


def recipe_page_ui(shown, *, audit: bool):
    """The recipe to read, the same in the right panel, in the window and in the pop-up. In Audit mode it says that the audit steps are not in it, and where they are."""
    if shown is None:
        return ui.p(NO_RECIPE, class_="spv-guide-muted")
    notices = list(shown.notices) + ([recipe_guide_view.AUDIT_TEXT_NOTE] if audit and shown.text else [])
    return ui.div(
        *[ui.div(line, class_="spv-guide-note", role="note") for line in notices],
        recipe_text_ui(shown.text) if shown.text else None,
        class_="spv-guide-page")


WINDOW_ID = "recipe_guide_window"


def guide_window_ui():
    """The window of "Open larger" (item 321): a browser `dialog` in the page shell, shown without blocking the page by `app/src/www/guide_window.js`. Its content is the output
    `recipe_guide_window_ui`, which only reads; position and size live in the browser. The title bar is the handle (a focus stop: arrow keys move the window)."""
    return ui.tags.dialog(
        ui.div(
            ui.tags.span(ui.output_text("recipe_window_name", inline=True), id="recipe_guide_window_title", class_="spv-guide-win-name"),
            ui.tags.button("Close", type="button", class_="btn spv-guide-btn spv-guide-win-close", title="Close this window (Escape)"),
            class_="spv-guide-win-title", tabindex="0", title="Drag to move the window; with the keyboard, the arrow keys move it (Shift: further)",
            aria_label="The title bar of the recipe window. Drag it, or use the arrow keys, to move the window."),
        ui.div(ui.output_ui("recipe_guide_window_ui"), class_="spv-guide-win-body"),
        id=WINDOW_ID, class_="spv-guide-win", aria_labelledby="recipe_guide_window_title")


ACCORDION_ID = "recipe_guide_accordion"
PANEL_VALUE = "guide"


def guide_card_ui(page, *, expanded: bool, audit: bool, title: str = _TITLES[GUIDE]):
    """The guide (or the recipe, under its own `title`) as ONE accordion panel of the right panel (D-1655; Eve 2026-12-21, item 302): the user folds and unfolds it, the audit panel under it stays in view. `expanded` is the state the app holds
    (default open: the user asked for the guide by pressing the button; PROVISIONAL). Closing it altogether is the button "Close"."""
    return ui.div(
        ui.accordion(
            ui.accordion_panel(
                title,
                ui.div(
                    ui.input_action_button("recipe_guide_larger", "Open larger", class_="spv-guide-btn"),
                    ui.input_action_button("recipe_guide_close", "Close", class_="spv-guide-btn"),
                    class_="d-flex gap-1 mb-2"),
                page,
                value=PANEL_VALUE),
            id=ACCORDION_ID, open=[PANEL_VALUE] if expanded else [], multiple=True, class_="spv-guide-accordion"),
        class_="spv-guide-card" + (" spv-guide-card-audit" if audit else ""))


def define_recipe_guide_server(input, output, session, *, bootloader, orchestrator, safe_input, guide_open, home_mode, recipe_run_version=None, data_refresh_trigger=None, home_visits=None):
    """`guide_open`: what stands in the right panel ("", GUIDE or RECIPE); `home_theater` reads it to keep the panel open (`frame_widths.right_panel_open`). `home_visits`: the counter of the returns of HOME,
    so that the panel is drawn again from the state held here when HOME is back (home_return.py)."""
    guide_expanded = reactive.Value(True)      # the accordion panel is open: kept here, so that a redraw (recipe, mode, return from another user space) draws it as the user left it
    line_shown = reactive.Value(False)         # a recipe is chosen: the lines of buttons exist only then
    shown_last = reactive.Value(GUIDE)         # what the window and the pop-up show: the page of the button pressed last

    def _has_right_panel() -> bool:
        return bool(bootloader.get_sidebar_config("home", "right").visible)

    def _chosen() -> str:
        """The id of the recipe chosen in HOME, "" when none is chosen or the chosen name is no recipe of this view."""
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
            return ""
        return recipe_id

    def _follow() -> str:
        """The chosen recipe, read by a page of it: the page is drawn again when the recipe, the run or the data change, and at a press of one of the buttons (the file is read again)."""
        for value in (recipe_run_version, data_refresh_trigger):
            if value is not None:
                value.get()
        for button in (BUTTON_ID, TEXT_BUTTON_ID, BUTTON_ID + FOLDED, TEXT_BUTTON_ID + FOLDED):
            safe_input(input, button, 0)
        return _chosen()

    @reactive.calc
    def _view():
        """The guide of the chosen recipe, or None when none is chosen. A press of a button reads it again, so a guide written meanwhile beside the recipe is seen."""
        recipe_id = _follow()
        return recipe_guide_view.page_view(orchestrator, recipe_id) if recipe_id else None

    @reactive.calc
    def _recipe():
        """The text of the chosen recipe, or None when none is chosen."""
        recipe_id = _follow()
        return recipe_guide_view.recipe_shown(orchestrator, recipe_id) if recipe_id else None

    def _page(what: str, *, audit: bool):
        return recipe_page_ui(_recipe(), audit=audit) if what == RECIPE else guide_page_ui(_view())

    @reactive.Effect
    def _line_follows_the_recipe():
        shown = bool(_chosen())
        with reactive.isolate():
            current = line_shown.get()
        if current != shown:      # idempotent (R3): a change of recipe does not draw the buttons again
            line_shown.set(shown)

    def _line(suffix: str):
        return recipe_line_ui(suffix) if line_shown.get() else None

    @output(id="recipe_line_ui")
    @render.ui
    def _left_line():
        return _line("")

    @output(id="recipe_line_folded_ui", suspend_when_hidden=False)      # hidden by the style sheet while the left panel is open: it must be there when the panel is folded
    @render.ui
    def _folded_line():
        if safe_input(input, "sidebar_nav", frame_widths.HOME) != frame_widths.HOME:
            return None
        return _line(FOLDED)

    def _status():
        view = _view()
        line = recipe_guide_view.status_line(view) if view is not None else ""
        return ui.div(line, class_="spv-guide-status", role="status") if line else None

    @output
    @render.ui
    def recipe_guide_status_ui():
        return _status()

    @output(suspend_when_hidden=False)
    @render.ui
    def recipe_guide_status_folded_ui():
        return _status()

    @output
    @render.ui
    def recipe_guide_link_ui():
        """Above the recipe steps of the right panel: the link that opens the guide (the same page as "?Recipe guide"), or the sentence for a recipe without one."""
        view = _view()
        if view is None:
            return None
        if view.missing:
            return ui.div(recipe_guide_view.NO_GUIDE_PANEL, class_="spv-guide-status spv-guide-link-line", role="note")
        line = recipe_guide_view.status_line(view)
        return ui.div(ui.input_action_button(PANEL_LINK_ID, recipe_guide_view.READ_GUIDE_LINK, class_="spv-guide-link"),
                      ui.div(line, class_="spv-guide-status") if line else None, class_="spv-guide-link-line")

    @output
    @render.ui
    def recipe_guide_panel_ui():
        """The guide or the recipe in the right panel of HOME, above what Audit mode shows there. Empty when it is closed or in another user space."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space (HOME-RETURN-STATE)
        what = guide_open.get()
        if not what or safe_input(input, "sidebar_nav", frame_widths.HOME) != frame_widths.HOME:
            return None
        with reactive.isolate():      # a fold of the panel must not draw it again (contract section 14, R4)
            expanded = guide_expanded.get()
        audit = home_mode.get() == "audit"
        return guide_card_ui(_page(what, audit=audit), expanded=expanded, audit=audit, title=_TITLES[what])

    @output(suspend_when_hidden=False)      # the dialog is hidden when closed: Shiny would never draw the text for a window that is opened by the page alone
    @render.ui
    def recipe_guide_window_ui():
        """The text of the movable window (item 321): the same page as the panel, drawn from the chosen recipe; it mounts no control, so a redraw loses nothing (contract section 14, R1, R4)."""
        if safe_input(input, "sidebar_nav", frame_widths.HOME) != frame_widths.HOME:
            return None
        return _page(shown_last.get(), audit=home_mode.get() == "audit")

    @output(suspend_when_hidden=False)
    @render.text
    def recipe_window_name():
        return _TITLES[shown_last.get()]

    @reactive.Effect
    @reactive.event(input.recipe_guide_fold)
    def _remember_fold():
        """The user's fold or unfold is the state (idempotent, R3). It comes from the page script `guide_fold.js`, which sends it for a real fold only: the value of the accordion input itself also
        changes when the panel is taken away with a visit to another user space (found by the browser test)."""
        info = input.recipe_guide_fold()
        now = bool(info.get("open")) if isinstance(info, dict) else None
        if now is not None and guide_expanded.get() != now:
            guide_expanded.set(now)

    def _open(what: str):
        shown_last.set(what)
        if not _has_right_panel():
            ui.modal_show(ui.modal(_page(what, audit=home_mode.get() == "audit"), title=_TITLES[what], easy_close=True, footer=ui.modal_button("Close"), size=frame_widths.GUIDE_MODAL_SIZE))
            return
        guide_open.set(what)
        guide_expanded.set(True)      # the button asks to read the page: it is shown open
        ui.update_sidebar("audit_sidebar", show=True)      # also when the user folded the panel by hand while the page was open

    def _on_press(button: str, what: str):
        @reactive.Effect
        @reactive.event(getattr(input, button))      # by name: the ids are constants of this file. One effect each: a button not mounted yet would silence an effect that waits for two
        def _pressed():
            _open(what)

    for suffix in ("", FOLDED):
        _on_press(BUTTON_ID + suffix, GUIDE)
        _on_press(TEXT_BUTTON_ID + suffix, RECIPE)
    _on_press(PANEL_LINK_ID, GUIDE)

    @reactive.Effect
    @reactive.event(input.recipe_guide_close)
    def _close_guide():
        guide_open.set("")      # home_theater folds the panel when the mode does not need it
