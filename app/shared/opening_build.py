# engine: python-polars (builds the tables as LazyFrames)
"""
@deps
provides: function:plan_places, function:build_plan, function:collections_of, function:run_opening, function:progress_text, function:opening_signature, function:large_plot_warning, function:check_store, function:stopped_text, function:orphan_tier3_files, function:sweep_orphan_tier3, class:BuildItem, class:OpeningResult, constant:LARGE_PLOT_ROWS
consumes: app/modules/orchestrator.py or app/blueprint/preview_service.py (materialize_tier1, materialize_tier2, materialize_tier3, materialize_plot_table: handed in, never imported), app/shared/build.py (tier1_path_for, tier2_path_for, named_place_path_for, stored_stem, STORED_SEPARATOR: the naming of the store, BP-S8b; the draw of a plot is draw_plot_proof of the same module, called by app/handlers/opening_handlers.py, BP-S8c), libs/transformer/src/transformer/anchor.py (remove_tables_without_separator), libs/utils/src/utils/table_keys.py (DataAnalysisRecipeKeys), libs/utils/src/utils/build_failure.py (short_engine_text, machine_cause), app/shared/failure_kind.py (failure_kind), libs/utils/src/utils/recipe_tiers.py (plot_entries, plot_from, named_place_index, place_steps)
consumed_by: app/modules/plan_composer.py (plan_places: the one order of the places), app/handlers/opening_handlers.py, app/blueprint/preview_service.py (opening: what HOME would find when it opens the draft), app/tests/test_opening_plan_places.py, app/tests/test_opening_failures.py
doc: .claude/knowledge/decision_ledger.md (D-0326, D-0343, D-0335, D-0334, D-0336, D-0327), .claude/rules/rules_data_engine.md, .claude/rules/rules_data_analysis_recipe_structure.md#11
@end_deps

The opening of a recipe in HOME: everything is built and stored by key before the user works (D-0326), no Shiny.

What opening does, in order (`build_plan`, ONE function: a later piece that needs "the plan of every place" reads the same list):
1. the Tier 1 table of every collection (every join, every table a plot reads and every table that holds a named place with steps);
2. the table of every named T2 that has steps (a named place without steps equals the place it reads, D-1470: nothing extra is stored);
3. the table of every named T3 that has steps (D-1473), then the table of every place "steps for this plot" (D-1612), which reads a named T3;
4. every plot drawn once, from the table of the place its `from:` names, with the code HOME draws it with (D-0335): the proof that it draws. The picture is not stored and a plot
   holds no step and no table of its own (D-1426).

A step that cannot be built, or a plot that cannot be drawn, is reported with a plain reason that names the table, tier and step or the plot. Every independent fault is one line with its place and table, and for each failed place ONE line says what below it was not checked (review of S5, finding B)
(D-0326, D-0327, D-0766): `OpeningResult.problems`. The caller reports them (HOME keeps the recipe listed and names the plot and the reason).

Only a fault of the RECIPE or its data is reported as a problem. A failure of the machine or the store (no space, no right, no memory, a store folder that cannot be used) and a
failure the app does not know are not the recipe's fault: the opening stops, says so in `OpeningResult.stopped`, and refuses nothing (`app.shared.failure_kind.failure_kind`).
A later opening with equal keys builds nothing: each table is read from its stored file while its key matches (the orchestrator's own rule).

This module builds. It does not know Shiny, the gate or the screen: the progress is a callback, the drawing is a callable.
"""
from __future__ import annotations

import tempfile
from glob import escape as glob_escape
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Optional

import polars as pl

from app.shared.build import STORED_SEPARATOR, named_place_path_for, stored_stem, tier1_path_for, tier2_path_for
from app.shared.failure_kind import MACHINE, RECIPE, failure_kind
from viz_factory.errors import NoRowToDraw
from utils.place_names import place_name
from utils.build_failure import machine_cause, short_engine_text
from utils.recipe_tiers import PLOT_STEPS, collection_bodies_in_order, join_from, named_place_index, place_kind, place_steps, plot_entries, plot_from, plot_table_of, schema_bodies

# The number of rows a plot receives above which the app warns in plain words; nothing is refused (D-0336). The value is decided: 1,000,000 rows per plot
# (D-0363, "provisional value is large enough"); the warning fires ABOVE it (more than 1,000,000), not at it. The TEXT of the warning (`large_plot_warning`)
# is PROVISIONAL. The one place of the number.
LARGE_PLOT_ROWS = 1_000_000

TIER1, TIER2, TIER3, PLOT = "tier1", "tier2", "tier3", "plot"
TABLE_KINDS = (TIER1, TIER2, TIER3)


@dataclass(frozen=True)
class BuildItem:
    """One thing the opening builds. `ident` is the table (tier 1), the named place (tier 2, tier 3) or the plot (plot); `key` is the key the stored table carries (for a plot: the key
    of the table it reads); `target` is the TABLE the item belongs to (a plot: the table of the place its `from:` names); `reads` is the name a named place or a plot reads (its
    `from:`), None for a table."""
    kind: str
    ident: str
    key: str
    target: Optional[str] = None
    reads: Optional[str] = None

    @property
    def is_table(self) -> bool:
        return self.kind in TABLE_KINDS


def _plot_reads(raw: dict, entry: dict) -> tuple:
    """(the name a plot's `from:` writes, the table of the place it names): both None when the plot names nothing."""
    source = plot_from(entry)
    return (source, plot_table_of(raw, entry)) if isinstance(source, str) and source else (None, None)


def collections_of(raw: dict) -> list[str]:
    """Every collection the recipe stores: its joins in the order written, then every table a plot reads (directly, or through a named place written in it), in plot order, then every
    source table that holds a named place with steps (D-1365: a table no plot reads is built when it holds a place with steps)."""
    found = list(dict.fromkeys(list((raw.get("joins") or {}).keys())))
    for entry in plot_entries(raw).values():
        target = _plot_reads(raw, entry)[1]
        if target and target not in found:
            found.append(target)
    for table in dict.fromkeys(held[1] for held in named_place_index(raw).values()):
        if table not in found and table in schema_bodies(raw):
            found.append(table)
    return found


def plan_places(raw: dict) -> list[tuple[str, str, Optional[str]]]:
    """The places the opening builds, in the order it builds them, as (kind, ident, table): the ONE ordering (D-0326, D-0343, D-0335).

    Tier 1 of every collection, then every named T2 with steps, then every named T3 with steps, then every place "steps for this plot" (it reads a named T3, D-1612; its kind
    here is TIER3 too: it is built by the same call), then every plot. A named place without steps has no place of its own: its table IS the
    table of the place it reads (D-1470), so nothing extra is built or stored. `build_plan` adds the keys; the plan of every place (`app/modules/plan_composer.py`) reads the same order,
    so there is no second one."""
    collections = collections_of(raw)
    held = named_place_index(raw)
    places: list[tuple[str, str, Optional[str]]] = [(TIER1, c, None) for c in collections]
    places += [(TIER2, name, table) for name, (tier, table, _) in held.items() if tier == "tier2" and place_steps(raw, name)]
    of_tier3 = [(TIER3, name, table) for name, (tier, table, _) in held.items() if tier == "tier3" and place_steps(raw, name)]
    places += sorted(of_tier3, key=lambda item: place_kind(raw, item[1]) == PLOT_STEPS)      # a stable sort: the order written, the places for one plot last
    places += [(PLOT, p, _plot_reads(raw, e)[1]) for p, e in plot_entries(raw).items()]
    return places


def build_plan(raw: dict, keys) -> list[BuildItem]:
    """The list of everything the opening builds, in the order it is built (`plan_places`), with the key of each (D-0326, D-0343, D-0335).

    `keys` is the `DataAnalysisRecipeKeys` of the recipe, computed once by the caller."""
    key_of = {TIER1: keys.tier1_key_of, TIER2: keys.place_key_of, TIER3: keys.place_key_of, PLOT: lambda ident: _plot_key(keys, ident)}
    entries = plot_entries(raw)
    held = named_place_index(raw)
    out = []
    for kind, ident, target in plan_places(raw):
        reads = None
        if kind == PLOT:
            reads = _plot_reads(raw, entries[ident])[0]
        elif kind in (TIER2, TIER3):
            reads = held[ident][2].get("from") if kind == TIER3 else target
        out.append(BuildItem(kind, ident, key_of[kind](ident), target, reads))
    return out


def _plot_key(keys, plot_id: str) -> str:
    try:
        return keys.plot_key_of(plot_id)
    except KeyError:   # a plot whose place the recipe does not name: it has no key; its build says why
        return ""


def opening_signature(recipe_id: str, keys) -> tuple:
    """What an opening was done for: the recipe, its files and the data. A later opening with the same signature has nothing to build."""
    return (recipe_id, keys.data_analysis_recipe_sha256, keys.data_batch_hash)


def progress_text(recipe_id: str, tables_done: int, tables_total: int, plots_done: int, plots_total: int) -> str:
    """The progress line in plain words, PROVISIONAL wording (D-0334): "Opening 'x': tables 12 of 24, plots 5 of 17"."""
    return f"Opening '{recipe_id}': tables {tables_done} of {tables_total}, plots {plots_done} of {plots_total}"


def large_plot_warning(plot_id: str, rows: int, limit: int) -> str:
    """The warning text, PROVISIONAL wording (D-0336): the plot receives very many rows; nothing is refused."""
    return (f"The plot '{plot_id}' receives {rows:,} rows (more than {limit:,}). Drawing it may take long and use much memory; nothing is refused. "
            f"Suggestion: count or aggregate in the recipe first (a tier-2 step of its table or a tier-3 step of the plot), so the plot receives fewer rows.")


@dataclass(frozen=True)
class OpeningFailure:
    """One table or figure that failed, with its place: `kind` "table" or "plot"; `ident` the table, named place or plot; `target` the table it belongs to; `tier`
    1, 2 or 3 (None for a plot); `step` the number of the first step that fails (1-based; None when no step is named); `text` the sentence of `problems`."""
    kind: str
    ident: str
    target: Optional[str]
    tier: Optional[int]
    step: Optional[int]
    text: str


@dataclass
class OpeningResult:
    """What the opening found. `problems` are plain sentences about the RECIPE or its data (a plot that cannot be drawn is named with its reason): they are reported, the recipe is not refused for them (D-0766). `warnings` do not refuse.
    `inputs_changed` are the orchestrator's notices (a table built while its inputs changed was returned and not stored). `stopped` is a plain sentence when
    the opening could not finish for a reason that is not the recipe's (the machine or the store failed, or a failure the app does not know): nothing is
    refused for it, and the problems found before it stopped are still in `problems` for the caller to tell."""
    problems: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    inputs_changed: list = field(default_factory=list)
    stopped: Optional[str] = None
    swept: list = field(default_factory=list)   # the stored Tier 3 files of plots that are not in the recipe any more, removed at the start of the opening
    unnamed: list = field(default_factory=list)   # the stored tables of the old naming (no recipe id in the name, D-0771), removed at the opening: they belong to no recipe and are built again
    failures: list = field(default_factory=list)          # `OpeningFailure`, one for each problem that names a table or a figure (BLUEPRINT opens the place)
    tables_total: int = 0
    plots_total: int = 0
    tables_not_built: set = field(default_factory=set)    # failed, or not tried because something it reads failed
    plots_not_drawn: set = field(default_factory=set)
    empty_figures: list = field(default_factory=list)     # figures of a table with no row: valid, nothing is drawn
    tables_done: int = 0   # tables of the plan that were gone through (built, or read because their stored file carries their key): the count follows the plan

    @property
    def ok(self) -> bool:
        return not self.problems and self.stopped is None


def check_store(anchors_dir: Path) -> None:
    """Make the folder of the stored tables and try to write one file in it; raises OSError when it cannot be used (read-only, no space, a file in the way).

    Done before anything is built: a store that cannot be written is the machine's failure, and it is found here, once, not as one table failure per item."""
    anchors_dir = Path(anchors_dir)
    anchors_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=anchors_dir):
        pass


def orphan_tier3_files(anchors_dir: Path, recipe_id: str, raw: dict, plan: Iterable[BuildItem]) -> list:
    """The stored Tier 3 files of the tables of THIS recipe that no place of the plan owns: a named T3 (or a place "steps for this plot") that was taken out of the recipe, or that
    lost its steps, leaves `<recipe id>@<table>__T3_<id>.parquet` (`__PS_<id>`) behind (`rules_verification_testing.md` section 9: what a change made invalid is removed when the change is found).

    Only the files of this recipe are looked at (D-0771): the folder of the stored tables is shared by every recipe of the deployment, and a file that carries
    the id of another recipe, or no recipe id at all, belongs to nobody this opening can speak for. A file named like a table of the plan (a table whose own
    name holds `__T3_` or `__PS_`) is never an orphan."""
    anchors_dir = Path(anchors_dir)
    items = list(plan)
    owned = {named_place_path_for(raw, anchors_dir, recipe_id, i.ident).name for i in items if i.kind == TIER3}
    tables = {tier1_path_for(anchors_dir, recipe_id, i.ident) for i in items if i.kind == TIER1}
    tables |= {tier2_path_for(tier1_path_for(anchors_dir, recipe_id, i.target), i.ident) for i in items if i.kind == TIER2}
    names = {path.name for path in tables}
    found = []
    for table in collections_of(raw):
        for kind in ("T3", PLOT_STEPS):
            for path in sorted(anchors_dir.glob(f"{glob_escape(stored_stem(recipe_id, table))}__{kind}_*.parquet")):
                if path.name not in owned and path.name not in names:
                    found.append(path)
    return found


def sweep_orphan_tier3(anchors_dir: Path, recipe_id: str, raw: dict, plan: Iterable[BuildItem]) -> list:
    """Remove the orphan Tier 3 files (`orphan_tier3_files`); the names removed. An OSError (a file that cannot be removed) is the machine's and goes up."""
    removed = []
    for path in orphan_tier3_files(anchors_dir, recipe_id, raw, plan):
        path.unlink(missing_ok=True)
        removed.append(path.name)
    return removed


def stopped_text(recipe_id: str, error: BaseException, anchors_dir: Path, kind: str) -> str:
    """PROVISIONAL wording: the plain sentence of an opening that stopped for a reason that is not the recipe's; says that nothing is refused and what to do."""
    why = short_engine_text(machine_cause(error) or error, limit=300)
    if kind == MACHINE:
        return (f"The opening of '{recipe_id}' stopped because the computer or its storage failed, not because of the recipe: {why} "
                f"Nothing is refused. Suggestion: free space or fix the rights of the folder where the tables are stored ('{anchors_dir}'), then open the recipe again "
                f"(reload the page).")
    return (f"The app could not finish the opening of '{recipe_id}': {why} The recipe is not refused. "
            f"Suggestion: open it again (reload the page); if it happens again, report it with the recipe.")


def _tables_read(raw: dict, ident: str) -> list:
    """The tables a joined table reads (its `from:`, in the written order); none for a table that is read from a file."""
    body = (raw.get("joins") or {}).get(ident)
    return join_from(body) if body is not None else []


def _unchecked_sources(raw: dict, ident: str, failed_tables: set) -> list:
    """The source tables (read from a file) that the joined table `ident` reads and that have not failed: their own reasons are not known yet."""
    sources = raw.get("data_schemas") or {}
    return [n for n in _tables_read(raw, ident) if n in sources and n not in failed_tables]


def _plain(error: BaseException) -> str:
    """A build error as one plain sentence: its text and its tip (the engine's plan is left out)."""
    text = short_engine_text(error, limit=900)
    tip = getattr(error, "tip", None)
    return f"{text} {tip}".strip() if tip and str(tip) not in text else text


def _place_label(raw: dict, item: BuildItem) -> str:
    """The place of an item as HOME names it (D-1766): `T1: C`, `T2: <label> (of C)`, `T3: <label> (of C)`, `T3: steps for this plot (p) (of C)`."""
    if item.kind == TIER1:
        return place_name(raw, f"T1:{item.ident}")
    kind = "T2" if item.kind == TIER2 else (PLOT_STEPS if place_kind(raw, item.ident) == PLOT_STEPS else "T3")
    return place_name(raw, f"{kind}:{item.ident}")


def _names_place(text: str, raw: dict, label: str) -> bool:
    """True when `text` names THE place `label`. A table name may be the start of another ("T1: Data" in "T1: Data extra"), so the longer names of other tables are taken out first."""
    longer = [n for n in (place_name(raw, f"T1:{t}") for t in collection_bodies_in_order(raw)) if label in n and n != label]
    for other in sorted(longer, key=len, reverse=True):
        text = text.replace(other, "")
    return label in text


def _table_problem(raw: dict, item: BuildItem, error: BaseException) -> str:
    """A table that cannot be built, told with its place: the engine's text is kept; it is put after the place unless the text already names it."""
    text = _plain(error)
    label = _place_label(raw, item)
    return text if _names_place(text, raw, label) else f"{label} cannot be built: {text}"


def _not_checked_lines(raw: dict, failed: dict, skipped: dict) -> list:
    """ONE line for each failed place that kept others from being built: what was not checked because of it (a fault below a failed place is not told a second time, it is not looked for).
    `failed` maps an id to its item, `skipped` maps the id of each skipped item to (its item, the id it waited for)."""
    def root(ident):
        while ident in skipped:
            ident = skipped[ident][1]
        return ident
    below: dict = {}
    for ident, (item, _) in skipped.items():
        below.setdefault(root(ident), []).append(item)
    lines = []
    for top, items in below.items():
        places = [_place_label(raw, i) for i in items if i.kind != PLOT]
        plots = [f"'{i.ident}'" for i in items if i.kind == PLOT]
        what = "; ".join(x for x in ((", ".join(places) if places else ""), (("the plot " if len(plots) == 1 else "the plots ") + ", ".join(plots) if plots else "")) if x)
        label = _place_label(raw, failed[top]) if top in failed else f"'{top}'"
        lines.append(f"Not checked, because {label} cannot be built: {what}.")
    return lines


def _plot_problem(plot_id: str, error: BaseException) -> str:
    text = _plain(error)
    return text if f"'{plot_id}'" in text else f"The plot '{plot_id}' cannot be drawn: {text}"


def run_opening(orchestrator, recipe_id: str, raw: dict, keys, anchors_dir: Path, *, draw: Callable[[str, pl.LazyFrame], None],
                progress: Optional[Callable[[int, int, int, int], None]] = None, large_rows: Optional[int] = None,
                plan: Optional[Iterable[BuildItem]] = None) -> OpeningResult:
    """Build every item of the plan, in order, and say what was found.

    Each table is built by the orchestrator through its own `materialize_*` with the keys handed in (computed once by the caller), so a table whose stored
    file carries its key is read, not built. A table that fails is not retried by anything that depends on it: its dependants are skipped (their reason is
    the one already told). A plot is drawn with `draw(plot_id, table)`, which raises when it cannot. `progress(tables_done, tables_total, plots_done,
    plots_total)` is called after every item; the counts are from the plan.

    A failure of an item whose type says that the recipe or its data is at fault is a problem of the recipe (`result.problems`): the engine's own error is
    turned into one plain sentence, and the opening goes on with the other items. A failure of the machine or the store, and a failure of a type the app does
    not know, STOPS the opening (`result.stopped`, nothing after it would say anything true) and refuses nothing. Only `Exception` is caught: an interrupt
    stops the opening."""
    large_rows = LARGE_PLOT_ROWS if large_rows is None else large_rows   # read when called, so that one change of the constant is the change everywhere
    result = OpeningResult()
    items = list(plan) if plan is not None else build_plan(raw, keys)
    tables_total = sum(1 for i in items if i.is_table)
    plots_total = sum(1 for i in items if i.kind == PLOT)
    done_tables = done_plots = 0
    result.tables_total, result.plots_total = tables_total, plots_total
    failed_tables: set = set()
    failed_places: set = set()   # named T2, named T3 and steps for one plot that failed: what reads them is skipped
    failed_plots: set = set()
    told_sources: set = set()  # the sources whose failure was told, each once, with its own reason
    failed_items: dict = {}    # id -> the item, of every table and place that failed
    skipped: dict = {}         # id (or "plot:<id>") -> (the item, the id it waited for): what was not built because something it reads failed
    anchors_dir = Path(anchors_dir)
    told = lambda change: result.inputs_changed.append(change.text)   # noqa: E731

    def tell_sources(item, sources):
        """Each source that failed is told ONCE with its own reason; one caused by a table already told goes under 'Not checked' (`skipped`)."""
        def caused_by(source, source_error):
            cause = getattr(source_error, "cause_table", None)        # a table whose ids could not be made equal because ANOTHER table could not be read
            return cause if cause and cause != source else None
        own_first = [s for s in sources if caused_by(*s) is None] + [s for s in sources if caused_by(*s) is not None]
        for source, source_error in own_first:
            if source in told_sources:
                continue
            cause = caused_by(source, source_error)
            failed_tables.add(source)
            failed_items[source] = item if source == item.ident else BuildItem(TIER1, source, "")
            if cause is not None and cause in told_sources:
                skipped[source] = (failed_items[source], cause)         # fails only because of the table that was told: "Not checked"
                continue
            told_sources.add(source)
            told_as = f"Dataset '{source}' could not be loaded: {_plain(source_error)}"
            result.problems.append(told_as)
            result.failures.append(OpeningFailure("table", source, source, 1, _step_of_error(source_error, source), told_as))


    try:
        check_store(anchors_dir)
        from transformer.anchor import remove_tables_without_separator
        result.unnamed = remove_tables_without_separator(anchors_dir, STORED_SEPARATOR)
        result.swept = sweep_orphan_tier3(anchors_dir, recipe_id, raw, items)
    except OSError as error:
        result.stopped = stopped_text(recipe_id, error, anchors_dir, MACHINE)
        return result
    if progress:
        progress(0, tables_total, 0, plots_total)
    for item in items:
        stage = "build"
        try:
            if item.kind == TIER1 and item.ident in told_sources:
                pass                                   # a source that failed and was told by a table that read it: its reason is told once
            elif item.kind == TIER1 and any(n in failed_tables for n in _tables_read(raw, item.ident)):
                # a table that reads a failed table is not built again: the same cause would be told a second time (the reason is the one already told). The sources it reads that nobody
                # has tried yet ARE read, each alone (a file is read once): one may fail for its own reason, which is told once like any other
                waited = next(n for n in _tables_read(raw, item.ident) if n in failed_tables)
                own = []
                for source in _unchecked_sources(raw, item.ident, failed_tables):
                    try:
                        orchestrator.materialize_tier1(recipe_id, source, tier1_path_for(anchors_dir, recipe_id, source), keys=keys, on_inputs_changed=told)
                    except Exception as source_error:
                        if failure_kind(source_error) != RECIPE:
                            raise
                        own.extend(getattr(source_error, "failed_sources", None) or [(source, source_error)])      # the source's own error, not its wrapper
                if own:
                    tell_sources(item, own)
                failed_tables.add(item.ident)
                skipped[item.ident] = (item, waited)
            elif item.kind == TIER1:
                orchestrator.materialize_tier1(recipe_id, item.ident, tier1_path_for(anchors_dir, recipe_id, item.ident), keys=keys, on_inputs_changed=told)
            elif item.kind == TIER2:
                if item.target not in failed_tables:
                    orchestrator.materialize_tier2(recipe_id, item.ident, tier1_path_for(anchors_dir, recipe_id, item.target), keys=keys, on_inputs_changed=told)
                else:
                    failed_places.add(item.ident)      # skipped: what reads it is skipped too, with no problem of its own
                    skipped[item.ident] = (item, item.target)
            elif item.kind == TIER3:
                if item.target not in failed_tables and item.reads not in failed_places:
                    orchestrator.materialize_tier3(recipe_id, item.ident, anchors_dir, keys=keys, on_inputs_changed=told)
                else:
                    failed_places.add(item.ident)
                    skipped[item.ident] = (item, item.target if item.target in failed_tables else item.reads)
            else:
                if item.target in failed_tables or item.reads in failed_places:
                    skipped[f"plot:{item.ident}"] = (item, item.target if item.target in failed_tables else item.reads)
                if item.target not in failed_tables and item.reads not in failed_places and item.ident not in failed_plots:
                    table = orchestrator.materialize_plot_table(recipe_id, item.ident, anchors_dir, keys=keys, on_inputs_changed=told)
                    rows = _row_count(table)
                    if rows is not None and rows > large_rows:
                        result.warnings.append(large_plot_warning(item.ident, rows, large_rows))
                    stage = "draw"
                    draw(item.ident, table)
        except NoRowToDraw:
            result.empty_figures.append(item.ident)   # a table with no row is valid: the recipe opens, and the figure says so where it is shown
        except Exception as error:
            kind = failure_kind(error)
            # the drawing is the plot engine's own check (`draw_checked` turns every failure of a plot into the one error form), so a failure of the drawing that is
            # not the machine's is a plot that cannot be drawn; a failure of a table build is the recipe's only when its type says so (`failure_kind`)
            if kind != MACHINE and stage == "draw":
                kind = RECIPE
            if kind != RECIPE:
                result.stopped = stopped_text(recipe_id, error, anchors_dir, kind)
                break
            sources = getattr(error, "failed_sources", None) if item.kind == TIER1 else None
            if item.kind == PLOT:
                result.problems.append(_plot_problem(item.ident, error))
                result.failures.append(OpeningFailure("plot", item.ident, item.target, None, None, result.problems[-1]))
            elif sources:
                # a table that could not read its sources: each source that failed is told ONCE with its own reason; the table itself only fails because of them (told under "Not checked")
                tell_sources(item, sources)
                if item.ident not in told_sources:
                    skipped[item.ident] = (item, sources[0][0])
            else:
                result.problems.append(_table_problem(raw, item, error))
                failed_items[item.ident] = item
                at = getattr(error, "failed_at", None)
                if at is not None and at.tier == 1 and at.name != item.ident:      # a table read inside this one (the metadata has no item of its own): the place is there
                    result.failures.append(OpeningFailure("table", at.name, at.name, 1, at.step, result.problems[-1]))
                else:
                    result.failures.append(OpeningFailure("table", item.ident, item.target or item.ident, {TIER1: 1, TIER2: 2, TIER3: 3}[item.kind],
                                                          _step_of_error(error, item.ident), result.problems[-1]))
            if item.kind == TIER1:
                failed_tables.add(item.ident)
            elif item.kind in (TIER2, TIER3):
                failed_places.add(item.ident)
            else:
                failed_plots.add(item.ident)
        if item.is_table:
            done_tables += 1
            result.tables_done = done_tables
        else:
            done_plots += 1
        if progress:
            progress(done_tables, tables_total, done_plots, plots_total)
    result.problems.extend(_not_checked_lines(raw, failed_items, skipped))
    result.tables_not_built = {i.ident for i in items if i.is_table and (i.ident in failed_tables or i.ident in failed_places or i.ident in failed_items or i.ident in skipped)}
    result.plots_not_drawn = {i.ident for i in items if i.kind == PLOT and (i.ident in failed_plots or f"plot:{i.ident}" in skipped)}
    return result


def _step_of_error(error: BaseException, ident: str) -> Optional[int]:
    """The step the engine's explanation named for `ident`, when it named one (`failed_at`, app/shared/build.py)."""
    at = getattr(error, "failed_at", None)
    return at.step if at is not None and at.name == ident else None


def _row_count(table: pl.LazyFrame) -> Optional[int]:
    """The rows of a plot's table, read from the stored file without reading its columns; None when it cannot be counted (the draw then says why)."""
    try:
        return int(table.select(pl.len()).collect().item())
    except Exception:
        return None
