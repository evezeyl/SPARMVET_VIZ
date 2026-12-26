"""The right panel of HOME in Audit mode, per place (ledger D-0779; AUDIT-ENTRY-REDESIGN, HOME-RIGHT-PANEL-OPEN-1, HOME-PLACE-ACCORDION-1; the `from:` form, FROM-KEYWORD-FORMAT S5): the pure rules, no Shiny.

The panel shows the recipe's own steps of each PLACE on the path of the item shown (one accordion per place, as the panels of the left side) with the audit steps written at that place in another
colour, and it follows the item SHOWN in the centre (D-0779, D-0782 point a: not the set of chosen places, whose change ends a trial). A place is the tier 1 of a table, a named T2 or a named
T3 (`place_path.path_of`: a table has several named places, so "the tier 2 of a table" no longer names one). This module answers two questions the screen asks:

- which places does the item shown have (`tiers_of`): a table or place shown has the places that lead to it (the tier 1 of its table, the named T2 and named T3 on the way); a plot shown has the places
  of the path to the place its `from:` names (`place_path.plot_path`); nothing shown has none;
- what are the recipe's own steps of a place, in words (`recipe_lines`, `utils.step_words`); the steps of the open file that carry an audit
  id are not its own: `file_audit_lines` lists them as audit steps (D-1280).

An audit step is listed under its PLACE (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`): a step written above the item shown (a place the shown one is built from) is listed under its own place, and its
card says where it is written.

PROVISIONAL (the builder's words and choices; the owner reads them): the titles of the places ("Tier 1", "T2: <ui_label>", "T3: <ui_label>"), that every place is open when the panel is drawn, that a step
of a place above the shown one is listed under that place.

# @deps
# provides: function:tiers_of, function:recipe_lines, function:file_audit_lines, function:tier_title, function:place_name, function:tier_value, function:tiers_open, constant:TIER1_NAME
# consumes: libs/utils/src/utils/recipe_tiers.py (author_steps, audit_steps_of, collection_body, place_parts), libs/utils/src/utils/recipe_graph.py (RecipeGraph), app/modules/place_path.py (path_of, plot_path, place_text), libs/utils/src/utils/step_words.py (step_words), libs/utils/src/utils/recipe_uses.py (RecipeUses.step_facts)
# consumed_by: app/handlers/audit_stack.py, app/tests/test_audit_tiers.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0779)
# @end_deps
"""
from __future__ import annotations

from typing import Any, List, Optional, Tuple

from app.modules import place_path
from app.modules.sidebar_open_panels import open_panels_after_redraw
from utils import recipe_tiers
from utils.recipe_graph import RecipeGraph
from utils.recipe_uses import RecipeUses
from utils.step_words import Known, step_words

TIER1_NAME = "Tier 1"      # PROVISIONAL: the title of the tier 1 of a table; a named place is titled by its own name (`place_name`)


def tiers_of(graph: RecipeGraph, shown_table_place: str, plot_id: str) -> Tuple[Optional[str], Tuple[str, ...]]:
    """(the table the places belong to, the places to show) for the item shown, as node ids in graph order.

    `shown_table_place`: the node shown when a table or a place is shown (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`), else "". `plot_id`: the plot shown or open, else "". A place shown: the
    places that lead to it, itself last (`place_path.path_of`). A plot: the places on its path to the place its `from:` names (`place_path.plot_path`). Nothing shown: no table and no place. A node the graph
    does not have (a stale id after a change of recipe) shows nothing, never another place."""
    if shown_table_place:
        if not graph.has_node(shown_table_place):
            return None, ()
        return graph.node(shown_table_place).table, tuple(place_path.path_of(graph, shown_table_place))
    if plot_id and graph.has_node(f"P:{plot_id}"):
        return graph.plot_table(plot_id), tuple(place_path.plot_path(graph, plot_id))
    return None, ()


def place_name(graph: RecipeGraph, raw: Any, place: str) -> str:
    """The name of a place in the right panel: "Tier 1" for the tier 1 of a table, "T2: <ui_label>" or "T3: <ui_label>" for a named place (`place_path.place_text`)."""
    return TIER1_NAME if graph.node(place).kind == "T1" else place_path.place_text(graph, raw, place)


def tier_title(name: str, recipe_count: int, audit_count: int) -> str:
    """The title of one accordion: "Tier 1 (3 recipe steps, 1 audit step)" or "T2: One row per sample (1 recipe step, 0 audit steps)". PROVISIONAL words."""
    def many(n: int, one: str, plural: str) -> str:
        return f"{n} {one if n == 1 else plural}"
    return f"{name} ({many(recipe_count, 'recipe step', 'recipe steps')}, {many(audit_count, 'audit step', 'audit steps')})"


def _own_and_audit(raw: dict, place: str) -> Tuple[list, list]:
    """(the recipe's own steps, the audit steps) of one place, from the recipe (`recipe_tiers`); empty for a place the recipe does not have."""
    kind, _, name = place.partition(":")
    if kind == "T1":
        body = recipe_tiers.collection_body(raw, name)
        return recipe_tiers.author_steps(body, "tier1"), recipe_tiers.audit_steps_of(body, "tier1")
    if kind in recipe_tiers.NAMED_KINDS:
        return recipe_tiers.place_parts(raw, name)
    return [], []


def _facts_of(raw: dict, place: str) -> Tuple[Optional[Known], Optional[Known]]:
    """(the columns before each of the recipe's own steps, before each audit step) of one place, in the order of `_own_and_audit`; None where the recipe cannot be followed."""
    uses = RecipeUses(raw, ())
    if uses.graph is None or not uses.graph.has_node(place):
        return (), ()
    pairs = list(zip(uses.graph.node(place).steps, uses.step_facts(place)))
    return (tuple(k for s, k in pairs if not recipe_tiers.is_audit_step(s)), tuple(k for s, k in pairs if recipe_tiers.is_audit_step(s)))


def _lines(steps: list, facts: tuple) -> List[str]:
    known = facts if len(facts) == len(steps) else (None,) * len(steps)
    return [step_words(s, k) for s, k in zip(steps, known)]


def recipe_lines(raw: dict, place: str) -> List[str]:
    """The recipe's own steps of one place of the item shown, one line each in words (`utils.step_words`); empty when there is none (a place the recipe does not have, or one with no step of its own).

    The recipe's own steps are the steps WITHOUT an audit id (D-1280): an audit step is a plain step of the same list that carries one (`recipe_tiers.is_audit_step`), so the two are told apart by
    the id, never by the list they are in."""
    return _lines(_own_and_audit(raw, place)[0], _facts_of(raw, place)[0])


def file_audit_lines(raw: dict, place: str) -> List[str]:
    """The audit steps that the OPEN recipe file itself holds in this place (a recipe the export wrote, D-0977), one line each, with the reason: they are audit steps and are shown as such, never as the
    recipe's own. The audit steps written in this session are not here: they are the cards (`audit_pipeline`, the copy HOME builds from the open original)."""
    steps = _own_and_audit(raw, place)[1]
    lines = []
    for step, line in zip(steps, _lines(steps, _facts_of(raw, place)[1])):
        reason = str(step.get("comment") or "").strip()
        lines.append(line + (f" (reason: {reason})" if reason else ""))
    return lines


def tier_value(place: str) -> str:
    """The value of the accordion panel of a place (its id on the page): the node id with the colon made an underscore (`T2:one_row` is `audit_tier_T2_one_row`; ids hold no colon, so two places never give one value)."""
    return "audit_tier_" + place.replace(":", "_")


def tiers_open(shown: Tuple[str, ...], previous_existing: Optional[List[str]], user_open: Optional[List[str]]) -> List[str]:
    """The place panels (`shown`: node ids) to draw OPEN when the right panel is drawn again (D-0502 for the left panel, the same rule): a place that was there at the last draw keeps what the user did with it (folded stays
    folded); a tier that is new (another item shown has another set of tiers, or the first draw) opens. `previous_existing` is the panels of the last draw (None at the first), `user_open` the panels the
    page says are open (None when it has not said yet). PROVISIONAL (D-0779 says one accordion per tier; it does not say which are open)."""
    existing = [tier_value(t) for t in shown]
    return open_panels_after_redraw(existing, existing, previous_existing, user_open)
