"""A layer never inherits a setting from another plot of the same process (the smooth leak, combined-9 review).

plotnine merges its default parameters shallowly, so `stat_smooth.DEFAULT_PARAMS["method_args"]` was one dict for the whole
process and the engine wrote `span`, `surface` and `window` into it while drawing. Here: (1) each picture drawn after a loess or a
moving average equals the picture of the same plot drawn alone in a fresh process; (2) after every registered component was
used once, the defaults of every plotnine class are unchanged; (3) a dict the recipe wrote is not changed by the draw.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_default_leak.py -q
"""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]

DRAW = r"""
import hashlib, io, json, sys, warnings
import matplotlib
matplotlib.use("Agg")
import numpy as np
import polars as pl
warnings.simplefilter("ignore")
from viz_factory.viz_factory import VizFactory

def one(kind):
    n = kind["n"]
    rng = np.random.default_rng(3)
    x = np.arange(float(n))
    df = pl.DataFrame({"x": x, "y": x ** 1.3 + rng.normal(size=n) * 3})
    params = {"method": kind["method"], **kind.get("params", {})}
    if sys.argv[2] == "plotnine":     # plotnine called by itself, as the audit tests and any other plotnine user do
        import plotnine
        plot = plotnine.ggplot(df.to_pandas(), plotnine.aes("x", "y")) + plotnine.geom_smooth(**params)
    else:
        spec = {"mapping": {"x": "x", "y": "y"}, "layers": [{"name": "plotnine_geom_smooth", "params": params}]}
        plot = VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p")
    buf = io.BytesIO()
    plot.draw().savefig(buf, format="png", dpi=50)
    return hashlib.sha256(buf.getvalue()).hexdigest()

print(json.dumps([one(k) for k in json.loads(sys.argv[1])]))
"""

LOESS = {"method": "loess", "n": 40, "params": {"span": 0.5}}
LM = {"method": "lm", "n": 40}
LOESS_OTHER = {"method": "loess", "n": 40, "params": {"span": 0.9}}
MAVG_SMALL = {"method": "mavg", "n": 50}
MAVG_LARGE = {"method": "mavg", "n": 200}


def run(kinds, via="factory"):
    paths = [str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(paths)}
    done = subprocess.run([sys.executable, "-c", DRAW, json.dumps(kinds), via], capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(REPO), timeout=300)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.fixture(params=["factory", "plotnine"], scope="module")
def via(request):
    return request.param


@pytest.fixture(scope="module")
def alone(via):
    cache = {}

    def get(kind):
        key = json.dumps(kind, sort_keys=True)
        if key not in cache:
            cache[key] = run([kind], via)[0]
        return cache[key]
    return get


@pytest.mark.parametrize("later", [LM, LOESS_OTHER, MAVG_SMALL], ids=["lm", "loess_other_span", "mavg"])
def test_a_plot_after_a_loess_equals_the_same_plot_alone(alone, via, later):
    after = run([LOESS, later], via)[1]
    assert after == alone(later)


def test_two_moving_averages_of_different_sizes_each_equal_their_own_picture_alone(alone, via):
    first, second = run([MAVG_SMALL, MAVG_LARGE], via)
    assert first == alone(MAVG_SMALL) and second == alone(MAVG_LARGE)
    assert first != second


def test_the_loess_after_another_loess_keeps_its_own_span(alone, via):
    first, second = run([LOESS, LOESS_OTHER], via)
    assert second == alone(LOESS_OTHER) and first != second


def _plotnine_classes():
    import plotnine
    from plotnine.geoms.geom import geom
    from plotnine.positions.position import position
    from plotnine.stats.stat import stat
    seen = set()
    stack = [geom, stat, position]
    while stack:
        cls = stack.pop()
        for sub in cls.__subclasses__():
            if sub not in seen:
                seen.add(sub)
                stack.append(sub)
    assert plotnine
    return sorted(seen, key=lambda c: (c.__module__, c.__name__))


def _defaults():
    return {f"{c.__module__}.{c.__name__}": copy.deepcopy(c.__dict__.get("DEFAULT_PARAMS", {})) for c in _plotnine_classes()}


def test_after_every_component_was_used_the_defaults_of_every_plotnine_class_are_unchanged():
    import warnings

    import matplotlib
    import polars as pl
    matplotlib.use("Agg")
    from viz_factory.registry import PLOT_COMPONENTS
    from viz_factory.viz_factory import VizFactory
    before = _defaults()
    df = pl.DataFrame({"x": [float(i) for i in range(60)], "y": [float(i) ** 1.2 + (i % 5) for i in range(60)], "g": ["a", "b", "c"] * 20})
    drawn = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for name in sorted(PLOT_COMPONENTS):
            layers = [{"name": name}]
            spec = {"mapping": {"x": "x", "y": "y"}, "layers": layers}
            try:
                plot = VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p")
                plot.draw()
                drawn += 1
            except Exception:
                continue    # a component that needs parameters it was not given is not what is measured here
        for method, extra in (("loess", {"span": 0.4}), ("mavg", {}), ("lm", {})):
            spec = {"mapping": {"x": "x", "y": "y"}, "layers": [{"name": "plotnine_geom_smooth", "params": {"method": method, **extra}}]}
            VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p").draw()
    assert drawn > 20, "too few components could be drawn for the check to mean anything"
    changed = {k: (before[k], v) for k, v in _defaults().items() if before[k] != v}
    assert not changed, f"a draw changed the defaults of: {sorted(changed)}"


def test_a_dict_the_recipe_wrote_is_not_changed_by_the_draw():
    import warnings

    import matplotlib
    import polars as pl
    matplotlib.use("Agg")
    from viz_factory.viz_factory import VizFactory
    df = pl.DataFrame({"x": [float(i) for i in range(50)], "y": [float(i) ** 1.2 for i in range(50)]})
    method_args = {"span": 0.6}
    spec = {"mapping": {"x": "x", "y": "y"}, "layers": [{"name": "plotnine_geom_smooth", "params": {"method": "loess", "method_args": method_args}}]}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p").draw()
    assert method_args == {"span": 0.6}
    assert spec["layers"][0]["params"] == {"method": "loess", "method_args": {"span": 0.6}}
