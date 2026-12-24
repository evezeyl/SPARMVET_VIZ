"""The guide of the recipe on the page of HOME: the button "?Recipe" above the Info panel, the guide in the right panel, "Open larger" as a movable window that does not block the page (D-1635, D-1655, D-1658, D-0084, item 321).

@deps
provides: function:guide_window_ui, output:recipe_guide_window_ui, function:define_recipe_guide_server, function:guide_card_ui, constant:ACCORDION_ID, input:recipe_guide_fold, function:guide_button_ui, function:guide_page_ui, function:without_relative_links, output:recipe_guide_status_ui, output:recipe_guide_panel_ui, constant:BUTTON_ID
consumes: app/modules/recipe_guide_view.py (page_view, status_line, GuideView), app/shared/safe_markdown.py (the one way text of a guide becomes markup), app/modules/gallery_listing.py (external_links_new_tab), app/modules/frame_widths.py (HOME, GUIDE_MODAL_SIZE), app/modules/recipe_start.py (recipe_choice)
consumed_by: app/handlers/home_theater.py, app/src/ui.py (the slot recipe_guide_panel_ui and the window guide_window_ui), app/src/www/guide_window.js (opens, moves and closes the window), app/tests/test_recipe_guide_window_browser.py, app/tests/test_recipe_guide_view.py, app/tests/test_recipe_guide_browser.py
doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/home_guardrails.md
@end_deps

The button stands in the shell of the left panel and is never drawn again by the guide; the line under it and the page are outputs of their own that only read (contract section 14, R1, R4). They follow the
chosen recipe in both modes. In a setup with no right panel the button opens the pop-up (a modal, since there is no panel to read beside). The page is the author's text, the notices of the app about it, and the places and steps read from the recipe itself
(D-1637). A guide is text from somebody else: it reaches the page only through `safe_markdown`. PROVISIONAL: every sentence and the layout.
"""
from __future__ import annotations

import re

from shiny import reactive, render, ui

from app.modules import frame_widths, recipe_guide_view
from app.modules.gallery_listing import external_links_new_tab
from app.modules.recipe_start import recipe_choice
from app.shared.safe_markdown import plain_markdown_html

_ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.IGNORECASE | re.DOTALL)
_HAS_HREF = re.compile(r"\bhref\s*=", re.IGNORECASE)
_KEPT_HREF = re.compile(r"""\bhref\s*=\s*["']?\s*(?:(?:https?:)?//|#|mailto:)""", re.IGNORECASE)
BUTTON_ID = "btn_recipe_guide"
NO_RECIPE = "Choose a recipe first: its guide is shown here."


def without_relative_links(html: str) -> str:
    """A link of a guide that is not a web address, a mail address or a place in the page leads nowhere in the app (the guide is one text in a page, not a folder of files): it is shown as its text, with no link."""
    return _ANCHOR.sub(lambda m: m.group(0) if not _HAS_HREF.search(m.group(1)) or _KEPT_HREF.search(m.group(1)) else m.group(2), html)


def guide_button_ui():
    """The button above the Info panel, visible also when Info is folded (D-1658), with the slot of its line."""
    return ui.div(
        ui.input_action_button(BUTTON_ID, "?Recipe", class_="spv-guide-btn w-100", title="The guide of this recipe: what it does, and where to put your own filter"),
        ui.output_ui("recipe_guide_status_ui"),
        class_="spv-guide-entry")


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
        ui.div(ui.HTML(without_relative_links(external_links_new_tab(plain_markdown_html(view.text)))), class_="spv-guide-text") if view.text else None,
        ui.tags.details(
            ui.tags.summary("The places and steps, read from the recipe"),
            ui.tags.ul(*[_place_ui(place) for place in view.outline], class_="spv-guide-places"),
            open=True if not view.text else None,
            class_="spv-guide-outline") if view.outline else None,
        ui.div(view.outline_problem, class_="spv-guide-note") if view.outline_problem else None,
        class_="spv-guide-page")


WINDOW_ID = "recipe_guide_window"


def guide_window_ui():
    """The window of "Open larger" (item 321): a browser `dialog` in the page shell, shown without blocking the page by `app/src/www/guide_window.js`. Its content is the output
    `recipe_guide_window_ui`, which only reads; position and size live in the browser. The title bar is the handle (a focus stop: arrow keys move the window)."""
    return ui.tags.dialog(
        ui.div(
            ui.tags.span("Recipe guide", id="recipe_guide_window_title", class_="spv-guide-win-name"),
            ui.tags.button("Close", type="button", class_="btn spv-guide-btn spv-guide-win-close", title="Close the guide window (Escape)"),
            class_="spv-guide-win-title", tabindex="0", title="Drag to move the window; with the keyboard, the arrow keys move it (Shift: further)",
            aria_label="Recipe guide window: the title bar. Drag it, or use the arrow keys, to move the window."),
        ui.div(ui.output_ui("recipe_guide_window_ui"), class_="spv-guide-win-body"),
        id=WINDOW_ID, class_="spv-guide-win", aria_labelledby="recipe_guide_window_title")


ACCORDION_ID = "recipe_guide_accordion"
PANEL_VALUE = "guide"


def guide_card_ui(page, *, expanded: bool, audit: bool):
    """The guide as ONE accordion panel of the right panel (D-1655; Eve 2026-12-21, item 302): the user folds and unfolds it, the audit panel under it stays in view. `expanded` is the state the app holds
    (default open: the user asked for the guide by pressing the button; PROVISIONAL). Closing it altogether is the button "Close"."""
    return ui.div(
        ui.accordion(
            ui.accordion_panel(
                "Recipe guide",
                ui.div(
                    ui.input_action_button("recipe_guide_larger", "Open larger", class_="spv-guide-btn"),
                    ui.input_action_button("recipe_guide_close", "Close", class_="spv-guide-btn"),
                    class_="d-flex gap-1 mb-2"),
                page,
                value=PANEL_VALUE),
            id=ACCORDION_ID, open=[PANEL_VALUE] if expanded else [], multiple=True, class_="spv-guide-accordion"),
        class_="spv-guide-card" + (" spv-guide-card-audit" if audit else ""))


def define_recipe_guide_server(input, output, session, *, bootloader, orchestrator, safe_input, guide_open, home_mode, recipe_run_version=None, data_refresh_trigger=None, home_visits=None):
    """`guide_open`: whether the guide stands in the right panel; `home_theater` reads it to keep the panel open (`frame_widths.right_panel_open`). `home_visits`: the counter of the returns of HOME, so that
    the panel is drawn again from the state held here when HOME is back (home_return.py)."""
    guide_expanded = reactive.Value(True)      # the accordion panel is open: kept here, so that a redraw (recipe, mode, return from another user space) draws it as the user left it

    def _has_right_panel() -> bool:
        return bool(bootloader.get_sidebar_config("home", "right").visible)

    @reactive.calc
    def _view():
        """The guide of the chosen recipe, or None when none is chosen. A press of the button reads it again, so a guide written meanwhile beside the recipe is seen."""
        for value in (recipe_run_version, data_refresh_trigger):
            if value is not None:
                value.get()
        safe_input(input, BUTTON_ID, 0)
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
            return None
        return recipe_guide_view.page_view(orchestrator, recipe_id)

    @output
    @render.ui
    def recipe_guide_status_ui():
        view = _view()
        line = recipe_guide_view.status_line(view) if view is not None else ""
        return ui.div(line, class_="spv-guide-status", role="status") if line else None

    @output
    @render.ui
    def recipe_guide_panel_ui():
        """The guide in the right panel of HOME, above what Audit mode shows there. Empty when it is closed or in another user space."""
        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space (HOME-RETURN-STATE)
        if not guide_open.get() or safe_input(input, "sidebar_nav", frame_widths.HOME) != frame_widths.HOME:
            return None
        with reactive.isolate():      # a fold of the panel must not draw it again (contract section 14, R4)
            expanded = guide_expanded.get()
        return guide_card_ui(guide_page_ui(_view()), expanded=expanded, audit=home_mode.get() == "audit")

    @output(suspend_when_hidden=False)      # the dialog is hidden when closed: Shiny would never draw the text for a window that is opened by the page alone
    @render.ui
    def recipe_guide_window_ui():
        """The text of the movable window (item 321): the same page as the panel, drawn from the chosen recipe; it mounts no control, so a redraw loses nothing (contract section 14, R1, R4)."""
        if safe_input(input, "sidebar_nav", frame_widths.HOME) != frame_widths.HOME:
            return None
        return guide_page_ui(_view())

    @reactive.Effect
    @reactive.event(input.recipe_guide_fold)
    def _remember_fold():
        """The user's fold or unfold is the state (idempotent, R3). It comes from the page script `guide_fold.js`, which sends it for a real fold only: the value of the accordion input itself also
        changes when the panel is taken away with a visit to another user space (found by the browser test)."""
        info = input.recipe_guide_fold()
        now = bool(info.get("open")) if isinstance(info, dict) else None
        if now is not None and guide_expanded.get() != now:
            guide_expanded.set(now)

    def _pop_up():
        ui.modal_show(ui.modal(guide_page_ui(_view()), title="Recipe guide", easy_close=True, footer=ui.modal_button("Close"), size=frame_widths.GUIDE_MODAL_SIZE))

    @reactive.Effect
    @reactive.event(getattr(input, BUTTON_ID))      # by name: the id is a constant of this file, and Shiny's input object answers an attribute as it answers an item
    def _open_guide():
        if not _has_right_panel():
            _pop_up()
            return
        guide_open.set(True)
        guide_expanded.set(True)      # the button asks to read the guide: it is shown open
        ui.update_sidebar("audit_sidebar", show=True)      # also when the user folded the panel by hand while the guide was open

    @reactive.Effect
    @reactive.event(input.recipe_guide_close)
    def _close_guide():
        guide_open.set(False)      # home_theater folds the panel when the mode does not need it
