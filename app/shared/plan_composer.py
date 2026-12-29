# engine: python-polars (reads the column plan from a Polars LazyFrame with its schema call)
"""The plan of every place of a recipe, composed by the build's own code and never built or stored (LBFB step 0b, D-0325).

D-0325: "the list of places where a column exists is found by asking the engine for the plan of every place (names and types), in HOME and in the audit". This
module is that question. It returns the plan book (`utils.plan_book.PlanBook`) the lineage walk reads: for every node of the recipe graph (a source table,
the tier 1, the tier 2 of a table or a join, a named T3) and every k, the columns (name, engine type) after k steps.

HOW IT IS MADE. The build composes a table from lazy frames and then stores it; it never needed the composition apart from the storing. The pieces that choose and
run it are functions of `app/shared/build.py` (`ingredient_parts`, `join_parts`, `tier2_parts`, `tier3_parts`, `tier3_frames`) and the build calls
the same ones: this module calls them and reads `collect_schema()` of the lazy frame after each step. No table is collected, no file is written, no key is made
(only a pivot, a sample or a describe read rows while the plan is made, and a few checks of the assembler read some, as in the build). So "the plan equals the
real run" is true because there is one code, and a standing test (`app/tests/test_plan_composer_places.py`, `app/tests/test_plan_composer_audit.py`) compares it with the tables really built on every shipped
recipe. The order of the places comes from `opening_build.plan_places`; the sources and the tables that are not stored (a table that only a join reads, a tier 2
nobody has steps for) are composed where a later place needs them, memoised, so each place is composed once.

A FAILURE IS A VALUE (D-0176, D-0342). A step that cannot be planned gives a `PlanFailure` with the engine's own sentence (and the table, tier and step) as the
entry of that place and of every place below it (k and the places that read it), so the walk greys them and says why; nothing is raised for a fault of the recipe
or its data (a missing file, a step naming a column the table does not have, a refused engine, audit steps in a recipe that is not an audit copy). The book has an
entry for EVERY (node, k) of the graph: `compose_plan_book` raises `PlanComposerBug` (a bug of this module, never a fault of the recipe) if one is missing. A
recipe that cannot be drawn as a graph has no places: `RecipeGraphError` goes up (the walk needs the graph too).

TWO CHOICES OF THE BUILDER (PROVISIONAL, not decided):
1. a failure below a failing place keeps the engine's sentence and where it first failed (`PlanFailure.node`, `.step`), not the place it is read at;
2. a join with no step and more than one ingredient has no plan (the build says "No step list and no ingredients"): its entry is that failure.

Pure: no Shiny, no write. It reads the data files the way the build does (`app.shared.build.ingredient_parts`, with the file of each table this view reads:
`locator` of the caller: `DataOrchestrator`, or BLUEPRINT's `DraftTableReader`).

Consumed by: app/blueprint/preview_service.py (the split of the empty values under a plot), app/modules/audit_run.py (the gate of an audit step), libs/utils/src/utils/table_keys.py, app/modules/session_manager.py, app/handlers/filter_and_audit_handlers.py, app/tests/test_plan_composer_places.py, app/tests/test_plan_composer_audit.py.
If deleted: the walk and the gate of a key drop have no engine plan, only the names the recipe declares.

# @deps
# provides: function:compose, function:compose_plan_book, function:kept_plan_book, function:composition_order, class:Composition, class:PlanComposerBug, function:plan_book_for_the_gate
# consumes: app/shared/build.py (ingredient_parts, join_parts, tier2_parts, tier3_parts, tier3_frames, schemas_of, refuse_an_unsound_audit_form: the parts of the build, BP-S8b, BP-S8c), app/shared/opening_build.py (plan_places), libs/utils/src/utils/build_failure.py (step_failure_error, text_without_counts, with_tip), libs/utils/src/utils/plan_book.py, libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/place_names.py, libs/utils/src/utils/config_loader.py, app/shared/reuse.py
# consumed_by: app/blueprint/preview_service.py, app/tests/test_plan_composer_places.py, app/tests/test_plan_composer_audit.py, app/modules/audit_run.py, libs/utils/src/utils/table_keys.py, app/modules/session_manager.py, app/handlers/filter_and_audit_handlers.py
# doc: .claude/knowledge/decision_ledger.md (D-0325, D-0351, D-0358, D-0195, D-0326, D-0342, D-0176)
# @end_deps
"""
from __future__ import annotations

import copy
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol, Tuple, Union

from utils.place_names import place_name
from utils.build_failure import step_failure_error, text_without_counts, with_tip
from app.shared.opening_build import PLOT, TIER1, plan_places
from app.shared.reuse import computing_anew
from app.shared.build import ingredient_parts, join_parts, refuse_an_unsound_audit_form, schemas_of, tier2_parts, tier3_frames, tier3_parts
from utils import recipe_tiers
from app.shared.failure_kind import RECIPE, failure_kind
from utils.plan_book import CAUSE_LIMIT, CAUSE_OTHER, CAUSE_RECIPE, Plan, PlanBook, PlanFailure
from utils.config_loader import ConfigManager
from utils.errors import RecipeLoadError
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph

PlanOrFailure = Union[Plan, PlanFailure]


class TableSource(Protocol):
    """What the composer asks of the caller to read a table: HOME gives its `DataOrchestrator`, BLUEPRINT the reader of its draft."""
    read_memo: Any

    def locator(self, recipe_id: Optional[str]) -> Any: ...
_NO_TIP = ""   # the sentence is data: the engine's words, no advice of ours


class PlanComposerBug(RuntimeError):
    """The book is not complete: a place of the graph was not composed. A bug of this module, never a fault of the recipe."""


_LOG = logging.getLogger(__name__)

BUG_NOTICE = ("The check of the column could not be run because of an error of the app, not of your recipe. Nothing was changed. "
              "Please report it; the details are in the log.")


def plan_book_for_the_gate(compose: Any, tell: Any) -> Optional[PlanBook]:
    """The plan book `compose()` makes, for the rule of a key drop, or None when there is truly no plan.

    None only when no plan is possible for a reason the user or the recipe owns: no recipe is open (a `RuntimeError` of the caller), a recipe that cannot be read
    (`RecipeLoadError`) or drawn as a graph (`RecipeGraphError`), a file that cannot be read (`OSError`). The rule then reads only the names the recipe declares: a drop it cannot follow is refused, "The app cannot YET follow ..." (D-0460). A `PlanComposerBug` is a fault of
    the app: it is logged with its cause, `tell(BUG_NOTICE)` shows the plain notice, and the bug is raised again, never shown as "cannot tell"."""
    try:
        return compose()
    except PlanComposerBug:
        _LOG.exception("The plan book of the open recipe could not be composed: a bug of the plan composer")
        tell(BUG_NOTICE)
        raise
    except (RecipeGraphError, RecipeLoadError, RuntimeError, OSError):
        return None


def _plan_of(lf: Any) -> Plan:
    return Plan.of((name, str(kind)) for name, kind in lf.collect_schema().items())


def _failure(error: BaseException, node: str, step: Optional[int]) -> PlanFailure:
    """The engine's sentence as data: the plain error of the build when it is one (it names the table, tier and step), else the error's text. The cause is decided HERE, once: a kind
    `failure_kind` knows as a fault of the recipe or its data is CAUSE_RECIPE; a failure of the machine and anything else (a bug of the app) is CAUSE_OTHER, never blamed on the recipe."""
    text = text_without_counts(str(error).strip())     # the plan reads no rows except for an eager step (pivot, sample, describe), whose count is that of one piece
    cause = CAUSE_RECIPE if failure_kind(error) == RECIPE else CAUSE_OTHER
    return PlanFailure(with_tip(text, error), node, step, cause)


@dataclass(frozen=True)
class Composition:
    """What one composition made: the book and the graph of the recipe."""
    book: PlanBook
    graph: RecipeGraph


class _Composer:
    """The state of one composition: the orchestrator, the recipe, the graph, the frames at the end of every node already composed, the book."""

    def __init__(self, source: TableSource, recipe_id: str, loaded: Any, graph: RecipeGraph) -> None:
        self.source = source
        self.recipe_id = recipe_id
        self.loaded = loaded
        self.raw = loaded.raw
        self.graph = graph
        self.schemas = schemas_of(self.raw)
        self.locate = source.locator(recipe_id)   # the file of each table in this view (the caller's half of the read)
        self.entries: Dict[Tuple[str, int], PlanOrFailure] = {}
        self.frames: Dict[str, Any] = {}               # node id -> the lazy table at the end of the node (only when its plan is a Plan)
        self.sources: Dict[str, Any] = {}              # schema id -> (lazy source table, engine, tier-1 steps) or the error of reading it

    # ------------------------------------------------------------------ the entries
    def _fail_from(self, nid: str, first: int, failure: PlanFailure) -> PlanFailure:
        """Entries `first`..n of `nid` are the failure; the engine's sentence and its first place are kept."""
        for k in range(first, len(self.graph.node(nid).steps) + 1):
            self.entries[(nid, k)] = failure
        return failure

    def _finish(self, nid: str, plan: PlanOrFailure, lf: Any = None) -> PlanOrFailure:
        if isinstance(plan, Plan) and lf is not None:
            self.frames[nid] = lf
        return plan

    def end(self, nid: str) -> PlanOrFailure:
        """The plan at the end of the node, composing the node (and what it reads) on the first ask."""
        n = len(self.graph.node(nid).steps)
        if (nid, n) not in self.entries:
            self._compose(nid)
        return self.entries[(nid, n)]

    def _compose(self, nid: str) -> None:
        node = self.graph.node(nid)
        try:
            if node.kind == "DS":
                self._source(node)
            elif node.kind == "T1" and node.collection_kind == "schema":
                self._tier1_schema(node)
            elif node.kind == "T1":
                self._tier1_join(node)
            elif node.kind == "T2":
                self._tier2(node)
            elif node.kind in ("T3", recipe_tiers.PLOT_STEPS):
                self._tier3(node)
            else:
                self._figure(node)
        except Exception as error:   # a fault of the recipe or its data that no step of the code above owned: still a value of the book
            self._fail_from(nid, 0, _failure(error, nid, None))
        for k in range(len(node.steps) + 1):
            if (nid, k) not in self.entries:
                raise PlanComposerBug(f"no plan for {nid} after {k} step(s)")

    # ------------------------------------------------------------------ one place of each kind
    def _read(self, schema_id: str) -> Any:
        if schema_id not in self.sources:
            try:
                self.sources[schema_id] = ingredient_parts(schema_id, self.schemas[schema_id], self.raw, self.locate, self.source.read_memo)
            except Exception as error:
                self.sources[schema_id] = error
        found = self.sources[schema_id]
        if isinstance(found, Exception):
            raise found
        return found

    def _source(self, node: Any) -> None:
        lf, _, _ = self._read(node.name)
        self.entries[(node.id, 0)] = self._finish(node.id, _plan_of(lf), lf)

    def _steps_agree(self, node: Any, steps: list) -> Optional[PlanFailure]:
        if len(steps) != len(node.steps):
            return PlanFailure(f"The build runs {len(steps)} step(s) at {node.id} and the recipe graph counts {len(node.steps)}; the plan of this place is not given.", node.id, None, CAUSE_LIMIT)
        return None

    def _tier1_schema(self, node: Any) -> None:
        nid = node.id
        before = self.end(f"DS:{node.name}")
        if isinstance(before, PlanFailure):
            self._fail_from(nid, 0, before)
            return
        _, engine, rules = self._read(node.name)
        mismatch = self._steps_agree(node, rules)
        if mismatch:
            self._fail_from(nid, 0, mismatch)
            return
        self.entries[(nid, 0)] = before
        self._steps(node, engine, self.frames[f"DS:{node.name}"], rules, place_name(self.raw, nid, self.graph))

    def _steps(self, node: Any, engine: Any, lf: Any, steps: list, where: str) -> None:
        """Run the steps of `node` one at a time through the build's runner and read the schema after each; the first that cannot be planned fails it and what is below."""
        nid = node.id
        runner = engine.wrangler()
        for k, step in enumerate(steps, start=1):
            try:
                lf = runner.run(lf, [copy.deepcopy(step)])
                plan = _plan_of(lf)
            except Exception as error:
                self._fail_from(nid, k, _failure(step_failure_error(where, steps, k, error, _NO_TIP), nid, k))
                return
            self.entries[(nid, k)] = plan
        self._finish(nid, self.entries[(nid, len(steps))], lf)

    def _tier1_join(self, node: Any) -> None:
        nid = node.id
        spec = self.raw.get("joins", {}).get(node.name)   # as the build reads it (`_materialize_tier1`)
        ingredients: Dict[str, Any] = {}
        for ds_id in dict.fromkeys(recipe_tiers.join_from(spec)):
            if ds_id not in self.schemas:
                continue
            end = self.end(f"T1:{ds_id}")
            if isinstance(end, PlanFailure):
                self._fail_from(nid, 0, end)
                return
            ingredients[ds_id] = self.frames[f"T1:{ds_id}"]
        parts = join_parts(self.recipe_id, self.raw, node.name, spec, ingredients, self.schemas)
        mismatch = self._steps_agree(node, parts.steps)
        if mismatch:
            self._fail_from(nid, 0, mismatch)
            return
        where = place_name(self.raw, nid, self.graph)
        steps = parts.steps
        if not steps:   # an empty list: the build assembles nothing and fails unless one ingredient is the whole table
            try:
                lf = parts.new_assembler().assemble([])
                self.entries[(nid, 0)] = self._finish(nid, _plan_of(lf), lf)
            except Exception as error:
                self._fail_from(nid, 0, _failure(error, nid, None))
            return
        base = self.end(f"T1:{parts.ingredient_ids[0]}")
        self.entries[(nid, 0)] = base
        lf = None
        for k in range(1, len(steps) + 1):
            try:
                lf = parts.new_assembler().assemble(copy.deepcopy(steps[:k]))
                plan = _plan_of(lf)
            except Exception as error:
                self._fail_from(nid, k, _failure(step_failure_error(where, steps, k, error, _NO_TIP), nid, k))
                return
            self.entries[(nid, k)] = plan
        self._finish(nid, self.entries[(nid, len(steps))], lf)

    def _tier2(self, node: Any) -> None:
        nid = node.id
        before = self.end(f"T1:{node.table}")
        if isinstance(before, PlanFailure):
            self._fail_from(nid, 0, before)
            return
        engine, steps = tier2_parts(self.raw, node.name)
        mismatch = self._steps_agree(node, steps)
        if mismatch:
            self._fail_from(nid, 0, mismatch)
            return
        self.entries[(nid, 0)] = before
        self._steps(node, engine, self.frames[f"T1:{node.table}"], steps, place_name(self.raw, nid, self.graph))

    def _tier3(self, node: Any) -> None:
        nid = node.id
        read = self.graph.parents(nid)[0]                      # the named T2 it reads (`from:`, D-1470); the named T3 for the steps for one plot (D-1612)
        before = self.end(read)
        if isinstance(before, PlanFailure):
            self._fail_from(nid, 0, before)
            return
        _, _, engine, steps = tier3_parts(self.recipe_id, self.raw, node.name)
        mismatch = self._steps_agree(node, steps)
        if mismatch:
            self._fail_from(nid, 0, mismatch)
            return
        self.entries[(nid, 0)] = before
        lf = self.frames[read]
        done = 0
        frames = tier3_frames(engine.wrangler(), lf, steps, self.recipe_id, node.name, raw=self.raw)
        try:
            for done, lf in frames:
                self.entries[(nid, done)] = _plan_of(lf)
        except Exception as error:
            self._fail_from(nid, done + 1, _failure(error, nid, done + 1))
            return
        self._finish(nid, self.entries[(nid, len(steps))], lf)

    def _figure(self, node: Any) -> None:
        """A figure (`P:<plot>`) holds no step (D-1426): its plan is the plan of the place its `from:` names."""
        nid = node.id
        read = self.graph.parents(nid)[0]
        before = self.end(read)
        if isinstance(before, PlanFailure):
            self._fail_from(nid, 0, before)
            return
        self.entries[(nid, 0)] = before
        self._finish(nid, before, self.frames.get(read))


def compose(source: TableSource, recipe_id: str, loaded: Any, graph: Optional[RecipeGraph] = None) -> Composition:
    """The plan of every place of `loaded` (the original recipe, or an audit copy in the form `table_keys.loaded_from_resolved` gives).

    `graph` is the graph of the same recipe when the caller has it (the walk needs it too); else it is built from `loaded.raw` (and `RecipeGraphError` goes up when
    the recipe cannot be drawn). Nothing is built, stored or keyed. A place that cannot be planned is a `PlanFailure` entry, with the places below it; nothing is raised
    for a fault of the recipe or its data."""
    graph = graph or build_graph(loaded.raw)
    composer = _Composer(source, recipe_id, loaded, graph)
    try:
        refuse_an_unsound_audit_form(loaded, recipe_id)
    except Exception as error:   # the engine refuses every build of this recipe: every place is the same failure
        failure = _failure(error, "", None)
        return Composition(PlanBook({(nid, k): failure for nid in graph.nodes() for k in range(len(graph.node(nid).steps) + 1)}), graph)
    for nid in composition_order(loaded.raw, graph):
        composer.end(nid)
    return Composition(PlanBook(composer.entries), graph)


def compose_plan_book(source: TableSource, recipe_id: str, loaded: Any, graph: Optional[RecipeGraph] = None) -> PlanBook:
    """The plan book of `loaded` (see `compose`): what the walk and the gate of a key drop read."""
    return compose(source, recipe_id, loaded, graph).book


_KEPT_BOOKS = 4      # recipes whose plan is kept at the same time, per source


def _keys_to_keep_by(source: TableSource, recipe_id: str, loaded: Any) -> Any:
    """The keys of the recipe and its data files as they are now, or None when they cannot be read."""
    try:
        return source.compute_data_analysis_recipe_keys(recipe_id, loaded=loaded)
    except Exception as error:      # the composer says what is wrong with the recipe or its files; nothing is kept
        _LOG.debug("The plan of %s is not kept: %s", recipe_id, error)
        return None


def kept_plan_book(source: TableSource, recipe_id: str, loaded: Any) -> PlanBook:
    """`compose_plan_book` of an ORIGINAL recipe, kept on `source` while the recipe (`loaded.signature`) and the content of every data file (`data_batch_hash`) are the
    same, read anew at every call: the one memo of the plan, for HOME and for the audit run. The keys are read again after the composition, and the book is kept only when
    the data are still the same (a change that is undone while it is composed stays unseen). Not kept: a book with a failure that is not the fault of the recipe or its
    data (a machine fault, asked again next time), a recipe whose keys cannot be read or that has a table without a file, and a recipe that is not read from a file (an
    audit copy, `loaded_for_source_removal`: it has the signature of its original, so it neither gets nor leaves a book). `source` gives
    `compute_data_analysis_recipe_keys` (`DataOrchestrator`); a source without it composes every time."""
    keys = None
    if not computing_anew() and isinstance(loaded.config, ConfigManager):
        keys = _keys_to_keep_by(source, recipe_id, loaded)
    if keys is None or keys.without_file:
        return compose_plan_book(source, recipe_id, loaded)
    kept: Dict[tuple, PlanBook] = source.__dict__.setdefault("_kept_plan_books", {})
    key = (recipe_id, loaded.signature, keys.data_batch_hash)
    if key not in kept:
        book = compose_plan_book(source, recipe_id, loaded)
        if any(failure.cause == CAUSE_OTHER for failure in book.failures()):
            return book
        after = _keys_to_keep_by(source, recipe_id, loaded)
        if after is None or after.without_file or after.data_batch_hash != keys.data_batch_hash:
            return book
        while len(kept) >= _KEPT_BOOKS:
            del kept[next(iter(kept))]
        kept[key] = book
    return kept[key]


def composition_order(raw: dict, graph: RecipeGraph) -> List[str]:
    """The nodes in the order they are composed: first the places the opening builds, in ITS order (`opening_build.plan_places`: tier 1 of every collection, then the tier 2 of those
    with steps, then the tier 3 of the plots with steps), then every other node of the graph (a source, a table only a join reads, an empty tier 2 or 3), so the book
    is complete. What a place reads is composed before it, once."""
    order: List[str] = []
    for kind, ident, _ in plan_places(raw):
        nid = f"P:{ident}" if kind == PLOT else f"T1:{ident}" if kind == TIER1 else recipe_tiers.place_node(raw, ident)
        if graph.has_node(nid) and nid not in order:
            order.append(nid)
    return order + [nid for nid in graph.nodes() if nid not in order]
