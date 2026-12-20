"""A test-only Shiny app that holds only the TEST_LAB screen (slice TL9a), so that the screen is tested in a browser without the rest of the frame.

The folder the screen keeps its copies in is `SPARMVET_TEST_TESTLAB_FOLDER` (the test sets it; default: the system's temporary folder). Run by `app/tests/test_testlab_screen_browser.py`.

# @deps
# consumes: app/testlab/screen.py, app/testlab/settings.py
# consumed_by: app/tests/test_testlab_screen_browser.py
# @end_deps
"""
import os
from pathlib import Path

from shiny import App, ui

from app.testlab.screen import testlab_server, testlab_ui
from app.testlab.settings import TestLabSettings

REPO = Path(__file__).resolve().parents[2]
FOLDER = os.environ.get("SPARMVET_TEST_TESTLAB_FOLDER")
SETTINGS = TestLabSettings(Path(FOLDER) if FOLDER else None)

app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"), testlab_ui("tl"))


def server(input, output, session):
    testlab_server("tl", SETTINGS)


app = App(app_ui, server)
