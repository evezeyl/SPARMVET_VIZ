"""Record the picture hash of the yaml_example of every registered plot component (the baseline of the rename test).

Writes `--out` (name -> recipe, field, sha256 of the pixels) and, next to it, `<out>.source.json` with the path of the
`viz_factory` package that drew the pictures, the project root, the plotnine version and the git head. It REFUSES to record
when that package is not inside `--project-root` (default: the project this file is in): with an editable install, a plain
`python` in a worktree can import the libraries of ANOTHER checkout and record the pictures of other code. Run it with the
libraries of this project on PYTHONPATH (`libs/*/src`).

Used once, before the rename (`component_pictures_before_rename.json`); the old names are not registered any more, so it
records the names of the registry it loads.

# @deps
# consumes: libs/viz_factory/tests/test_every_yaml_example_renders.py (TABLE, recipe_of, NOT_JUDGED, KNOWN_DEFECTS)
# @end_deps
"""
import argparse
import hashlib
import importlib
import json
import subprocess
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np
from matplotlib import pyplot as plt

HERE = Path(__file__).resolve().parent


def own_package_path(project_root: Path) -> Path:
    """The folder of the imported `viz_factory`; stops the run when it is outside `project_root`."""
    module = importlib.import_module("viz_factory")
    path = Path(module.__file__).resolve().parent
    print(f"viz_factory imported from: {path}")
    if not path.is_relative_to(project_root.resolve()):
        sys.exit(f"REFUSED: viz_factory comes from {path}, which is not inside the project root {project_root.resolve()}. "
                 f"Put this project's libs/*/src on PYTHONPATH and run again; nothing was recorded.")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", required=True, help="the baseline file to write (a sidecar <out>.source.json is written next to it)")
    parser.add_argument("--project-root", default=str(HERE.parents[2]), help="the project the libraries must come from (default: this project)")
    args = parser.parse_args()
    root = Path(args.project_root)
    package = own_package_path(root)

    sys.path.insert(0, str(HERE))
    import test_every_yaml_example_renders as ex
    from viz_factory.registry import COMPONENT_SCHEMAS, PLOT_COMPONENTS
    from viz_factory.viz_factory import VizFactory, draw_checked

    def pixels(name):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            figure = draw_checked(VizFactory().render(ex.TABLE, ex.recipe_of(name), "p"))
        figure.canvas.draw()
        array = np.asarray(figure.canvas.buffer_rgba())
        plt.close(figure)
        return hashlib.sha256(array.tobytes()).hexdigest(), list(array.shape)

    out = {}
    for name in sorted(COMPONENT_SCHEMAS):
        entry = {"field": COMPONENT_SCHEMAS[name]["plotnine"], "recipe": ex.recipe_of(name)}
        if name in ex.NOT_JUDGED or name in ex.KNOWN_DEFECTS:
            entry["sha256"] = None
            entry["not_drawn"] = ex.NOT_JUDGED.get(name) or ex.KNOWN_DEFECTS.get(name)
        else:
            first, shape = pixels(name)
            second, _ = pixels(name)
            assert first == second, f"{name}: two draws in one process differ"
            entry["sha256"], entry["shape"] = first, shape
        out[name] = entry
    assert set(out) == set(PLOT_COMPONENTS)
    out_path = Path(args.out)
    out_path.write_text(json.dumps(out, indent=1, sort_keys=True, default=str))

    import plotnine
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    source = {"viz_factory": str(package), "project_root": str(root.resolve()), "plotnine": plotnine.__version__, "git_head": head}
    Path(str(out_path) + ".source.json").write_text(json.dumps(source, indent=1))
    print(f"recorded {len(out)} components ({sum(1 for v in out.values() if v['sha256'])} drawn) from {package}")


if __name__ == "__main__":
    main()
