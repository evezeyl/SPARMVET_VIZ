# @deps
# provides: app_ui (Shiny UI definition, page_fillable layout)
# consumes: pathlib, shiny, app.src.bootloader, base64, mimetypes, app/blueprint/screen.py (blueprint_ui), app/blueprint/helper_tab.py (HelperPanel: the Claude helper's tab, None when the deployment does not offer it; BP-S20), app/testlab/screen.py (testlab_ui: the new TEST_LAB screen, gated: test_lab_enabled; TL9a)
# consumes: app/src/www/guide_window.js (the movable guide window), app/handlers/recipe_guide_handlers.py (guide_window_ui)
# consumes: app/src/www/export_ready.js (D-0270, included via ui.tags.script)
# consumes: app/src/www/gallery_select_all.js (GALLERY-CHECK-1, included via ui.tags.script, only with gallery_enabled)
# consumes: app/src/www/lineage_view.js (the lineage panel of HOME's Audit mode), app/src/www/trial_counting.js (the line of the count at the click on Try), app/src/www/adding_step.js ("Confirm and add" is off and says so while the step is added), app/src/www/guide_fold.js (the fold of the recipe guide panel), app/src/www/result_lines.js (a new result line stays when the old one is fading), app/src/www/audit_folds.js (the boxes of the right panel of Audit mode), app/src/www/tab_reclick.js (a click on the open plot tab ends the pick of a table, D-1415), app/src/www/preview_switch.js (the "All rows" switch of the data preview does not fold the data panel), app/src/www/column_notes.js (the explanation of a column on hover and focus)
# consumes: app/src/www/panel_widths.js (D-0381, D-0382, D-0384: the drag of the side panels), app/modules/frame_widths.py (the widths) , app/modules/home_return.py + app/src/www/return_state.js (HOME-RETURN-STATE: the page forgets the last draw of the outputs that mount a control, when HOME is left), app/src/www/keep_click.js (STRIP-CLICK-1: a click made while a control of HOME is drawn again is kept), app/src/www/button_count.js (RESTORE-CLICK-STALL: a button drawn again keeps its click count), app/src/www/scroll_keep.js (D-1488: the scroll position of the centre column stays on a switch of Exploration and Audit)
# consumes: app/handlers/recipe_guide_handlers.py (the slot recipe_guide_panel_ui of the right panel; D-1655)
# consumes: app/src/www/drawing_sign.js (the sign while a figure is drawn or a click waits), app/shared/drawing_note.py (note_holder; item 657)
# consumed_by: app.src.main
# doc: ADR-027, ADR-029a, ADR-030, ADR-039, ADR-052
# @end_deps
# app/src/ui.py
from pathlib import Path
from shiny import ui
from app.src.bootloader import PUT_BACK, bootloader, told_at_start
from app.handlers.recipe_guide_handlers import guide_window_ui
from app.modules.panel_of_space import only_in_space
from app.modules import frame_widths, home_return
from app.shared.drawing_note import note_holder

print("--- LOADING UI VERSION V5.1 (Aggressive Centering) ---")
# 1. System Aesthetics (ADR-027, ADR-030)
# Base theme is always injected first.  If the app features points to a different
# CSS file it is injected as a second <style> block so it only needs overrides
# — no @import required (which wouldn't resolve when injected as a string).
_BASE_THEME = bootloader.get_base_css_path()
_base_css = _BASE_THEME.read_text(encoding="utf-8")
_app_features_theme_path = bootloader.get_theme_css_path()
_app_features_extra_css = (
    _app_features_theme_path.read_text(encoding="utf-8")
    if _app_features_theme_path.resolve() != _BASE_THEME.resolve()
    else ""
)


_WWW_DIR = Path(__file__).parent / "www"


def _versioned(served_path: str) -> str:
    """Append ?v=<mtime> to a /-rooted static asset path served from app/src/www/.

    Issue #37 (Eve): an edited first-party or vendored script kept running the
    old version after a hard refresh — Shiny's static_assets mount serves the current
    file from disk every request, but the browser can still treat the URL itself as
    cacheable. Appending the file's own mtime makes the URL change whenever the file
    does, forcing a real fetch — no cache-busting needed when nothing changed either.
    A file that is not there is said at the start (the page would otherwise lose what the
    script does and nobody would know why); the page then asks for the bare path.
    """
    local_path = _WWW_DIR / served_path.lstrip("/")
    try:
        mtime = int(local_path.stat().st_mtime)
    except OSError:
        told_at_start(f"a file of the app's page is missing: {local_path}. Some buttons or panels of the page will not work. {PUT_BACK}.")
        return served_path
    sep = "&" if "?" in served_path else "?"
    return f"{served_path}{sep}v={mtime}"


def _resolve_logo_src(logo_url: str) -> str:
    """Return a usable <img src> value for logo_url from app features config.

    Remote URLs (http/https) are returned as-is.
    Local paths are read from disk and returned as a base64 data URI so no
    static file serving setup is required — the image is embedded in the page.
    Returns empty string if the path is empty or the file is not found.
    """
    if not logo_url:
        return ""
    if logo_url.startswith("http://") or logo_url.startswith("https://"):
        return logo_url
    import base64, mimetypes
    p = Path(logo_url)
    if not p.exists():
        print(f"[ui] WARNING: logo_url '{logo_url}' not found — banner logo skipped.")
        return ""
    mime = mimetypes.guess_type(str(p))[0] or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:{mime};base64,{b64}"

NO_ICON = "data:,"      # an empty icon: the browser asks for no /favicon.ico, so nothing answers 404


PAGE_TITLE = "SPARMVET-VIZ"      # the title of the browser tab: the name of the app (D-1116), in every deployment


def favicon_href(logo_src: str, tab_icon_src: str = "") -> str:
    """What the page's <link rel="icon"> points to: the tab icon of the deployment (branding.tab_icon, D-1113), else the logo of the deployment banner (branding.banner.logo_url), both already
    resolved to an <img src> value, else an empty icon. Without this line every browser asks the server for /favicon.ico, which the app does not have (a 404 in the console of every page). The app has no logo of its own:
    the tab shows the icon or the logo of the deployment, or none."""
    return tab_icon_src or logo_src or NO_ICON


def _right_sidebar_wanted() -> bool:
    """HOME's right panel, or TEST_LAB's, which comes with the lab (D-1888). One element of the page serves both."""
    return bootloader.get_sidebar_config("home", "right").visible or bootloader.is_enabled("test_lab_enabled")


def _testlab_screen() -> list:
    """The CENTRE of the user space TEST_LAB (slices TL9a and TL9b): only the tool that is open in the menu of the left panel. "Prepare and check files" and the other tools (Dummy data, Anonymise)
    are each in the page once, shown by a conditional panel, so what a user did in one stays when she uses another. Positive inclusion: no element when `test_lab_enabled` is off (ADR-071)."""
    if not bootloader.is_enabled("test_lab_enabled"):
        return []
    from app.testlab.screen import other_tools_ui, testlab_ui
    return [ui.panel_conditional(f"input.sidebar_nav == '{frame_widths.TEST_LAB}'", testlab_ui("tl"), *other_tools_ui(), class_="theater-container-main")]


def _testlab_menu() -> list:
    """The LEFT panel of TEST_LAB: the accordion menu of its tools, mounted once in the frame's left panel below the panels the sidebar file lists (the alerts come first, item 335). Same gate as the centre."""
    if not bootloader.is_enabled("test_lab_enabled"):
        return []
    from app.testlab.screen import testlab_menu_ui
    return [ui.panel_conditional(f"input.sidebar_nav == '{frame_widths.TEST_LAB}'", testlab_menu_ui("tl"), class_="px-2")]


def _blueprint_screen() -> list:
    """The BLUEPRINT screen (slice BP-S18), mounted once in the page and shown only in the user space BLUEPRINT (a conditional panel on the navigation value). It replaces the
    old screen at once (Eve's answer to question 233): the old one is no longer mounted. Positive inclusion: no element when `blueprint_enabled` is off (ADR-071). It stays
    in the page, never swapped in and out, so that none of its outputs shows an old value when the user comes back."""
    if not bootloader.is_enabled("blueprint_enabled"):
        return []
    from app.blueprint.helper_tab import HelperPanel
    from app.blueprint.screen import blueprint_ui
    helper = HelperPanel.from_bootloader(bootloader)      # None when the deployment does not offer the Claude helper: no tab (BP-S20, ADR-071)
    return [ui.panel_conditional(f"input.sidebar_nav == '{frame_widths.BLUEPRINT}'", blueprint_ui("bp", helper=helper), class_="theater-container-main")]


def _home_centre():
    """The outputs of HOME above its theater. Shown only while HOME is open: the server cannot take them away while a recipe opens, so the page does (`only_in_space`)."""
    return only_in_space(
        frame_widths.HOME,
        ui.div(ui.output_ui("recipe_line_folded_ui"), class_="spv-recipe-line-folded"),     # "?Recipe", "?Recipe guide" while the left panel is folded (item 639)
        # The warning of the ids (D-0582): above the tabs, in every app features file; empty when the checks found nothing (id_warning_handlers.py).
        ui.output_ui("opening_problems_ui"),     # the notice of the problems the opening of the recipe found (opening_handlers.py; D-0766)
        ui.output_ui("id_warning_ui"),
        ui.output_ui("recipe_run_banner_ui"),     # W2: the line that says the session runs on its copy of the template (recipe_run_handlers.py)
        ui.output_ui("session_list_ui"),     # D-1058: the sessions of the chosen template, listed, never opened by themselves (session_list_handlers.py)
        ui.output_ui("template_notice_ui"),     # W7: the template changed since the session took its copy: Keep my copy / Start a new session (template_notice_handlers.py)
        ui.output_ui("example_data_notice_ui"),     # W4b: before the first run on a template's example data: Replace it / Continue (example_data_handlers.py)
        ui.output_ui("home_mode_row_ui"),     # the mode row of HOME, outside the output that redraws the theater (MODE-ROW-REDRAW-1)
    )


def export_ready_script_tags() -> list:
    """The script of the Export button, only where the Export panel can exist (ADR-071 rule 2: positive inclusion).

    The script reads the panel that export_enabled gates; loading it elsewhere would put code on a page that has no
    such panel.
    """
    if not bootloader.is_enabled("export_enabled"):
        return []
    return [ui.tags.script(src=_versioned("/export_ready.js"))]


def panel_widths_script_tags() -> list:
    """The drag of the side panels: limit, keep and restore the widths in the browser (D-0381, D-0382, D-0384). The numbers come from
    `app/modules/frame_widths.py` as data attributes of a hidden element, never from a string built into a style."""
    return [ui.tags.script(src=_versioned("/panel_widths.js"))]


def panel_widths_data() -> object:
    """The hidden element that carries the numbers of `panel_widths_script_tags` (in the body: a head cannot hold a div)."""
    return ui.div(id="spv_frame_widths", hidden=True, **frame_widths.data_attributes())


def gallery_script_tags() -> list:
    """The script of the Gallery filter groups, only where the Gallery can exist (ADR-071 rule 2: positive inclusion)."""
    if not bootloader.is_enabled("gallery_enabled"):
        return []
    return [ui.tags.script(src=_versioned("/gallery_select_all.js"))]


app_ui = ui.page_fillable(
    ui.head_content(
        ui.tags.link(rel="icon", href=favicon_href(_resolve_logo_src(bootloader.get_ui_banner().get("logo_url", "") if bootloader.get_ui_banner() else ""),
                                                   _resolve_logo_src(bootloader.get_tab_icon()))),
        ui.tags.style(_base_css),
        *([ui.tags.style(_app_features_extra_css)] if _app_features_extra_css else []),
        # Vendored locally — air-gap / restricted-network safe (DEPLOY-CDN-1).
        # Source: app/src/www/vendor/ — pinned versions, no CDN dependency.
        ui.tags.link(
            rel="stylesheet", href=_versioned("/vendor/bootstrap-icons.css")),
        # [BP-EXPR-EDITOR-1] Expression widget column autocomplete — vanilla JS, no CDN.
        # Cache-busted by mtime (issue #37) so an edit during development is always
        # picked up on reload, without needing "Disable cache" in DevTools.
        # [D-0270] Export button is ready only when the server holds the values on the screen — vanilla JS, no CDN.
        *export_ready_script_tags(),
        # [GALLERY-CHECK-1] "Select all" of a Gallery filter group is done in the page, not by a server answer that can arrive late.
        *gallery_script_tags(),
        *panel_widths_script_tags(),
        # the "All rows" switch of the data preview sits in a panel header: its click must not fold the panel
        ui.tags.script(src=_versioned("/column_notes.js")),      # the explanation of a column on hover and focus (items 645, 649)
        ui.tags.script(src=_versioned("/preview_switch.js")),
        ui.tags.script(src=_versioned("/tab_reclick.js")),
        ui.tags.script(src=_versioned("/guide_fold.js")),      # the fold of the recipe guide panel tells the app (item 302)
        ui.tags.script(src=_versioned("/result_lines.js")),      # a new result line is not removed with the fading line it replaces
        ui.tags.script(src=_versioned("/audit_folds.js")),      # a click on a title of a box of the right panel of Audit mode tells the app (item 495)
        ui.tags.script(src=_versioned("/guide_window.js")),      # "Open larger": the movable window of the guide that does not block the page (item 321)
        # the places of the audit dialog as the path of the lineage; the places that follow from a ticked place are derived (greyed)
        # the lineage panel of HOME in Audit mode: the list and the map of dots to choose the place of an audit step (D-0629, D-0634)
        ui.tags.script(src=_versioned("/lineage_view.js")),
        # the line "Counting the rows each place loses..." at the click on Try (FLOW-1): the server cannot show a line while it works
        ui.tags.script(src=_versioned("/trial_counting.js")),
        # from the click on "Confirm and add" until the app has answered, the buttons are off and the page says that it works
        ui.tags.script(src=_versioned("/adding_step.js")),
        # HOME comes back as it was after a visit to another user space: the page forgets the last draw of the outputs that mount a control from an isolated choice (HOME-RETURN-STATE)
        ui.tags.script(home_return.data_script(frame_widths.HOME)),
        ui.tags.script(src=_versioned("/return_state.js")),
        # a button drawn again keeps counting its clicks where the one before stopped, so that a click right after a redraw is not lost (RESTORE-CLICK-STALL)
        ui.tags.script(src=_versioned("/button_count.js")),
        # a choice clicked while the server draws "Table to view", the source table list or "All rows" again is put on the new control (STRIP-CLICK-1)
        ui.tags.script(src=_versioned("/keep_click.js")),
        # HOME keeps what the user looks at when she switches between Exploration and Audit: the block at the top of the view stays at the same distance from the top (HOME-AUDIT-ENTRY-MOVE part 1, D-1488)
        ui.tags.script(src=_versioned("/scroll_keep.js")),
        # while a figure is drawn or a click waits, the page says so with the time passed (item 657)
        ui.tags.script(src=_versioned("/drawing_sign.js")),
    ),

    # Optional deployment banner: logo, ui_label and description from branding.banner of the deployment file
    *([ui.div(
        *([ui.tags.img(
            src=_resolve_logo_src(bootloader.get_ui_banner().get("logo_url", "")),
            class_="sparmvet-banner-logo",
            alt="Logo",
        )] if _resolve_logo_src(bootloader.get_ui_banner().get("logo_url", "")) else []),
        *([ui.tags.span(
            bootloader.get_ui_banner()["ui_label"],
            class_="sparmvet-banner-title",
        )] if bootloader.get_ui_banner().get("ui_label") else []),
        *([ui.tags.span(
            bootloader.get_ui_banner()["description"],
            class_="sparmvet-banner-subtitle",
        )] if bootloader.get_ui_banner().get("description") else []),
        class_="sparmvet-banner",
    )] if bootloader.get_ui_banner() else []),

    panel_widths_data(),

    note_holder(),     # the notes of a draw that is about to start (app/shared/drawing_note.py), read by drawing_sign.js

    guide_window_ui(),     # the window of "Open larger" of the recipe guide: in the shell, so that no redraw of an output removes it (item 321)

    # 3-Zone Shell (ADR-029a)
    ui.layout_sidebar(
        # 1. Navigation Panel (Left)
        ui.sidebar(
            ui.div(
                # Persistent Global Navigation (Always Visible)
                ui.div(
                    ui.output_ui("sidebar_nav_ui"),
                    class_="px-3 py-2 border-bottom bg-white mb-2"
                ),
                ui.div(
                    ui.output_ui("sidebar_tools_ui"),
                    *_testlab_menu(),      # after the panels of the sidebar file: the Alerts are the first accordion under the chooser in every user space (item 335)
                    class_="flex-grow-1 overflow-auto"
                ),
                class_="h-100 w-100 d-flex flex-column"
            ),
            class_="sidebar-content p-0",
            width=frame_widths.css_width(frame_widths.LEFT),
            # an <aside> (a landmark for a screen reader; `panel_widths.js` finds the panel by it): Shiny makes one only with this role and a name (PROVISIONAL words)
            role="complementary",
            aria_label="Left panel",
            id="nav_sidebar"
        ),
        # 3. Right sidebar — excluded from DOM when not visible (ADR-073).
        # Structural exclusion (not CSS hide) so the center column fills full width.
        # Visibility is driven by workspaces.home.right_sidebar.visible in app features file;
        # replacing the prior t3_sandbox_enabled flag check (ADR-053 violation, task 25-O).
        (
            ui.div(
                _home_centre(),
                *_testlab_screen(),
                ui.output_ui("dynamic_tabs"),
                *_blueprint_screen(),
                class_="central-theater p-0 bg-transparent h-100",
                id="main_layout_inner",
                style="height:100%; flex:1;"
            )
            if not _right_sidebar_wanted()
            else ui.layout_sidebar(
                ui.sidebar(
                    # the guide of the recipe, in both modes, above the audit panel (recipe_guide_handlers.py; D-1655)
                    *([ui.output_ui("recipe_guide_panel_ui")] if bootloader.get_sidebar_config("home", "right").visible else []),
                    ui.output_ui("right_sidebar_content_ui"),
                    id="audit_sidebar",
                    role="complementary",
                    aria_label="Right panel",
                    bg="#c0c0c0",
                    width=frame_widths.css_width(frame_widths.RIGHT),
                    position="right",
                    # where only TEST_LAB brings this panel, the other user spaces have no right panel (D-1888; theme.css section 45 hides its button there)
                    class_=None if bootloader.get_sidebar_config("home", "right").visible else "spv-lab-only-right",
                    # HOME starts in Exploration: closed; the server opens it with the mode (D-0375, D-0385)
                    open="closed"
                ),
                # 2. Central Theater (Center)
                ui.div(
                    _home_centre(),
                    *_testlab_screen(),
                    ui.output_ui("dynamic_tabs"),
                    *_blueprint_screen(),
                    class_="central-theater p-0 bg-transparent h-100"
                ),
                id="main_layout_inner",
                fillable=True,
                border=False
            )
        ),
        id="main_layout_outer",
        fillable=True,
        border=False
    ),
    title=PAGE_TITLE,
    fillable=True
)
