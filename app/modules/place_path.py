"""The places of a plot and HOME's data choice, in the `from:` form (FROM-KEYWORD-FORMAT S5; study `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections A.5, 7.1, 9.1).

Pure: no Shiny, no file, no engine. It reads the recipe graph (`utils.recipe_graph`) and the recipe's own names and answers, for the readers of HOME:

- `plot_path`: the places a plot reads, from the tier 1 of its table up to the node its `from:` names (the places on its path, D-1461);
- `choices`: HOME's data choice for an open plot: Source, T1, `T2: <ui_label>` for each named T2 on the path, `T3: <ui_label>` for each named T3 on the path, the id on hover
  (D-1461, D-1471). A plot STARTS on its T3 (259.5a): the named T3 its `from:` names, or a T3 that is equal to the named T2 or the table it names (the value `T3`);
- `table_choices`: the choice while a table of the tables list is picked and no plot is open: Source, T1 and every named place of that table (PROVISIONAL);
- `resolve`: the graph node a choice stands for (None for Source and for a stale value).

`T3:` is a named T3, never a plot (study 7.1). The node of a figure is `P:<plot id>`.

The values of the data choice (PROVISIONAL names): `SRC`, `T1`, `T2:<named T2 id>`, `T3:<named T3 id>` and `T3` (the T3 that equals the place the plot reads: it has no id of its own).

Consumed by: app/handlers/home_theater.py, app/modules/audit_place_view.py, app/modules/tables_list.py, app/tests/test_place_path.py.

# @deps
# provides: function:plot_path, function:path_of, function:choices, function:table_choices, function:start_choice, function:resolve, function:place_text, function:place_text_with_table, function:plot_place, function:is_choice, class:Choice, constant:SRC, constant:T1, constant:T3_EQUAL
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/display_names.py (shown_names, shown_name)
# consumed_by: app/handlers/home_theater.py, app/modules/audit_place_view.py, app/modules/tables_list.py, app/tests/test_place_path.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md sections 7.1, 9.1
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from utils import display_names, recipe_tiers
from utils.step_for_one_plot import made_by_the_audit_for
from utils.recipe_graph import RecipeGraph

SRC = "SRC"
T1 = "T1"
T3_EQUAL = "T3"   # the T3 of a plot that reads a table or a named T2: it equals that place and has no id of its own

TIERS = recipe_tiers.PLACE_KINDS      # T1, T2, T3 and PS (the place "steps for this plot")
STEP_KINDS = ("T3", recipe_tiers.PLOT_STEPS)      # the kinds of node a plot may read last: a named T3 or the place "steps for this plot"


@dataclass(frozen=True)
class Choice:
    """One entry of the data choice. value: what `data_view` holds. tier: `SRC`, `T1`, `T2` or `T3`. text: what the entry says ("T2: One row per sample"). hover: the id of the place (the
    graph node id), or the table id for T1, or "" for Source. node: the graph node the entry shows (None for Source). equals: for the entry `T3` of a plot that reads a table or a
    named T2, the node the T3 equals; "" for every other entry."""
    value: str
    tier: str
    text: str
    hover: str
    node: Optional[str]
    equals: str = ""


def is_choice(value: Any) -> bool:
    """True when `value` has the form of a value of the data choice (it may still name a place the recipe does not have: `resolve` says)."""
    if not isinstance(value, str):
        return False
    return value in (SRC, T1, T3_EQUAL) or (value.partition(":")[0] in recipe_tiers.NAMED_KINDS and len(value.partition(":")[2]) > 0)


def path_of(graph: RecipeGraph, node_id: str) -> List[str]:
    """The places of the table a node belongs to that lead to it, in graph order, the node last: the tier 1 of its table, the named T2 and the named T3 on the way. A joined table's
    tier 1 stands for the join; the tables it reads are not on the path (the place of another table is not a place of this table). A figure (`P:`) gives the path of the node it reads."""
    node = graph.node(node_id)
    if node.kind == "P":
        node_id = graph.parents(node_id)[0]
        node = graph.node(node_id)
    if node.kind == "DS":
        return [node_id]
    back = [n for n in graph.lineage_back(node_id) if graph.node(n).kind in TIERS and graph.node(n).table == node.table]
    return back + [node_id]


def plot_place(graph: RecipeGraph, plot_id: str) -> str:
    """The node a plot reads (its `from:`): `T1:<table>`, `T2:<named T2>` or `T3:<named T3>`."""
    return graph.plot_from(plot_id)


def plot_path(graph: RecipeGraph, plot_id: str) -> List[str]:
    """The places on the path of a plot, from the tier 1 of its table to the node its `from:` names."""
    return path_of(graph, plot_place(graph, plot_id))


def place_text(graph: RecipeGraph, raw: Any, node_id: str) -> str:
    """How the data choice and the lineage name a place: `T1` for a tier 1 (the table is named by the place around it), `T2: <ui_label>` or `T3: <ui_label>` for a named place. The
    `ui_label` is required on a named place (D-1451); a place the recipe writes without one is shown by its id, never by an invented name."""
    node = graph.node(node_id)
    if node.kind == recipe_tiers.PLOT_STEPS:
        made = made_by_the_audit_for(raw, node.name)
        return f"T3: steps for this plot ({made.plot_id if made else node.name})"      # PROVISIONAL words: the plot's name tells two such places apart
    if node.kind in ("T2", "T3"):
        label = str(graph.place_entry(node_id).get("ui_label") or "").strip() or node.name
        return f"{node.kind}: {label}"
    if node.kind == "T1":
        return "T1"
    return node_id


def place_text_with_table(graph: RecipeGraph, raw: Any, node_id: str) -> str:
    """A place named where no table is around it (a tag beside an audit step, the badge of a plot): `place_text`, and for a tier 1 `T1: <shown name of the table>` (the bare `T1` of the data
    choice names no table). A node the recipe does not have is named by its id, never by another place. PROVISIONAL words for the tier 1 form."""
    if not graph.has_node(node_id):
        return node_id
    node = graph.node(node_id)
    if node.kind == "T1":
        return f"T1: {_table_text(raw, node.name)}"
    return place_text(graph, raw, node_id)


def _table_text(raw: Any, table: str) -> str:
    return display_names.shown_name(display_names.shown_names(raw), display_names.TABLE, table)


def _choice_of(graph: RecipeGraph, raw: Any, node_id: str) -> Choice:
    node = graph.node(node_id)
    if node.kind == "T1":
        return Choice(T1, "T1", "T1", node.name, node_id)
    return Choice(f"{node.kind}:{node.name}", node.kind, place_text(graph, raw, node_id), node_id, node_id)


def _source() -> Choice:
    return Choice(SRC, "SRC", "Source", "", None)


def start_choice(graph: RecipeGraph, plot_id: str) -> str:
    """The value the data choice starts on when a plot is open (259.5a: the T3, the data the plot uses): `T3:<id>` when the plot's `from:` names a named T3, else `T3` (a T3 that equals
    the named T2 or the table the plot names). KeyError for a plot the recipe does not have."""
    node = graph.node(plot_place(graph, plot_id))
    return f"{node.kind}:{node.name}" if node.kind in STEP_KINDS else T3_EQUAL


def choices(graph: RecipeGraph, raw: Any, plot_id: str) -> List[Choice]:
    """HOME's data choice for the open plot, in order: Source, T1, the named T2 and named T3 on the path of the plot (`T2: <ui_label>`, `T3: <ui_label>`, the id on hover, D-1461), and,
    when the plot reads a table or a named T2, the entry `T3` that equals that place (it says which: `T3 = T1` or `T3 = T2: <ui_label>`). The places of another plot of the same table that are
    not on this plot's path are not offered (a place that no part of this plot reads is not the data of this plot)."""
    path = plot_path(graph, plot_id)
    out = [_source()]
    out += [_choice_of(graph, raw, n) for n in path]
    read = path[-1]
    if graph.node(read).kind not in STEP_KINDS:
        equal = place_text(graph, raw, read) if graph.node(read).kind == "T2" else "T1"
        out.append(Choice(T3_EQUAL, "T3", f"T3 = {equal}", read, read, equals=read))
    return out


def table_choices(graph: RecipeGraph, raw: Any, table: str) -> List[Choice]:
    """The data choice while a table of the tables list is picked (no plot is open): Source, T1 and every named T2 and named T3 of that table, in graph order (PROVISIONAL: the places of
    the table are listed so that each can be looked at; none of them is a "T3 of the table"; a table is not a plot). The metadata has only Source and T1."""
    out = [_source(), _choice_of(graph, raw, f"T1:{table}")]
    for node_id in graph.nodes():
        node = graph.node(node_id)
        if node.kind in recipe_tiers.NAMED_KINDS and node.table == table:
            out.append(_choice_of(graph, raw, node_id))
    return out


def fallback_of_table(entries: List[Choice], carried: str) -> str:
    """The value the data choice takes when a table is picked and does not offer the value carried over (`entries`: `table_choices` of that table). A carried T3 ("T3", a named T3 or the steps
    of one plot, which HOME reads as T3) goes to the table's own named T3 when it has exactly one, else to its named T2 when it has exactly one, else to T1 (D-1699). Every other value goes to T1."""
    if carried == T3_EQUAL or str(carried).startswith(tuple(f"{kind}:" for kind in STEP_KINDS)):
        for tier in ("T3", "T2"):
            own = [c.value for c in entries if c.tier == tier]
            if len(own) == 1:
                return own[0]
    return T1


def resolve(graph: RecipeGraph, plot_id: Optional[str], table: Optional[str], value: str) -> Optional[str]:
    """The graph node a value of the data choice stands for, or None for Source and for a stale value (a place another recipe had, a place not on the path of the plot). With a plot open the
    path of the plot decides; with only a table (`plot_id` None) the places of that table do. `T3` is the node the plot reads (the T3 equals it)."""
    if value == SRC or not is_choice(value):
        return None
    if plot_id is not None and graph.has_node(f"P:{plot_id}"):
        path = plot_path(graph, plot_id)
        own_table = graph.plot_table(plot_id)
    elif table is not None and graph.has_node(f"T1:{table}"):
        path = [n for n in graph.nodes() if graph.node(n).kind in TIERS and graph.node(n).table == table]
        own_table = table
    else:
        return None
    if value == T1:
        return f"T1:{own_table}"
    if value == T3_EQUAL:
        return path[-1] if plot_id is not None and graph.node(path[-1]).kind not in STEP_KINDS else None
    return value if value in path else None
