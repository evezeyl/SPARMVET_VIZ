"""A panel drawn by the server for one user space is shown in that space only.

While the app is busy (a recipe opens) the server cannot draw the left panel of the space the user goes to. The page decides by itself what is shown:
the panel drawn for the open space, or one line that says it comes; never the panel of another space, whose controls the user could press.

# @deps
# provides: function:panel_of_space, function:only_in_space, constant:COMING_LINE, constant:HOME_CENTRE
# consumes: app/modules/frame_widths.py (HOME)
# consumed_by: app/handlers/home_theater.py (sidebar_tools_ui), app/src/ui.py (the centre outputs of HOME), app/tests/test_panel_of_space.py
# @end_deps
"""
from shiny import ui

from app.modules import frame_widths

COMING_LINE = "This panel comes when the app is free."      # PROVISIONAL words
# the outputs of HOME above its theater (app/src/ui.py, `_home_centre`): the tests of the page look for each of them
HOME_CENTRE = ("recipe_line_folded_ui", "opening_problems_ui", "id_warning_ui", "recipe_run_banner_ui", "session_list_ui", "template_notice_ui",
               "example_data_notice_ui", "home_mode_row_ui")


def _here(space: str) -> str:
    """The page's condition "the open user space is `space`" (a value of `sidebar_nav`); before the navigation has reported, the space is HOME."""
    return f"(input.sidebar_nav || '{frame_widths.HOME}') == '{space}'"


def only_in_space(space: str, *content):
    """`content`, which belongs to the user space `space`, shown only while that space is open."""
    return ui.panel_conditional(_here(space), *content)


def panel_of_space(space: str, content):
    """`content`, the panel drawn for the user space `space`, shown only while that space is open; a line in its place otherwise."""
    return ui.TagList(
        only_in_space(space, content),
        ui.panel_conditional(f"!({_here(space)})", ui.p(COMING_LINE, class_="text-muted px-3 py-2 ultra-small")),
    )
