# engine: python-polars (reads the stored tables of an audit copy with Parquet scans, counts their rows and compares two tables; hands out the lazy table a plot reads)
"""A run of an audit copy without a screen: which tables and plots of the copy are the original's and which are rebuilt (piece A5 of slice A, changed over to the one form of D-1280: an audit step is a plain step with an audit id, in the `steps` of its tier).

Serves the audit that the next slices put on the screen. Nothing a user sees is wired to it yet.

Inputs: the orchestrator (`DataOrchestrator`), the id of the recipe, the audit copy (`utils.audit_copy`, the resolved dictionary `AuditCopy.recipe`: each tier holds the author's steps and, after them, the audit steps, plain steps that carry an audit id), the folder of the
stored tables (SPARMVET-VIZ_APP/tables) of the ORIGINAL and a SEPARATE folder for the stored tables of the audit ("its own folder, never in the anchors folder",
`home_audit_steps.md` section 7.1). Output: an `AuditRun`, a plain record of what was reused, what was built and which plots are affected.

How: the copy and the original are built by the SAME engine functions (`DataOrchestrator.materialize_tier1`, `materialize_tier2`,
`materialize_tier3`); the copy is handed to them as a recipe (`table_keys.loaded_from_resolved`, the `loaded` argument). "Nothing is ever copied: a stage
is either reused or recomputed":
- a table whose key in the copy EQUALS its key in the original is not rebuilt and not copied: it is read from the original's stored table (the original's
  table is stored first when it was not, as the app does);
- a table whose key differs is built into the audit's own folder (its Tier 1 and its Tier 2 separately: a step at tier 2 rebuilds the Tier 2 only and
  reads the original's Tier 1); the engine runs the `steps` of the tier as written, the author's, then the audit steps (`utils.recipe_tiers.step_list`);
- a plot has no stored table (the tier-3 reader is lazy, A4): equal keys mean the same table; different keys mean the two tables are built and compared.

A plot is AFFECTED when the CONTENT of its table differs between the original and the audit run (ADR-101 point 6: "equal keys imply identical data;
different keys do not imply different data"). A filter that removes nothing moves a key and no row: that plot is not affected.

A step that the engine cannot apply is refused, naming the id of the step and its place; never skipped (D-0102). A table built while its inputs changed
(a data file) is returned and not stored, as for every caller of a build; the run says so in `AuditRun.inputs_changed`, never silently. The audit folder holds only what the
copy needs: a table that is the original's again (the step was removed) is taken out of it at once.

PROVISIONAL: the names and fields of the result; the words of `source` (`original`, `audit store`, `built`); that the run checks the copy with
`integrity_errors` (which also refuses an action that is not one of `AUDIT_ACTIONS`) and not with the checker's audit profile (it needs the registries; the
engine refuses what it cannot apply).

Consumed by: app/tests/test_audit_run_places.py. If deleted: nothing runs a copy yet; the slices that put the audit on the screen need it.

# @deps
# provides: function:run_audit, function:reference_table, function:row_count, function:same_table, function:compare_tables, function:compare_shapes, function:changed_besides, class:AuditRun, class:PlaceRun, class:PlotRun, class:AuditRunError
# consumes: libs/utils/src/utils/build_failure.py (short_engine_text: the sentence of an audit step that cannot be applied has no plan of the engine; with_tip: its way out, once; without_counts: no count of one piece), app/shared/plan_composer.py (kept_plan_book: the engine's plan of the original, handed to the check of every copy), app/modules/orchestrator.py (materialize_tier1, materialize_tier2, materialize_tier3 with a handed recipe), libs/utils/src/utils/table_keys.py (loaded_from_resolved, load_data_analysis_recipe), libs/utils/src/utils/audit_copy.py, libs/utils/src/utils/recipe_graph.py, libs/transformer/src/transformer/anchor.py (read_anchor_if_key), app/shared/build.py (TIER1_KEY_META, TIER2_KEY_META, tier1_path_for, tier2_path_for: the naming and the key of a stored table, BP-S8b)
# consumed_by: app/tests/test_audit_run_places.py, app/tests/test_audit_shared_folder.py, app/modules/steps_effect.py, app/modules/calculated_run.py
# doc: .claude/knowledge/architecture_decisions.md#adr-101, .claude/knowledge/architecture_decisions.md#adr-105, .claude/design/home_audit_steps.md (section 7.1)
# @end_deps
"""
import copy
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import polars as pl

from utils.place_names import place_name
from utils.build_failure import short_engine_text, with_tip, without_counts
from utils.recipe_fault import recipe_fault_words
from app.shared.failure_kind import MACHINE, failure_kind
from utils.table_keys import (
    DataAnalysisRecipeKeys, LoadedDataAnalysisRecipe, load_data_analysis_recipe, loaded_from_resolved)
from app.shared.plan_composer import kept_plan_book
from app.shared.reuse import computing_anew
from app.modules.orchestrator import DataOrchestrator, InputsChanged
from app.shared.build import TIER1_KEY_META, TIER2_KEY_META, tier1_path_for, tier2_path_for
from transformer.anchor import read_anchor_if_key
from utils import action_names
from utils.audit_copy import AuditStep, all_audit_steps, base_of, integrity_errors, integrity_refusal, with_audit_steps, without_empty_made_places
from utils.plan_book import PlanBook
from utils import recipe_tiers
from utils.recipe_graph import RecipeGraph, build_graph

# Where a table of the copy comes from.
FROM_ORIGINAL = "original"      # the key equals the original's: read from the original's stored table
FROM_AUDIT_STORE = "audit store"  # the key differs and the audit's own folder already held that table
BUILT = "built"                 # the key differs and the table was built now, into the audit's own folder
NONE = "none"                   # no tier-2 steps: Tier 2 is the Tier 1 table


class AuditRunError(Exception):
    """The run of a copy cannot go on. `step_id` and `place` name the audit step that cannot be applied, when the cause is one."""

    def __init__(self, message: str, step_id: Optional[str] = None, place: Optional[str] = None) -> None:
        super().__init__(message)
        self.step_id = step_id
        self.place = place
        self.later: List["AuditRunError"] = []      # `explain_failure`: the other steps of the same lineage that fail by themselves, judged without this one
        self.found_after: Optional[str] = None      # the id of the step that was found first, when this step was found after it


class RecipeFault(AuditRunError):
    """The recipe (or its data) cannot be built at `fault_place` even with no audit step; `blocks` are the audit steps written there or below it, which cannot be judged because of it."""

    def __init__(self, fault_place: str, blocks: List[str], why: str, shown: Optional[str] = None, copy_advice: str = "") -> None:
        """`shown`: the place as HOME names it (D-1766), for the sentence; `fault_place` stays the node id."""
        super().__init__(recipe_fault_words(shown or fault_place, blocks, why, copy_advice=copy_advice))
        self.fault_place = fault_place
        self.blocks = list(blocks)
        self.why = why


@dataclass(frozen=True)
class PlaceRun:
    """One place that holds a stored table in the copy (a table's Tier 1, a named T2) in the original and in the copy: its keys, where the copy's table came from and the
    file that holds it. `source` is `original`, `audit store`, `built` (and `none` for a named place with no steps: it is the place it reads). `node` is the id of the place in the
    graph (`T1:<table>`, `T2:<id>`). `key_original` of a place the audit made is the key of the place it reads in the original. A named T3 and the steps for one plot are stored nowhere in a copy (`materialize_tier3`), so it has no entry here: `AuditRun.place_lazy` reads it."""
    node: str
    key_original: str
    key_audit: str
    source: str
    path: Optional[Path]


@dataclass(frozen=True)
class PlotRun:
    """One plot: the key of the table it reads in the original and in the copy (the key of the place its `from:` names), `reused` (equal keys, so the same table, nothing was
    built) or not, and whether the content of its table differs (`affected`)."""
    plot: str
    key_original: str
    key_audit: str
    reused: bool
    affected: bool


@dataclass(frozen=True)
class AuditRun:
    recipe_id: str
    audit_dir: Path
    places: Dict[str, PlaceRun] = field(default_factory=dict)
    plots: Dict[str, PlotRun] = field(default_factory=dict)
    inputs_changed: tuple = ()   # one sentence per build whose inputs changed while it ran ("the data files changed"): that table was not stored
    context: Optional["_Run"] = field(default=None, compare=False, repr=False)   # what `plot_table` needs to read a plot of the copy (set by `run_audit`)

    @property
    def affected_plots(self) -> List[str]:
        """The plots whose table differs in content between the original and the audit run, in the order of the recipe."""
        return [plot_id for plot_id, run in self.plots.items() if run.affected]

    def plot_table(self, plot_id: str, told: Optional[Callable[[InputsChanged], None]] = None) -> Optional[pl.LazyFrame]:
        """The table a plot reads in the copy, LAZY, read from the tables this run placed; None when the copy leaves the plot's table as it is (the key of the place its `from:` names is
        the original's), so that the caller reads the original's table as it always does. KeyError for a plot the recipe does not have."""
        if plot_id not in self.plots:
            raise KeyError(f"The recipe has no plot '{plot_id}'.")
        if self.plots[plot_id].reused or self.context is None:
            return None
        return self.context.plot_lazy(plot_id, told)

    def place_lazy(self, node: str, told: Optional[Callable[[InputsChanged], None]] = None) -> Optional[pl.LazyFrame]:
        """The place `node` (`T1:<table>`, `T2:<id>`, `T3:<id>`, `PS:<id>`) as the copy builds it, LAZY; None when the copy leaves it as the original's (no audit step reaches it): the view then shows the
        original. A named T2 or T3 with no steps equals the place it reads (D-1470), so its audited table is that place's. This is the table HOME's views show in Audit mode."""
        if self.context is None:
            return None
        return self.context.audited_place(node, self.places, told)

    def audited_place_frames(self) -> Dict[str, pl.DataFrame]:
        """The tables the copy changes, `{node id: frame}` for each table's Tier 1 and each named place (a named T2, a named T3, the steps for one plot) whose table the copy changes (a place the copy leaves as the original's has
        no entry). The frames are collected. The export writes them beside the originals (PROVISIONAL form)."""
        found: Dict[str, pl.DataFrame] = {}
        for node in self.context.graph.nodes() if self.context is not None else ():
            if self.context.graph.node(node).kind in recipe_tiers.PLACE_KINDS:
                lazy = self.place_lazy(node)
                if lazy is not None:
                    found[node] = lazy.collect()
        return found

    def original_place_lazy(self, node: str, told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The ORIGINAL's table of the place `node`, LAZY (a place with no steps of its own has the table of the place it reads): what the copy's table is compared with when no applied audit
        step changes it (the run of steps, `steps_effect.py`). Raises KeyError when this run has no context."""
        if self.context is None:
            raise KeyError("This run has no context to read the original's tables.")
        return self.context.original_place(node, told)

    def original_plot_lazy(self, plot_id: str, told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The table a plot reads in the ORIGINAL, LAZY, keyed as the app keys it; KeyError for a plot the recipe does not have or a run with no context."""
        if plot_id not in self.plots or self.context is None:
            raise KeyError(f"The recipe has no plot '{plot_id}'.")
        return self.context.original_plot(plot_id, told)

    @property
    def built_tables(self) -> List[str]:
        """The stages built now, as the id of the place, in the order of the recipe."""
        return [p.node for p in self.places.values() if p.source == BUILT]



def row_count(table: pl.LazyFrame) -> int:
    """The number of rows of a lazy table, counted lazily (the table is not held in memory)."""
    return int(table.select(pl.len()).collect().item())


def compare_shapes(first: pl.LazyFrame, second: pl.LazyFrame) -> Tuple[int, int, int, int, bool]:
    """(rows of the first, rows of the second, columns of the first, columns of the second, whether they are the same table): each table is read ONCE (collected); the row counts are
    compared first and the tables are compared only when the counts are equal (same columns, same rows, same order). A step that drops a column changes the columns and no row."""
    left, right = first.collect(), second.collect()
    return left.height, right.height, left.width, right.width, left.height == right.height and left.equals(right)


def removed_ids(before: pl.LazyFrame, after: pl.LazyFrame, id_columns: Sequence[str]) -> dict:
    """The entities that lost ALL their rows at a place (D-0688: ALL of them, complete, written in the audit log): the values of the first entity id column present in the table before the step
    that are absent from the table after it, as the table holds them (never trimmed or changed in case), sorted. `{"column", "ids", "distinct", "why"}`. A place with no entity id column (or one
    that the step removed) has no ids to write: `ids` is None and `why` says so (never a row number made up). A column DROP removes no row, so it has no ids either (the caller does not ask)."""
    names = before.collect_schema().names()
    usable = [c for c in id_columns if c in names]
    if not usable:
        return {"column": None, "ids": None, "distinct": None, "why": "no entity id column at this place"}
    column = usable[0]
    if column not in after.collect_schema().names():
        return {"column": column, "ids": None, "distinct": None, "why": f"the column {column} is not in the table after the step"}
    ids_before = before.select(pl.col(column).cast(pl.String)).drop_nulls().unique()
    ids_after = after.select(pl.col(column).cast(pl.String)).drop_nulls().unique()
    gone = ids_before.join(ids_after, on=column, how="anti").sort(column).collect()[column].to_list()
    return {"column": column, "ids": gone, "distinct": len(gone), "why": ""}


def compare_tables(first: pl.LazyFrame, second: pl.LazyFrame) -> Tuple[int, int, bool]:
    """(rows of the first, rows of the second, whether they are the same table): `compare_shapes` without the columns."""
    rows_first, rows_second, _, _, same = compare_shapes(first, second)
    return rows_first, rows_second, same


def same_table(first: pl.LazyFrame, second: pl.LazyFrame) -> bool:
    """Whether two lazy tables hold the same columns, the same rows and the same order (each is read once, `compare_tables`)."""
    return compare_tables(first, second)[2]


def changed_besides(before: pl.LazyFrame, after: pl.LazyFrame, dropped: Sequence[str]) -> Tuple[bool, str]:
    """(whether the two tables are the same, what differs besides the `dropped` columns in plain words): what a column drop did to a table built from its place, measured on the two tables and not
    worked out from the steps (D-0477, D-0927). Nothing in words when only dropped columns are gone. The order of the columns is not a change of the data; the order of the rows is. Each table is read once. PROVISIONAL words."""
    left, right = before.collect(), after.collect()
    said: List[str] = []
    if left.height != right.height:
        said.append(f"{left.height} rows before, {right.height} rows after")
    gone = [c for c in left.columns if c not in right.columns and c not in dropped]
    new = [c for c in right.columns if c not in left.columns]
    if gone:
        said.append("columns that are also gone: " + ", ".join(gone))
    if new:
        said.append("new columns: " + ", ".join(new))
    if left.height == right.height:
        other = [c for c in left.columns if c in right.columns and not left.select(c).equals(right.select(c))]
        if other:
            said.append("other values in: " + ", ".join(other))
    return left.equals(right), "; ".join(said)


def _stored(path: Path, meta_key: str, key: str) -> bool:
    return read_anchor_if_key(path, meta_key, key) is not None


def take_built(built_dir: Optional[Path], path: Path, meta_key: str, key: str) -> bool:
    """Copy the table of the same name from `built_dir` to `path` when `path` does not exist and the file there holds exactly `key` (the key written in the file, never its
    name); True when it did. `built_dir` is only read. The build that follows reads the key of the copy again, so a file replaced meanwhile is built anew."""
    if built_dir is None or computing_anew() or path.exists() or not _stored(built_dir / path.name, meta_key, key):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(built_dir / path.name, path)
    except FileNotFoundError:      # removed meanwhile (another step, another session): built here instead
        return False
    return True


class _Run:
    """The state of one run: the orchestrator, the original with its keys, the copy as a recipe, the two folders. Places are named by their node id in the graph of the copy
    (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`, `PS:<steps for one plot>`, D-1425, D-1473, D-1612).

    The copy may hold places the original does not have: the ones the audit made for ONE plot (an empty named T2 or T3, or the place beside a shared named T3; `utils.step_for_one_plot`). The
    original's table of such a place is the table of the place it reads (`original_node`): what the plot read before the step. A method that is handed a recipe (`loaded`) reads the places from
    THAT recipe (`graph_of`): the recipes tried to find the step that fails hold fewer places than the copy."""

    def __init__(self, orchestrator: DataOrchestrator, recipe_id: str, audit_recipe: dict, original_dir: Path, audit_dir: Path, original: LoadedDataAnalysisRecipe,
                 plans: PlanBook, loaded: Optional[LoadedDataAnalysisRecipe] = None, built_dir: Optional[Path] = None) -> None:
        """`built_dir`: a folder of tables already built, taken from when their key is the one wanted (`take_built`). `loaded`: the form of `audit_recipe` the engine reads, when it is no audit copy (`reference_plot`)."""
        self.orch = orchestrator
        self.recipe_id = recipe_id
        self.original_dir = original_dir
        self.audit_dir = audit_dir
        self.built_dir = built_dir
        self.original: LoadedDataAnalysisRecipe = original
        self.plans = plans   # the engine's plan book of the ORIGINAL: the engine's check of every copy it builds from (the rule of a key drop) reads it
        self.audit_raw = copy.deepcopy(audit_recipe)
        self.audit_loaded = loaded or loaded_from_resolved(self.original, self.audit_raw, plans)
        self.keys_original = orchestrator.compute_data_analysis_recipe_keys(recipe_id, loaded=self.original)
        self.keys_audit = orchestrator.compute_data_analysis_recipe_keys(recipe_id, loaded=self.audit_loaded)
        self.graph = build_graph(self.audit_raw)
        self.original_graph = build_graph(self.original.raw)
        self.changed: List[str] = []   # the builds whose inputs changed while they ran

    # -- where a stage of the copy is
    def key_of(self, node: str, keys: DataAnalysisRecipeKeys) -> str:
        """The key of the table of a place: the Tier 1 key of its table, or the key of the named T2 or named T3."""
        kind, _, name = node.partition(":")
        return keys.tier1_key_of(name) if kind == "T1" else keys.place_key_of(name)

    def graph_of(self, loaded: LoadedDataAnalysisRecipe) -> RecipeGraph:
        """The graph of the recipe a build is handed: the copy's, or the one of a recipe tried on its own (`refuse`)."""
        return self.graph if loaded is self.audit_loaded else build_graph(loaded.raw)

    def original_node(self, node: str) -> str:
        """The place of the ORIGINAL whose table `node` starts from: the place itself, or for a place the audit made the nearest place above it that the original has."""
        while not self.original_graph.has_node(node):
            node = self.graph.parents(node)[0]
        return node

    def original_key(self, node: str) -> str:
        """The key of the original's table of a place (`original_node`)."""
        return self.key_of(self.original_node(node), self.keys_original)

    def t1_dir(self, table: str, keys: DataAnalysisRecipeKeys, out_dir: Path) -> Path:
        """The folder of the Tier 1 table the copy reads for `table`: the original's folder when the key is the original's, else `out_dir`."""
        return self.original_dir if keys.tier1_key_of(table) == self.keys_original.tier1_key_of(table) else out_dir

    def t2_node_read_by(self, node: str, graph: RecipeGraph) -> Optional[str]:
        """The named T2 a place is built on: the place itself for a named T2, the named T2 above a named T3 or above the steps for one plot, else None (a table)."""
        while graph.node(node).kind in recipe_tiers.NAMED_KINDS:
            if graph.node(node).kind == "T2":
                return node
            node = graph.parents(node)[0]
        return None

    def t2_path(self, node: str, keys: DataAnalysisRecipeKeys, out_dir: Path, graph: RecipeGraph) -> Path:
        """Where the table of the named T2 `node` is stored in the copy: beside the original's Tier 1 table when it is the original's own named T2 with the same key, else in `out_dir`."""
        found = graph.node(node)
        same = self.original_graph.has_node(node) and keys.place_key_of(found.name) == self.keys_original.place_key_of(found.name)
        return tier2_path_for(tier1_path_for(self.original_dir if same else out_dir, self.recipe_id, found.table), found.name)

    def has_steps(self, node: str) -> bool:
        return bool(recipe_tiers.place_steps(self.audit_raw, self.graph.node(node).name))

    def read_by_place(self, node: str) -> str:
        """The place a named place without steps equals (D-1470): the place it reads."""
        return self.graph.parents(node)[0]

    # -- the original
    def shown(self, place: str) -> str:
        """A place as HOME names it (D-1766), for a sentence the user reads; the places the audit made included."""
        return place_name(self.audit_raw, place, self.graph)

    def told(self, changed: List[str], what: str) -> Callable[[InputsChanged], None]:
        """What a build says when its inputs changed while it ran: kept as a sentence in `changed`, shown in the result (never silent)."""
        return lambda change: changed.append(f"{what}: {change.text}; it was returned and not stored")

    def ensure_original(self, table: str) -> None:
        """The original's tables of `table` (its Tier 1 and each named T2 with steps) are stored under their keys (built now when they were not), as the app stores them."""
        path = tier1_path_for(self.original_dir, self.recipe_id, table)
        told = self.told(self.changed, f"the original's {self.shown(f'T1:{table}')}")
        # A table of the original that cannot be built is the recipe's own fault (the original has no audit step). It is left unstored here: the app does not build it either until a plot or a view
        # reads it, and then it says its own error; the audit steps that need it are refused by the copy (`copy_table`), the others are judged (FROM-EXPORT-FIX, third round).
        try:
            self.orch.materialize_tier1(self.recipe_id, table, path, keys=self.keys_original, on_inputs_changed=told)
        except Exception as error:
            if failure_kind(error) == MACHINE:
                raise                                                              # a failure of the machine is never the recipe's
            return
        for child in self.original_graph.children(f"T1:{table}"):
            node = self.original_graph.node(child)
            if node.kind == "T2" and recipe_tiers.place_steps(self.original.raw, node.name):
                try:
                    self.orch.materialize_tier2(self.recipe_id, node.name, path, keys=self.keys_original, on_inputs_changed=told)
                except Exception as error:
                    if failure_kind(error) == MACHINE:
                        raise
                    continue

    # -- the copy
    def original_builds(self, node: str) -> bool:
        """True when the ORIGINAL's table of the place `node` really builds (in a scratch folder, no audit step): the one test of whose fault a failure is. A place the original does not have (one
        the audit made) builds."""
        if node not in self.original_graph.nodes():
            return True
        scratch = Path(tempfile.mkdtemp(prefix=".audit_probe_", dir=self.audit_dir))
        try:
            loaded = self.original
            self.place_frame(node, loaded, self.orch.compute_data_analysis_recipe_keys(self.recipe_id, loaded=loaded), scratch, None).collect()
            return True
        except Exception as error:
            if failure_kind(error) == MACHINE:
                raise
            return False
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def faulty_place(self, places: List[str]) -> Optional[str]:
        """The highest place of `places` (a lineage, with the place read) whose original table does not build: where the recipe is at fault."""
        bad = [n for n in places if n in self.graph.nodes() and self.graph.node(n).kind in recipe_tiers.PLACE_KINDS and not self.original_builds(n)]
        return min(bad, key=lambda n: len(self.graph.lineage_back(n))) if bad else None

    def lineage_of(self, node: str) -> List[str]:
        return [*self.graph.lineage_back(node), node] if node in self.graph.nodes() else [node]

    def recipe_fault_of(self, error: BaseException, nodes: List[str]) -> Optional[RecipeFault]:
        """The recipe's own fault behind the failure `error` found at the place `node`: the place that does not build (the original builds it no better) and the audit steps written at it or below
        it. None when the original builds the place (an audit step causes it) or when the machine failed (never the recipe's)."""
        if failure_kind(error) == MACHINE:
            return None
        place = self.faulty_place(nodes)
        if place is None:
            return None
        return RecipeFault(place, steps_judged_through(self.audit_raw, self.graph, place), short_engine_text(without_counts(error), limit=900), self.shown(place), self.orch.copy_advice)

    def recipe_fault_unneeded(self, error: BaseException, node: str) -> bool:
        """True when the failure `error` at `node` is the recipe's own fault and no audit step is written at the faulty place or below it: no step could be judged on it, so it must not stop the run
        of the others; reading the place later gives its own error (the export tells it the same way, `export_audit_check`). A failure that an audit step causes, or the machine's, is not this."""
        fault = self.recipe_fault_of(error, self.lineage_of(node))
        return fault is not None and not fault.blocks

    def build_node(self, node: str, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, out_dir: Path, changed: List[str]) -> None:
        """The probe of one place: its table is REALLY built (`copy_table` builds nothing when the key is the original's, so it cannot tell a faulty original from a good one). A place that a
        tried copy does not hold is not probed."""
        if self.graph_of(loaded).has_node(node):
            self.place_frame(node, loaded, keys, out_dir, self.told(changed, f"the probe of {self.shown(node)}")).collect()

    def copy_table(self, table: str, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, out_dir: Path, changed: List[str], tolerate: bool = False) -> List[PlaceRun]:
        """Tier 1 and each named T2 of `table` in the copy `loaded` with `keys`: read from the original when the key is its own, else built into `out_dir`. With `tolerate` (the run of the audit,
        not a probe), a named T2 that fails by the recipe's own fault with no audit step at or below it is left out (no `PlaceRun`): reading it later raises its own error at its place."""
        found: List[PlaceRun] = []
        k1o, k1c = self.keys_original.tier1_key_of(table), keys.tier1_key_of(table)
        t1_path = tier1_path_for(self.t1_dir(table, keys, out_dir), self.recipe_id, table)
        if k1c == k1o:
            source = FROM_ORIGINAL
        else:
            source = FROM_AUDIT_STORE if _stored(t1_path, TIER1_KEY_META, k1c) else BUILT
            if source == BUILT:
                take_built(self.built_dir, t1_path, TIER1_KEY_META, k1c)
            try:
                self.orch.materialize_tier1(self.recipe_id, table, t1_path, keys=keys, loaded=loaded,
                                            on_inputs_changed=self.told(changed, f"the audit's {self.shown(f'T1:{table}')}"))
            except Exception as error:
                _failed_at(error, f"T1:{table}")
                raise
        found.append(PlaceRun(f"T1:{table}", k1o, k1c, source, t1_path))
        graph = self.graph_of(loaded)
        for child in graph.children(f"T1:{table}"):
            node = graph.node(child)
            if node.kind != "T2":
                continue
            k2o, k2c = self.original_key(child), keys.place_key_of(node.name)      # a named T2 the audit made for one plot starts as the Tier 1 of its table
            if not recipe_tiers.place_steps(loaded.raw, node.name):
                found.append(PlaceRun(child, k2o, k2c, NONE, None))
                continue
            path = self.t2_path(child, keys, out_dir, graph)
            if k2c == k2o:
                found.append(PlaceRun(child, k2o, k2c, FROM_ORIGINAL, path))
                continue
            source = FROM_AUDIT_STORE if _stored(path, TIER2_KEY_META, k2c) else BUILT
            if source == BUILT:
                take_built(self.built_dir, path, TIER2_KEY_META, k2c)
            try:
                self.orch.materialize_tier2(self.recipe_id, node.name, t1_path, keys=keys, loaded=loaded, tier2_path=path,
                                            on_inputs_changed=self.told(changed, f"the audit's {self.shown(child)}"))
            except Exception as error:
                if not tolerate or not self.recipe_fault_unneeded(error, child):
                    _failed_at(error, child)
                    raise
                continue
            found.append(PlaceRun(child, k2o, k2c, source, path))
        return found

    def place_frame(self, node: str, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, out_dir: Path,
                    told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The lazy table of a place of the copy, over the tables the run placed (the table of a named T3 of a copy, and of the steps for one plot, is stored nowhere, see `materialize_tier3`)."""
        graph = self.graph_of(loaded)
        found = graph.node(node)
        folder = self.t1_dir(found.table, keys, out_dir)
        if found.kind == "T1":
            return self.orch.materialize_tier1(self.recipe_id, found.name, tier1_path_for(folder, self.recipe_id, found.name), keys=keys, loaded=loaded, on_inputs_changed=told)
        if found.kind == "T2":
            return self.orch.materialize_tier2(self.recipe_id, found.name, tier1_path_for(folder, self.recipe_id, found.table), keys=keys, loaded=loaded,
                                               tier2_path=self.t2_path(node, keys, out_dir, graph), on_inputs_changed=told)
        read = self.t2_node_read_by(node, graph)
        return self.orch.materialize_tier3(self.recipe_id, found.name, folder, keys=keys, loaded=loaded,
                                           tier2_path=None if read is None else self.t2_path(read, keys, out_dir, graph), on_inputs_changed=told)

    def audited_place(self, node: str, places: Dict[str, PlaceRun], told: Optional[Callable[[InputsChanged], None]] = None) -> Optional[pl.LazyFrame]:
        """The place `node` of the copy, LAZY, or None when the copy leaves it as the original's (the key is the original's)."""
        found = self.graph.node(node)
        if found.kind != "T1" and not self.has_steps(node):
            return self.audited_place(self.read_by_place(node), places, told)      # no steps: the place it reads (D-1470)
        if self.key_of(node, self.keys_audit) == self.original_key(node):
            return None
        run = places.get(node)
        if run is not None and run.path is not None:
            meta = TIER1_KEY_META if found.kind == "T1" else TIER2_KEY_META
            scan = read_anchor_if_key(run.path, meta, run.key_audit)
            if scan is None:
                self.copy_table(found.table if found.kind != "T1" else found.name, self.audit_loaded, self.keys_audit, self.audit_dir, self.changed)
                scan = read_anchor_if_key(run.path, meta, run.key_audit)
            if scan is None:
                raise AuditRunError(f"The audited table '{found.name}' was changed by another session on the same recipe and data and could not be built again here. Reload the page and look again.")
            return scan
        return self.place_frame(node, self.audit_loaded, self.keys_audit, self.audit_dir, told)

    def original_place(self, node: str, told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The original's stored table of the place `node` (the original's tables are stored first by `ensure_original`); a named place with no steps is the place it reads, and a place the
        audit made is the place of the original it starts from."""
        node = self.original_node(node)
        found = self.original_graph.node(node)
        if found.kind == "T1":
            path = tier1_path_for(self.original_dir, self.recipe_id, found.name)
            if not path.exists():                                                  # `ensure_original` left it unstored (the recipe's own fault): build it now, it says its own plain error
                return self.orch.materialize_tier1(self.recipe_id, found.name, path, keys=self.keys_original, on_inputs_changed=told)
            return pl.scan_parquet(path)
        if found.kind == "T2" and recipe_tiers.place_steps(self.original.raw, found.name):
            t1_path = tier1_path_for(self.original_dir, self.recipe_id, found.table)
            path = tier2_path_for(t1_path, found.name)
            if not path.exists():                                                  # same: its own plain error, never a raw "No such file"
                if not t1_path.exists():
                    self.orch.materialize_tier1(self.recipe_id, found.table, t1_path, keys=self.keys_original, on_inputs_changed=told)
                return self.orch.materialize_tier2(self.recipe_id, found.name, t1_path, keys=self.keys_original, on_inputs_changed=told)
            return pl.scan_parquet(path)
        if found.kind == "T2":
            return self.original_place(self.original_graph.parents(node)[0], told)
        return self.orch.materialize_tier3(self.recipe_id, found.name, self.original_dir, keys=self.keys_original, on_inputs_changed=told)

    def plot_lazy(self, plot_id: str, told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The lazy table of a plot of the copy: the table of the place its `from:` names, over the tables the run placed."""
        return self.place_frame(self.graph.plot_from(plot_id), self.audit_loaded, self.keys_audit, self.audit_dir, told)

    def original_plot(self, plot_id: str, told: Optional[Callable[[InputsChanged], None]] = None) -> pl.LazyFrame:
        """The lazy table a plot reads in the original, over the original's stored tables."""
        return self.original_place(self.original_graph.plot_from(plot_id), told)

    def plot_frame(self, plot_id: str, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, out_dir: Path, changed: List[str]) -> pl.DataFrame:
        """The table a plot reads in the copy, collected. The tables under it are those `copy_table` placed."""
        return self.place_frame(self.graph_of(loaded).plot_from(plot_id), loaded, keys, out_dir, self.told(changed, f"the table of the plot '{plot_id}'")).collect()

    # -- an audit step that cannot be applied
    def refuse(self, error: BaseException, places: List[str], attempt: Callable[[LoadedDataAnalysisRecipe, DataAnalysisRecipeKeys, Path, List[str]], object]) -> None:
        """Raise the error of the engine as an `AuditRunError` that names the audit step that causes it. `places` are the lists whose audit steps can
        cause it. One candidate is named at once; several are tried in order, the first N added to the original on their own (ids and reasons kept), in a
        scratch folder, and the first that fails is named. An error that no audit step can cause (the original's own) is raised as it is."""
        if failure_kind(error) == MACHINE:
            raise error                                                              # a failure of the machine is never told as a fault of a step or of the recipe
        candidates = [m for m in all_audit_steps(self.audit_raw) if m.place in places]
        if self.fails_without_audit(attempt):                                        # the original fails the same: no audit step is blamed, the recipe is
            fault = self.recipe_fault_of(error, places)
            if fault is not None:
                raise fault from error
            candidates = []
        if not candidates:
            plain = short_engine_text(without_counts(error), limit=900)
            if plain == str(error):
                raise error
            raise AuditRunError(plain) from error                                   # an error that no audit step causes still never shows the engine's plan
        culprit, own = (candidates[0], error) if len(candidates) == 1 else (self.first_failing_with_error(candidates, attempt) or (None, error))
        why = with_tip(short_engine_text(without_counts(own), limit=900), own)   # one line, without the engine's plan (D-0450: a step that cannot be applied ends as a plain error)
        if culprit is None:
            ids = ", ".join(f"{m.step_id} at {self.shown(m.place)}" for m in candidates)
            raise AuditRunError(f"An audit step cannot be applied; it is one of these, which together cannot be applied: {ids}. The engine says: {why}") from error
        why += self.removed_note(culprit, candidates, attempt)
        raise AuditRunError(f"The audit step {culprit.step_id} at {self.shown(culprit.place)} cannot be applied: {why}", culprit.step_id, culprit.place) from error

    def removed_note(self, culprit: AuditStep, ordered: List[AuditStep], attempt, skip=()) -> str:
        """FROM-EXPORT-FIX (the review's F2a): " Column 'x' was removed by step ID at PLACE." when the step `culprit` fails because an earlier step of `ordered` dropped
        the column it names, and nothing else; else "". Said only when it is certain: the earlier step is a column drop of that column, upstream of (or at) the place of the culprit, and
        the steps WITHOUT that drop (`skip` are the steps judged without) apply, run through `attempt`. Never guessed: a step whose column never existed gets no such line."""
        named = culprit.step.get("columns") if isinstance(culprit.step.get("columns"), list) else [culprit.step.get("column")]
        wanted = {c for c in named if isinstance(c, str)}
        if not wanted:
            return ""
        upstream = set(self.graph.lineage_back(culprit.place)) | {culprit.place} if culprit.place in self.graph.nodes() else {culprit.place}
        for earlier in ordered[:ordered.index(culprit)] if culprit in ordered else []:
            drops = earlier.step.get("columns") if earlier.step.get("action") == action_names.DROP else None
            hit = wanted & set(drops or [])
            if not hit or earlier.place not in upstream:
                continue
            rest = [m for m in ordered if m is not earlier and m.step_id not in skip]
            if rest and self.first_failing_with_error(rest, attempt) is None:
                return f" Column {sorted(hit)[0]!r} was removed by the step {earlier.step_id} at {self.shown(earlier.place)}."
        return ""

    def fails_without_audit(self, attempt) -> bool:
        """True when the original recipe, with no audit step, fails the same attempt: the failure is the author's, not an audit step's."""
        scratch = Path(tempfile.mkdtemp(prefix=".audit_probe_", dir=self.audit_dir))
        try:
            loaded = self.original      # the original as it is: a copy with no audit step but with the places the audit made is not a sound audit form
            attempt(loaded, self.orch.compute_data_analysis_recipe_keys(self.recipe_id, loaded=loaded), scratch, [])
            return False
        except Exception:
            return True
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def first_failing(self, candidates: List[AuditStep], attempt) -> Optional[AuditStep]:
        found = self.first_failing_with_error(candidates, attempt)
        return None if found is None else found[0]

    def first_failing_with_error(self, candidates: List[AuditStep], attempt) -> Optional[Tuple[AuditStep, BaseException]]:
        """The first of `candidates` (added to the original one after the other, in order) whose adding makes `attempt` fail, with the error it gives; None when none does."""
        scratch = Path(tempfile.mkdtemp(prefix=".audit_probe_", dir=self.audit_dir))
        try:
            for count in range(1, len(candidates) + 1):
                probe = without_empty_made_places(with_audit_steps(base_of(self.audit_raw), candidates[:count]), self.original.raw)    # the place that only a later step fills is not there yet
                loaded = loaded_from_resolved(self.original, probe, self.plans)
                try:
                    attempt(loaded, self.orch.compute_data_analysis_recipe_keys(self.recipe_id, loaded=loaded), scratch, [])
                except Exception as error:
                    return candidates[count - 1], error
            return None
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def later_failures(self, first_step_id: Optional[str], places: List[str], attempt) -> List["AuditRunError"]:
        """Every other audit step of `places` that fails by itself, found after the step `first_step_id` (FROM-EXPORT-FIX point 2): the search goes on with the table as it was BEFORE
        the steps already found, so a later step is judged without them. Each is an `AuditRunError` that names the step and its place and says which step was found first. Steps that
        only filter rows and drop columns make no column for a later step, so a step judged without an earlier one is judged on the table it would have had; when no step can be named for
        what still fails, the search stops there (the caller says nothing more than it knows)."""
        if first_step_id is None:
            return []
        gone = {first_step_id}
        found: List[AuditRunError] = []
        while True:
            remaining = [m for m in all_audit_steps(self.audit_raw) if m.place in places and m.step_id not in gone]
            hit = self.first_failing_with_error(remaining, attempt) if remaining else None
            if hit is None:
                return found
            step, error = hit
            why = with_tip(short_engine_text(without_counts(error), limit=900), error)
            ordered = [m for m in all_audit_steps(self.audit_raw) if m.place in places]
            why += self.removed_note(step, ordered, attempt, skip=gone)
            later = AuditRunError(f"The audit step {step.step_id} at {self.shown(step.place)} cannot be applied: {why}", step.step_id, step.place)
            later.found_after = first_step_id
            found.append(later)
            gone.add(step.step_id)

    def plot_places(self, plot_id: str) -> List[str]:
        """The places whose audit steps can break a plot: every place it is built from, the place its `from:` names included (an audit step there can take away a column that the plot needs).
        A plot holds no step of its own (D-1426)."""
        return [n for n in self.graph.lineage_back(f"P:{plot_id}") if self.graph.node(n).kind in recipe_tiers.PLACE_KINDS]

    # -- the whole run
    def run(self) -> AuditRun:
        places: Dict[str, PlaceRun] = {}
        for table in self.graph.collections():
            self.ensure_original(table)
        for table in self.graph.collections():
            try:
                for run in self.copy_table(table, self.audit_loaded, self.keys_audit, self.audit_dir, self.changed, tolerate=True):
                    places[run.node] = run
            except AuditRunError:
                raise
            except Exception as error:
                node = getattr(error, "failed_place", None) or f"T1:{table}"
                if self.recipe_fault_unneeded(error, node):
                    continue                                                       # the table's own fault, no audit step at it or below it: left out, read later it says its own error
                self.refuse(error, self.lineage_of(node), lambda loaded, keys, out, changed, node=node: self.build_node(node, loaded, keys, out, changed))
        plots: Dict[str, PlotRun] = {}
        failures: List[AuditRunError] = []     # every plot whose table cannot be built from the audit steps is named, not only the first (the export tells them all)
        for plot_id in self.graph.plots():
            key_original, key_audit = self.keys_original.plot_key_of(plot_id), self.keys_audit.plot_key_of(plot_id)
            if key_original == key_audit:
                plots[plot_id] = PlotRun(plot_id, key_original, key_audit, True, False)
                continue
            try:
                table_audit = self.plot_frame(plot_id, self.audit_loaded, self.keys_audit, self.audit_dir, self.changed)
            except Exception as error:
                if self.recipe_fault_unneeded(error, self.graph.plot_from(plot_id)):
                    plots[plot_id] = PlotRun(plot_id, key_original, key_audit, False, False)      # the plot fails by the recipe's own fault, no step is at its place or below: it says its own error when read
                    continue
                try:
                    self.refuse(error, self.plot_places(plot_id), lambda loaded, keys, out, changed, plot_id=plot_id: self.plot_frame(plot_id, loaded, keys, out, changed))
                except AuditRunError as refused:
                    failures.append(refused)
                    continue
            table_original = self.original_plot(plot_id, self.told(self.changed, f"the original's table of the plot '{plot_id}'")).collect()
            plots[plot_id] = PlotRun(plot_id, key_original, key_audit, False, not table_original.equals(table_audit))
        if failures:
            first = failures[0]
            texts = list(dict.fromkeys(str(f) for f in failures))      # the same step that breaks several plots is told once
            raise first if len(texts) == 1 else AuditRunError(" ".join(texts), first.step_id, first.place)
        self.clean(places)
        return AuditRun(self.recipe_id, self.audit_dir, places, plots, tuple(self.changed), self)

    def clean(self, places: Dict[str, PlaceRun]) -> None:
        """Take out of the audit's folder the stored tables that are the original's again: a leftover that cannot be served today can be served by a
        later bug (rules_verification_testing.md section 9)."""
        for run in places.values():
            if run.source in (FROM_ORIGINAL, NONE):
                found = self.graph.node(run.node)
                path = tier1_path_for(self.audit_dir, self.recipe_id, found.name) if found.kind == "T1" else tier2_path_for(tier1_path_for(self.audit_dir, self.recipe_id, found.table), found.name)
                path.unlink(missing_ok=True)


def _snapshot(folder: Path) -> Dict[str, tuple]:
    """{path relative to `folder`: (size, modification time)} of every file now in the audit folder (empty when it does not exist)."""
    if not folder.is_dir():
        return {}
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns) for p in folder.rglob("*") if p.is_file()}


def _rollback(folder: Path, before: Dict[str, tuple], created: bool) -> None:
    """After a run that did not finish (a refused step, any error, an interrupt): take out of the audit folder what THIS run built, so that nothing is left
    that should be gone (rules_verification_testing.md section 9).

    The rule: a file that is not in `before` (the run created it) or whose size or modification time differs from `before` (the run replaced it) is removed;
    a file that was there before and was not touched stays, so a table that a previous successful run of the same copy left, and that this run only read,
    is still served. The folder itself is removed when this run created it and it is empty. The original's folder is never touched here: `run_audit` refuses an audit folder that is, holds or lies inside the original's folder before anything is built, so it is not inside the folder this function cleans."""
    if not folder.is_dir():
        return
    for path in sorted(folder.rglob("*"), reverse=True):
        if path.is_file() and before.get(str(path.relative_to(folder))) != (path.stat().st_size, path.stat().st_mtime_ns):
            path.unlink(missing_ok=True)
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    if created and not any(folder.iterdir()):
        folder.rmdir()


def _failed_at(error: BaseException, node: str) -> None:
    """Remember on the error the place of the copy whose build failed (the first one that does): the run judges THAT place, not the whole table."""
    if getattr(error, "failed_place", None) is None:
        try:
            error.failed_place = node
        except (AttributeError, TypeError):
            pass


def steps_judged_through(audit_recipe: dict, graph: RecipeGraph, place: Optional[str]) -> List[str]:
    """The ids of the audit steps written AT `place` or BELOW it: they are judged on the table of `place`, so a fault of the recipe there stops them from being judged."""
    if not place or not graph.has_node(place):
        return []
    return [s.step_id for s in all_audit_steps(audit_recipe) if s.place == place or (graph.has_node(s.place) and place in graph.lineage_back(s.place))]


def reference_table(run: AuditRun, loaded: LoadedDataAnalysisRecipe, out_dir: Path, node: str) -> pl.LazyFrame:
    """The table of the graph node `node` (a place, or a plot: the table it reads) in `loaded`, the original of the run `run` with the removal done at the start
    (`table_keys.loaded_for_source_removal`), built into `out_dir`; a table whose key equals the original's is read from the original's stored table. LAZY. The engine's own error when it
    cannot be built."""
    context = run.context
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    other = _Run(context.orch, context.recipe_id, loaded.raw, context.original_dir, Path(out_dir), context.original, context.plans, loaded=loaded)
    if node.startswith("P:"):
        node = other.graph.plot_from(node[2:])
    other.copy_table(other.graph.node(node).table, loaded, other.keys_audit, other.audit_dir, [])
    return other.place_frame(node, loaded, other.keys_audit, other.audit_dir)


def run_audit(orchestrator: DataOrchestrator, recipe_id: str, audit_recipe: dict, original_dir: Path, audit_dir: Path, *, built_dir: Optional[Path] = None) -> AuditRun:
    """Build every table and every plot table of an audit copy, reusing the original's stored tables where the keys are equal; say which plots are affected.

    `original_dir` holds the original's stored tables (`<recipe id>@<table>.parquet`, `<recipe id>@<table>__T2.parquet`); `audit_dir` is the audit's own folder and must be another
    folder. Raises `AuditRunError` when the copy is not a copy of the original plus audit steps in the `steps` of their tiers (`integrity_errors`), when the
    folders are the same or one lies inside the other (symlinks followed), or when an audit step cannot be applied (naming its id and its place). Changes neither the original's recipe nor the audit copy. A run that does not finish (a refused step, any error, an interrupt)
    leaves in the audit folder nothing that it built (`_rollback`). `built_dir`: see `take_built`."""
    original_dir, audit_dir = Path(original_dir), Path(audit_dir)
    original_real, audit_real = original_dir.resolve(), audit_dir.resolve()
    if original_real == audit_real:
        raise AuditRunError("The audit's stored tables go in a folder of their own, never in the folder of the original's tables.")
    # Symlinks are followed. A run that does not finish removes what it built in the audit folder (`_rollback`): that folder must never hold the original's tables.
    if audit_real.is_relative_to(original_real) or original_real.is_relative_to(audit_real):
        raise AuditRunError("The audit's stored tables go in a folder of their own: the folder of the audit and the folder of the original's tables must not be one inside the other.")
    original = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id))
    plans = kept_plan_book(orchestrator, recipe_id, original)   # the engine's plan of the original (LBFB step 0b): nothing is built or stored by it
    problems = integrity_errors(audit_recipe, original.raw, plans)
    if problems:
        raise AuditRunError(integrity_refusal(problems))
    created = not audit_dir.exists()
    before = _snapshot(audit_dir)
    audit_dir.mkdir(parents=True, exist_ok=True)
    try:
        return _Run(orchestrator, recipe_id, audit_recipe, original_dir, audit_dir, original, plans, built_dir=built_dir).run()
    except BaseException:
        _rollback(audit_dir, before, created)
        raise


def explain_failure(orchestrator: DataOrchestrator, recipe_id: str, audit_recipe: dict, original_dir: Path, audit_dir: Path, error: BaseException, *,
                    node: Optional[str] = None, plot: Optional[str] = None) -> BaseException:
    """The error of a read of the audit copy (the place `node`, or the table of the plot `plot`), as an `AuditRunError` that names the audit step that causes it (`_Run.refuse`: the one way a
    failing step is found), or `error` itself when no audit step causes it (the original's own fault). Builds nothing in the original's folder; the probes are built under `audit_dir`."""
    original = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id))
    run = _Run(orchestrator, recipe_id, audit_recipe, Path(original_dir), Path(audit_dir), original, kept_plan_book(orchestrator, recipe_id, original))
    places = run.plot_places(plot) if plot else [n for n in [node, *run.graph.lineage_back(node)] if run.graph.node(n).kind in recipe_tiers.PLACE_KINDS]

    def attempt(loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, out: Path, changed: List[str]) -> None:
        graph = run.graph_of(loaded)
        target = graph.plot_from(plot) if plot else node
        while not graph.has_node(target):         # a recipe tried with fewer steps does not hold a place that only a later step made: what it starts from is read (a failure there is a failure)
            target = run.graph.parents(target)[0]
        run.copy_table(graph.node(target).table, loaded, keys, out, changed)
        run.place_frame(target, loaded, keys, out).collect_schema()

    try:
        run.refuse(error, places, attempt)
    except BaseException as refused:             # `refuse` always raises: the named step, or the error as it was
        if isinstance(refused, AuditRunError) and refused.step_id:
            refused.later = run.later_failures(refused.step_id, places, attempt)      # every other step of the same lineage that fails by itself, judged without the first one
        return refused
    return error

