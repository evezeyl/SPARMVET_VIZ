# engine: python-polars (collects the first rows and the row count of a previewed Polars LazyFrame)
"""BLUEPRINT's preview: the table at a place of a draft recipe, built by HOME's own build (design round 2, section 4; slice BP-S13; D-1137, D-1144, D-0009, D-0068).

WHAT IT SHOWS. A place is the tier 1 of a table or a join, a named T2 or a named T3 of the draft, after a step: `Place(name, tier, step)` (`name` is the id of the table,
the join or the named place; a named place is found by its own id, one name space, D-1463). A plot draws the place its `from:` names (`place_of_plot`). `step` None is the table after the last step of the tier, `step` k the table after its
first k steps (0: before the first step). `preview(place)` gives the first rows of that table, its row count and its columns (`Preview`), or the plain error of
the first step that fails, with the table after the step before it (`PreviewFailed`). `step_rows(place)` gives the rows after each step of the tier (only when the
screen asks: only what is on screen is computed). `draw(plot_id)` draws the plot from its table (`Drawn`, the caller closes the figure). `opening()` runs HOME's opening on the draft
(`app/shared/opening_build.py`: every table, every plot drawn once), for "What HOME would say".

ONE BUILD (D-1137). Every table is built by the parts of `app/shared/build.py` that HOME's orchestrator calls: `ingredient_parts` (the read as HOME reads it: the
declared types, the full read check, the completion of the ids; the engine and the steps of tier 1), `join_parts` and its assembler, `tier2_parts`, `tier3_parts`
and `tier3_frames`, `draw_plot`, and the failure explanations `explain_*_failure` (the table, the tier and the step, D-0176). What this module adds is only
the order HOME builds in (a source table, or the tables of `from:` then the join; then tier 2; then tier 3) and a prefix of the steps of a tier, the way the failure
explanations already run one. `app/tests/test_blueprint_preview_service.py` compares the tables with HOME's build on the same files.

ITS OWN FOLDER (D-1144; the trial-folder pattern of `app/modules/steps_effect.py`). The full table of a tier is stored in `<session>/preview/` with the names of
`tier1_path_for`, `tier2_path_for`, `tier3_path_for` and the keys of `utils.table_keys` (the key in the footer, served again only under the same key, ADR-089,
ADR-101), so a tier 2 or a plot reads the stored tier 1 and does not build it again. The folder is refused when it does not lie inside the session's own folder
(a link could point it at HOME's folders); it is emptied when the service starts and when the recipe's files or the data change (the file-set hash of the recipe
and the hash of the data), at the moment the change is seen. Two sessions have two folders. A table of a prefix is never stored. HOME's folders are never read
or written: the files are those the draft's example-data file lists (`DraftTableReader.locate`; a table with no file says so in plain words, D-0968).

ERRORS (D-0068). A fault of the recipe or its data (`app.shared.failure_kind`, RECIPE) is shown as the recipe's, with the build's plain words; a failure of the
machine (no space, no right) as the machine's; anything else as "a fault of the app, not of your recipe: report it". Building is never blocked (D-0009): a
preview that fails says why and nothing else changes.

PROVISIONAL (the builder's, MINE in the design; the owner has not seen them): the number of rows shown (100, the design's PROPOSAL), the names, every sentence,
that the folder is emptied when the service starts (two services on one session would empty each other's tables: one service per open session), that a join
has no step 0 (before its first step there are only the tables of its `from:`, each previewed by its own name), and that the tables are stored on disk rather than kept
in memory (measured on the demo recipe, `app/tests/debug_preview_cost.py`: the write adds about 30 ms to a first look, a second look reads the stored table in
about 45 ms, and the store is the one HOME uses; `.claude/design/spaces/BLUEPRINT.md` section 4, Built state).

Consumed by: app/tests/test_blueprint_preview_service.py, app/tests/debug_preview_cost.py (the screen, slice S18, is next). If deleted: BLUEPRINT has no preview.

# @deps
# provides: method:PreviewService.opening, class:PreviewService, class:Place, class:Preview, class:PreviewFailed, class:StepRows, class:Drawn, class:NotDrawn, constant:HEAD_ROWS, constant:COUNT_ROWS_LIMIT, function:marker_columns
# consumes: app/shared/opening_build.py (run_opening, OpeningResult), app/shared/build.py (draw_plot_proof, ingredient_parts, join_parts, tier2_parts, tier3_parts, tier3_frames, schemas_of, store_table, tier1_path_for, tier2_path_for, tier3_path_for, TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META, explain_table_failure, explain_join_failure, explain_tier2_failure, explain_tier3_failure, draw_plot, FailedAt), app/shared/engines.py (PlotEngines), app/shared/plot_rows_line.py (plot_lines, place_origins), app/shared/plan_composer.py (compose_plan_book), libs/utils/src/utils/recipe_graph.py (build_graph), app/shared/failure_kind.py (failure_kind), app/blueprint/draft_reader.py (DraftTableReader: the files of the draft and the no-file words), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe, data_analysis_recipe_keys, dataset_file_hashes, place_key_of), libs/transformer/src/transformer/anchor.py (read_anchor_if_key), libs/blueprint_arch/src/blueprint_arch/draft_session.py (DraftSession, PREVIEW_DIR), libs/utils/src/utils/id_completion.py (participants), libs/ingestion/src/ingestion/ingestor.py (file_kind, parquet_lines), libs/utils/src/utils/action_names.py (TIER1_ONLY)
# consumed_by: app/tests/test_blueprint_preview_service.py, app/tests/debug_preview_cost.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 4, slice S13), .claude/knowledge/decision_ledger.md (D-1137, D-1144, D-0009, D-0068, D-0176, D-0968), .claude/rules/rules_data_engine.md
# @end_deps
"""
from __future__ import annotations

import contextlib
import copy
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

import polars as pl

from app.blueprint.draft_reader import DraftTableReader
from app.shared.build import (rows_of, TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META, FailedAt, broken_table_of_join, explain_join_failure, explain_table_failure, explain_tier2_failure,
                              explain_tier3_failure, draw_plot, draw_plot_proof, ingredient_parts, join_parts, schemas_of, store_table, tier1_path_for, tier2_parts,
                              tier2_path_for, tier3_frames, tier3_parts, tier3_path_for)
from app.shared.engines import PlotEngines
from app.shared.failure_kind import MACHINE, RECIPE, failure_kind
from app.shared.opening_build import OpeningResult, run_opening
from app.shared.plan_composer import compose_plan_book
from app.shared.plot_rows_line import place_origins, plot_lines
from blueprint_arch.draft_session import PREVIEW_DIR, DraftSession
from ingestion.ingestor import file_kind, parquet_lines
from transformer.anchor import read_anchor_if_key
from utils.links import is_any_link
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.recipe_place import RecipeLines, add_place
from utils.recipe_tiers import join_from, named_place_index, plot_entries
from utils.id_completion import participants
from utils import action_names
from utils.table_keys import DataAnalysisRecipeKeys, LoadedDataAnalysisRecipe, data_analysis_recipe_keys, dataset_file_hashes, load_data_analysis_recipe

# How many rows of a table the preview shows (design section 4: "the first 100 rows", PROPOSAL there). PROVISIONAL.
HEAD_ROWS = 100
# Above this many rows in the data files of the tables of a join step the matching ids are not counted: the tables are read and built again for the count, on the screen's only
# loop (measured: 23 s at 1 million rows in each of two tables). PROVISIONAL.
COUNT_ROWS_LIMIT = 200_000

APP_FAULT = "This is a fault of the app, not of your recipe: report it."     # D-0068 (PROVISIONAL words)
MACHINE_FAULT = "The computer could not do it (no space, no memory or no right to write in the session's folder); nothing in the recipe is wrong."


@dataclass(frozen=True)
class Place:
    """A place of the draft: tier 1 of a table or a join (`name` its id, `tier` 1), a named T2 (`name` its id, `tier` 2) or a named T3 (`name` its id, `tier` 3), and the
    step after which the table is shown (None: after the last step of the place; 0: before the first). A plot has no place of its own: it draws the place its `from:` names."""
    name: str
    tier: int
    step: Optional[int] = None


@dataclass(frozen=True)
class Preview:
    """The table at a place: its first `HEAD_ROWS` rows (`head`), its row count, its columns ((name, type) in order), the number of steps of the tier, the key
    of the stored table (None for a table after a prefix of the steps, which is never stored)."""
    place: Place
    head: pl.DataFrame
    rows: int
    columns: tuple
    steps: int
    key: Optional[str] = None


@dataclass(frozen=True)
class PreviewFailed:
    """Why the table at a place cannot be shown. `text` and `tip`: the plain error (the build's own words for a fault of the recipe); `kind`: "recipe",
    "machine" or "app" (D-0068). `failed_at`: the table, tier and step the build found failing (`app.shared.build.FailedAt`); it may be a place upstream of the
    one asked (a join whose source table fails names the table), and then the place asked is "not built". `before`: the table after the step before the failing
    one, when the failing step is in the place asked (design section 4, point 4)."""
    place: Place
    text: str
    tip: str
    kind: str
    failed_at: Optional[FailedAt] = None
    before: Optional[Preview] = None

    @property
    def not_built(self) -> bool:
        """True when the failure is upstream of the place asked (another table, or an earlier tier): the place itself was not reached."""
        at = self.failed_at
        return at is not None and (at.name, at.tier) != (self.place.name, self.place.tier)


@dataclass(frozen=True)
class StepRows:
    """The rows after each step of the tier of a place: ((step number, action, rows), ...), from step 0 (the table before the first step). `failed`: the
    error of the first step that fails; the steps after it have no row count. `start`: for a join, which has no step 0, the rows of the table its first step
    starts from (the first of its `from:`); None when that is not known. `added`: {number of a join step: the lines after it that hold a line the completion of
    the ids added, or None when that number is not known}; a join step with no such line is not in it."""
    place: Place
    rows: tuple
    failed: Optional[PreviewFailed] = None
    start: Optional[int] = None
    added: dict = field(default_factory=dict)


@dataclass(frozen=True)
class NotDrawn:
    """A line under the plot on rows it does not draw (the words of `app.shared.plot_rows_line`, the same as HOME's), with the rows it is about: `total` of them,
    the first `HEAD_ROWS` in `head`, a part of the table the plot reads (None: the line names no row)."""
    text: str
    total: int = 0
    head: Optional[pl.DataFrame] = None


@dataclass(frozen=True)
class Drawn:
    """The figure of a plot, drawn from its table by `app.shared.build.draw_plot` (the checked draw). The caller owns the figure and closes it.
    `warnings`: what the drawing warns about, one text each (the problem and its suggestion), in the words HOME's Alerts have.
    `name_advices`: the comparison of the names given to labels and colours with the data (`viz_factory.checked_plot.NameAdvice`, one per scale layer that differs);
    for the recipe maker only, HOME does not read it."""
    plot_id: str
    figure: Any
    warnings: tuple = ()
    lines: tuple = ()      # the sentences to write under the figure (a table with no row)
    name_advices: tuple = ()
    not_drawn: tuple = ()     # `NotDrawn` lines (D-1854); BLUEPRINT shows the rows and never removes them


class _Refused(Exception):
    """A place the preview cannot show for a reason of its own (no such table, a tier a place does not have): told as a fault of the recipe draft."""

    def __init__(self, text: str, tip: str):
        super().__init__(text)
        self.text, self.tip = text, tip


@dataclass
class _Tier:
    """One tier of one place, as the shared parts give it: its steps, the table after the first k steps (`prefix`, never stored), the full table stored under
    its key (`full`), and the shared plain error of a failure of the tier (`explain`)."""
    steps: list
    prefix: Callable[[int], pl.LazyFrame]
    full: Callable[[], tuple]                      # () -> (the stored table, its key)
    explain: Callable[[BaseException], Exception]
    first: int = 0      # the first step that has a table: 1 for a join (before its first step there are only the tables of its `from:`, each previewed by its own name)
    start: Optional[Callable[[], pl.LazyFrame]] = None      # for a join, the table its first step starts from (only counted, never stored)
    markers: Optional[Callable[[], dict]] = None            # for a join, {table: marker column} of its tables that the completion of the ids added lines to
    joined: Optional[Callable[[int], list]] = None          # for a join, the tables in it after its first k steps (a table joined with itself twice)

    @property
    def actions(self) -> tuple:
        return tuple(s.get("action") if isinstance(s, dict) else None for s in self.steps)

    def table(self, k: int) -> pl.LazyFrame:
        """The table after the first k steps, checked: a failure the engine finds when it computes the table is said by the shared explanation."""
        try:
            lf = self.prefix(k)
            lf.collect_schema()
            return lf
        except pl.exceptions.PolarsError as exc:
            raise self.explain(exc) from exc


def marker_columns(schema: Any, joined: list, markers: dict, steps: list) -> tuple:
    """(whether a line that the completion of the ids added can be in the table, the columns that say which line, or None when they cannot all be told). `schema`: of the table;
    `joined`: the tables in it at this step, a table once for each time it is in it; `markers`: {table with added lines: its marker column}; `steps`: the steps run so far (a join
    step may name the suffix of the columns that are in both tables). Only a marker column that is still true or false counts: a step may have changed its type, renamed it or dropped it."""
    held = [table for table in markers if table in joined]
    if not held:
        return False, []
    suffixes = {"", "_right", *(str(s["suffix"]) for s in steps if isinstance(s, dict) and s.get("suffix"))}
    columns = []
    for table in held:
        found = [c for c in (markers[table] + suffix for suffix in suffixes) if schema.get(c) == pl.Boolean]
        if len(found) != joined.count(table):
            return True, None
        columns += found
    return True, columns


def _added_lines(lf: pl.LazyFrame, joined: list, markers: dict, steps: list) -> tuple:
    """(whether a line that the completion of the ids added can be in the table `lf`, the expression that counts the lines holding one, or None when that number
    cannot be told). The arguments: `marker_columns`."""
    held, columns = marker_columns(lf.collect_schema(), joined, markers, steps)
    if not held or columns is None:
        return held, None
    return True, pl.any_horizontal([pl.col(c).fill_null(False) for c in columns]).sum()


def _at(name: str, tier: int):
    """Mark an error raised while a table or tier is read or set up (no step can be named) with where it happened, unless the build already did."""
    @contextlib.contextmanager
    def marked():
        try:
            yield
        except Exception as exc:
            if getattr(exc, "failed_at", None) is None:
                try:
                    exc.failed_at = FailedAt(name, tier, None)
                except AttributeError:
                    pass
            raise
    return marked()


class _OpeningBuild:
    """The tables of the draft as HOME's opening asks for them (`app.shared.opening_build.run_opening`): the same four calls its builder has, answered from the preview's
    own tiers (the shared parts and HOME's keys, stored in the session's folder). The folder an opening hands in is not used."""

    def __init__(self, service: "PreviewService", loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys) -> None:
        self.service, self.loaded, self.keys = service, loaded, keys

    def _full(self, name: str, tier: int) -> pl.LazyFrame:
        return self.service._tier(self.loaded, self.keys, name, tier).full()[0]

    def materialize_tier1(self, recipe_id, ident, path, **_):
        return self._full(ident, 1)

    def materialize_tier2(self, recipe_id, ident, tier1_path, **_):
        return self._full(ident, 2)

    def materialize_tier3(self, recipe_id, ident, anchors_dir, **_):
        return self._full(ident, 3)

    def materialize_plot_table(self, recipe_id, plot_id, anchors_dir, **_):
        place = self.service.place_of_plot(self.loaded.raw, plot_id)
        return self._full(place.name, place.tier)


class PreviewService:
    """The preview of one open BLUEPRINT session (`DraftSession`). `plot_engines`: the plot engines of the deployment (its palettes), handed in by the caller
    like the rest of BLUEPRINT's settings (`app.shared.engines.PlotEngines`; default: no deployment palette)."""

    def __init__(self, session: DraftSession, *, plot_engines: Optional[PlotEngines] = None) -> None:
        self.session = session
        self.folder = self._own_folder(session)
        self.reader = DraftTableReader(session.recipe_file, session.data_folders)
        self.plot_engines = plot_engines if plot_engines is not None else PlotEngines()
        self._signature: Optional[tuple] = None
        self.empty()

    # -- the folder ---------------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _own_folder(session: DraftSession) -> Path:
        """`<session>/preview/`, refused when it would lie outside the session's own folder (a link pointing elsewhere, for example at HOME's folders)."""
        folder = session.folder / PREVIEW_DIR
        own = Path(os.path.realpath(session.folder))
        real = Path(os.path.realpath(folder))
        if is_any_link(folder) or not real.is_relative_to(own) or real == own:
            raise ValueError(f"The preview folder of the session '{session.name}' does not lie inside the session's own folder ({folder} is {real}); "
                             "the preview writes nowhere else. Remove the link and open the session again.")
        return folder

    def empty(self) -> None:
        """Remove every table the preview stored (at the start, and when the recipe's files or the data changed)."""
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True, exist_ok=True)

    def _compute(self) -> tuple[LoadedDataAnalysisRecipe, DataAnalysisRecipeKeys]:
        """The draft as it is now and its keys (`utils.table_keys`, over the files the draft's example data lists). No side effect."""
        loaded = load_data_analysis_recipe(self.session.recipe_file, require_plot=False)   # a draft may have no plot yet (design 4); HOME's gate keeps the rule
        entries = self.reader.entries()
        files = {table: entry.path for table, entry in entries.items() if entry.usable and table in schemas_of(loaded.raw)}
        return loaded, data_analysis_recipe_keys(loaded, dataset_file_hashes(files))

    def _state(self) -> tuple[LoadedDataAnalysisRecipe, DataAnalysisRecipeKeys]:
        """`_compute`, and the folder is emptied when the file set of the recipe or the content of the data changed since the last look."""
        loaded, keys = self._compute()
        signature = (keys.data_analysis_recipe_sha256, keys.data_batch_hash)
        if self._signature is not None and signature != self._signature:
            self.empty()
        self._signature = signature
        return loaded, keys

    # -- the tiers of a place, from the shared parts --------------------------------------------------------------------------------------------------------
    def _tier(self, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, name: str, tier: int) -> _Tier:
        raw, rid = loaded.raw, self.session.recipe_id
        if tier == 1:
            return self._tier1(raw, rid, keys, name)
        if tier == 2:
            return self._tier2(loaded, keys, name)
        if tier == 3:
            return self._tier3(loaded, keys, name)
        raise _Refused(f"A place has tier 1, 2 or 3, not {tier!r}.", "Choose the tier 1 of a table or a join, a named T2 or a named T3.")

    def _tier1(self, raw: dict, rid: str, keys: DataAnalysisRecipeKeys, name: str) -> _Tier:
        """Tier 1 of a join (the tables of its `from:` first, each through its own tier 1) or of a source table: HOME's order (`DataOrchestrator._materialize_tier1`)."""
        schemas = schemas_of(raw)
        spec = (raw.get("joins") or {}).get(name)
        locate, memo = self.reader.locate, self.reader.memo
        path = tier1_path_for(self.folder, rid, name)
        if spec is None and name not in schemas:
            raise _Refused(f"The recipe has no table or join '{name}'.", "Choose a table or a join of the recipe, or add it first.")

        if spec is None:
            with _at(name, 1):
                source, engine, steps = ingredient_parts(name, schemas[name], raw, locate, memo)

            def prefix(k: int) -> pl.LazyFrame:
                return engine.wrangler().run(source, copy.deepcopy(steps[:k]))

            def explain(exc: BaseException) -> Exception:
                return explain_table_failure(exc, rid, raw, name, schemas[name], locate, memo)

            def full() -> tuple:
                key = keys.tier1_key_of(name)
                stored = read_anchor_if_key(path, TIER1_KEY_META, key)
                if stored is not None:
                    return stored, key
                with _at(name, 1):
                    lf = prefix(len(steps))
                try:
                    return store_table(lf, path, TIER1_KEY_META, key, still_valid=self._unchanged(lambda now: now.tier1_key_of(name), key)), key
                except pl.exceptions.PolarsError as exc:
                    raise explain(exc) from exc
            return _Tier(steps, prefix, full, explain)

        read_tables, sources = {}, {}
        for ds in join_from(spec):
            if ds in schemas and ds not in read_tables:
                with _at(ds, 1):
                    source, engine, steps = ingredient_parts(ds, schemas[ds], raw, locate, memo)
                    sources[ds] = source
                    read_tables[ds] = engine.wrangler().run(source, copy.deepcopy(steps))
        with _at(name, 1):
            parts = join_parts(rid, raw, name, spec, read_tables, schemas)

        def prefix(k: int) -> pl.LazyFrame:
            return parts.new_assembler().assemble(copy.deepcopy(parts.steps[:k]))

        def explain(exc: BaseException) -> Exception:
            return explain_join_failure(exc, rid, raw, name, parts, read_tables, schemas, locate, memo)

        def full() -> tuple:
            key = keys.tier1_key_of(name)
            stored = read_anchor_if_key(path, TIER1_KEY_META, key)
            if stored is not None:
                return stored, key
            with _at(name, 1):
                try:
                    lf = parts.assembler.assemble(copy.deepcopy(parts.steps))
                except Exception as exc:       # a joined table whose own step is wrong is told only here (as HOME's `_materialize_tier1`)
                    told = broken_table_of_join(exc, rid, raw, name, parts, read_tables, schemas, locate, memo)
                    if told is None:
                        raise
                    raise told from exc
            try:
                return store_table(lf, path, TIER1_KEY_META, key, join_checks=parts.assembler.join_checks,
                                   still_valid=self._unchanged(lambda now: now.tier1_key_of(name), key)), key
            except pl.exceptions.PolarsError as exc:
                raise explain(exc) from exc
        def markers() -> dict:       # asked of the table as read: a step of the table may drop the column later
            return {p.table: p.marker for p in participants(raw) if p.table in sources and sources[p.table].select(pl.col(p.marker).sum()).collect().item()}

        def joined(k: int) -> list:
            return [parts.ingredient_ids[0], *(s["right_ingredient"] for s in parts.steps[:k] if isinstance(s, dict) and s.get("right_ingredient"))]

        return _Tier(parts.steps, prefix, full, explain, first=1, start=lambda: read_tables[parts.ingredient_ids[0]], markers=markers, joined=joined)

    def _place(self, raw: dict, place_id: str, tier: str, words: str) -> tuple:
        """(the table the named place is written in, the place) for the id of a named T2 (`tier2`) or named T3 (`tier3`); the plain refusal when the recipe has none."""
        found = named_place_index(raw).get(place_id)
        if found is None or found[0] != tier:
            raise _Refused(f"The recipe has no {words} '{place_id}'.", f"Choose a {words} of the recipe, or add it first (from the end of a tier).")
        return found[1], found[2]

    def _tier2(self, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, place_id: str) -> _Tier:
        """A named T2 on the stored tier 1 of its table (`materialize_tier2`): a place with no step is its tier 1 and nothing more is stored."""
        raw, rid = loaded.raw, self.session.recipe_id
        table, _place = self._place(raw, place_id, "tier2", "named T2")
        t1 = self._tier1(raw, rid, keys, table)
        with _at(place_id, 2):
            engine, steps = tier2_parts(raw, place_id)
        path = tier2_path_for(tier1_path_for(self.folder, rid, table), place_id)

        def prefix(k: int) -> pl.LazyFrame:
            lf_t1, _ = t1.full()
            return engine.wrangler().run(lf_t1, copy.deepcopy(steps[:k])) if k else lf_t1

        def explain(exc: BaseException) -> Exception:
            return explain_tier2_failure(exc, rid, place_id, engine, steps, t1.full()[0], raw=raw)

        def full() -> tuple:
            lf_t1, _t1_key = t1.full()
            key = keys.place_key_of(place_id)
            if not steps:
                path.unlink(missing_ok=True)       # a stored table of an earlier text is not the table of this one (as HOME)
                return lf_t1, key
            stored = read_anchor_if_key(path, TIER2_KEY_META, key)
            if stored is not None:
                return stored, key
            with _at(place_id, 2):
                lf = engine.wrangler().run(lf_t1, copy.deepcopy(steps))
            try:
                return store_table(lf, path, TIER2_KEY_META, key, still_valid=self._unchanged(lambda now: now.place_key_of(place_id), key)), key
            except pl.exceptions.PolarsError as exc:
                raise explain(exc) from exc
        return _Tier(steps, prefix, full, explain)

    def _tier3(self, loaded: LoadedDataAnalysisRecipe, keys: DataAnalysisRecipeKeys, place_id: str) -> _Tier:
        """A named T3: the table of the named T2 it reads with its own steps, one step at a time (`tier3_frames`, `materialize_tier3`)."""
        raw, rid = loaded.raw, self.session.recipe_id
        table, _place = self._place(raw, place_id, "tier3", "named T3")
        with _at(place_id, 3):
            entry, source, engine, steps = tier3_parts(rid, raw, place_id)
        t2 = self._tier2(loaded, keys, source)
        path = tier3_path_for(self.folder, rid, table, place_id)

        def run(lf: pl.LazyFrame, k: int) -> pl.LazyFrame:
            done = 0
            try:
                for done, lf in tier3_frames(engine.wrangler(), lf, steps[:k], rid, place_id, raw=raw):
                    pass
            except Exception as exc:
                exc.failed_at = FailedAt(place_id, 3, done + 1)      # `tier3_frames` names the step in its sentence; the number is the one after the last good
                raise
            return lf

        def prefix(k: int) -> pl.LazyFrame:
            return run(t2.full()[0], k)

        def explain(exc: BaseException) -> Exception:
            return explain_tier3_failure(exc, rid, place_id, engine.wrangler(), steps, t2.full()[0], raw=raw)

        def full() -> tuple:
            lf_t2, _t2_key = t2.full()
            key = keys.place_key_of(place_id)
            if not steps:
                path.unlink(missing_ok=True)       # the place lost its steps: its stored table is not its table any more (as HOME)
                return lf_t2, key
            stored = read_anchor_if_key(path, TIER3_KEY_META, key)
            if stored is not None:
                return stored, key
            lf = run(lf_t2, len(steps))
            try:
                return store_table(lf, path, TIER3_KEY_META, key, still_valid=self._unchanged(lambda now: now.place_key_of(place_id), key)), key
            except pl.exceptions.PolarsError as exc:
                raise explain(exc) from exc
        return _Tier(steps, prefix, full, explain)

    def _unchanged(self, key_of: Callable[[DataAnalysisRecipeKeys], str], key: str) -> Callable[[], bool]:
        """The last check before a table is stored (STALE-KEY-STORE-1, as HOME): the key of the place as the files are now is still the key it was built under.
        A table built while its inputs changed is shown and not stored."""
        def still() -> bool:
            try:
                return key_of(self._compute()[1]) == key
            except Exception:       # noqa: BLE001 - the draft or its data cannot be read now: nothing is stored, the next look tells why
                return False
        return still

    # -- what the screen asks -------------------------------------------------------------------------------------------------------------------------------
    def preview(self, place: Place) -> Preview | PreviewFailed:
        """The table at `place` (the first rows, the row count, the columns), or why it cannot be shown. Never raises for a fault of the draft or of its data."""
        with self.reader.look():
            return self._preview(place)

    def _preview(self, place: Place) -> Preview | PreviewFailed:
        try:
            loaded, keys = self._state()
            tier = self._tier(loaded, keys, place.name, place.tier)
            count = len(tier.steps)
            step = _step_of(place, count, tier.first)
            if step == count:
                lf, key = tier.full()
                return _shown(place, lf, count, key)
            try:
                return _shown(place, tier.table(step), count)
            except pl.exceptions.PolarsError as exc:      # a value that fails only when the rows are computed
                raise tier.explain(exc) from exc
        except Exception as exc:        # noqa: BLE001 - every failure becomes the plain answer of the place; whose fault it is is said (D-0068)
            return self._failed(place, exc)

    def frame(self, place: Place) -> pl.LazyFrame | PreviewFailed:
        """The whole table at `place` (not only the first rows), for a count over it, or why it cannot be built (the answer of `preview`)."""
        with self.reader.look():
            shown = self._preview(place)
            if isinstance(shown, PreviewFailed):
                return shown
            try:
                loaded, keys = self._state()
                tier = self._tier(loaded, keys, place.name, place.tier)
                step = _step_of(place, len(tier.steps), tier.first)
                return tier.full()[0] if step == len(tier.steps) else tier.table(step)
            except Exception as exc:        # noqa: BLE001 - as `preview`
                return self._failed(place, exc)

    def added_markers(self, tables: list) -> dict:
        """{table: marker column} of those of `tables` to which the completion of the ids added lines (the tables as read)."""
        with self.reader.look():
            loaded, _keys = self._state()
            raw, found = loaded.raw, {}
            schemas = schemas_of(raw)
            for part in participants(raw):
                if part.table in tables:
                    source, _engine, _steps = ingredient_parts(part.table, schemas[part.table], raw, self.reader.locate, self.reader.memo)
                    if source.select(pl.col(part.marker).sum()).collect().item():
                        found[part.table] = part.marker
            return found

    def data_rows(self, tables: list) -> int:
        """The rows of the data files of `tables` (each file table once), without reading them as tables: the lines of a text file less its header, the row count a
        Parquet file holds. A quoted value over two lines counts as two. A table with no usable file counts nothing (the build says it)."""
        with self.reader.look():
            entries, total = self.reader.entries(), 0
            for table in set(tables):
                entry = entries.get(table)
                if entry is None or not entry.usable:
                    continue
                path = Path(entry.path)
                if file_kind(path) == "parquet":
                    total += parquet_lines(path) or 0
                    continue
                lines, last = 0, b"\n"
                with path.open("rb") as handle:
                    while block := handle.read(1 << 20):
                        lines, last = lines + block.count(b"\n"), block[-1:]
                total += max(0, lines + (last != b"\n") - 1)
            return total

    def count_keys_of(self, place: Place, other: str) -> Optional[tuple]:
        """The keys of the table at `place` and of the table `other` (recipe and data, as for the stored tables), so that a count over the two is made again only when one
        of them changed; None when a key cannot be told (a file missing, a draft that does not load)."""
        try:
            with self.reader.look():
                _loaded, keys = self._compute()
                return (keys.tier1_key_of(place.name) if place.tier == 1 else keys.place_key_of(place.name)), keys.tier1_key_of(other)
        except Exception:       # noqa: BLE001 - no key: count again and let the count say what is wrong
            return None

    def step_rows(self, place: Place) -> StepRows:
        """The rows after each step of the tier of `place` (step 0: before the first), up to the first step that fails."""
        with self.reader.look():
            return self._step_rows(place)

    def _step_rows(self, place: Place) -> StepRows:
        rows: list = []
        try:
            loaded, keys = self._state()
            tier = self._tier(loaded, keys, place.name, place.tier)
        except Exception as exc:        # noqa: BLE001
            return StepRows(place, (), self._failed(place, exc))
        added: dict = {}
        markers, known = {}, True
        if tier.markers is not None:
            try:
                markers = tier.markers()
            except Exception:           # noqa: BLE001 - not known, so the screen says it in words; a fault of a table is said by its own count below
                known = False
        for k in range(min(tier.first, len(tier.steps)), len(tier.steps) + 1):
            try:
                try:
                    lf = tier.table(k)
                    is_join = k > 0 and tier.actions[k - 1] in action_names.TIER1_ONLY
                    n, may_hold, number = self._count(lf, tier, k, markers if is_join else {})
                    if is_join and (not known or may_hold) and number != 0:
                        added[k] = number
                except pl.exceptions.PolarsError as exc:
                    raise tier.explain(exc) from exc
            except Exception as exc:    # noqa: BLE001
                return StepRows(place, tuple(rows), self._failed(Place(place.name, place.tier, None), exc), added=added)
            rows.append((k, tier.actions[k - 1] if k else None, n))
        start = None
        if tier.start is not None and rows:
            try:
                start = tier.start().select(pl.len()).collect().item()
            except Exception:           # noqa: BLE001 - not known: the screen then says the rows after the first step only; a failing step is said by its own table
                pass
        return StepRows(place, tuple(rows), start=start, added=added)

    @staticmethod
    def _count(lf: pl.LazyFrame, tier: _Tier, k: int, markers: dict) -> tuple:
        """(the lines of the table after step k, whether a line the completion added can be in it, how many hold one or None when not known). The count of added
        lines is information: when it cannot be made, the lines are counted alone and the step is not said to fail."""
        may_hold = False
        if markers:
            may_hold = True
            try:
                may_hold, expression = _added_lines(lf, tier.joined(k), markers, tier.steps[:k])
                if expression is not None:
                    counted = lf.select(pl.len().alias("lines"), expression.alias("added")).collect()      # one run of the steps for both numbers
                    return counted["lines"][0], may_hold, counted["added"][0]
            except (Exception, pl.exceptions.PanicException):     # noqa: BLE001 - a fault of the step itself shows again in the count of the lines below
                pass
        return lf.select(pl.len()).collect().item(), may_hold, None

    def draw(self, plot_id: str, before_draw: Optional[Callable[[Any, Optional[int]], None]] = None) -> Drawn | PreviewFailed:
        """The plot drawn from its table (`draw_plot`, the checked draw HOME uses). The caller closes the figure.
        `before_draw(name, rows)`: called once the plot is built and before it is drawn, with the `ui_label` of the plot entry and the rows of its table (item 657)."""
        with self.reader.look():
            return self._draw(plot_id, before_draw)

    def _draw(self, plot_id: str, before_draw: Optional[Callable[[Any, Optional[int]], None]] = None) -> Drawn | PreviewFailed:
        place = Place(plot_id, 1)
        try:
            loaded, keys = self._state()
            place = self.place_of_plot(loaded.raw, plot_id)
            table = self._tier(loaded, keys, place.name, place.tier).full()[0].collect()     # read once: drawn from, and the rows not drawn are shown from it
            found: list = []
            under: list = []
            names: list = []
            missing: list = []

            def hook(plot):
                if before_draw is not None:
                    before_draw(plot_entries(loaded.raw)[plot_id].get("ui_label"), rows_of(plot))
                missing.extend(_not_drawn(plot, table, self.origins_of_plot(loaded, plot_id)))     # asked before the draw: a drawn plot cannot always be counted

            figure = draw_plot(self.plot_engines, loaded.raw, plot_id, table.lazy(), warnings_to=found, lines_to=under, name_advices_to=names, before_draw=hook)
            return Drawn(plot_id, figure, tuple(" ".join(t for t in (w.problem, w.fix) if t) for w in found), lines=tuple(under), name_advices=tuple(names),
                         not_drawn=tuple(missing))
        except Exception as exc:        # noqa: BLE001
            return self._failed(place, exc)

    def origins_of_plot(self, loaded: LoadedDataAnalysisRecipe, plot_id: str) -> Callable:
        """Where the columns of the table of a plot come from: HOME's reading (`app.shared.plot_rows_line.place_origins`) of the engine's own plan of every
        place (`app.shared.plan_composer`), made only when it is asked. What cannot be read is not split."""
        def origins(columns):
            try:
                graph = build_graph(loaded.raw)
            except RecipeGraphError:     # another part of the draft is half written: the lines keep their numbers, without the split by cause
                return {}
            plans = lambda: compose_plan_book(self.reader, self.session.recipe_id, loaded, graph)
            return place_origins(loaded.raw, graph, plans, graph.plot_from(plot_id))(columns)
        return origins

    def opening(self, progress: Optional[Callable[[int, int, int, int], None]] = None) -> OpeningResult:
        """What HOME would find when it opens the draft: HOME's own opening (`run_opening`: every table built, every plot drawn once and thrown away) on the draft and its data.
        Takes seconds, so it runs only when asked for. A failure that is not of the recipe or its data is `stopped`, never a refusal of the recipe."""
        with self.reader.look():
            try:
                loaded, keys = self._state()
                return run_opening(_OpeningBuild(self, loaded, keys), self.session.recipe_id, loaded.raw, keys, self.folder,
                                   draw=lambda plot_id, table: draw_plot_proof(self.plot_engines, loaded.raw, plot_id, table), progress=progress)
            except Exception as exc:        # noqa: BLE001 - said, not raised: the screen shows that the figures could not be checked
                return OpeningResult(stopped=f"{APP_FAULT if failure_kind(exc) != MACHINE else MACHINE_FAULT} ({type(exc).__name__}: {exc})")

    @staticmethod
    def place_of_plot(raw: dict, plot_id: str, step: Optional[int] = None) -> Place:
        """The place a plot draws from: what its `from:` names (a table or a join: its tier 1; a named T2 or T3 by its id). A plot holds no steps (D-1426)."""
        entry = plot_entries(raw).get(plot_id)
        source = entry.get("from") if isinstance(entry, dict) else None
        if not isinstance(source, str):
            raise _Refused(f"The plot '{plot_id}' does not say what it draws from (from:).", "Choose a table or a named place for it.")
        found = named_place_index(raw).get(source)
        return Place(source, 1 if found is None else int(found[0][-1]), step)

    # -- a failure, said ------------------------------------------------------------------------------------------------------------------------------------
    def _failed(self, place: Place, exc: BaseException) -> PreviewFailed:
        if isinstance(exc, _Refused):
            return PreviewFailed(place, exc.text, exc.tip, RECIPE)
        kind = failure_kind(exc)
        if kind == MACHINE:
            return PreviewFailed(place, f"{MACHINE_FAULT} ({type(exc).__name__}: {exc})", "", MACHINE)
        if kind != RECIPE:
            return PreviewFailed(place, f"The preview could not be made ({type(exc).__name__}: {exc}).", APP_FAULT, "app")
        failed_at = getattr(exc, "failed_at", None)
        before = None
        if failed_at is not None and failed_at.step and (failed_at.name, failed_at.tier) == (place.name, place.tier):
            shown = self.preview(Place(place.name, place.tier, failed_at.step - 1))
            before = shown if isinstance(shown, Preview) else None
        try:
            add_place(exc, RecipeLines(self.session.recipe_file), load_data_analysis_recipe(self.session.recipe_file, require_plot=False).raw)
        except Exception:      # noqa: BLE001 - the place is an addition: a draft that no longer loads keeps the sentence as it is
            pass
        return PreviewFailed(place, str(exc), getattr(exc, "tip", None) or "", RECIPE, failed_at, before)


def _step_of(place: Place, count: int, first: int = 0) -> int:
    if place.step is None:
        return count
    first = min(first, count)
    if not isinstance(place.step, int) or isinstance(place.step, bool) or not first <= place.step <= count:
        if first and place.step == 0:
            raise _Refused(f"The join '{place.name}' has no table before its first step: its tables are those of its `from:`.",
                           f"Preview each ingredient by its own name, or choose a step from 1 to {count}.")
        raise _Refused(f"The tier {place.tier} of '{place.name}' has {count} step(s); there is no step {place.step!r}.",
                       f"Choose a step from {first}{' (before the first step)' if not first else ''} to {count}.")
    return place.step


def _not_drawn(plot: Any, table: pl.DataFrame, origins_of: Callable) -> list:
    """The lines on the rows that `plot` does not draw, with the first of those rows taken from `table`, the table it is drawn from."""
    lines = plot_lines(plot, origins_of)
    named = table.height == len(plot.data)      # else the positions of the lines would name other rows
    return [NotDrawn(line.text, len(line.rows), table[list(line.rows[:HEAD_ROWS])]) if named and line.rows else NotDrawn(line.text) for line in lines]


def _shown(place: Place, lf: pl.LazyFrame, steps: int, key: Optional[str] = None) -> Preview:
    head = lf.head(HEAD_ROWS).collect()
    rows = lf.select(pl.len()).collect().item()
    return Preview(place, head, rows, tuple((n, str(t)) for n, t in head.schema.items()), steps, key)
