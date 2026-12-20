"""
The check of the audit steps before an export writes anything (PLOT-TABLE-ORDER-1, S6 review blocker 2).

Every audited place that the export writes and every audited plot table is read once, here, before the first byte of the bundle. A read that fails is sorted by ONE path, the kind
of the fault (`app.shared.failure_kind`): a fault of the recipe or of the audit steps becomes a `StepFailure` that names the step, its reason, its place and the plots it concerns;
a failure of the machine (no memory, no space, no right) or one nobody knows is NOT told as a fault of a step: it is raised as it is. No half bundle either way.

Consumed by: app/handlers/export_handlers.py (the download), app/tests/test_export_audit_failures.py.
No Shiny.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional, Tuple

from app.modules.audit_run import AuditRunError, steps_judged_through
from app.shared.failure_kind import MACHINE, RECIPE, failure_kind
from utils.audit_copy import AuditCopyError, all_audit_steps
from utils.recipe_graph import RecipeGraph
from utils.t3_translator import UntranslatableNode

# The errors that the audit's own machinery raises about its steps: a fault of the steps, whatever the type list of `failure_kind` says.
AUDIT_FAULTS = (AuditRunError, AuditCopyError, UntranslatableNode)


@dataclass
class StepFailure:
    """One audit step (or, when no step can be named, one place) that cannot run: the step id and its words, its reason, the place, the plots it concerns and the engine's own words."""
    step_id: Optional[str]
    place: Optional[str]
    message: str
    step_words: str = ""
    reason: str = ""
    plots: List[str] = field(default_factory=list)
    found_after: Optional[str] = None      # the id of the step found first, when this one was found after it and judged without it (FROM-EXPORT-FIX point 2)
    recipe_fault: bool = False             # the recipe (or its data) is at fault at this place, no audit step causes it; `blocks` are the audit steps that cannot be judged because of it
    blocks: List[str] = field(default_factory=list)


def is_step_fault(error: BaseException) -> bool:
    """True when the failure is the recipe's or the audit steps' (told to the user as that); False for the machine's and for a failure nobody can classify (raised as it is)."""
    if failure_kind(error) == MACHINE:
        return False
    return isinstance(error, AUDIT_FAULTS) or failure_kind(error) == RECIPE


def step_words(step: dict) -> str:
    """The audit step as the recipe holds it, in one line: the action and its parameters (PROVISIONAL words)."""
    action = step.get("action") or step.get("name") or "step"
    params = {k: v for k, v in step.items() if k not in ("id", "comment", "action", "name")}
    return action + (" " + ", ".join(f"{k}: {v}" for k, v in params.items()) if params else "")


def plots_of_place(graph: RecipeGraph, place: Optional[str], plot_ids: Iterable[str]) -> List[str]:
    """The plots built from a place (the place itself, or any place above it), in the order of `plot_ids`."""
    if not place or not graph.has_node(place):
        return []
    return [p for p in plot_ids if place == graph.plot_from(p) or place in graph.lineage_back(f"P:{p}")]


def failure_of(error: BaseException, audit_recipe: dict, graph: RecipeGraph, plot_ids: Iterable[str], fallback_place: Optional[str] = None) -> StepFailure:
    """A `StepFailure` from an error that names a step (`AuditRunError.step_id`, `.place`) or does not (then the place that was being read)."""
    step_id = getattr(error, "step_id", None)
    place = getattr(error, "place", None) or fallback_place
    found = next((s for s in all_audit_steps(audit_recipe) if s.step_id == step_id), None) if step_id else None
    # an error raised while the copy was made (`audit_places.audit_copy_for`) carries the step it concerns as data: the copy has no step then to read the words from
    words = step_words(found.step) if found else str(getattr(error, "step_words", None) or "")
    reason = str(found.step.get("comment", "")) if found else str(getattr(error, "reason", None) or "")
    plots = plots_of_place(graph, place, plot_ids)
    own_plots = [p for p in getattr(error, "plots", None) or [] if p in list(plot_ids)]
    return StepFailure(step_id, place, str(error), words, reason, own_plots or plots, getattr(error, "found_after", None))


def check_reads(reads: Iterable[Tuple[str, Optional[str], Optional[str], Callable[[], object]]], explain: Callable[[BaseException, Optional[str], Optional[str]], BaseException],
                audit_recipe: dict, graph: RecipeGraph, plot_ids: List[str], builds: Optional[Callable[[str], bool]] = None) -> List[StepFailure]:
    """Run every read `(label, node, plot, read)`; a failing one of the steps is explained by `explain(error, node, plot)` (it names the audit step that causes it) and collected, once per
    step; a failure that is not a step's is raised. The place of an unnamed failure is the place read (a plot: the place its `from:` names); when `builds(place)` (does the ORIGINAL's table of
    the place build) is given, the place named is the faulty one: the highest place of the lineage that does not build."""
    failures: List[StepFailure] = []
    seen = set()
    for _label, node, plot, read in reads:
        try:
            read()
        except Exception as error:      # noqa: BLE001 - sorted by is_step_fault: the machine's and the unknown are re-raised
            if not is_step_fault(error):
                raise
            named = explain(error, node, plot)
            place = node or (graph.plot_from(plot) if plot else None)
            item = failure_of(named, audit_recipe, graph, plot_ids, place)
            if not item.step_id and not getattr(named, "later", None):
                # a fault of the recipe, caused by no audit step: told as the recipe's, and it stops the export only when an audit step is written at the place or below it
                # (that step cannot be judged); elsewhere the export goes on and the place has its `_ERROR.txt`, as without audit steps (FROM-EXPORT-FIX, third round)
                item.recipe_fault = True
                if builds is not None and place and graph.has_node(place):
                    faulty = [n for n in [*graph.lineage_back(place), place] if graph.has_node(n) and graph.node(n).kind in ("T1", "T2", "T3", "PS") and not builds(n)]
                    if faulty:
                        place = item.place = min(faulty, key=lambda n: len(graph.lineage_back(n)))
                item.blocks = steps_judged_through(audit_recipe, graph, place)
                if not item.blocks:
                    continue
            for found in [item, *(failure_of(later, audit_recipe, graph, plot_ids, place) for later in getattr(named, "later", None) or [])]:
                key = (found.step_id, found.place) if found.step_id else (None, found.place, found.message)
                if key not in seen:
                    seen.add(key)
                    failures.append(found)
    return failures


def blocked_audit_notice(failures: List[StepFailure]) -> str:
    """Text of `EXPORT_NOT_CREATED.txt` when an audit step cannot run or cannot be judged: for each audit step the step in words, its reason, its place, the plots it concerns and the
    engine's words; for a fault of the recipe the place, the audit steps that cannot be judged because of it and where to correct it; then what to do (PROVISIONAL words)."""
    steps = [f for f in failures if not f.recipe_fault]
    faults = [f for f in failures if f.recipe_fault]
    lines = ["EXPORT NOT CREATED", ""]
    if steps:
        lines += ["An audit step cannot run on its table, so nothing was exported.", ""]
    for number, item in enumerate(steps, start=1):
        lines.append(f"Audit step {number}: {item.step_id or 'not named (see the engine words below)'}")
        if item.found_after:
            lines.append(f"  Found after step {item.found_after}: this step was judged without it, on the table as it was before that step.")
        if item.step_words:
            lines.append(f"  The step: {item.step_words}")
        if item.reason:
            lines.append(f"  The reason given for it: {item.reason}")
        lines.append(f"  The place: {item.place or 'not known'}")
        lines.append(f"  The plots it concerns: {', '.join(item.plots) if item.plots else 'none found'}")
        lines.append(f"  The engine says: {item.message}")
        lines.append("")
    if any(item.found_after for item in steps):
        lines += ["Every step above fails by itself, on its own place. A step that is marked as found after another was judged without that other step: audit steps only filter rows and drop columns,",
                  "so the table it was judged on is the table as it was before the earlier step. The steps are listed in the order they were found.", ""]
    if faults:
        lines += ["The recipe is at fault at or above a place where an audit step is written, so that step cannot be judged and nothing was exported. The audit steps are not the cause.", ""]
        for number, item in enumerate(faults, start=1):
            lines.append(f"Fault of the recipe {number}: the place {item.place or 'not known'} cannot be built")
            lines.append(f"  The audit steps that cannot be judged because of it: {', '.join(item.blocks) if item.blocks else 'none'}")
            lines.append(f"  The engine says: {item.message}")
            lines.append("")
    lines += ["What it means: the table, the plot and the recipe that the export writes would not agree, or the recipe would stop.",
              "In a scientific export that must never happen silently, so nothing was exported.", ""]
    if steps:
        lines.append("What to do: remove the step named above from the audit list (right panel), check the plots, export again.")
    if faults:
        lines.append("What to do for a fault of the recipe: correct the recipe at the place named (BLUEPRINT, Validate), then export again. Removing an audit step does not help.")
    return "\n".join(lines)
