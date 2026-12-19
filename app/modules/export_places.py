"""The places an export writes as table files, and the one reader of their tables (slice S6 of the `from:` change; D-1503 to D-1507, D-1516, answer 265).

A recipe is a graph of places (`T1:<table>`, `T2:<id>`, `T3:<id>`) and plots that read them. The export writes, in the folder of each table:

- `T1.tsv`: always, for every table of the recipe (also for a table no plot reads);
- `T2_<id>.tsv`, `T3_<id>.tsv`: one for every named place that HAS STEPS. A named place with no steps equals the place before it: it has no file, and a plot that reads it
  is told the file of the place it equals (`file_node`);
- the same names with `_audited` for the table with the audit steps applied, in an export made in Audit mode, for every place that an audit step reaches (the place of the step and
  every place below it) and has a file of its own, and for a place the audit made;
- `_ERROR.txt` in place of `.tsv` when a table could not be written.

A plot reads exactly one place (its `from:`). The table of a plot is the table its place gives: the file the export names for the plot is the file of that place, and
`PlaceReader.plot` reads it with `DataOrchestrator.materialize_plot_table`, the one reader HOME's plot uses (D-1425, D-1426), so a plot equals its table.

Pure helpers over the recipe dictionary and the graph; `PlaceReader` is the only part that reads data (through the orchestrator). No Shiny.

PROVISIONAL (no decision gives them): the README and report words that use these names; the dictionary shape of `PlaceFile`.

# @deps
# provides: class:PlaceFile, class:PlaceReader, class:WrittenFile, function:write_table_files, function:table_file_of_plot, function:places_with_files, function:file_node, function:plot_place, function:audited_nodes, function:tables_of_recipe, function:plot_table_of, function:place_file_member
# consumes: app/modules/export_names.py (place_file_name), libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/recipe_tiers.py (is_audit_step), app/modules/orchestrator.py (materialize_*), app/shared/build.py (tier1_path_for)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_export_places.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (section 8.1), .claude/knowledge/decision_ledger.md (D-1503 to D-1507, D-1516)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Set, Tuple

import polars as pl

from app.modules.export_names import place_file_name
from app.shared.build import tier1_path_for
from utils.recipe_graph import RecipeGraph, build_graph
from utils.recipe_tiers import is_audit_step


@dataclass(frozen=True)
class PlaceFile:
    """One place that has a file in the folder of its table: the node id, the table, the id of the named place (None for a T1), its `ui_label` and `why`."""
    node: str
    kind: str
    table: str
    place_id: Optional[str]
    ui_label: str
    why: str

    def member(self, *, audited: bool = False, error: bool = False) -> str:
        """The file name in the folder of the table."""
        return place_file_name(self.kind, self.table, self.place_id, audited=audited, error=error)


def _has_steps(graph: RecipeGraph, node_id: str) -> bool:
    return bool(graph.node(node_id).steps)


def _is_named(graph: RecipeGraph, node_id: str) -> bool:
    return graph.node(node_id).kind in ("T2", "T3")


def tables_of_recipe(graph: RecipeGraph) -> List[str]:
    """The ids of the tables of the recipe (every `T1:` node), in graph order: the sources, the metadata and the joins."""
    return [graph.node(n).name for n in graph.nodes() if graph.node(n).kind == "T1"]


def place_file_of(graph: RecipeGraph, node_id: str) -> PlaceFile:
    node = graph.node(node_id)
    if node.kind == "T1":
        return PlaceFile(node_id, "T1", node.table or node.name, None, _label(graph, node), "")
    entry = graph.place_entry(node_id)
    return PlaceFile(node_id, node.kind, node.table or "", node.name, str(entry.get("ui_label") or node.name), str(entry.get("why") or ""))


def _label(graph: RecipeGraph, node) -> str:
    """The label of a table: the `ui_label` of its body, else its id."""
    body = graph._bodies.get(node.name)          # noqa: SLF001 - the one place that holds the body of a table
    label = body.get("ui_label") if isinstance(body, dict) else None
    return str(label or node.name)


def places_with_files(graph: RecipeGraph) -> List[PlaceFile]:
    """Every place that has a file in the original export: every T1, and every named T2 and T3 with steps, in graph order (a table, then its named places)."""
    found: List[PlaceFile] = []
    for node_id in graph.nodes():
        node = graph.node(node_id)
        if node.kind == "T1" or (node.kind in ("T2", "T3") and _has_steps(graph, node_id)):
            found.append(place_file_of(graph, node_id))
    return found


def file_node(graph: RecipeGraph, node_id: str, has_file: Optional[Callable[[str], bool]] = None) -> str:
    """The place whose file holds the table of `node_id`: the place itself when it has a file, else the place it equals (a named T3 with no steps equals its named T2, a named
    T2 with no steps equals its table's tier 1), followed until a place with a file. `has_file` defaults to "T1, or steps"."""
    has_file = has_file or (lambda n: graph.node(n).kind == "T1" or _has_steps(graph, n))
    current = node_id
    for _ in range(len(graph.nodes()) + 1):
        if has_file(current):
            return current
        parents = graph.parents(current)
        if not parents:
            return current
        current = parents[0]
    return current


def plot_place(graph: RecipeGraph, plot_id: str) -> str:
    """The node a plot reads (its `from:`)."""
    return graph.plot_from(plot_id)


def plot_table_of(graph: RecipeGraph, plot_id: str) -> str:
    """The table whose folder holds the plot: the table of the place the plot reads."""
    return graph.plot_table(plot_id)


def audited_nodes(audit_graph: RecipeGraph) -> Set[str]:
    """The places the audit changes and that have a file in an audited export: every place that holds an audit step, and every place below it, that is a T1 or has steps (a named
    place the audit made holds only audit steps). Empty when the recipe holds no audit step."""
    sources = [n for n in audit_graph.places() if any(is_audit_step(s) for s in audit_graph.node(n).steps)]
    changed: Set[str] = set(sources)
    for source in sources:
        changed.update(audit_graph.below(source))
    return {n for n in changed if audit_graph.node(n).kind in ("T1", "T2", "T3")
            and (audit_graph.node(n).kind == "T1" or _has_steps(audit_graph, n))}


def audited_file_node(audit_graph: RecipeGraph, node_id: str, audited: Set[str]) -> Optional[str]:
    """The audited file that holds the table of `node_id` in the audit copy, or None when the place is not changed by the audit (then the original's file is the table)."""
    target = file_node(audit_graph, node_id, lambda n: n in audited or (audit_graph.node(n).kind == "T1") or _has_steps(audit_graph, n))
    return target if target in audited else None


def place_file_member(table_folder: str, place: PlaceFile, *, audited: bool = False, error: bool = False) -> str:
    """The path of a place file below the bundle folder: `<table folder>/<file>`."""
    return f"{table_folder}/{place.member(audited=audited, error=error)}"


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
class PlaceReader:
    """The tables of the places and of the plots, lazy, through the orchestrator.

    `original`: reads the recipe on disk into `anchors_dir` with the export's keys (the stored tables HOME reads). `audit`: the audit copy as a resolved recipe, built into a folder of
    its own (`audit_dir`) with its own keys, so that the original's stored tables are never touched by an audit step. `told` receives a build whose inputs changed while it ran (the
    export is then refused by the caller)."""

    def __init__(self, orchestrator, recipe_id: str, anchors_dir: Path, keys, told: Optional[Callable] = None, *,
                 audit_loaded=None, audit_dir: Optional[Path] = None, audit_keys=None) -> None:
        self.orch = orchestrator
        self.recipe_id = recipe_id
        self.anchors_dir = Path(anchors_dir)
        self.keys = keys
        self.told = told
        self.audit_loaded = audit_loaded
        self.audit_dir = Path(audit_dir) if audit_dir is not None else None
        self.audit_keys = audit_keys

    def _side(self, audited: bool):
        if not audited:
            return self.anchors_dir, self.keys, None
        if self.audit_loaded is None or self.audit_dir is None or self.audit_keys is None:
            raise ValueError("an audited table was asked for, but the export has no audit copy")
        return self.audit_dir, self.audit_keys, self.audit_loaded

    def place(self, graph: RecipeGraph, node_id: str, *, audited: bool = False) -> pl.LazyFrame:
        """The table of a place. A place with no steps gives the table before it (the orchestrator says so)."""
        folder, keys, loaded = self._side(audited)
        node = graph.node(node_id)
        if node.kind == "T1":
            return self.orch.materialize_tier1(self.recipe_id, node.name, tier1_path_for(folder, self.recipe_id, node.name), keys, self.told, loaded)
        if node.kind == "T2":
            return self.orch.materialize_tier2(self.recipe_id, node.name, tier1_path_for(folder, self.recipe_id, node.table), keys, self.told, loaded)
        if node.kind == "T3":
            return self.orch.materialize_tier3(self.recipe_id, node.name, folder, keys, self.told, loaded)
        raise ValueError(f"{node_id!r} is not a place")

    def plot(self, plot_id: str, *, audited: bool = False) -> pl.LazyFrame:
        """The table a plot is drawn from: `DataOrchestrator.materialize_plot_table`, the one reader of HOME's plot."""
        folder, keys, loaded = self._side(audited)
        return self.orch.materialize_plot_table(self.recipe_id, plot_id, folder, keys, self.told, loaded)


def sha256_of_text(text: str) -> str:
    """The hash of the bytes of a table file (UTF-8 text)."""
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def table_text(frame: pl.DataFrame) -> str:
    """The table as the export writes it: tab-separated, UTF-8, the order of the rows kept, no byte-order mark (D-1285)."""
    return frame.write_csv(separator="\t")


@dataclass
class WrittenFile:
    """What the export wrote for one place: the file (or the `_ERROR.txt` that replaced it), the size and the hash of the table, and the error text when it failed."""
    place: PlaceFile
    audited: bool
    member: str
    rows: Optional[int] = None
    columns: Optional[int] = None
    sha256: Optional[str] = None
    error: Optional[str] = None


def write_table_files(graph: RecipeGraph, reader: PlaceReader, folder_of: Callable[[str], str], put: Callable[[str, bytes], None], *,
                      audit_graph: Optional[RecipeGraph] = None, on_error: Optional[Callable[[str, BaseException], None]] = None) -> List[WrittenFile]:
    """Write every table file of the export through `put(path below the bundle folder, bytes)`; return what was written, in the order written.

    Original files: every place of `places_with_files(graph)`. Audited files (only when `audit_graph`, the audit copy, is given and `reader` holds the audit side): every place of
    `audited_nodes(audit_graph)`. A table that cannot be built or written becomes `<place>_ERROR.txt` with the reason, and `on_error(what, exception)` is told; the other
    files are still written (nothing is dropped silently)."""
    done: List[WrittenFile] = []

    def one(g: RecipeGraph, node_id: str, audited: bool) -> None:
        place = place_file_of(g, node_id)
        folder = folder_of(place.table)
        member = place_file_member(folder, place, audited=audited)
        try:
            frame = reader.place(g, node_id, audited=audited).collect()
            text = table_text(frame)
            put(member, text.encode("utf-8"))
            done.append(WrittenFile(place, audited, member, frame.height, len(frame.columns), sha256_of_text(text)))
        except Exception as exc:                      # noqa: BLE001 - a table that fails is named in its ERROR file and in the notice, never dropped
            label = ("audited " if audited else "") + f"{place.kind} table {place.place_id or place.table}"
            if on_error is not None:
                on_error(f"the {label} of '{place.table}'", exc)
            error_member = place_file_member(folder, place, audited=audited, error=True)
            put(error_member, f"{place.kind} data export failed:\n{exc}".encode("utf-8"))
            done.append(WrittenFile(place, audited, error_member, error=str(exc)))

    for place in places_with_files(graph):
        one(graph, place.node, False)
    if audit_graph is not None:
        wanted = audited_nodes(audit_graph)
        for node_id in audit_graph.nodes():
            if node_id in wanted:
                one(audit_graph, node_id, True)
    return done


def table_file_of_plot(graph: RecipeGraph, plot_id: str, audit_graph: Optional[RecipeGraph] = None) -> Tuple[PlaceFile, Optional[PlaceFile]]:
    """(the original file that holds the table of a plot, the audited file when an audit step changes it): the file of the place the plot reads, or of the place that place equals."""
    original = place_file_of(graph, file_node(graph, plot_place(graph, plot_id)))
    if audit_graph is None:
        return original, None
    wanted = audited_nodes(audit_graph)
    audited = audited_file_node(audit_graph, plot_place(audit_graph, plot_id), wanted)
    return original, (place_file_of(audit_graph, audited) if audited else None)
