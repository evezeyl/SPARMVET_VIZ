"""
@deps
provides: function:css_width, function:data_attributes, function:right_panel_open, constant:LEFT, constant:RIGHT, constant:MAIN_MIN_SHARE, constant:HOME, constant:BLUEPRINT, constant:GUIDE_MODAL_SIZE
consumes: none
consumed_by: app/src/ui.py, app/handlers/home_theater.py, app/handlers/recipe_guide_handlers.py, app/modules/orchestrator_helpers.py, app/tests/test_frame_widths.py, app/tests/test_panel_widths_browser.py
doc: .claude/rules/rules_css_style_spec.md#12, .claude/design/spaces/HOME.md sections 2 to 14
@end_deps

The widths of the two side panels of the app frame, in ONE place (D-0386). Pure logic, no Shiny.

All four user spaces share the frame (`app/src/ui.py`): a left panel, a main panel and a right panel. The side panels follow the window
(D-0375): their default width is a share of the window between a floor and a ceiling (a CSS `clamp()`), so the main panel keeps about two thirds
of the window at every width from 1100 to 1920 px. The user may drag a panel wider or narrower (D-0381); a dragged width is kept in the browser as a
share of the window (D-0382) and the main panel never goes below half of the window (D-0384). That limit is applied by the page script
(`panel_widths.js`) only, from `MAIN_MIN_SHARE` and the floors read from the data attributes: there is no second copy of the rule in Python, and the browser
tests (`app/tests/test_panel_widths_browser.py`) guard it.

PROVISIONAL (D-0386: "Her manual test will judge the visuals", the values are expected to change): every number below. They are the architect's
starting values of the study `tmpAI/panel/panel_widths/`, then adjusted by measurement in the real app (see the report of the task).
The page script `app/src/www/panel_widths.js` reads these same values from data attributes (`data_attributes()`); nothing is repeated in it.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PanelWidth:
    """The default width of one side panel: `share` of the window, never below `floor` px nor above `ceiling` px."""
    share: float
    floor: int
    ceiling: int


# PROVISIONAL values (D-0386)
LEFT = PanelWidth(share=0.17, floor=190, ceiling=340)
RIGHT = PanelWidth(share=0.15, floor=170, ceiling=340)
# After a drag the main panel keeps at least this share of the window (D-0384: one half)
MAIN_MIN_SHARE = 0.5
# A stored share outside these limits is not used (a broken or hand-edited value of the browser's local storage, D-0382)
STORED_SHARE_MIN = 0.05
STORED_SHARE_MAX = 0.5

PANELS = {"left": LEFT, "right": RIGHT}

# The user spaces (the values of the input `sidebar_nav`)
HOME = "Home"
BLUEPRINT = "Wrangle Studio"      # the VALUE of `sidebar_nav` (an internal key, never shown); the name the user sees is in SPACE_LABELS
GALLERY = "Gallery"
TEST_LAB = "Test Lab"

# The name of each user space as the navigation shows it and as the help title says it: one place, so that they cannot differ.
SPACE_LABELS = {HOME: "Home", BLUEPRINT: "Blueprint Architect", GALLERY: "Gallery", TEST_LAB: "Test Lab"}

# The size of the help popup. Shiny accepts only "s", "m", "l" and "xl" (an unknown size is ignored). No design page names a size: PROVISIONAL.
HELP_MODAL_SIZE = "l"
# The size of the guide of a recipe opened "larger" (D-0084, D-1655): it holds tables. PROVISIONAL.
GUIDE_MODAL_SIZE = "xl"


def css_width(panel: PanelWidth) -> str:
    """The `width` of the sidebar at build: a share of the window between the floor and the ceiling (CSS `clamp()`, vw = 1% of the window)."""
    return f"clamp({panel.floor}px, {panel.share * 100:g}vw, {panel.ceiling}px)"


def data_attributes() -> dict:
    """The values the page script needs, as HTML data attributes (the script never builds a style from text: it reads numbers)."""
    attrs = {"data-main-min-share": f"{MAIN_MIN_SHARE:g}", "data-stored-share-min": f"{STORED_SHARE_MIN:g}",
             "data-stored-share-max": f"{STORED_SHARE_MAX:g}"}
    for side, panel in PANELS.items():
        attrs[f"data-{side}-share"] = f"{panel.share:g}"
        attrs[f"data-{side}-floor"] = str(panel.floor)
        attrs[f"data-{side}-ceiling"] = str(panel.ceiling)
    return attrs


def default_px(panel: PanelWidth, window_px: float) -> float:
    """What the CSS `clamp()` of the default width gives at this window width."""
    return min(max(panel.share * window_px, panel.floor), panel.ceiling)


def right_panel_open(user_space: str, mode: str, audit_available: bool, guide_open: bool = False) -> bool:
    """Whether the right panel is open for this user space and mode (D-0375, D-0385).

    In HOME it is open in Audit mode only; with no audit in the app features the mode is always Exploration, so it is closed. The other user
    spaces keep it open (D-0381). In HOME it is also open, in both modes, while the guide of the recipe stands in it (`guide_open`, D-1655). A panel the user opened by hand in Exploration is not undone until the mode or the user space changes.
    """
    if user_space != HOME:
        return True
    return bool(guide_open or (audit_available and mode == "audit"))
