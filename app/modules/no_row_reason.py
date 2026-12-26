"""Which audit step took the last row of the table of a plot, in one sentence, for the figure that has nothing to draw.

@deps
provides: function:why_no_row
consumes: app/modules/audit_view.py (PlaceAudit, AUDIT_ERRORS), app/modules/audit_run.py (row_count), app/modules/audit_places.py (place_step_records), app/modules/audit_steps_table.py (what_words), app/modules/temp_folder.py, libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/step_for_one_plot.py (with_places_for_plots)
consumed_by: app/handlers/home_theater.py (the plot of Audit mode), app/handlers/export_handlers.py (the plots of the bundle and its report)
@end_deps

The audit steps are applied one more at a time, in the order they were added, in a folder of their own (the tables of the audit copy on screen are not touched);
the first one after which the table of the plot has no row is named. Only asked when the figure cannot be drawn. No Shiny. PROVISIONAL words.
"""
from pathlib import Path
from typing import Any, Iterable, Optional

from app.modules.audit_places import place_step_records
from app.modules.audit_run import row_count
from app.modules.audit_steps_table import what_words
from app.modules.audit_view import AUDIT_ERRORS, PlaceAudit
from app.modules.temp_folder import temporary_folder
from utils.recipe_graph import build_graph
from utils.step_for_one_plot import with_places_for_plots


def why_no_row(orchestrator: Any, recipe_id: str, original_dir: Path, raw: dict, plot_id: str, nodes: Iterable[dict],
               plans: Optional[Any] = None) -> str:
    """'The audit step "..." at ... removes every row.', or "" when no step does (the table had no row before them) or the steps cannot be run (their own error is told)."""
    listed = list(nodes)
    if not listed or row_count(orchestrator.materialize_plot_table(recipe_id, plot_id, original_dir)) == 0:
        return ""
    with temporary_folder() as folder:
        audit = PlaceAudit(orchestrator, original_dir, Path(folder) / "audit")
        for count in range(1, len(listed) + 1):
            try:
                table = audit.plot_lazy(recipe_id, plot_id, listed[:count], plans)
                empty = table is not None and row_count(table) == 0
            except AUDIT_ERRORS:
                return ""
            if empty:
                node = listed[count - 1]
                named = with_places_for_plots(raw, [node["for_plot"]] if node.get("for_plot") else [])
                record = place_step_records(build_graph(named), [node], named)[0]
                return f'The audit step "{what_words(record)}" at {record["place_words"]} removes every row.'
    return ""
