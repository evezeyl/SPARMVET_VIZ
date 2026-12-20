# engine: python-plotnine (builds a pandas table for the help grid of the interface; no plot is drawn and plotnine is not used here, so pandas has no plot engine to belong to in this file; not decided)
# Clean package imports via editable install (ADR-016). sys.path hacks are PROHIBITED.
# @deps
# provides: module:help_registry_ui, module:help_registry_server, function:registry_rows
# consumes: libs/transformer/src/transformer/actions/base.py (AVAILABLE_WRANGLING_ACTIONS)
# consumes: libs/transformer/src/transformer/actions/texts.py (engine_help_of_action), libs/viz_factory/src/viz_factory/summaries.py (engine_help_of_component)
# consumes: app/shared/safe_markdown.py (plain_markdown), app/shared/catalogues.py (action_schemas, component_schemas: the form schemas of the registries, D-1137)
# consumed_by: nothing (not wired into the running app, F-20)
# doc: .claude/rules/rules_data_engine.md
# @end_deps
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from shiny import module, ui, render
import pandas as pd

from app.shared.catalogues import action_schemas, component_schemas
from app.shared.safe_markdown import plain_markdown

# Source of truth: live registry populated via @register_action / @register_plot_component decorators


@module.ui
def help_registry_ui():
    return ui.nav_panel(
        "Help & Configuration Registry",
        ui.h2("YAML Action Registry Cookbook"),
        plain_markdown(
            "This table is **automatically generated** directly from the Python backend logic. "
            "It represents the exact list of `action` commands you can currently use in your Data Contract `data_wrangling` rules."
        ),
        ui.card(
            ui.output_data_frame("registry_table")
        ),
        ui.hr(),
        ui.h3("Missing a feature?"),
        plain_markdown(
            "Did you try to use an action that isn't listed above? Don't worry, the pipeline is designed to be easily extensible."
        ),
        ui.a(
            "Request Implementation",
            href="#",  # Replace with actual issue tracker URL when available
            target="_blank",
            class_="btn btn-primary"
        )
    )


def _one_line(text: str, limit: int = 0) -> str:
    """The text on one line (the words of the help grid), cut to `limit` characters when it is given."""
    line = " ".join(part.strip() for part in text.split("\n") if part.strip())
    return line[:limit] if limit else line


def registry_rows() -> list:
    """One row for every registered action and plot component: the help grid, built from the registries and the help of each library.

    The summary and the engine help come from the libraries (`transformer.actions.texts.engine_help_of_action`,
    `viz_factory.summaries.engine_help_of_component`, D-1154); the grid adds nothing of its own. A description that is missing
    falls back to the help of the engine function the entry wraps.
    """
    from transformer.actions.texts import engine_help_of_action
    from viz_factory.summaries import engine_help_of_component

    rows = []
    for action_name in AVAILABLE_WRANGLING_ACTIONS:
        help_of = engine_help_of_action(action_name) if action_name in action_schemas() else {}
        ui_schema = action_schemas().get(action_name, {})
        rows.append({
            "Type": "action",
            "Name": f"`{action_name}`",
            "Category": ui_schema.get("category", ""),
            "Summary": help_of.get("summary", ""),
            "Description": help_of.get("description", "") or _one_line(help_of.get("engine_help", "")),
            "YAML Example": ui_schema.get("yaml_example", ""),
        })
    for comp_name, ui_schema in component_schemas().items():
        help_of = engine_help_of_component(comp_name)
        rows.append({
            "Type": "component",
            "Name": f"`{comp_name}`",
            "Category": ui_schema.get("category", "viz"),
            "Summary": help_of["summary"],
            "Description": help_of["description"] or _one_line(help_of["engine_help"], 200),
            "YAML Example": ui_schema.get("yaml_example", ""),
        })
    return rows


@module.server
def help_registry_server(input, output, session):
    @render.data_frame
    def registry_table():
        df = pd.DataFrame(registry_rows(), columns=["Type", "Name", "Category", "Summary", "Description", "YAML Example"])
        return render.DataGrid(df, filters=True, selection_mode="none")
