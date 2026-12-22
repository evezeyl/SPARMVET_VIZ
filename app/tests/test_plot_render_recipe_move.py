"""
@deps
provides: test:plot_render_recipe_move
consumes: libs/utils/src/utils/plot_render_recipe.py (plot_render_recipe), libs/utils/src/utils/config_loader.py, libs/utils/src/utils/recipe_tiers.py (plot_entries)
@end_deps

BP-S4 (D-1136): `plot_render_recipe` lives in utils, is pure, and gives for every plot of every shipped recipe and Gallery example the dictionary recorded in
`app/tests/golden/plot_render_recipes.json`.

The record was rewritten for the `from:` format (FROM-FINISH, 2026-12-20). It was compared plot by plot with the record made before the move (62 plots): every
difference was (a) a component or theme name that gained its prefix `plotnine_`, `modif_` or `step_` (247 values, each a registered name of the old name),
(b) `target_dataset` written as `from` with the same table (44 plots), or (c) a plot that now reads a named place (T2 or T3): the steps of the plot are the
last steps of the chain below the place, the older steps of the chain are the old tier 2 of the table it read (the tier2 of `typing_qc` is the named T2 `isolates`;
the unique of `multi_resistance_by_*` is the named T2 `one_row_per_sample`, written before the fill of nulls, which does not change which row of a sample is kept).
Nothing else differed.
"""
import contextlib
import glob
import io
import json
import subprocess
from pathlib import Path

from utils.config_loader import ConfigManager
from utils.plot_render_recipe import plot_render_recipe
from utils.recipe_tiers import plot_entries

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "app/tests/golden/plot_render_recipes.json"


def _git_excluded(root: Path) -> set[str]:
    """The files of `root` that git excludes (.gitignore or .git/info/exclude), as paths relative to `root`. Only git is asked: a private file is never opened.
    A file git tracks is not excluded, even when a pattern matches it."""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--ignored", "--exclude-standard", "-z"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return {name for name in out.split("\0") if name}


def _current(root: Path = ROOT) -> dict:
    files = sorted(set(glob.glob(str(root / "testing/recipes/*.yaml")) + glob.glob(str(root / "config/data_analysis_recipes/**/*.yaml"), recursive=True)
                       + glob.glob(str(root / "assets/gallery_data/*/data_analysis_recipe.yaml"))))
    files = [f for f in files if not f.endswith('.data.yaml')]   # an example-data file (D-1022) is not a recipe
    excluded = _git_excluded(root)                               # a private recipe that git excludes is not part of the result (rules: a local file changes nothing)
    files = [f for f in files if Path(f).relative_to(root).as_posix() not in excluded]
    out = {}
    for f in files:
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                raw = ConfigManager(f).raw_config
            entries = plot_entries(raw)
        except BaseException as exc:  # noqa: BLE001 - a file that cannot load (an example-data file) is part of the record
            out[str(Path(f).relative_to(root))] = "LOADERR " + type(exc).__name__
            continue
        out[str(Path(f).relative_to(root))] = {pid: plot_render_recipe(raw, pid, spec) for pid, spec in entries.items()}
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


# A small recipe with one plot; the name only changes the ids, so two recipes give two different results.
RECIPE = """\
id: {name}
analysis_groups:
  group:
    ui_label: Group
    plots:
      plot_{name}:
        ui_label: Plot
        layers:
          - name: plotnine_geom_point
"""


def _repo_with_recipes(tmp_path: Path) -> Path:
    """A throwaway git repository: one tracked recipe under testing/recipes; the caller adds the files it needs."""
    root = tmp_path / "repo"
    (root / "testing/recipes").mkdir(parents=True)
    (root / "testing/recipes/shared.yaml").write_text(RECIPE.format(name="shared"), encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "--", "testing/recipes/shared.yaml"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"], check=True)
    return root


def test_a_git_excluded_recipe_in_the_folder_does_not_change_the_result(tmp_path):
    root = _repo_with_recipes(tmp_path)
    before = _current(root)
    (root / "testing/recipes/private.yaml").write_text(RECIPE.format(name="private"), encoding="utf-8")
    with (root / ".git/info/exclude").open("a", encoding="utf-8") as fh:
        fh.write("testing/recipes/private.yaml\n")
    assert _current(root) == before
    assert "testing/recipes/private.yaml" not in _current(root)
    assert "testing/recipes/shared.yaml" in before, "the tracked recipe is still part of the result"


def test_an_untracked_recipe_that_git_does_not_exclude_is_still_part_of_the_result(tmp_path):
    root = _repo_with_recipes(tmp_path)
    (root / "testing/recipes/visible.yaml").write_text(RECIPE.format(name="visible"), encoding="utf-8")
    assert "testing/recipes/visible.yaml" in _current(root), "the filter removes only what git excludes, not every untracked file"


def test_a_tracked_recipe_that_a_pattern_matches_is_not_excluded(tmp_path):
    root = _repo_with_recipes(tmp_path)
    (root / ".gitignore").write_text("testing/recipes/*.yaml\n", encoding="utf-8")
    assert "testing/recipes/shared.yaml" in _current(root), "git tracks it, so a pattern does not exclude it"
