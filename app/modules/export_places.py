# engine: python-polars (the tables of the places as LazyFrames, written as tab-separated text)
"""The places an export writes as table files, and the one reader of their tables (slice S6 of the `from:` change; D-1503 to D-1507, D-1516, answer 265).

A recipe is a graph of places (`T1:<table>`, `T2:<id>`, `T3:<id>`) and plots that read them. The export writes, in the folder of each table:

- `T1.tsv`: always, for every table of the recipe (also for a table no plot reads);
- `T2_<id>.tsv`, `T3_<id>.tsv`: one for every named place that HAS STEPS. A named place with no steps equals the place before it: it has no file, and a plot that reads it
  is told the file of the place it equals (`file_node`);
- the same names with `_audited` for the table with the audit steps applied, whatever the mode on screen (D-1622), for every place that an audit step reaches (the place of the step and
  every place below it) and has a file of its own, and for a place the audit made;
- `_ERROR.txt` in place of `.tsv` when a table could not be written.

A plot reads exactly one place (its `from:`). The table of a plot is the table its place gives: the file the export names for the plot is the file of that place, and
`PlaceReader.plot` reads it with `DataOrchestrator.materialize_plot_table`, the one reader HOME's plot uses (D-1425, D-1426), so a plot equals its table.

Pure helpers over the recipe dictionary and the graph; `PlaceReader` is the only part that reads data (through the orchestrator). No Shiny.

PROVISIONAL (no decision gives them): the README and report words that use these names; the dictionary shape of `PlaceFile`.

# @deps
# provides: class:PlaceFile, class:PlaceReader, class:WrittenFile, function:write_table_files, function:table_file_of_plot, function:places_with_files, function:file_node, function:plot_place, function:audited_nodes, function:tables_of_recipe, function:plot_table_of, function:place_file_member, function:planned_members, function:colliding_members
# consumes: app/modules/export_names.py (place_file_name), libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/recipe_tiers.py (is_audit_step), app/modules/orchestrator.py (materialize_*), app/shared/build.py (tier1_path_for)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_export_places.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (section 8.1), .claude/knowledge/decision_ledger.md (D-1503 to D-1507, D-1516)
# @end_deps
"""
from __future__ import annotations

import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Mapping, Optional, Sequence, Set, Tuple

import polars as pl

from app.modules.export_fault import ZipMemberCollision
from app.modules.export_names import place_file_name
from app.modules.temp_folder import remove_folder
from app.shared.build import tier1_path_for
from utils.audit_place_id import is_audit_place_id, plot_of_audit_place
from utils.recipe_graph import RecipeGraph, build_graph
from utils.recipe_tiers import NAMED_KINDS, PLACE_KINDS, is_audit_step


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
    return graph.node(node_id).kind in NAMED_KINDS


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
        if node.kind == "T1" or (node.kind in NAMED_KINDS and _has_steps(graph, node_id)):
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
    return {n for n in changed if audit_graph.node(n).kind in PLACE_KINDS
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
                 audit_loaded=None, audit_dir: Optional[Path] = None, audit_keys=None, owns_audit_dir: bool = False) -> None:
        self.orch = orchestrator
        self.recipe_id = recipe_id
        self.anchors_dir = Path(anchors_dir)
        self.keys = keys
        self.told = told
        self.audit_loaded = audit_loaded
        self.audit_dir = Path(audit_dir) if audit_dir is not None else None
        self.audit_keys = audit_keys
        self._finalizer = None
        if owns_audit_dir and self.audit_dir is not None:
            # the audit's tables are scratch: the folder goes with the reader, and `close` removes it at once (a table of a failed export is never left behind)
            self._finalizer = weakref.finalize(self, remove_folder, self.audit_dir)

    def close(self) -> None:
        """Remove the audit's own folder now when the reader owns it."""
        if self._finalizer is not None:
            self._finalizer()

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
            return self.orch.materialize_tier1(self.recipe_id, node.name, tier1_path_for(folder, self.recipe_id, node.name), keys=keys, on_inputs_changed=self.told, loaded=loaded)
        if node.kind == "T2":
            return self.orch.materialize_tier2(self.recipe_id, node.name, tier1_path_for(folder, self.recipe_id, node.table), keys=keys, on_inputs_changed=self.told, loaded=loaded)
        if node.kind in ("T3", "PS"):      # the node "steps for this plot" is stored as a tier 3 place (recipe_tiers.TIER_OF_KIND)
            return self.orch.materialize_tier3(self.recipe_id, node.name, folder, keys=keys, on_inputs_changed=self.told, loaded=loaded)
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
                      audit_graph: Optional[RecipeGraph] = None, on_error: Optional[Callable[[str, BaseException], None]] = None,
                      name_of: Callable[[str], str] = str) -> List[WrittenFile]:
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
        except ZipMemberCollision:
            raise                                       # two files with one name is not a failed table: the export is refused (FROM-EXPORT-FIX point 4)
        except Exception as exc:                      # noqa: BLE001 - a table that fails is named in its ERROR file and in the notice, never dropped
            if on_error is not None:
                on_error(f"the {'audited ' if audited else ''}table of {name_of(place.node)}", exc)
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


def planned_members(graph: RecipeGraph, folder_of: Callable[[str], str], audit_graph: Optional[RecipeGraph] = None, name_of: Callable[[str], str] = str) -> List[Tuple[str, str]]:
    """`(member, what writes it)` for every table file `write_table_files` will write, in its order (the `_ERROR.txt` files of a failed table are not planned)."""
    planned: List[Tuple[str, str]] = []
    for place in places_with_files(graph):
        planned.append((place_file_member(folder_of(place.table), place), f"the table of {name_of(place.node)}"))
    if audit_graph is not None:
        wanted = audited_nodes(audit_graph)
        for node_id in audit_graph.nodes():
            if node_id in wanted:
                place = place_file_of(audit_graph, node_id)
                planned.append((place_file_member(folder_of(place.table), place, audited=True), f"the audited table of {name_of(place.node)}"))
    return planned


def colliding_members(graph: RecipeGraph, folder_of: Callable[[str], str], audit_graph: Optional[RecipeGraph] = None, name_of: Callable[[str], str] = str) -> dict:
    """`{member: [what writes it, ...]}` for the table files that two places would write under one name (a place called `c_audited` beside `c` that has an audited file, or names that differ by
    capitals only: one file on a computer that ignores capitals). Empty when every file has its own name."""
    seen: dict = {}
    for member, what in planned_members(graph, folder_of, audit_graph, name_of):
        seen.setdefault(member.casefold(), (member, []))[1].append(what)
    return {member: whats for member, whats in seen.values() if len(whats) > 1}


def table_file_of_plot(graph: RecipeGraph, plot_id: str, audit_graph: Optional[RecipeGraph] = None) -> Tuple[PlaceFile, Optional[PlaceFile]]:
    """(the original file that holds the table of a plot, the audited file when an audit step changes it): the file of the place the plot reads, or of the place that place equals."""
    original = place_file_of(graph, file_node(graph, plot_place(graph, plot_id)))
    if audit_graph is None:
        return original, None
    wanted = audited_nodes(audit_graph)
    audited = audited_file_node(audit_graph, plot_place(audit_graph, plot_id), wanted)
    return original, (place_file_of(audit_graph, audited) if audited else None)


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# What the README and the report say about the table files (D-1503 to D-1507; all words PROVISIONAL)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class PlotData:
    """What a plot reads and where its table is: the node it reads, the label and why of that place, its file and the audited file (None when no audit step changes it)."""
    plot_id: str
    folder: str
    read_node: str
    place_label: str
    why: str
    original: Optional[WrittenFile]
    audited: Optional[WrittenFile]


class ExportIndex:
    """The files an export wrote, by place, and what each plot reads. Built once after the tables are written; the README and the report read it."""

    def __init__(self, graph: RecipeGraph, written: Sequence[WrittenFile], folder_of: Callable[[str], str], audit_graph: Optional[RecipeGraph] = None, *,
                 name_of: Callable[[str], str]) -> None:
        """`name_of`: the name of a place as HOME says it (D-1766, `utils.place_names.place_namer`), for the README and the report."""
        self.name_of = name_of
        self.graph = graph
        self.audit_graph = audit_graph
        self.written = list(written)
        self.folder_of = folder_of
        self._by = {(w.place.node, w.audited): w for w in self.written}

    def get(self, node: str, audited: bool = False) -> Optional[WrittenFile]:
        return self._by.get((node, audited))

    def plot(self, plot_id: str) -> PlotData:
        original, audited = table_file_of_plot(self.graph, plot_id, self.audit_graph)
        read = plot_place(self.graph, plot_id)
        node = self.graph.node(read)
        entry = place_file_of(self.graph, read)
        return PlotData(plot_id, self.folder_of(plot_table_of(self.graph, plot_id)), read, self.name_of(read), entry.why,
                        self.get(original.node), self.get(audited.node, True) if audited is not None else None)

    def plots_reading_file(self, node: str) -> List[str]:
        """The plots whose table is the file of `node` (a plot that reads an empty place is listed at the place it equals)."""
        return [p for p in self.graph.plots() if file_node(self.graph, plot_place(self.graph, p)) == node]

    def tables(self) -> List[str]:
        return tables_of_recipe(self.graph)


def _size(written: WrittenFile) -> str:
    return "NOT WRITTEN" if written.error is not None else f"{written.rows} rows x {written.columns} columns"


def _with_table(index: ExportIndex, place: PlaceFile) -> str:
    """The name of a place with its table where the list does not group by table: `T1: C`, `T2: <label> (table C)`."""
    if place.kind == "T1":
        return index.name_of(place.node)
    return f"{index.name_of(place.node)} (table {index.name_of(f'T1:{place.table}').partition(': ')[2] or place.table})"


def made_from_sentence(index: ExportIndex, place: PlaceFile, esc: Callable[[str], str] = str) -> str:
    """For a place the audit made for one plot ("steps for this plot", D-1612, N4 option a): ONE plain line that says which place it comes from. It has no original file of its own, its table
    is the audited one. Empty for any other place."""
    graph = index.audit_graph
    if not is_audit_place_id(place.place_id or "") or graph is None or not graph.has_node(place.node):
        return ""
    parents = graph.parents(place.node)
    if not parents:
        return ""
    source = place_file_of(graph, parents[0])
    plot = plot_of_audit_place(place.place_id)
    return f"{esc(index.name_of(place.node))} was made by the audit for the plot '{esc(plot)}' and comes from {esc(_with_table(index, source))}; it has no original table, only the one with the audit steps."


def completion_lines(raw: dict) -> List[str]:
    """The line on the completion of the ids (A.1, D-0613): the tables that take part get the ids of each other added, so the rows of each depend on the ids of the others; the `from:`
    arrows do not show this. Empty when fewer than two tables take part."""
    from utils.id_completion import participants
    try:
        names = [p.table for p in participants(raw)]
    except Exception:             # noqa: BLE001 - a recipe whose completion cannot run is refused by the check; the export says nothing here
        return []
    if len(names) < 2:
        return []
    return [f"The tables {', '.join(names)} take part in the completion of the ids: the added lines of each depend on the ids of the others (an edge between these tables that `from:` does not show)."]


def readme_table_lines(index: ExportIndex, plot_labels: dict, plot_file_of: Callable[[str], str]) -> List[str]:
    """The README block "Tables and plots": per table folder its files (one per place with steps, with id, label and why), then per plot the place it reads and its file."""
    lines = ["Tables and plots", "-" * 20]
    for table in index.tables():
        folder = index.folder_of(table)
        lines.append(f"  {folder}/" if folder == table else f"  {folder}/   (the table '{table}'; another table has the same name on a system that ignores capitals)")
        for w in index.written:
            if w.place.table != table:
                continue
            tag = " (audit steps applied)" if w.audited else ""
            why = f"; why: {w.place.why}" if w.place.why else ""
            lines.append(f"    {Path(w.member).name}  {index.name_of(w.place.node)}{tag}  [{_size(w)}]{why}")
            made = made_from_sentence(index, w.place)
            if made:
                lines.append(f"      {made}")
    lines.append("")
    for plot in index.graph.plots():
        data = index.plot(plot)
        label = plot_labels.get(plot, plot)
        where = f"{data.folder}/{data.original.place.member()}" if data.original is not None and data.original.error is None else "not written"
        text = f"  plot {plot} ({label}): picture {data.folder}/plots/{plot_file_of(plot)}; reads {data.place_label}; its table is {where}"
        if data.audited is not None:
            text += f"; with the audit steps: {data.folder}/{Path(data.audited.member).name}"
        lines.append(text)
        if data.why:
            lines.append(f"      why: {data.why}")
    return lines


def report_plot_data_lines(index: ExportIndex, plot_id: str, esc: Callable[[str], str] = str, code: Callable[[str], str] = lambda t: f"`{t}`") -> List[str]:
    """Under a plot in the report (D-1506, D-1507): "Data: <label of the place> (`<file>`)" and, when the place has one, its why line. `esc` and `code` make text and file names
    safe for the report source."""
    data = index.plot(plot_id)
    names = []
    if data.original is not None:
        names.append(code(f"{data.folder}/{Path(data.original.member).name}"))
    if data.audited is not None:
        names.append(code(f"{data.folder}/{Path(data.audited.member).name}") + " (with the audit steps)")
    lines = [f"*Data: {esc(data.place_label)} ({'; '.join(names) if names else 'no file'})*  "]
    if data.why:
        lines.append(f"*Why: {esc(data.why)}*  ")
    return lines


def report_table_result_lines(index: ExportIndex, esc: Callable[[str], str] = str, code: Callable[[str], str] = lambda t: f"`{t}`") -> List[str]:
    """The table results of `# Results` (D-1503): every named T3 that has a file, every place the audit made for one plot (its one file is the audited one), and every table no plot reads, each with its label, file name, size, why and the plots that read it.
    Empty when there is none."""
    lines: List[str] = []
    read_tables = {plot_table_of(index.graph, p) for p in index.graph.plots()}
    for w in index.written:
        place = w.place
        if place.kind == "PS" and w.audited:
            # the place the audit made for one plot: it has no original table, only the one with the audit steps, so its one file is the audited one (D-1612)
            graph = index.audit_graph if index.audit_graph is not None else index.graph
            readers = graph.plots_reading(place.node) if graph.has_node(place.node) else []
            lines += [f"### {esc(index.name_of(place.node))}", "", f"*Table file (with the audit steps): {code(w.member)}, {_size(w)}*  "]
            made = made_from_sentence(index, place, esc)
            if made:
                lines.append(f"*{made}*  ")
            lines.append(f"*Read by: {', '.join(esc(p) for p in readers) if readers else 'no plot'}*  ")
            lines.append("")
            continue
        if w.audited or not (place.kind == "T3" or (place.kind == "T1" and place.table not in read_tables)):
            continue
        readers = index.plots_reading_file(place.node)
        lines += [f"### {esc(index.name_of(place.node))}", "", f"*Table file: {code(w.member)}, {_size(w)}*  "]
        if place.why:
            lines.append(f"*Why: {esc(place.why)}*  ")
        lines.append(f"*Read by: {', '.join(esc(p) for p in readers) if readers else 'no plot'}*  ")
        audited = index.get(place.node, True)
        if audited is not None:
            lines.append(f"*With the audit steps: {code(audited.member)}, {_size(audited)}*  ")
        lines.append("")
    return lines


def report_technical_pointer_lines(index: ExportIndex, esc: Callable[[str], str] = str, code: Callable[[str], str] = lambda t: f"`{t}`") -> List[str]:
    """Every table of the bundle as a pointer with its file name, in the order of the lineage (D-1504): the source and joined tables, the named T2 and T3 (a place with no steps says
    which place it equals), the audited files and the places the audit made. The report does not include the data (D-1504)."""
    lines: List[str] = []
    for node_id in index.graph.nodes():
        node = index.graph.node(node_id)
        if node.kind not in PLACE_KINDS:
            continue
        place = place_file_of(index.graph, node_id)
        head = esc(_with_table(index, place))
        w = index.get(node_id)
        if w is None:
            equals = place_file_of(index.graph, file_node(index.graph, node_id))
            lines.append(f"- {head}: no file of its own (no steps); it equals {esc(index.name_of(equals.node))}")
            continue
        lines.append(f"- {head}: NOT WRITTEN, see {code(w.member)}" if w.error is not None else f"- {head}: {code(w.member)}, {_size(w)}")
        for a in (a for a in index.written if a.audited and a.place.node == node_id):
            lines.append(f"  - with the audit steps: {code(a.member)}" if a.error is None else f"  - with the audit steps: NOT WRITTEN, see {code(a.member)}")
    for a in index.written:
        if a.audited and not index.graph.has_node(a.place.node):
            lines.append(f"- {esc(_with_table(index, a.place))}, made by the audit: {code(a.member)}, {_size(a)}")
            made = made_from_sentence(index, a.place, esc)
            if made:
                lines.append(f"  - {made}")
    return lines


def audited_file_sentences(index: ExportIndex, esc: Callable[[str], str] = str, code: Callable[[str], str] = lambda t: f"`{t}`",
                           step_words: Optional[Mapping[str, str]] = None) -> List[str]:
    """One sentence per audited table file in the bundle: which file is which, which file is its original (none for a place the audit made) and which audit steps reach it
    (the steps at the place and at every place above it).

    `step_words` is `{id of the step in the audit recipe: the step in the words of the report}` (its condition, its place and the id `audit_steps.yaml` holds, see `audit_places.node_of_copy_step`):
    the audit recipe's own id stands nowhere else in the bundle, so a reader follows the line to the step by those words. An id with no words is written as it is and says so."""
    if index.audit_graph is None:
        return []
    graph = index.audit_graph
    sentences: List[str] = []
    for w in index.written:
        if not w.audited or w.error is not None:
            continue
        node = w.place.node
        reaching = [n for n in [*graph.lineage_back(node), node] if graph.node(n).kind in PLACE_KINDS]
        ids = [str(step.get("id")) for n in reaching for step in graph.node(n).steps if is_audit_step(step)]
        original = index.get(node, False)
        original_text = (f"the original is {code(original.member)}" if original is not None and original.error is None
                         else "the audit made this place, so there is no original file of it" if not index.graph.has_node(node)
                         else "its original has no file of its own")
        named = [esc((step_words or {}).get(i) or f"{i} (this id is not in audit_steps.yaml)") for i in ids]
        sentences.append(f"{code(w.member)} is {esc(_with_table(index, w.place))} with the audit steps applied; {original_text}. "
                         f"Steps that made the difference: {'; '.join(named) if named else 'none listed'}.")
    return sentences
