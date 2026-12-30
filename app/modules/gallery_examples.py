# engine: python-plotnine+python-polars (builds a gallery example as a LazyFrame and sets the matplotlib backend to draw it)
"""Gallery examples in the app layer: check them with the registries, and draw one through the app's own path.

A gallery example is a standard recipe (spec section 9). Two things need the app layer, because only this layer may
combine the libraries (rules_runtime_environment.md, Tier 3):

- `check_gallery`: the full check of every example, with the action and plot-component registries given to
  `check_recipe` as catalogs. It returns the accepted examples and the rejected ones with their reasons. The index
  rebuild, the tests and (decision DEC48) the check at app start call it.
- `render_example`: the picture of an example by the same path as HOME (ConfigManager, DataOrchestrator, PlotEngines),
  so an example that the app could not load gets no picture (finding G2).

No Shiny import. App features gate: none here; the Gallery panel itself is gated by `gallery_enabled`.
If deleted: the examples are checked for structure only and the previews cannot be regenerated.

# @deps
# provides: function:check_gallery, function:check_gallery_at_start, function:rebuild_gallery_index, function:render_example, function:example_table, function:example_sample, constant:PREVIEW_SIZE
# consumes: app/shared/catalogues.py (checker_catalogs), libs/viz_gallery/src/viz_gallery/gallery_manager.py, libs/viz_gallery/src/viz_gallery/taxonomy.py, app/modules/orchestrator.py, libs/utils/src/utils/table_keys.py, libs/utils/src/utils/config_loader.py, app/shared/engines.py (PlotEngines), libs/viz_factory/src/viz_factory/arguments.py, libs/viz_factory/src/viz_factory/registry.py, libs/transformer/src/transformer/actions/base.py, app/shared/build.py (tier1_path_for, inputs_changed_during_build_notice)
# consumed_by: app/src/bootloader.py, app/handlers/gallery_handlers.py, assets/scripts/refresh_gallery.py, assets/scripts/gallery_previews.py, app/tests/test_gallery_app_path.py
# doc: .claude/design/recipe_format_spec.md (section 9: G2, G3, D4, D5; section 14)
# @end_deps
"""
import contextlib
import os
import io
import shutil
import tempfile
from pathlib import Path

import yaml
from utils.column_notes import column_notes
from utils.recipe_graph import build_graph
from utils.strict_yaml import load_no_shortcuts
from typing import Dict, Optional, Tuple, Union

import polars as pl

from app.shared.catalogues import checker_catalogs
from app.shared.plot_rows_line import has_no_row, no_row_line, plot_lines
from viz_gallery.gallery_manager import RECIPE_FILE, Examples, GalleryManager
from viz_gallery.taxonomy import the_plot

APP_FOLDER = Path(__file__).resolve().parents[2]      # the shipped gallery is named from here in its index: a start from another folder must not rewrite that file

# The one standard size of a preview picture (finding G5): 8 x 5 inches at 120 dots per inch, 960 x 600 pixels.
PREVIEW_SIZE = {"width": 8, "height": 5, "dpi": 120}


def check_gallery(gallery_dir: Union[str, Path]) -> Examples:
    """Check every example of a gallery folder with the registries; returns the accepted and the rejected with reasons."""
    return GalleryManager(str(gallery_dir), APP_FOLDER).check_examples(checker_catalogs())


def check_gallery_at_start(gallery_dir: Union[str, Path]) -> Tuple[Examples, str]:
    """The check at app start (DEC48): the full check of every example, the index fixed if it disagrees with it.

    The same check and the same build of the index as the rebuild (`GalleryManager.sync_index` builds the index with `build_index` and writes it with `write_index` only when it differs from the file). It never raises for an
    example: one that fails is left out of the index and its reasons are in `metadata.rejected`.
    """
    return GalleryManager(str(gallery_dir), APP_FOLDER).sync_index(checker_catalogs())


def rebuild_gallery_index(gallery_dir: Union[str, Path]) -> dict:
    """Rebuild `gallery_index.json` from the examples that pass the full check; returns the index."""
    return GalleryManager(str(gallery_dir), APP_FOLDER).rebuild_index(checker_catalogs())


class InputsChangedDuringBuild(RuntimeError):
    """A preview table was built while its recipe or data changed (STALE-KEY-STORE-1): the picture may mix two states."""


def tell_inputs_changed(change) -> None:
    """A preview was drawn from a table built while its recipe or data changed: the preview command FAILS with the plain notice
    (Eve's decision D-0181, option b: "The gallery preview command fails (option b) when its input files change during a build"; D-0050 no silent error). A picture that may mix the files
    from before and after the change is never drawn: the example gets no picture, the command prints why and exits with 1."""
    from app.shared.build import inputs_changed_during_build_notice
    raise InputsChangedDuringBuild(inputs_changed_during_build_notice(change.text, "run the command again when the files are stable"))


def stage_example(example_dir: Path, work_dir: Path) -> Path:
    """The recipe file: the recipe of an example copied as `<example id>.yaml` into `work_dir` (the app finds a
    recipe as <id>.yaml in its recipes folder; the id of an example is its folder name, GP04), with its example-data file next to it.

    W5 (D-0967): a recipe names no data file. The data of a Gallery example is its bundle's own `example_data.tsv` (rules_gallery_standards.md section 1), so
    the example-data file of the copy lists it for every table of the example (PROVISIONAL reading, the builder's: GP06 asked the same of every table's path
    before W5). The path is relative to the recipe's own folder (`work_dir`, D-1148) and may go up to a parent folder (D-1225: nothing checks where it leads)."""
    from utils.example_data import example_data_file_of, example_data_text
    from viz_gallery.example_recipe import DATA_FILE
    example_id = Path(example_dir).name
    work_dir.mkdir(parents=True, exist_ok=True)
    recipe_path = work_dir / f"{example_id}.yaml"
    shutil.copyfile(Path(example_dir) / RECIPE_FILE, recipe_path)
    data = (Path(example_dir) / DATA_FILE).resolve()
    raw = load_no_shortcuts(recipe_path.read_text(encoding="utf-8")) or {}
    tables = [*(raw.get("data_schemas") or {}), *(raw.get("additional_datasets_schemas") or {}), *(["metadata_schema"] if raw.get("metadata_schema") else [])]
    listed = os.path.relpath(data, work_dir.resolve())
    example_data_file_of(recipe_path).write_text(example_data_text(example_id, {table: listed for table in tables}), encoding="utf-8")
    return recipe_path


def _build(example_dir: Path, work_dir: Path) -> Tuple[dict, str, pl.LazyFrame]:
    """Load the example as the app loads a recipe and build the table its plot reads."""
    from utils.table_keys import clear_data_analysis_recipe_cache
    from app.modules.orchestrator import DataOrchestrator
    from utils.config_loader import ConfigManager

    example_id = example_dir.name
    recipe_path = stage_example(example_dir, work_dir)
    clear_data_analysis_recipe_cache()
    try:
        raw = ConfigManager(str(recipe_path)).raw_config
    except SystemExit as stop:
        raise ValueError(f"the app cannot load the recipe of the example {example_id} (the loader stopped with {stop.code})") from None
    plot = the_plot(raw)
    if plot is None:
        raise ValueError(f"the example {example_id} does not hold exactly one plot")
    plot_id, entry = plot
    orchestrator = DataOrchestrator(work_dir)
    keys = orchestrator.compute_data_analysis_recipe_keys(example_id)
    # the table the plot reads: the one reader of a plot's data (the place its `from:` names), for the app, the export and the previews
    return raw, plot_id, orchestrator.materialize_plot_table(example_id, plot_id, work_dir, keys=keys, on_inputs_changed=tell_inputs_changed)


def example_table(example_dir: Union[str, Path], work_dir: Union[str, Path]) -> pl.DataFrame:
    """The table the plot of an example reads, built by the app's path (its data is the bundle's own example_data.tsv)."""
    with contextlib.redirect_stdout(io.StringIO()):
        return _build(Path(example_dir), Path(work_dir))[2].collect()


def example_sample(example_dir: Union[str, Path]) -> pl.DataFrame:
    """The data sample the Gallery shows for an example: the table its plot is drawn from (`example_table`), never the file read plainly.

    The file is read through the declared types of the recipe, so a number kept as text, or a column the recipe
    changes in tier 1, shows as the plot sees it. The work files go to a temporary folder that is removed.
    """
    with tempfile.TemporaryDirectory(prefix="gallery_sample_") as work_dir:
        return example_table(example_dir, work_dir)


def example_column_notes(raw: dict) -> Dict[str, list]:
    """{column: the lines of its explanation} of the table the plot of an example reads (items 645, 649); {} when the recipe has no plot."""
    graph = build_graph(raw)
    plot = next((node for node in graph.nodes() if graph.node(node).kind == "P"), None)
    return column_notes(raw).get(graph.parents(plot)[0], {}) if plot else {}


def render_example(example_dir: Union[str, Path], work_dir: Union[str, Path], out_path: Union[str, Path],
                   size: Optional[dict] = None, rows_to: Optional[list] = None) -> Path:
    """Draw the plot of an example by the app's path and save it as a PNG; returns `out_path`.

    The data is the bundle's own example_data.tsv (W5: the recipe names no data file). `work_dir` receives the copy of the
    recipe and the stored tables; nothing is written into the example folder unless `out_path` is inside it.
    `size` is `{width, height, dpi}`; without it the picture has the standard size (`PREVIEW_SIZE`). Another size is
    only for comparing with a picture that was drawn at that size. `rows_to`: gets the sentences about the rows the picture does not draw (D-1965: under the picture in the Gallery).
    """
    import matplotlib
    matplotlib.use("Agg")
    from app.shared.engines import PlotEngines

    out_path = Path(out_path)
    with contextlib.redirect_stdout(io.StringIO()):
        raw, plot_id, table = _build(Path(example_dir), Path(work_dir))
        plot = PlotEngines().render(table, raw, plot_id)
        if rows_to is not None:
            lines = [no_row_line()] if has_no_row(plot) else plot_lines(plot)      # asked before the plot is drawn
            rows_to.extend(line.text for line in lines)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        plot.save(out_path, verbose=False, **(size or PREVIEW_SIZE))
    return out_path
