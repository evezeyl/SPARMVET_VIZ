"""@deps
provides: function:engine_record, function:failed_plot_record, constant:NOT_RUN
consumes: libs/utils/src/utils/engines.py (tier_engine, place_engine, effective_engine, engine_versions: the functions the run chooses with), libs/utils/src/utils/recipe_graph.py (build_graph: the one reader of which places a plot reads), libs/utils/src/utils/recipe_tiers.py (NAMED_KINDS, collection_body)
consumed_by: app/handlers/export_handlers.py, app/tests/test_engine_record.py
doc: .claude/knowledge/decision_ledger.md (D-0248, D-0258, D-0219), .claude/design/export_specification.md
@end_deps

The `engines` part of `effective_run.yaml` (D-0248), headless, no Shiny.

The Publication export carries no recipe, so this record is the only place the engine of an export is written. It holds:
- `recipe_default`: the `data_engine` and `plot_engine` the recipe writes at its top (None when it writes none: no default is invented);
- `tables`: every table and join the plots of the export read (found in the graph of the recipe: everything a plot reads, directly or below), with the engine of its tier 1 and,
  under `places`, the engine of every named place (T2, T3, or the place "steps for this plot") that lies on the way from the table to a plot, by the id the recipe writes the place
  with; a place with no steps ran nothing and is recorded as `NOT_RUN`;
- `plots`: per plot the engine it was drawn with, whether it was drawn, the theme as it was applied (or why none is recorded). A plot holds no steps (D-1456, D-1612);
- `library_versions`: per engine that appears, the installed versions of the libraries behind it, read when the record is made.

One source: the engine of a tier is `utils.engines.tier_engine`, the function `DataOrchestrator` chooses the entry with; the engine
of a plot and its theme come from `PlotEngines.record_of`, taken from the plot that was drawn; this module reads the graph of the recipe
for nothing else than which tables and places the plots read.
"""
from typing import Any, Dict, Iterable, Tuple

from utils import engines
from utils.recipe_graph import build_graph
from utils import recipe_tiers
from utils.recipe_tiers import NAMED_KINDS, collection_body

# What a named place with no steps is recorded as: nothing ran, the place equals the one it reads.
NOT_RUN = "none (no steps: the place equals the one it reads)"


def failed_plot_record(raw: dict, entry: Any, exc: BaseException) -> dict:
    """The record of a plot that was not drawn: its engine as the dispatcher reads it (the entry's own, else the recipe's, as
    written, also when the app has no library for it), no theme, and the first line of the reason."""
    first = (str(exc).strip().splitlines() or [type(exc).__name__])[0]
    return {"plot_engine": engines.effective_engine("plot_engine", entry, raw), "drawn": False, "theme": None, "not_drawn_because": first}


def _place_record(raw: dict, graph: Any, node_id: str) -> dict:
    """One named place: its kind, the id of the place it reads, and the engine that ran it (`utils.engines.place_engine`, the one the build chooses with)."""
    node = graph.node(node_id)
    place = graph.place_entry(node_id)
    return {"kind": node.kind, "reads": place.get("from"), "engine": engines.place_engine(raw, place) if recipe_tiers.step_list({"place": place}, "place") else NOT_RUN}


def engine_record(raw: dict, plots: Iterable[Tuple[str, Any]], drawn: Dict[str, dict]) -> dict:
    """The `engines` record of one export.

    `raw` is the resolved recipe, `plots` the (plot id, plot entry) of the export in scope, `drawn` the record of each plot that was
    attempted (`PlotEngines.record_of` for a plot that was drawn, `failed_plot_record` for one that was not). A plot of the scope
    that is in no record is shown as not drawn: nothing is left out silently (D-0050).
    """
    plots = list(plots)
    graph = build_graph(raw)
    tables: Dict[str, dict] = {}
    for plot_id, entry in plots:
        if not isinstance(entry, dict) or not graph.has_node(f"P:{plot_id}"):
            continue          # a plot with no `from:` reads no table
        for node_id in graph.lineage_back(f"P:{plot_id}"):
            node = graph.node(node_id)
            if node.kind == "T1":
                body = collection_body(raw, node.name)
                if body is not None and node.name not in tables:
                    kind = "join" if isinstance(raw.get("joins"), dict) and node.name in raw["joins"] else "table"
                    tables[node.name] = {"kind": kind, "tier1": engines.tier_engine(raw, body, "tier1")}
            elif node.kind in NAMED_KINDS:
                table = tables.setdefault(node.table, {"kind": "join" if isinstance(raw.get("joins"), dict) and node.table in raw["joins"] else "table",
                                                       "tier1": engines.tier_engine(raw, collection_body(raw, node.table), "tier1")})
                table.setdefault("places", {})[node.name] = _place_record(raw, graph, node_id)

    plot_records: Dict[str, dict] = {}
    for plot_id, entry in plots:
        plot_records[plot_id] = dict(drawn.get(plot_id) or {
            "plot_engine": engines.effective_engine("plot_engine", entry, raw), "drawn": False, "theme": None,
            "not_drawn_because": "it was not attempted in this export"})

    used = []
    for record in tables.values():
        used.append(record["tier1"])
        used += [place["engine"] for place in record.get("places", {}).values() if place["engine"] != NOT_RUN]
    used += [record["plot_engine"] for record in plot_records.values()]
    versions: Dict[str, Any] = {}
    for engine in used:
        found = engines.engine_versions(engine) if isinstance(engine, str) else None
        if found is not None:
            versions[engine] = found

    return {
        "recipe_default": {"data_engine": raw.get("data_engine"), "plot_engine": raw.get("plot_engine")},
        "tables": tables,
        "plots": plot_records,
        "library_versions": versions,
    }
