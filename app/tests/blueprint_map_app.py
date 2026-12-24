"""A test-only Shiny app that holds only the BLUEPRINT screen with the editable recipe text switched on (the flag `data_analysis_recipe_edit_enabled`), the lineage script, and a fixed folder
for its sessions: it serves the browser tests of the map (slice BP-S19) and of the recipe-text edit.

Run by `app/tests/test_blueprint_map_browser.py`.

# @deps
# consumes: app/shared/notices.py (alert_row), app/blueprint/screen.py, app/blueprint/settings.py, app/src/www/lineage_view.js
# consumed_by: app/tests/test_blueprint_map_browser.py
# @end_deps
"""
import os
from pathlib import Path

from shiny import App, reactive, render, ui

from app.blueprint.screen import blueprint_server, blueprint_ui
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.shared.notices import alert_row, sync_source_lines

REPO = Path(__file__).resolve().parents[2]
FOLDER = Path(os.environ["SPARMVET_TEST_BLUEPRINT_FOLDER"])      # the test that starts this app names its own folder
ALERT_LINES = []      # the Alerts log of the real app (D-1383): here a plain list the page shows, the real panel is HOME's; the lines follow the check as in server.py (D-1395)


def _alerts(lines):
    ALERT_LINES[:] = sync_source_lines(list(ALERT_LINES), "blueprint", lines)


SETTINGS = BlueprintSettings(FOLDER, edit_text_enabled=True, name_check=name_problem, alerts=_alerts)

app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"), ui.include_js(REPO / "app" / "src" / "www" / "lineage_view.js"), blueprint_ui("bp"), ui.input_action_button("poll_alerts", "alerts"), ui.output_ui("alert_lines"))


def server(input, output, session):
    blueprint_server("bp", SETTINGS)

    @render.ui
    def alert_lines():
        input.poll_alerts()
        return ui.div(*[ui.div(alert_row(e, "#d62828"), class_="test-alert") for e in ALERT_LINES], id="test_alerts", data_poll=str(input.poll_alerts()))


app = App(app_ui, server)
