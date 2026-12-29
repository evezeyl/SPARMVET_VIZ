"""Measures, for every figure the audit steps in force take rows from, whether the values the recipe works out followed them (D-2045; rules and words: `calculated_values.py`).

Two tables are built in a folder of its own under the trial folder, which is removed again: the figure's table with the audit steps (a run of the audit copy) and the figure's table with the same
removal done at the start of the lineage (`audit_run.reference_table`). Nothing is applied, saved or exported. It costs about one more run of the recipe for the tables that change, so a caller
asks for it after the figure is drawn, keeps the answer, and hands in `stop` to give up between two figures; after `limit` seconds the figures not yet measured say that it took too long (the
limit is looked at before each table is built: a build that is running is not cut).

# @deps
# provides: function:measure
# consumes: app/modules/calculated_values.py, app/modules/steps_effect.py (StepsEffect, new_token), app/modules/audit_run.py (reference_table), app/modules/audit_view.py (PlaceAudit), app/modules/audit_places.py (effective_place), app/modules/removal_facts.py (plot_filtered), app/modules/audit_log_use.py (entity_id_columns)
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
from dataclasses import replace
from pathlib import Path
from typing import Callable, Dict, Iterable, Optional

from app.modules import calculated_values as CV
from app.modules.audit_log_use import entity_id_columns
from app.modules.audit_places import effective_place
from app.modules.audit_run import compare_shapes, reference_table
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
            id_columns = entity_id_columns(original)
            checked: Dict[str, str] = {}      # {place a row step is written at: "" when both ways took the same rows, else why not}
            references: dict = {}             # {the places whose steps are taken out: (removal, the recipe with it done at the start, the folder of its tables)}

            def late() -> bool:
                return time.monotonic() - start > limit

            def reference_of(here: frozenset):
                """The removal of the steps written at the places `here` alone: a table, and a figure, is compared with the steps that reach it and no other."""
                if here not in references:
                    removal = CV.source_removal(original, graph, [w for w in written if w[1] in here], table_at)
                    loaded = None if removal.why else loaded_for_source_removal(run.context.original, removal.prepend)
                    references[here] = (removal, loaded, trial.trial_dir / f"start_{len(references)}")
                return references[here]

            def check_place(place: str) -> str:
                if place not in checked:
                    here = frozenset(q for q in places if q == place or q in graph.lineage_back(place))
                    removal, loaded, folder = reference_of(here)
                    if removal.why:
                        return removal.why
                    audited = table_at(place)[1]
                    if late():
                        return CV.TOO_LONG
                    other = reference_table(run, loaded, folder, place)
                    checked[place] = CV.same_rows(audited, other, CV.calculated_columns(graph, place))
                return checked[place]

            def removed_by_id(removal, reaching: list) -> int:
                """How many entities the steps that name them by their id took away at their places."""
                gone: set = set()
                for node, place in written:
                    column = (node.get("params") or {}).get("column")
                    if place in reaching and column in {c for c, _ in removal.named}:
                        before, after = (t.lazy() for t in table_at(place))
                        if column in before.collect_schema().names():
                            first, last = (set(t.select(column).collect()[column].to_list()) for t in (before, after))
                            gone |= first - last
                return len(gone)

            def judge(plot: str) -> CV.Verdict:
                node = f"P:{plot}"
                reaching = [q for q in places if node in graph.below(q)]
                removal, loaded, folder = reference_of(frozenset(reaching))
                why = removal.why or CV.blocking_step(graph, reaching, removal, id_columns)
                for place in sorted(reaching):
                    why = why or check_place(place)
                if why:
                    return CV.Verdict(CV.CANNOT_TELL, why=why)
                audited = table_at(node)[1]
                if late():
                    return CV.Verdict(CV.CANNOT_TELL, why=CV.TOO_LONG)
                other = reference_table(run, loaded, folder, node)
                filters = _plot_filters(original, plot)
                if filters:
                    audited, other = plot_filtered(audited, filters), plot_filtered(other, filters)
                columns = CV.figure_columns(_entry(original, plot), audited.collect_schema().names())
                calculated = CV.calculated_columns(graph, node)
                verdict = CV.compare_plot(audited, other, columns, calculated)
                wider = CV.removed_elsewhere(original, graph, removal, node) if verdict.state == CV.FOLLOWED else None
                if wider is None:
                    return verdict
                if late():
                    return CV.Verdict(CV.CANNOT_TELL, why=CV.TOO_LONG)
                # an entity named by its id is taken out of the other tables of the figure as well: a value that still counts it shows here
                other = reference_table(run, loaded_for_source_removal(run.context.original, wider), folder.with_name(folder.name + "_all"), node)
                if filters:
                    other = plot_filtered(other, filters)
                elsewhere = CV.compare_plot(audited, other, columns, calculated)
                if elsewhere.state == CV.NOT_FOLLOWED and not CV.same_rows(audited, other, calculated):
                    return replace(elsewhere, one_table=max(1, removed_by_id(removal, reaching)))
                if elsewhere.state == CV.FOLLOWED:
                    return elsewhere
                return CV.Verdict(CV.CANNOT_TELL, why=CV.STILL_ELSEWHERE)

            for plot in calculating:
                if stop():
                    return None
                if late():
                    found[plot] = CV.Verdict(CV.CANNOT_TELL, why=CV.TOO_LONG)
                    continue
                try:
                    verdict = judge(plot)
                except Exception:      # told at the figure as "cannot tell"; the cause goes to the log of the app
                    logging.getLogger(__name__).warning("the removal could not be done at the start for the figure %s", plot, exc_info=True)
                    verdict = CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_RUN)
                if verdict.state == CV.FOLLOWED:
                    verdict = CV.Verdict(CV.FOLLOWED, after=CV.worked_out_after(graph, f"P:{plot}", places))
                found[plot] = verdict
    except Exception:
        logging.getLogger(__name__).warning("whether the calculated values followed the audit steps could not be measured", exc_info=True)
        return {p: CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_RUN) for p in reached} or None
    finally:
        if trial is not None:
            trial.discard()
        shutil.rmtree(base, ignore_errors=True)
    return found
