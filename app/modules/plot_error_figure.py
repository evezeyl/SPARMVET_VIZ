"""The picture a plot shows in its own place when its table or its drawing failed (D-0766: "the plot shows its own error in its place").

@deps
provides: function:readable_error, function:plot_error_line, function:error_figure
consumes: libs/utils/src/utils/build_failure.py (engine_text_without_plan), libs/viz_factory/src/viz_factory/checked_plot.py (text_error_figure)
consumed_by: app/handlers/home_theater.py (the plot handlers: the plot and the original pane of Compare)
doc: .claude/knowledge/decision_ledger.md (D-0766), .claude/rules/rules_data_engine.md#1
@end_deps

The text is the engine's own reason without its plan dump, on lines of at most 72 characters, centred inside the picture (the old picture held one long line that was cut at both
edges: the first word was lost; demo walk 2026-12-05, finding 1). No Shiny. PROVISIONAL: the headings and the layout.
"""
from __future__ import annotations

from typing import Union

from utils.build_failure import engine_text_without_plan


def readable_error(error: Union[BaseException, str], limit: int = 700) -> str:
    """The reason of a failure as one line: the engine's sentence without its plan, then the tip of the error when it has one and the text does not hold it already."""
    text = engine_text_without_plan(str(error), limit)
    tip = getattr(error, "tip", None) if not isinstance(error, str) else None
    if tip and str(tip) not in text:
        text = f"{text} {tip}".strip()
    return text


def plot_error_line(raw_recipe: dict, plot_id: str, error: BaseException) -> str:
    """The failure of the table of a plot as ONE plain line (the engine's sentence without its plan): what the data preview and the figure of the plot show, the same words in both."""
    from app.modules.orchestrator import plot_read_error_text
    return readable_error(plot_read_error_text(raw_recipe, plot_id, error))


def error_figure(heading: str, text: str, size=(6.4, 4.8), color: str = "#d62828"):
    """A figure that holds the heading and the reason in the place of the plot; every line is wrapped so that none runs over the edge. It is the picture of the plot factory itself
    (`viz_factory.checked_plot.text_error_figure`): the app draws no figure of its own."""
    from viz_factory.checked_plot import text_error_figure
    return text_error_figure(heading, text, size, color)
