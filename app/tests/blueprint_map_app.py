"""A test-only Shiny app that holds only the BLUEPRINT screen with the editable recipe text switched on (the flag `data_analysis_recipe_edit_enabled`), the lineage script, and a fixed folder
for its sessions: it serves the browser tests of the map (slice BP-S19) and of the recipe-text edit.

Run by `app/tests/test_blueprint_map_browser.py`.

# @deps
# consumes: app/blueprint/screen.py, app/blueprint/settings.py, app/src/www/lineage_view.js
# consumed_by: app/tests/test_blueprint_map_browser.py
# @end_deps
"""
from pathlib import Path

from shiny import App, ui

from app.blueprint.screen import blueprint_server, blueprint_ui
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem

REPO = Path(__file__).resolve().parents[2]
FOLDER = REPO / "tmpAI" / "browser_state" / "blueprint_map_app"
SETTINGS = BlueprintSettings(FOLDER, edit_text_enabled=True, name_check=name_problem)

app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"), ui.include_js(REPO / "app" / "src" / "www" / "lineage_view.js"), blueprint_ui("bp"))


def server(input, output, session):
    blueprint_server("bp", SETTINGS)


app = App(app_ui, server)
