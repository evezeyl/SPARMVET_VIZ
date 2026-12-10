# engine: python-plotnine+python-polars (builds the tables as LazyFrames and closes the matplotlib figure of each drawing proof)
"""
@deps
provides: function:plan_places, function:build_plan, function:collections_of, function:run_opening, function:plot_render_recipe, function:draw_plot_proof, function:progress_text, function:opening_signature, function:large_plot_warning, function:check_store, function:stopped_text, function:orphan_tier3_files, function:sweep_orphan_tier3, class:BuildItem, class:OpeningResult, constant:LARGE_PLOT_ROWS
consumes: app/modules/orchestrator.py (materialize_tier1, materialize_tier2, materialize_tier3, tier1_path_for, tier2_path_for, tier3_path_for, stored_stem, STORED_SEPARATOR), libs/transformer/src/transformer/anchor.py (remove_tables_without_separator), app/modules/cache_keys.py (DataAnalysisRecipeKeys), libs/utils/src/utils/build_failure.py (short_engine_text, machine_cause), app/modules/build_failure.py (failure_kind), libs/utils/src/utils/recipe_tiers.py (plot_entries, tier2_steps, tier3_steps), libs/viz_factory/src/viz_factory/checked_plot.py (draw_checked), libs/utils/src/utils/engines.py (plot_engine_slot)
consumed_by: app/modules/plan_composer.py (plan_places: the one order of the places), app/handlers/opening_handlers.py, app/handlers/home_theater.py (plot_render_recipe: the recipe HOME draws a plot from), app/tests/test_opening_build.py, app/tests/test_opening_failures.py
doc: .claude/knowledge/decision_ledger.md (D-0326, D-0343, D-0335, D-0334, D-0336, D-0327), .claude/rules/rules_data_engine.md, .claude/rules/rules_data_analysis_recipe_structure.md#11
@end_deps

The opening of a recipe in HOME: everything is built and stored by key before the user works (D-0326), no Shiny.

What opening does, in order (`build_plan`, ONE function: a later piece that needs "the plan of every place" reads the same list):
1. the Tier 1 table of every collection (every join, and every table a plot reads directly);
2. the Tier 2 table of every collection that has tier-2 steps (a collection without them has T2 = T1: nothing extra is stored);
3. the Tier 3 table of every plot that has tier-3 steps of its own (D-0343; a plot without them reads its Tier 2: T3 = T2, nothing extra);
4. every plot drawn once, from its table, with the code HOME draws it with (D-0335): the proof that it draws. The picture is not stored.

A step that cannot be built, or a plot that cannot be drawn, is reported with a plain reason that names the table, tier and step or the plot
(D-0326, D-0327, D-0766): `OpeningResult.problems`. The caller reports them (HOME keeps the recipe listed and names the plot and the reason).

Only a fault of the RECIPE or its data is reported as a problem. A failure of the machine or the store (no space, no right, no memory, a store folder that cannot be used) and a
failure the app does not know are not the recipe's fault: the opening stops, says so in `OpeningResult.stopped`, and refuses nothing (`build_failure.failure_kind`).
A later opening with equal keys builds nothing: each table is read from its stored file while its key matches (the orchestrator's own rule).

This module builds. It does not know Shiny, the gate or the screen: the progress is a callback, the drawing is a callable.
"""
from __future__ import annotations

import gc
import tempfile
from glob import escape as glob_escape
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

import polars as pl

from app.modules.orchestrator import STORED_SEPARATOR, stored_stem, tier1_path_for, tier2_path_for, tier3_path_for
from app.modules.build_failure import MACHINE, RECIPE, failure_kind
from utils.build_failure import machine_cause, short_engine_text
from utils.recipe_tiers import plot_entries, tier2_steps, tier3_steps

# The number of rows a plot receives above which the app warns in plain words; nothing is refused (D-0336). The value is decided: 1,000,000 rows per plot
# (D-0363, "provisional value is large enough"); the warning fires ABOVE it (more than 1,000,000), not at it. The TEXT of the warning (`large_plot_warning`)
# is PROVISIONAL. The one place of the number.
LARGE_PLOT_ROWS = 1_000_000

TIER1, TIER2, TIER3, PLOT = "tier1", "tier2", "tier3", "plot"
TABLE_KINDS = (TIER1, TIER2, TIER3)


@dataclass(frozen=True)
class BuildItem:
    """One thing the opening builds. `ident` is the table (tier 1, tier 2) or the plot (tier 3, plot); `key` is the key the stored table carries (for a
    plot: the key of the table it reads); `target` is the table a plot reads."""
    kind: str
    ident: str
    key: str
    target: Optional[str] = None

    @property
    def is_table(self) -> bool:
        return self.kind in TABLE_KINDS


def collections_of(raw: dict) -> list[str]:
    """Every collection the recipe stores: its joins in the order written, then every table a plot reads directly, in plot order."""
    found = list(dict.fromkeys(list((raw.get("joins") or {}).keys())))
    for entry in plot_entries(raw).values():
        target = entry.get("target_dataset")
        if target and target not in found:
            found.append(target)
    return found


def plan_places(raw: dict) -> list[tuple[str, str, Optional[str]]]:
    """The places the opening builds, in the order it builds them, as (kind, ident, target): the ONE ordering (D-0326, D-0343, D-0335).

    Tier 1 of every collection, then Tier 2 of those with tier-2 steps, then Tier 3 of the plots with tier-3 steps of their own, then every plot. A
    collection or plot without steps of a tier has no place of that tier: its table IS the table before it (T2 = T1, T3 = T2), so nothing extra is built or
    stored. `build_plan` adds the keys; the plan of every place (`app/modules/plan_composer.py`) reads the same order, so there is no second one."""
    collections = collections_of(raw)
    plots = plot_entries(raw)
    places: list[tuple[str, str, Optional[str]]] = [(TIER1, c, None) for c in collections]
    places += [(TIER2, c, None) for c in collections if tier2_steps(raw, c)]
    places += [(TIER3, p, e.get("target_dataset")) for p, e in plots.items() if tier3_steps(raw, p)]
    places += [(PLOT, p, e.get("target_dataset")) for p, e in plots.items()]
    return places


def build_plan(raw: dict, keys) -> list[BuildItem]:
    """The list of everything the opening builds, in the order it is built (`plan_places`), with the key of each (D-0326, D-0343, D-0335).

    `keys` is the `DataAnalysisRecipeKeys` of the recipe, computed once by the caller."""
    key_of = {TIER1: keys.tier1_key_of, TIER2: keys.tier2_key_of, TIER3: lambda ident: _plot_key(keys, ident), PLOT: lambda ident: _plot_key(keys, ident)}
    return [BuildItem(kind, ident, key_of[kind](ident), target) for kind, ident, target in plan_places(raw)]


def _plot_key(keys, plot_id: str) -> str:
    try:
        return keys.plot_key_of(plot_id)
    except KeyError:   # a plot whose target the recipe does not name: it has no key; its build says why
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
    tables_done: int = 0   # tables of the plan that were gone through (built, or read because their stored file carries their key): the count follows the plan

    @property
    def ok(self) -> bool:
        return not self.problems and self.stopped is None


def plot_render_recipe(raw: dict, plot_id: str, spec: dict) -> dict:
    """The recipe HOME hands the plot engine to draw `plot_id`: the plot entry, the recipe's `plot_defaults` and its plot engine. The one place that makes
    it: HOME's plot, the comparison pane and the opening's proof of drawing all call this."""
    import copy
    from utils.engines import plot_engine_slot
    return {"plots": {plot_id: copy.deepcopy(spec)}, "plot_defaults": raw.get("plot_defaults", {}), **plot_engine_slot(raw)}


def draw_plot_proof(viz_factory, raw: dict, plot_id: str, lf: pl.LazyFrame) -> None:
    """Draw the plot once from its table and discard the picture (D-0335): raises the plot engine's own error when it cannot be drawn.

    The same build as HOME's plot (`plot_render_recipe`, `viz_factory.render`) and the one checked draw (`draw_checked`: every failure is the one error form that
    names the plot and the layer). The figure is closed at once: nothing is stored and memory is given back before the next plot."""
    from viz_factory.checked_plot import draw_checked
    figure = draw_checked(viz_factory.render(lf, plot_render_recipe(raw, plot_id, plot_entries(raw)[plot_id]), plot_id), plot_id)
    try:
        import matplotlib.pyplot as plt
        plt.close(figure)
    finally:
        del figure
        gc.collect()


def check_store(anchors_dir: Path) -> None:
    """Make the folder of the stored tables and try to write one file in it; raises OSError when it cannot be used (read-only, no space, a file in the way).

    Done before anything is built: a store that cannot be written is the machine's failure, and it is found here, once, not as one table failure per item."""
    anchors_dir = Path(anchors_dir)
    anchors_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=anchors_dir):
        pass


def orphan_tier3_files(anchors_dir: Path, recipe_id: str, plan: Iterable[BuildItem], collections: Iterable[str]) -> list:
    """The stored Tier 3 files of the tables of THIS recipe that no plot of the plan owns: a plot that was taken out of the recipe, or that lost its tier-3 steps,
    leaves `<recipe id>@<table>__T3_<plot>.parquet` behind (`rules_verification_testing.md` section 9: what a change made invalid is removed when the change is found).

    Only the files of this recipe are looked at (D-0771): the folder of the stored tables is shared by every recipe of the deployment, and a file that carries
    the id of another recipe, or no recipe id at all, belongs to nobody this opening can speak for. A file named like a table of the plan (a table whose own
    name holds `__T3_`) is never an orphan."""
    anchors_dir = Path(anchors_dir)
    items = list(plan)
    owned = {tier3_path_for(anchors_dir, recipe_id, i.target, i.ident).name for i in items if i.kind == TIER3}
    tables = {tier1_path_for(anchors_dir, recipe_id, i.ident) for i in items if i.kind == TIER1}
    tables |= {tier2_path_for(path) for path in tables}
    names = {path.name for path in tables}
    found = []
    for table in dict.fromkeys(collections):
        for path in sorted(anchors_dir.glob(f"{glob_escape(stored_stem(recipe_id, table))}__T3_*.parquet")):
            if path.name not in owned and path.name not in names:
                found.append(path)
    return found


def sweep_orphan_tier3(anchors_dir: Path, recipe_id: str, plan: Iterable[BuildItem], collections: Iterable[str]) -> list:
    """Remove the orphan Tier 3 files (`orphan_tier3_files`); the names removed. An OSError (a file that cannot be removed) is the machine's and goes up."""
    removed = []
    for path in orphan_tier3_files(anchors_dir, recipe_id, plan, collections):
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


def _plain(error: BaseException) -> str:
    """A build error as one plain sentence: its text and its tip (the engine's plan is left out)."""
    text = short_engine_text(error, limit=900)
    tip = getattr(error, "tip", None)
    return f"{text} {tip}".strip() if tip and str(tip) not in text else text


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
    failed_tables: set = set()
    failed_plots: set = set()
    anchors_dir = Path(anchors_dir)
    told = lambda change: result.inputs_changed.append(change.text)   # noqa: E731

    try:
        check_store(anchors_dir)
        from transformer.anchor import remove_tables_without_separator
        result.unnamed = remove_tables_without_separator(anchors_dir, STORED_SEPARATOR)
        result.swept = sweep_orphan_tier3(anchors_dir, recipe_id, items, collections_of(raw))
    except OSError as error:
        result.stopped = stopped_text(recipe_id, error, anchors_dir, MACHINE)
        return result
    if progress:
        progress(0, tables_total, 0, plots_total)
    for item in items:
        stage = "build"
        try:
            if item.kind == TIER1:
                orchestrator.materialize_tier1(recipe_id, item.ident, tier1_path_for(anchors_dir, recipe_id, item.ident), keys=keys, on_inputs_changed=told)
            elif item.kind == TIER2:
                if item.ident not in failed_tables:
                    orchestrator.materialize_tier2(recipe_id, item.ident, tier1_path_for(anchors_dir, recipe_id, item.ident), keys=keys, on_inputs_changed=told)
            elif item.kind == TIER3:
                if item.target not in failed_tables:
                    orchestrator.materialize_tier3(recipe_id, item.ident, anchors_dir, keys=keys, on_inputs_changed=told)
            else:
                if item.target not in failed_tables and item.ident not in failed_plots:
                    table = orchestrator.materialize_tier3(recipe_id, item.ident, anchors_dir, keys=keys, on_inputs_changed=told)
                    rows = _row_count(table)
                    if rows is not None and rows > large_rows:
                        result.warnings.append(large_plot_warning(item.ident, rows, large_rows))
                    stage = "draw"
                    draw(item.ident, table)
        except Exception as error:
            kind = failure_kind(error)
            # the drawing is the plot engine's own check (`draw_checked` turns every failure of a plot into the one error form), so a failure of the drawing that is
            # not the machine's is a plot that cannot be drawn; a failure of a table build is the recipe's only when its type says so (`failure_kind`)
            if kind != MACHINE and stage == "draw":
                kind = RECIPE
            if kind != RECIPE:
                result.stopped = stopped_text(recipe_id, error, anchors_dir, kind)
                break
            if item.kind == PLOT:
                result.problems.append(_plot_problem(item.ident, error))
            else:
                result.problems.append(_plain(error))
            if item.kind == TIER1 or item.kind == TIER2:
                failed_tables.add(item.ident)
            elif item.kind == TIER3:
                failed_plots.add(item.ident)
        if item.is_table:
            done_tables += 1
            result.tables_done = done_tables
        else:
            done_plots += 1
        if progress:
            progress(done_tables, tables_total, done_plots, plots_total)
    return result


def _row_count(table: pl.LazyFrame) -> Optional[int]:
    """The rows of a plot's table, read from the stored file without reading its columns; None when it cannot be counted (the draw then says why)."""
    try:
        return int(table.select(pl.len()).collect().item())
    except Exception:
        return None
