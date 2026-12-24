"""The "Tables" section of HOME's left panel: which tables are listed, which one is marked, and what a pick means (D-1397 to D-1400; pure code, no Shiny).

THE RULES (decided; read the ledger):
- D-1397: the section lists EVERY table of the recipe, tables only (no plot). A table that no plot reads shows the empty plot area "No plot for this table" with its data below, and T3 is greyed.
- D-1398: a click on a plot tab shows that plot's own table and the list marks it; a table picked from the list does not stay under another plot.
- D-1399: the metadata is in the list. D-1400: it stays not viewable in Audit mode for now (the section is for Exploration; Audit mode reaches tables through "Path of the data").
- D-0327: viewing is exploration: it changes no plot, no stored table and nothing of the export.

THE PICK. `pick` is None while the screen follows the open plot (the table the plot reads is shown, as before this section existed) and a table id after the user chose a table that is not the one the open
plot reads. Choosing the table the open plot reads is following (pick None), so there is one way to say it.

FOLLOW-UP (D-1410, D-1413 to D-1416, D-1420): with a table picked the plot area draws NO plot: it lists the plots built from the table (its whole lineage, also after joins) as buttons, a click opens the plot's tab
with its own table, and with none it says "No plot for this table". A click on the tab of the open plot ends the pick. T3 is not greyed: a table has a T3 only where steps are written there, and
none can be written yet, so the table shown is the table itself (`exploration_view`). The Source choice names the source tables that feed the picked table (D-1414). The words below are PROVISIONAL.

# @deps
# provides: class:TableEntry, function:tables_listed, function:marked_table, function:pick_from_choice, function:valid_pick, function:no_plot_reads, function:exploration_view, constant:NO_PLOT_WORDS, function:plots_of_table, function:plot_buttons, constant:PICK_PLOTS_WORDS
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/display_names.py (shown_names, shown_name)
# consumed_by: app/handlers/home_theater.py, app/tests/test_tables_list.py
# doc: .claude/design/spaces/HOME.md (the Tables section), .claude/knowledge/decision_ledger.md (D-1397, D-1398, D-1399, D-1400)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence, Tuple

from utils import display_names
from utils.recipe_graph import RecipeGraph

NO_PLOT_WORDS = "No plot for this table"     # D-0808, D-0867: her words, exact
METADATA_LABEL = "Metadata"                   # PROVISIONAL words
PICK_PLOTS_WORDS = "Plots built from this table (click one to open it):"               # PROVISIONAL words
AUDIT_NOTE = "In Audit mode a table is chosen in Path of the data."                    # PROVISIONAL words


@dataclass(frozen=True)
class TableEntry:
    """One line of the list. id: the table id of the recipe. label: the name shown. is_metadata: the metadata table. plots: the ids of the plots that read it (directly or through a join), in recipe order."""
    id: str
    label: str
    is_metadata: bool
    plots: Tuple[str, ...]

    @property
    def read_words(self) -> str:
        """One plain line: who reads the table (PROVISIONAL words)."""
        return ("read by " + ", ".join(self.plots)) if self.plots else "no plot reads it"


def tables_listed(graph: RecipeGraph, raw: Any) -> list:
    """Every table of the recipe (the data tables, the additional tables, the joins and the metadata), in graph order, each with its shown name and the plots that read it."""
    names = display_names.shown_names(raw)
    out = []
    for table in graph.collections():
        node_id = f"T1:{table}"
        meta = graph.is_metadata_node(node_id)
        label = METADATA_LABEL if meta else display_names.shown_name(names, display_names.TABLE, table)
        out.append(TableEntry(table, label, meta, tuple(graph.plots_reading(node_id))))
    return out


def valid_pick(pick: Optional[str], graph: RecipeGraph) -> Optional[str]:
    """`pick` when it is a table of this recipe, else None (a pick that no longer exists after a change of recipe falls back to following the open plot)."""
    return pick if pick and pick in graph.collections() else None


def marked_table(pick: Optional[str], open_plot_target: Optional[str]) -> Optional[str]:
    """The table the list marks: the pick, else the table the open plot reads (None when neither exists)."""
    return pick or open_plot_target


def mark_to_send(marked: Optional[str], shown: Optional[str]) -> Optional[str]:
    """The table the app must tell the page to mark: `marked` when the page does not already show it, else None. Shiny sends a `change` for an update of a radio, so an update that repeats what the
    page shows is reported back as a choice of the user; one that arrives after a newer click puts the click back (FLAKY-TABLES-SECTION)."""
    return marked if marked and marked != shown else None


def pick_from_choice(choice: Optional[str], open_plot_target: Optional[str], tables: Sequence[str]) -> Optional[str]:
    """What the user's click means for the pick: None (follow the open plot) for an empty choice, a table that is not listed, or the table the open plot reads; else the table."""
    if not choice or choice not in tables or choice == open_plot_target:
        return None
    return choice


def no_plot_reads(graph: RecipeGraph, table: str) -> bool:
    """True when no plot reads `table`, directly or through a join (the plot area then gives the empty holder)."""
    return not graph.plots_reading(f"T1:{table}")


def plots_of_table(graph: RecipeGraph, table: str) -> Tuple[str, ...]:
    """The plots built from `table`, directly or through a join, in recipe order (D-1416). Empty when no plot reads it."""
    return tuple(graph.plots_reading(f"T1:{table}"))


def plot_buttons(raw: Any, plots: Sequence[str]) -> list:
    """For each plot of `plots`: (plot id, group id, the name of the plot tab), in the order given. The group id is the key in `analysis_groups`; a plot that is in no group is left out (it has no tab to open)."""
    out = []
    groups = (raw or {}).get("analysis_groups", {}) or {}
    for plot in plots:
        for group_id, spec in groups.items():
            entry = ((spec or {}).get("plots") or {}).get(plot)
            if entry is not None:
                out.append((plot, group_id, (entry or {}).get("ui_label") or plot))
                break
    return out


def exploration_view(view: str, offered: Optional[Iterable[str]], fallback: str = "T1") -> str:
    """The data choice in force in Exploration: the user's choice when what is shown offers it, else `fallback` (what the radio shows then: `place_path.fallback_of_table` of a picked table, D-1699; the start choice of an open plot).
    `offered` is the values of the choices of what is shown (`place_path.table_choices` of the picked table, `place_path.choices` of the open plot); None when nothing is shown, and the choice
    is left as it is. THE one rule: the radio, the rows, the label and the filters all read this value, so they cannot differ (a picked table, an open plot, a change of plot or recipe, a return to HOME)."""
    return fallback if offered is not None and view not in set(offered) else view
