"""After which audit step no row is left in the table of a plot, in one sentence, for the figure that has nothing to draw.

@deps
provides: function:why_no_row
consumes: app/modules/audit_view.py (PlaceAudit, AUDIT_ERRORS), app/modules/audit_run.py (row_count), app/modules/audit_places.py (place_step_records), app/modules/audit_steps_table.py (what_words), app/modules/temp_folder.py, libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/step_for_one_plot.py (with_places_for_plots)
consumed_by: app/handlers/home_theater.py (the plot of Audit mode), app/handlers/export_handlers.py (the plots of the bundle and its report)
@end_deps

Some of the audit steps are applied, in the order they were added, in a folder of their own (the tables of the audit copy on screen are not touched). The step
after which no row is left is found by halving the list, and the answer is kept for the same steps and data. Above `ROW_LIMIT` rows no step is named, so that
the figure does not wait. Whatever goes wrong here, the answer is "" and the figure keeps its own sentence. Only asked when the figure cannot be drawn. No
Shiny. PROVISIONAL words and limit.
"""
import logging
from collections import OrderedDict
from pathlib import Path
from typing import Any, Iterable, Optional

from app.modules.audit_places import place_step_records
from app.modules.audit_run import row_count
from app.modules.audit_steps_table import what_words
from app.modules.audit_view import PlaceAudit, nodes_signature
from app.modules.temp_folder import temporary_folder
from utils.recipe_graph import build_graph
from utils.step_for_one_plot import with_places_for_plots

ROW_LIMIT = 200_000          # rows of the plot's original table above which no step is named (a replay of a million rows takes about 10 s for one step)
TRIAL_SENTENCE = "After the step you are trying, no row is left."
_ANSWERS: "OrderedDict[tuple, str]" = OrderedDict()
_KEPT = 128


def why_no_row(orchestrator: Any, recipe_id: str, original_dir: Path, raw: dict, plot_id: str, nodes: Iterable[dict],
               plans: Optional[Any] = None, tried: bool = False, in_picture: bool = False) -> str:
    """'After the audit step "..." at ..., no row is left.', the sentence about the step being tried (`tried`: a trial reaches the plot), or "" when no step
    is to be named: the table had no row before the steps, it is too large, or the steps cannot be run (their own error is told).

    `in_picture`: the step is named by its column and place only. A picture travels alone and never holds the values of a condition, which can be names of samples."""
    listed = list(nodes)
    if not listed and not tried:
        return ""
    try:
        keys = orchestrator.compute_data_analysis_recipe_keys(recipe_id)
        signature = (recipe_id, plot_id, keys.data_analysis_recipe_sha256, keys.data_batch_hash, nodes_signature(listed), tried)
        if signature not in _ANSWERS:
            _ANSWERS[signature] = _found(orchestrator, recipe_id, original_dir, raw, plot_id, listed, plans, tried)
            while len(_ANSWERS) > _KEPT:
                _ANSWERS.popitem(last=False)
        return _ANSWERS[signature][1 if in_picture else 0]
    except Exception:                   # noqa: BLE001 - this only adds to a sentence: its own failure (disk full, no folder) must not replace that sentence
        logging.getLogger(__name__).warning("no step could be named for the empty table of plot %s", plot_id, exc_info=True)
        return ""


def _found(orchestrator: Any, recipe_id: str, original_dir: Path, raw: dict, plot_id: str, listed: list, plans: Optional[Any], tried: bool) -> tuple[str, str]:
    """(the sentence that names the step in full, the one for a picture)."""
    rows = row_count(orchestrator.materialize_plot_table(recipe_id, plot_id, original_dir))
    if rows == 0:
        return "", ""
    if not listed:
        return TRIAL_SENTENCE, TRIAL_SENTENCE           # the table has rows and no step was added: the trial takes them
    if rows > ROW_LIMIT:
        return "", ""
    with temporary_folder() as folder:
        audit = PlaceAudit(orchestrator, original_dir, Path(folder) / "audit")

        def empty_after(count: int) -> bool:
            table = audit.plot_lazy(recipe_id, plot_id, listed[:count], plans)
            return table is not None and row_count(table) == 0

        if not empty_after(len(listed)):
            return (TRIAL_SENTENCE, TRIAL_SENTENCE) if tried else ("", "")
        with_rows, without = 0, len(listed)
        while without - with_rows > 1:
            middle = (with_rows + without) // 2
            with_rows, without = (with_rows, middle) if empty_after(middle) else (middle, without)
    node = listed[without - 1]
    named = with_places_for_plots(raw, [node["for_plot"]] if node.get("for_plot") else [])
    record = place_step_records(build_graph(named), [node], named)[0]
    column = (record.get("params") or {}).get("column")
    short = f"After an audit step{f' on the column {column}' if column else ''} at {record['place_words']}, no row is left."
    return f'After the audit step "{what_words(record)}" at {record["place_words"]}, no row is left.', short
