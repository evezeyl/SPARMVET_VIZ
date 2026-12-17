"""A test-only Shiny app that holds only the BLUEPRINT screen (slice BP-S18), so that the screen is tested in a browser without the rest of the frame.

The folder of its sessions is `SPARMVET_TEST_BLUEPRINT_FOLDER` (the test sets it); `SPARMVET_TEST_BLUEPRINT_EDIT_TEXT=1` switches on the editable recipe text, the way the flag
`data_analysis_recipe_edit_enabled` does in the real app.

Run by `app/tests/test_blueprint_screen_browser.py`.

# @deps
# consumes: app/blueprint/screen.py, app/blueprint/settings.py
# consumed_by: app/tests/test_blueprint_screen_browser.py
# @end_deps
"""
import os
from pathlib import Path

from shiny import App, ui

from app.blueprint.screen import blueprint_server, blueprint_ui
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem

REPO = Path(__file__).resolve().parents[2]
FOLDER = Path(os.environ.get("SPARMVET_TEST_BLUEPRINT_FOLDER") or REPO / "tmpAI" / "browser_state" / "blueprint_screen_app")
SETTINGS = BlueprintSettings(FOLDER, edit_text_enabled=os.environ.get("SPARMVET_TEST_BLUEPRINT_EDIT_TEXT") == "1", name_check=name_problem)

app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"), ui.include_js(REPO / "app" / "src" / "www" / "shared" / "lineage_view.js"), blueprint_ui("bp"))


def server(input, output, session):
    blueprint_server("bp", SETTINGS)


app = App(app_ui, server)
