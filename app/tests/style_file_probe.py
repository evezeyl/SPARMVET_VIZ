"""style_file_probe.py - draws the figures of one shipped recipe by HOME's path and by the export, in THIS process, and writes them to a folder.

For `app/tests/test_style_file_changes_no_figure.py`: matplotlib reads a style file (`matplotlibrc`) once, when it is first imported, so each
setup needs a process of its own, started in the folder and with the variables that are tried. Writes `home_<plot>.png` (Shiny's own draw of
a `@render.plot`, at a fixed screen size) and `export_<format>_<plot>` (the pictures of the real download of an export) into the folder given.

# @deps
# consumes: app/shared/build.py (draw_plot), app/tests/test_export_download_path.py (the headless export download), app/modules/orchestrator.py
# consumed_by: app/tests/test_style_file_changes_no_figure.py
# @end_deps
"""
import argparse
import base64
import contextlib
import io
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
RECIPE_ID = "cgmlst_hamming"


def draw(out: Path) -> None:
    """Every plot of the recipe: as HOME shows it and as the export writes it (PNG, SVG and PDF), in a process where the app has started."""
    import matplotlib   # noqa: F401  (first: matplotlib reads its style file here, from the folder the probe was started in)
    os.chdir(ROOT)      # the app reads its settings from the project folder
    import app.src.main  # noqa: F401  (the app's start, as `shiny run` does it)
    from shiny.render._try_render_plot import PlotSizeInfo, try_render_matplotlib
    from _pytest.monkeypatch import MonkeyPatch

    from app.modules.orchestrator import DataOrchestrator
    from app.shared.build import draw_plot
    from app.shared.engines import PlotEngines
    from app.tests.test_export_download_path import _download_function, _run
    from utils.table_keys import load_data_analysis_recipe

    out.mkdir(parents=True, exist_ok=True)
    recipes = ROOT / "testing" / "recipes"
    with tempfile.TemporaryDirectory(prefix="style_probe_") as work:
        world = SimpleNamespace(root=Path(work), data_analysis_recipes_dir=recipes, orch=DataOrchestrator(recipes, example_base=ROOT))
        raw = load_data_analysis_recipe(recipes / f"{RECIPE_ID}.yaml").config.raw_config
        keys = world.orch.compute_data_analysis_recipe_keys(RECIPE_ID)
        size = PlotSizeInfo((lambda: 800.0, lambda: 500.0), (None, None), 1.0)
        for group in raw["analysis_groups"].values():
            for plot_id in group["plots"]:
                table = world.orch.materialize_plot_table(RECIPE_ID, plot_id, Path(work) / "tables", keys=keys)
                drawn, picture = try_render_matplotlib(draw_plot(PlotEngines(), raw, plot_id, table), plot_size_info=size, allow_global=False, alt=None)
                assert drawn, plot_id
                (out / f"home_{plot_id}.png").write_bytes(base64.b64decode(picture["src"].split(",", 1)[1]))
        for picture_format in ("png", "svg", "pdf"):
            notes, patch = [], MonkeyPatch()
            try:
                download = _download_function(world, keys, notes, patch, recipe_id=RECIPE_ID, extra_values={"export_plot_format": picture_format})
                bundle = b"".join(_run(download))
            finally:
                patch.undo()
            with zipfile.ZipFile(io.BytesIO(bundle)) as zf:
                members = [name for name in zf.namelist() if "/plots/" in name]
                assert members, (zf.namelist(), notes)
                for name in members:
                    (out / f"export_{picture_format}_{Path(name).name}").write_bytes(zf.read(name))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("out", type=Path, help="folder the pictures are written to")
    args = parser.parse_args(argv)
    with contextlib.redirect_stdout(io.StringIO()):
        draw(args.out.resolve())
    import matplotlib
    print(f"settings file read: {matplotlib.matplotlib_fname()}", file=sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
