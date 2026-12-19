"""Which plots an audit step reaches, and which place holds it: the rule behind the choice "every plot that reads this table" or "only one plot" (D-1456, D-1469, D-1475, D-1514, D-1612).

Pure: no Shiny, no table is read. The screen (`app/handlers/step_bar_handlers.py`, `app/handlers/trial_handlers.py`) asks it for the choices to offer, for the plain sentence that says where the
step will be written (shown before Try and in the panel of the trial), and for the plot the nodes of the trial are made for. The place itself is chosen by `utils.step_for_one_plot`, the one
function that HOME and the audit copy both use; this module only puts it into words and never chooses for the user: the default is every reader, and a choice is the user's.

WHAT IS OFFERED. A step written at a place reaches every plot that reads the place or is built from it (D-1475). The choice is offered only when TWO OR MORE plots are built from the place shown
and one place is shown (the step for one plot is written for one place, not for a set of places). Then the user picks `ALL` (the default, what a step at a place does) or `ONE_PREFIX + <plot id>`.
When one plot only is built from the place, nothing is offered: the step is written at the place and the sentence says so.

All words are PROVISIONAL (the owner reads them).

# @deps
# provides: function:readers_of, function:offered, function:choices, function:plot_of_choice, function:choice_problem, function:plan_for, function:reach_sentence, function:effective_choice, function:chosen_of, function:places_of_trial, function:recipe_after, function:plot_label_of, const:ALL, const:ONE_PREFIX, class:ReachPlan
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/step_for_one_plot.py (place_for_one_plot, with_place_for_one_plot, PlacePlan, NoPlaceError, ITSELF, NEW_T2, NEW_T3, NEW_PLOT_STEPS)
# consumed_by: app/handlers/step_bar_handlers.py, app/handlers/trial_handlers.py, app/modules/step_bar.py, app/tests/test_step_reach.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 3.7, 8.2, 9.3), .claude/knowledge/decision_ledger.md (D-1456, D-1469, D-1475, D-1514, D-1612, D-1613)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from utils import recipe_tiers
from utils.recipe_graph import RecipeGraph
from utils.step_for_one_plot import ITSELF, NEW_PLOT_STEPS, NEW_T2, NEW_T3, NoPlaceError, place_for_one_plot, with_place_for_one_plot

ALL = "all"                    # the default: the step is written at the place and reaches every reader
ONE_PREFIX = "plot:"           # `plot:<plot id>`: the step is meant for that plot only
CHOICE_LABEL = "This step reaches"          # PROVISIONAL
STALE_CHOICE = "The plot chosen does not read the place shown. Choose again in \"This step reaches\"."      # PROVISIONAL


@dataclass(frozen=True)
class ReachPlan:
    """What the choice means. `sentence`: one plain line that says which place will hold the step and which plots it reaches. `plot`: the plot the step is for, None for every reader. `node`: the
    node that will hold the step (the place shown, the place the plot reads, or the id of the place the audit makes); "" when no place can hold it. `problem`: why no step can be tried now
    (Try is off with this sentence), "" when it can. `made`: True when the audit makes a new place for the step."""
    sentence: str
    plot: Optional[str] = None
    node: str = ""
    problem: str = ""
    made: bool = False


def readers_of(graph: RecipeGraph, place: Optional[str]) -> List[str]:
    """The plots built from `place` (it, or a table below it): the plots a step written there reaches (D-1475), in the order of the recipe. Empty for a node the graph does not have, for a figure and for no graph (a screen with no recipe open)."""
    if not isinstance(graph, RecipeGraph) or not place or not graph.has_node(place) or graph.node(place).kind == "P":
        return []
    return list(graph.plots_reading(place))


def offered(graph: RecipeGraph, places: Sequence[str]) -> bool:
    """True when the user may choose between every reader and one plot: ONE place and two or more plots built from it."""
    return len(set(places)) == 1 and len(readers_of(graph, places[0])) >= 2


def choices(graph: RecipeGraph, place: str, plot_label: Callable[[str], str], open_plot: Optional[str] = None) -> Dict[str, str]:
    """The options of the choice, in order: every reader first (the default), then each plot built from the place (the plot open first). Keys are the values of the control."""
    readers = readers_of(graph, place)
    out: Dict[str, str] = {ALL: f"Every plot that reads this table ({len(readers)})"}
    ordered = ([open_plot] if open_plot in readers else []) + [p for p in readers if p != open_plot]
    for plot in ordered:
        out[ONE_PREFIX + plot] = f"Only {plot_label(plot)}"
    return out


def plot_of_choice(value: Any) -> Optional[str]:
    """The plot a value of the control names, None for every reader (or for anything else: a missing control, a stale value). A value is `ALL` or `ONE_PREFIX + <plot id>`."""
    if isinstance(value, str) and value.startswith(ONE_PREFIX) and len(value) > len(ONE_PREFIX):
        return value[len(ONE_PREFIX):]
    return None


def choice_problem(graph: RecipeGraph, places: Sequence[str], value: Any) -> str:
    """"" when the value of the control can be used, else one plain sentence. A plot is chosen only for one place and only among the plots built from it; a stale choice stops the step (never
    silently turned into another choice)."""
    plot = plot_of_choice(value)
    if plot is None:
        return ""
    if len(set(places)) != 1:
        return "A step for one plot only is written at one place. Choose one place in Path of the data, or choose \"" + choices_label_all() + "\"."
    if plot not in readers_of(graph, places[0]):
        return STALE_CHOICE
    return ""


def choices_label_all() -> str:
    return "Every plot that reads this table"


def _names(items: Sequence[str], name_of: Callable[[str], str]) -> str:
    return ", ".join(name_of(i) for i in items)


def plan_for(recipe: Dict[str, Any], graph: RecipeGraph, place: str, value: Any, plot_label: Callable[[str], str], place_name: Callable[[str], str]) -> ReachPlan:
    """The plain sentence and the node for the choice `value` at `place`, from the recipe as it is NOW (the audit copy with the steps applied: a plot that already has a place of its own gets its
    next step there). `graph` is the graph of the recipe the user sees (the original), for the lines of who reads the place.

    - every reader: "The step is written at <place>. It reaches N plots: ..." (the plots are listed by name, before the step is added, D-1456);
    - one plot: the place `utils.step_for_one_plot.place_for_one_plot` gives, said in words: the place the plot reads when no other plot does, else the new place the audit makes for it (a named T2 or T3
      before the plot, or the node "steps for this plot" when the plot reads a named T3 that other plots read);
    No step is moved or made by this function."""
    plot = plot_of_choice(value)
    readers = readers_of(graph, place)
    if plot is None:
        shown = place_name(place)
        if not readers:
            return ReachPlan(f"The step is written at {shown}. No plot is built from it, so no figure changes.", None, place)
        if len(readers) == 1:
            return ReachPlan(f"The step is written at {shown}. Only {plot_label(readers[0])} is built from it.", None, place)
        return ReachPlan(f"The step is written at {shown}. It reaches every plot that reads it or is built from it ({len(readers)}): {_names(readers, plot_label)}.", None, place)
    problem = choice_problem(graph, [place], value)
    if problem:
        return ReachPlan(problem, plot, "", problem)
    try:
        plan = place_for_one_plot(recipe, plot)
    except NoPlaceError as error:
        return ReachPlan(str(error), plot, "", str(error))
    name = plot_label(plot)
    others = [p for p in readers if p != plot]
    keep = f"{_names(others, plot_label)} keep their table." if others else ""
    reads = place_name(plan.reads) if graph.has_node(plan.reads) else plan.reads
    if plan.case == ITSELF:
        where = place_name(plan.node) if graph.has_node(plan.node) else plan.node
        return ReachPlan(f"Only {name}: the step is written at {where}, which only this plot reads. {keep}".strip(), plot, plan.node)
    if plan.case in (NEW_T2, NEW_T3):
        tier = "T2" if plan.case == NEW_T2 else "T3"
        return ReachPlan(f"Only {name}: other plots read {reads} too, so the audit makes a new place for it (a named {tier} that only {name} reads, id {plan.place_id}) and writes the step there. "
                         f"{name} reads that place instead of {reads}. {keep}".strip(), plot, plan.node, made=True)
    assert plan.case == NEW_PLOT_STEPS
    return ReachPlan(f"Only {name}: it reads {reads}, which other plots read too, and no empty tier is left before it. The audit makes the node \"steps for this plot\" (id {plan.place_id}) beside {reads} "
                     f"and writes the step there. {name} reads that node instead of {reads}. {keep}".strip(), plot, plan.node, made=True)


def reach_sentence(plan: ReachPlan) -> str:
    """The sentence shown under the control and in the panel of the trial: the plan's sentence (a problem is its own sentence)."""
    return plan.sentence


def effective_choice(graph: RecipeGraph, places: Sequence[str], value: Any) -> str:
    """The choice that counts: what the control reports when it is on the page (`offered`), else `ALL`. A control that left the page keeps its last value in the browser; that value must not act."""
    if offered(graph, places) and isinstance(value, str) and value:
        return value
    return ALL


def plot_label_of(raw: Dict[str, Any], plot_id: str) -> str:
    """The name of a plot as the user reads it: its `ui_label`, else its id."""
    entry = recipe_tiers.plot_entry(raw, plot_id)
    label = entry.get("ui_label") if isinstance(entry, dict) else None
    return str(label) if isinstance(label, str) and label.strip() else plot_id


def recipe_after(raw: Dict[str, Any], committed: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """The recipe with the places the audit has made for the steps of one plot that are already written (`for_plot` on a committed step): the shape the audit copy has now, with no step in it. Only
    the SHAPE matters to `plan_for` (a plot that has a place of its own gets its next step there), so no step is checked or run here and no engine plan is needed. A plot the recipe lacks is skipped."""
    out = raw
    for node in committed:
        plot = node.get("for_plot") if isinstance(node, dict) else None
        if not plot:
            continue
        try:
            out, _plan = with_place_for_one_plot(out, plot)
        except NoPlaceError:
            continue
    return out


def chosen_of(value: Any) -> List[str]:
    """The places chosen in the lineage panel as a list of node ids (the input is one text, a list, or nothing)."""
    if isinstance(value, str):
        return [value]
    return [v for v in (value or []) if isinstance(v, str)]


def places_of_trial(shown: Optional[str], chosen: Sequence[str]) -> Tuple[str, ...]:
    """The places a step would be written at: the places chosen, else the place shown (`audit_try.trial_places` checks them; this is only the shape, for the screen that asks "how many places?")."""
    picks = tuple(dict.fromkeys(c for c in chosen if c))
    return picks or ((shown,) if shown else ())
