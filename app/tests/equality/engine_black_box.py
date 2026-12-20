"""Run the engine on a recipe as a black box and return the tables it builds (EQUALITY-CHECK-1, PROVISIONAL).

Same calls as `assets/scripts/golden_baseline.py`: `DataOrchestrator.materialize_tier1` for a table, `materialize_tier2` for a named T2 (a table that has
none has no T2: the old "T2 equals T1" comparison was a duplicate of the T1 one) and `DataOrchestrator.materialize_plot_table` (the table a plot reads: the
place its `from:` names, D-1425) and `VizFactory().render` for a plot. Nothing is read from inside the engine. A table or plot that fails is returned as
the exception, so a test can say what the engine did instead of crashing the collection.
"""
import contextlib
import copy
import io
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from utils.config_loader import ConfigManager
from viz_factory.viz_factory import VizFactory

RAW_DATA = Path("testing/data")


@dataclass
class EngineResult:
    t1: dict[str, "pl.DataFrame | BaseException"] = field(default_factory=dict)
    t2: dict[str, "pl.DataFrame | BaseException"] = field(default_factory=dict)
    t3: dict[str, "pl.DataFrame | BaseException"] = field(default_factory=dict)  # plot id -> the table the plot reads (the place its `from:` names)
    plots: dict[str, object] = field(default_factory=dict)  # a plotnine ggplot, or the exception
    places: dict[str, "pl.DataFrame | BaseException"] = field(default_factory=dict)  # named place id -> its table
    log: str = ""  # what the engine printed while it worked (for FINDINGS: did it tell the user anything?)


def run_engine(recipes_dir: Path, recipe_id: str, tables: list[str], plots: dict[str, str],
               named_t2: dict[str, str] | None = None, places: dict[str, tuple[str, int]] | None = None) -> EngineResult:
    """Tier 1 of every named table, the named T2 of the tables in `named_t2` (table -> the id of its T2), and every plot (plot id -> its table, for the
    record only: the table a plot reads is the place its `from:` names, found by the orchestrator), by the orchestrator."""
    named_t2 = named_t2 or {}
    import matplotlib
    matplotlib.use("Agg")
    result = EngineResult()
    clear_data_analysis_recipe_cache()
    work = Path(tempfile.mkdtemp(prefix="equality_"))
    sink = io.StringIO()
    try:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            raw = ConfigManager(str(recipes_dir / f"{recipe_id}.yaml")).raw_config
            orchestrator = DataOrchestrator(recipes_dir)
            keys = orchestrator.compute_data_analysis_recipe_keys(recipe_id)
            for name in tables:
                anchor = work / f"{name}.parquet"
                try:
                    result.t1[name] = orchestrator.materialize_tier1(recipe_id, name, anchor, keys=keys).collect()
                    if name in named_t2:
                        result.t2[name] = orchestrator.materialize_tier2(recipe_id, named_t2[name], anchor, keys=keys).collect()
                except BaseException as exc:  # noqa: BLE001 - what the engine does is the result
                    result.t1.setdefault(name, exc)
                    if name in named_t2:
                        result.t2.setdefault(name, exc)
            for place, (table, tier) in (places or {}).items():
                try:
                    folder = work / f"place_{place}"
                    folder.mkdir(exist_ok=True)
                    if tier == 2:
                        result.places[place] = orchestrator.materialize_tier2(recipe_id, place, work / f"{table}.parquet", keys=keys).collect()
                    else:
                        result.places[place] = orchestrator.materialize_tier3(recipe_id, place, folder, keys=keys).collect()
                except BaseException as exc:  # noqa: BLE001
                    result.places[place] = exc
            for plot_id, target in plots.items():
                try:
                    # the table the plot reads: the place its `from:` names (one reader for HOME, the export and the pictures)
                    plot_dir = work / f"plot_{plot_id}"
                    plot_dir.mkdir(exist_ok=True)
                    table = orchestrator.materialize_plot_table(recipe_id, plot_id, plot_dir, keys=keys)
                    result.t3[plot_id] = table.collect()
                    result.plots[plot_id] = VizFactory().render(table, raw, plot_id)
                except BaseException as exc:  # noqa: BLE001
                    result.t3.setdefault(plot_id, exc)
                    result.plots[plot_id] = exc
    finally:
        shutil.rmtree(work, ignore_errors=True)
    result.log = sink.getvalue()
    return result


def built(plot) -> dict:
    """Build a copy of a plotnine plot and return what it computed: labels, one frame per layer, the panels."""
    clone = copy.deepcopy(plot)
    clone._build()
    return {
        "labels": {k: v for k, v in vars(clone.labels).items() if v is not None},
        "layers": [pl.from_pandas(layer.data.reset_index(drop=True)) for layer in clone.layers],
        "geoms": [type(layer.geom).__name__ for layer in clone.layers],
        "panels": pl.from_pandas(clone.layout.layout.reset_index(drop=True)),
    }
