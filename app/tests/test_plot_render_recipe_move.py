"""
@deps
provides: test:plot_render_recipe_move
consumes: libs/utils/src/utils/plot_render_recipe.py (plot_render_recipe), libs/utils/src/utils/config_loader.py, libs/utils/src/utils/recipe_tiers.py (plot_entries)
@end_deps

BP-S4 (D-1136): `plot_render_recipe` lives in utils, is pure, and gives for every plot of every shipped recipe and Gallery example the dictionary recorded before the move
(`app/tests/golden/plot_render_recipes.json`).
"""
import contextlib
import glob
import io
import json
from pathlib import Path

from utils.config_loader import ConfigManager
from utils.plot_render_recipe import plot_render_recipe
from utils.recipe_tiers import plot_entries

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "app/tests/golden/plot_render_recipes.json"


def _current() -> dict:
    files = sorted(set(glob.glob(str(ROOT / "testing/recipes/*.yaml")) + glob.glob(str(ROOT / "config/data_analysis_recipes/**/*.yaml"), recursive=True)
                       + glob.glob(str(ROOT / "assets/gallery_data/*/data_analysis_recipe.yaml"))))
    files = [f for f in files if not f.endswith('.data.yaml')]   # an example-data file (D-1022) is not a recipe
    out = {}
    for f in files:
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                raw = ConfigManager(f).raw_config
            entries = plot_entries(raw)
        except BaseException as exc:  # noqa: BLE001 - a file that cannot load (an example-data file) is part of the record
            out[str(Path(f).relative_to(ROOT))] = "LOADERR " + type(exc).__name__
            continue
        out[str(Path(f).relative_to(ROOT))] = {pid: plot_render_recipe(raw, pid, spec) for pid, spec in entries.items()}
    return json.loads(json.dumps(out, sort_keys=True, default=str))


def test_every_plot_dictionary_equals_the_one_recorded_before_the_move():
    recorded = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert _current() == recorded
    assert sum(len(v) for v in recorded.values() if isinstance(v, dict)) >= 60, "the record must hold the plots of every recipe and Gallery example"


def test_the_dictionary_is_a_copy_of_the_entry_and_carries_defaults_and_engine():
    spec = {"layers": [{"name": "plotnine_geom_bar"}]}
    recipe = plot_render_recipe({"plot_engine": "python-plotnine", "plot_defaults": {"palette": "x"}}, "p", spec)
    assert recipe["plot_defaults"] == {"palette": "x"} and recipe["plot_engine"] == "python-plotnine"
    recipe["plots"]["p"]["layers"].append(1)
    assert spec == {"layers": [{"name": "plotnine_geom_bar"}]}, "the entry is copied, never shared"
