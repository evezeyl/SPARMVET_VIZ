"""The "Tables" section of HOME's left panel: which tables are listed, which one is marked, and what a pick means (D-1397 to D-1400; pure code, no Shiny).

THE RULES (decided; read the ledger):
- D-1397: the section lists EVERY table of the recipe, tables only (no plot). A table that no plot reads shows the empty plot area "No plot for this table" with its data below, and T3 is greyed.
- D-1398: a click on a plot tab shows that plot's own table and the list marks it; a table picked from the list does not stay under another plot.
- D-1399: the metadata is in the list. D-1400: it stays not viewable in Audit mode for now (the section is for Exploration; Audit mode reaches tables through "Path of the data").
- D-0327: viewing is exploration: it changes no plot, no stored table and nothing of the export.

THE PICK. `pick` is None while the screen follows the open plot (the table the plot reads is shown, as before this section existed) and a table id after the user chose a table that is not the one the open
plot reads. Choosing the table the open plot reads is following (pick None), so there is one way to say it.

PROVISIONAL (the builder's closest reading of the decisions; Eve confirms): with a table picked, the data choice T3 is greyed and a T3 that was chosen reads as T2 (T3 is the Result data of a plot; a table has
no plot of its own); the Source choice then names the source tables that feed the picked table; a picked table that some plot reads (directly or through a join) keeps the open plot in the plot area (only an
unread table gives the empty holder, because "No plot for this table" would be false otherwise); the words below.

# @deps
# provides: class:TableEntry, function:tables_listed, function:marked_table, function:pick_from_choice, function:valid_pick, function:no_plot_reads, function:exploration_view, constant:NO_PLOT_WORDS, constant:T3_OFF_WORDS
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/display_names.py (shown_names, shown_name)
# consumed_by: app/handlers/home_theater.py, app/tests/test_tables_list.py
# doc: .claude/design/spaces/HOME.md (the Tables section), .claude/knowledge/decision_ledger.md (D-1397, D-1398, D-1399, D-1400)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

from utils import display_names
from utils.recipe_graph import RecipeGraph

NO_PLOT_WORDS = "No plot for this table"     # D-0808, D-0867: her words, exact
METADATA_LABEL = "Metadata"                   # PROVISIONAL words
T3_OFF_WORDS = "T3 is the Result data of a plot: a table of the list has none."      # PROVISIONAL words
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


def pick_from_choice(choice: Optional[str], open_plot_target: Optional[str], tables: Sequence[str]) -> Optional[str]:
    """What the user's click means for the pick: None (follow the open plot) for an empty choice, a table that is not listed, or the table the open plot reads; else the table."""
    if not choice or choice not in tables or choice == open_plot_target:
        return None
    return choice


def no_plot_reads(graph: RecipeGraph, table: str) -> bool:
    """True when no plot reads `table`, directly or through a join (the plot area then gives the empty holder)."""
    return not graph.plots_reading(f"T1:{table}")


def exploration_view(view: str, picked: bool) -> str:
    """The data choice the readers use in Exploration: the user's choice, except that T3 reads as T2 while a table is picked (a table has no Result data of its own)."""
    return "T2" if picked and view == "T3" else view
