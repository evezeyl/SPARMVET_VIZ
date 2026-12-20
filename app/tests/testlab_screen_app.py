"""A test-only Shiny app that holds only the TEST_LAB screen (slices TL9a, TL9b: menu, open tool, decisions), so that the screen is tested in a browser without the rest of the frame.

The folder the screen keeps its copies in is `SPARMVET_TEST_TESTLAB_FOLDER` (the test sets it; default: the system's temporary folder). Run by `app/tests/test_testlab_screen_browser.py`.

# @deps
# consumes: app/testlab/screen.py, app/testlab/settings.py
# consumed_by: app/tests/test_testlab_screen_browser.py
# @end_deps
"""
import os
from pathlib import Path

from shiny import App, ui

from app.testlab.screen import testlab_menu_ui, testlab_right_ui, testlab_server, testlab_ui
from app.testlab.settings import TestLabSettings

REPO = Path(__file__).resolve().parents[2]
FOLDER = os.environ.get("SPARMVET_TEST_TESTLAB_FOLDER")
SETTINGS = TestLabSettings(Path(FOLDER) if FOLDER else None)

# the frame's three places, as a plain grid: the menu (left panel), the open tool (centre), the decisions (right panel)
app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"),
                       ui.div(ui.div(testlab_menu_ui("tl"), id="nav_sidebar"), ui.div(testlab_ui("tl")), ui.div(testlab_right_ui("tl"), id="audit_sidebar"),
                              style="display:grid; grid-template-columns: 240px minmax(0, 1fr) 260px; gap: 10px; align-items: start;"))


def server(input, output, session):
    testlab_server("tl", SETTINGS)


app = App(app_ui, server)
