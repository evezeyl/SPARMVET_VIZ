"""A panel drawn by the server for one user space is shown in that space only.

While the app is busy (a recipe opens) the server cannot draw the left panel of the space the user goes to. The page decides by itself what is shown:
the panel drawn for the open space, or one line that says it comes; never the panel of another space, whose controls the user could press.

# @deps
# provides: function:panel_of_space, constant:COMING_LINE
# consumes: app/modules/frame_widths.py (HOME)
# consumed_by: app/handlers/home_theater.py (sidebar_tools_ui), app/tests/test_panel_of_space.py
# @end_deps
"""
from shiny import ui

from app.modules import frame_widths

COMING_LINE = "This panel comes when the app is free."      # PROVISIONAL words


def panel_of_space(space: str, content):
    """`content`, the panel drawn for the user space `space` (a value of `sidebar_nav`), shown only while that space is open; a line in its place otherwise."""
    here = f"(input.sidebar_nav || '{frame_widths.HOME}') == '{space}'"      # before the navigation has reported, the space is HOME
    return ui.TagList(
        ui.panel_conditional(here, content),
        ui.panel_conditional(f"!({here})", ui.p(COMING_LINE, class_="text-muted px-3 py-2 ultra-small")),
    )
