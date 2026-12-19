"""The shown item of HOME in Audit mode: what "Show" does, what the band says, when a selection is not the table shown (slice 3a of the new Audit flow; pure code, no Shiny).

THE RULE (D-0655, D-0653, D-0654, D-0657; the owner's words are in the ledger): in Audit mode, choosing a place in "Path of the data" only STAGES it. A button shows it: "Show" on a line
of the list of the chosen places, or "Show selection" (the first place clicked). The place shown is the SHOWN ITEM: the data preview, its title, its badge, the column chooser and the filter form read
its table through `app/modules/audit_place_view.py` (the one reader), nothing else. With no item shown the preview shows the table the open plot reads (her answer 1, a: `Viewed.is_default`).
In Audit mode there are no plot tabs (slice 3b, D-0657): the plot shown IS the open plot; a click on a plot tab in Exploration only says which plot is shown by default when Audit mode is entered.

This module holds the small decisions around that, so that they can be tested without a browser:

- `request_to_show(requested, chosen, graph, lineage)`: which place a "Show" or a "Show selection" shows, or why nothing is shown (`ShowOutcome`). A stale id, the metadata, a place that cannot be chosen
  never raises: it is a plain sentence (the same refusals as `audit_place_view.viewed`).
- `others_chosen(chosen, shown_place)`: how many chosen places are not the one shown (the band says "First clicked shown, N other places not shown. Select individually to show.").
- `band_lines(...)`: the words of the band above the preview.
- `open_subtab_of(viewed)`: the open plot of Audit mode (the plot shown, "" while a table is shown), `plot_area_title(name)` and `table_shown_lines(name, plots)`: the words of the plot area; `table_shown_in_panel(place)` and `unlisted_pending_line(...)`: what the right panel needs.
- `selection_problem(chosen, shown_place)`: the refusal "Nothing was tried." after the band wording (D-0803) when the places chosen do not include the place shown (item 9 of the brief; PROVISIONAL, see the handler for where it is asked).

PROVISIONAL (the builder's words and choices; the owner reads them): every sentence below; that "Show selection" shows the first place clicked (header-strip question 4 says so; the browser keeps the
order of the clicks).

Consumed by: app/handlers/lineage_handlers.py, app/handlers/home_theater.py, app/handlers/filter_and_audit_handlers.py, app/handlers/audit_stack.py, app/tests/test_audit_shown.py. If deleted: HOME's Audit mode has no shown item.

# @deps
# provides: function:plot_kept_above, function:plot_and_table_line, function:request_to_show, function:others_chosen, function:band_lines, function:selection_problem, function:open_subtab_of, function:table_shown_in_panel, function:plot_area_title, function:table_shown_lines, class:ShowOutcome, constant:CHOOSE_FIRST
# consumes: app/modules/audit_places.py (plots_below), app/modules/audit_place_view.py (viewed, TableFacts), libs/utils/src/utils/lineage_data.py (Lineage), libs/utils/src/utils/recipe_graph.py (RecipeGraph)
# consumed_by: app/handlers/lineage_handlers.py, app/handlers/home_theater.py, app/handlers/filter_and_audit_handlers.py, app/handlers/audit_stack.py, app/tests/test_audit_shown.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0653, D-0654, D-0655, D-0657)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from app.modules.audit_places import plots_below
from app.modules.audit_place_view import AUDIT, SOURCE, TableFacts, Viewed, viewed
from app.modules.source_view import BAND_LINE
from utils.lineage_data import Lineage
from utils.recipe_tiers import PLACE_KINDS
from utils.recipe_graph import RecipeGraph

CHOOSE_FIRST = "Choose a place in Path of the data first. Nothing was shown."


@dataclass(frozen=True)
class ShowOutcome:
    """What a request to show comes to: `place` (the id to show) or None with `problem` (one plain sentence). Exactly one of them is set."""
    place: Optional[str]
    problem: str = ""


def request_to_show(requested: Optional[str], chosen: Sequence[str], graph: RecipeGraph, lineage: Lineage) -> ShowOutcome:
    """The place a request shows. `requested` is the place of the "Show" that was pressed, None for "Show selection" (the first place chosen, in the order the user clicked). A place that is
    not valid (a stale id after a change of recipe, the metadata, a table with no tier 2, a node that cannot be chosen) gives its plain reason and shows nothing: the app never picks another
    place in its stead."""
    place = requested if requested else (chosen[0] if chosen else None)
    if not place:
        return ShowOutcome(None, CHOOSE_FIRST)
    state = viewed(AUDIT, "T3", None, None, [place], graph, lineage)
    if state.refused:
        return ShowOutcome(None, state.refused[0][1])
    return ShowOutcome(place)


def others_chosen(chosen: Sequence[str], shown_place: Optional[str]) -> int:
    """How many distinct chosen places are not the one shown (they are staged, not shown)."""
    return len([c for c in dict.fromkeys(chosen) if c != shown_place])


def band_lines(name: str, facts: TableFacts, others: int = 0, from_open_plot: Optional[bool] = None, restored_steps: int = 0,
               nothing_note: str = "") -> tuple:
    """The lines of the band above the preview, first line first. `name` is the text the lineage panel writes for the place (`lineage_layout.line_text`); `facts` says original or audited and why
    (`audit_place_view.table_for`); `others`: the chosen places that are not shown; `from_open_plot`: False when the open plot is not built from what is shown (a step written there does not
    change the open figure); `restored_steps`: the number of audit steps of a restored session (the band says they are applied). A view with nothing to show gives its note."""
    lines = []
    if restored_steps > 0:
        lines.append(f"Restored session: {restored_steps} audit step{' is' if restored_steps == 1 else 's are'} applied.")
    if facts.table is None:
        lines.append(nothing_note or facts.why_original)
        if others:
            lines.append(_others_words(others))
        return tuple(lines)
    if facts.tier == SOURCE:
        # a source file opened to be seen (HOME-SOURCE-TABLE-READONLY-1, D-0842): no original/audited state, one plain sentence
        lines.append(f"Shown: {name}. {BAND_LINE}")
        if others:
            lines.append(_others_words(others))
        return tuple(lines)
    head = f"Shown: {name}. {facts.words}"
    lines.append(head)
    if facts.why_original:
        lines.append(facts.why_original)
    if facts.no_plot_reads:
        lines.append("No plot reads this table.")
    elif from_open_plot is False:
        lines.append("The open plot is not built from this table: a step written here does not change the open figure.")
    if others:
        lines.append(_others_words(others))
    return tuple(lines)


def _others_words(n: int) -> str:
    return f"First clicked shown, {n} other place{'' if n == 1 else 's'} not shown. Select individually to show."


def selection_problem(chosen: Sequence[str], shown_place: Optional[str]) -> Optional[str]:
    """None when the places chosen are consistent with the place shown (nothing chosen, or the shown place is among them); else the band wording (D-0803: "First clicked shown, N other places not shown. Select individually to show.") and "Nothing was tried.". A condition is built on the table
    shown, so a confirmation that names other places than the one shown asks the user to show them first (PROVISIONAL, the design page's recommendation (a): D-0655 point 5)."""
    chosen = [c for c in dict.fromkeys(chosen) if c]
    if not chosen or shown_place in chosen:
        return None
    return f"{_others_words(len([c for c in chosen if c != shown_place]))} Nothing was tried."



def open_subtab_of(shown: Optional[Viewed]) -> str:
    """The open plot of Audit mode, as the id of its tab ("subtab_<plot>"): the plot SHOWN (the default plot when nothing is shown). While a table is shown, or when nothing can be shown
    (`None`, the recipe cannot be read; the nothing-chosen state), no plot is open: "". Every reader of "the open plot" gets this in Audit mode (slice 3b, D-0657)."""
    if shown is None or shown.nothing_chosen or not shown.shown_plot:
        return ""
    return f"subtab_{shown.shown_plot}"


def plot_area_title(name: str) -> str:
    """The one line above the plot of Audit mode (it replaces the name the tab carried in Exploration). PROVISIONAL words."""
    return f"Plot shown: {name}"


NO_PLOT_WORDS = "No plot for this table"     # D-0808, D-0850 point 3; her words, exact


def table_shown_lines(name: str, plot_names: Sequence[str]) -> tuple:
    """The lines of the plot area while a table is shown (D-0808, D-0850): a table no plot is built from gives exactly the sentence "No plot for this table" and no list (the holder is empty by
    intention: it is not an error); a table with plots built from it names them, as information (not buttons to tick). `name` is the text the lineage panel writes for the table; `plot_names` the
    plots built from it. PROVISIONAL words, except the sentence of D-0808."""
    if not plot_names:
        return (NO_PLOT_WORDS,)
    lines = [f"No figure: {name} is a table, not the Result data (T3) of a plot."]
    n = len(plot_names)
    lines.append(f"{n} plot{'' if n == 1 else 's'} {'is' if n == 1 else 'are'} built from it: {', '.join(plot_names)}.")
    lines.append("To see a figure, choose a plot in Path of the data and press Show.")
    return tuple(lines)


def table_shown_in_panel(shown_place: Optional[str]) -> str:
    """The node of the table shown ("T1:<table>", "T2:<named T2>" or "T3:<named T3>"), or "" when a figure (a plot, `P:<plot>`) is shown or nothing is (Exploration, `audit_shown_place` None). The right panel (`audit_stack`) lists the
    steps of the TABLE then, not of a plot."""
    place = shown_place or ""
    return place if place.partition(":")[0] in PLACE_KINDS else ""


def plot_kept_above(graph: RecipeGraph, shown_place: Optional[str], held_plot: Optional[str]) -> Optional[str]:
    """The plot that stays above while a TABLE is shown (D-1423): the plot that was open (`held_plot`) when the table shown lies in its lineage (that plot is built from the table), else None
    (the plot area then says what the table's own plots are, or that there is none, as for every other choice). None when no plot is held, when a plot is shown, or when the plot is not in the
    recipe any more (a change of recipe)."""
    if not held_plot or not shown_place or shown_place.startswith("P:"):
        return None
    if not graph.has_node(f"P:{held_plot}") or not graph.has_node(shown_place):
        return None
    return held_plot if held_plot in plots_below(graph, [shown_place]) else None


def plot_and_table_line(plot_name: str, table_name: str) -> str:
    """The line that says which is which when a plot stays above and a table of its lineage is shown below (D-1423). PROVISIONAL words."""
    return f"Plot: {plot_name}. Table below: {table_name}, on the way to this plot."
