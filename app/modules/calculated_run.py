"""Measures, for every figure the audit steps in force take rows from, whether the values the recipe works out followed them (D-2045; rules and words: `calculated_values.py`).

Two tables are built in a folder of its own under the trial folder, which is removed again: the figure's table with the audit steps (a run of the audit copy) and the figure's table with the same
removal done at the start of the lineage (`audit_run.reference_plot`). Nothing is applied, saved or exported. It costs about one more run of the recipe for the tables that change, so a caller
asks for it after the figure is drawn, keeps the answer, and hands in `stop` to give up between two figures; after `limit` seconds the figures not yet measured say that it took too long (the
limit is looked at between two figures: a build that is running is not cut).

# @deps
# provides: function:measure
# consumes: app/modules/calculated_values.py, app/modules/steps_effect.py (StepsEffect, new_token), app/modules/audit_run.py (reference_plot), app/modules/audit_view.py (PlaceAudit), app/modules/audit_places.py (effective_place), app/modules/removal_facts.py (plot_filtered), app/modules/audit_log_use.py (entity_id_columns)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_calculated_run.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

import contextlib
import io
import logging
import shutil
import time
from pathlib import Path
from typing import Callable, Dict, Iterable, Optional

from app.modules import calculated_values as CV
from app.modules.audit_log_use import entity_id_columns
from app.modules.audit_places import effective_place
from app.modules.audit_run import compare_shapes, reference_plot
from app.modules.audit_view import PlaceAudit
from app.modules.incomplete_removal import ROW_STEP_TYPES
from app.modules.removal_facts import plot_filtered
from app.modules.steps_effect import StepsEffect, _plot_filters, new_token
from utils.plan_book import PlanBook
from utils.table_keys import loaded_for_source_removal

LIMIT_SECONDS = 60.0      # PROVISIONAL


def _entry(raw: dict, plot_id: str) -> dict:
    for group in (raw.get("analysis_groups") or {}).values():
        found = ((group or {}).get("plots") or {}).get(plot_id)
        if isinstance(found, dict):
            return found
    return {}


def measure(orchestrator, tables_dir: Path, trial_root: Path, recipe_id: str, steps: Iterable[dict], plans: Optional[PlanBook] = None, *,
            stop: Callable[[], bool] = lambda: False, limit: float = LIMIT_SECONDS) -> Optional[Dict[str, CV.Verdict]]:
    """{plot id: Verdict} for every figure below a place a row step of `steps` (the audit nodes in force) is written at, against the original recipe. A figure with nothing to say has no entry.
    None when `stop` said to give up. It never raises for a recipe or a file: the figures then say that the app cannot tell."""
    wanted = [n for n in steps if n.get("node_type") in ROW_STEP_TYPES]
    if not wanted:
        return {}
    start = time.monotonic()
    base = Path(trial_root) / new_token()
    trial = None
    found: Dict[str, CV.Verdict] = {}
    reached: list = []
    try:
        trial = StepsEffect(orchestrator, PlaceAudit(orchestrator, tables_dir, base), trial_root)
        with contextlib.redirect_stdout(io.StringIO()):
            run = trial._reader.run_of(recipe_id, [{**n, "reason": trial.COPY_REASON} for n in steps], plans)
            graph, original = run.context.graph, run.context.original.raw
            written = [(n, effective_place(graph, n)) for n in wanted]
            places = {p for _, p in written}
            below = {node for p in places for node in graph.below(p)}
            reached = [graph.node(n).name for n in graph.nodes() if n in below and graph.node(n).kind == "P"]

            def table_at(node: str):
                return trial._pair(graph, run, None, node)

            removed = {p: (lambda s: (s[0] != s[1]))(compare_shapes(*table_at(p))) for p in places}
            calculating = [p for p in reached if CV.can_calculate(graph, f"P:{p}") and any(removed[q] and f"P:{p}" in graph.below(q) for q in places)]
            if not calculating:
                return {}
            removal = CV.source_removal(original, graph, written, table_at)
            id_columns = entity_id_columns(original)
            reference = None if removal.why else loaded_for_source_removal(run.context.original, removal.prepend)
            for plot in calculating:
                if stop():
                    return None
                node = f"P:{plot}"
                why = removal.why or CV.blocking_step(graph, [q for q in places if node in graph.below(q)], removal, id_columns)
                if why:
                    found[plot] = CV.Verdict(CV.CANNOT_TELL, why=why)
                    continue
                if time.monotonic() - start > limit:
                    found[plot] = CV.Verdict(CV.CANNOT_TELL, why=CV.TOO_LONG)
                    continue
                try:
                    audited = table_at(node)[1]
                    other = reference_plot(run, reference, trial.trial_dir / "start", plot)
                    filters = _plot_filters(original, plot)
                    if filters:
                        audited, other = plot_filtered(audited, filters), plot_filtered(other, filters)
                    columns = CV.figure_columns(_entry(original, plot), audited.collect_schema().names())
                    verdict = CV.compare_figure(audited, other, columns, CV.calculated_columns(graph, node))
                except Exception:      # told at the figure as "cannot tell"; the cause goes to the log of the app
                    logging.getLogger(__name__).warning("the removal could not be done at the start for the figure %s", plot, exc_info=True)
                    verdict = CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_RUN)
                if verdict.state == CV.FOLLOWED:
                    verdict = CV.Verdict(CV.FOLLOWED, after=CV.worked_out_after(graph, node, places))
                found[plot] = verdict
    except Exception:
        logging.getLogger(__name__).warning("whether the calculated values followed the audit steps could not be measured", exc_info=True)
        return {p: CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_RUN) for p in reached} or None
    finally:
        if trial is not None:
            trial.discard()
        shutil.rmtree(base, ignore_errors=True)
    return found
