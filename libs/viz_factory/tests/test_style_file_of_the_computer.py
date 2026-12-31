"""A `matplotlibrc` of the computer does not change a figure (ADR-090), in any of the three places matplotlib reads it from.

matplotlib reads it once, when it is first imported, so every setup is a process of its own. The clean process and the ones with a file use
the same matplotlib settings folder (set here, so that the computer's own file plays no part) and the same start folder.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_style_file_of_the_computer.py -q
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]

# Each of these changed the saved picture, the draw or the date axis before the library put matplotlib's defaults back.
STYLE = """\
savefig.facecolor: red
savefig.transparent: False
savefig.bbox: tight
savefig.pad_inches: 1.0
savefig.orientation: landscape
figure.facecolor: green
text.hinting: none
path.sketch: 2, 30, 5
image.composite_image: False
lines.dash_capstyle: round
pdf.fonttype: 42
timezone: Asia/Tokyo
date.epoch: 2000-01-01T00:00:00
backend: svg
"""

WORKER = r"""
import hashlib, io, json, os, re, sys, warnings
warnings.filterwarnings("ignore")
import matplotlib
if "--no-choice" not in sys.argv:
    matplotlib.use("Agg")
import datetime
import matplotlib.pyplot as plt
import polars as pl
from viz_factory import VizFactory
from viz_factory.own_style import KEPT_SETTINGS

lf = pl.LazyFrame({"when": [datetime.datetime(2026, 1, 1, i) for i in range(12)], "y": [(i * 7) % 11 for i in range(12)], "g": ["a", "b", "c"] * 4})
spec = {"mapping": {"x": "when", "y": "y", "color": "g"}, "layers": [{"name": "plotnine_geom_point"}, {"name": "plotnine_geom_line"}]}
plot = VizFactory().render(lf, {"plots": {"p": spec}}, "p")
out = {}
for form in ("png", "pdf", "svg"):           # as the export and the gallery write it
    buffer = io.BytesIO()
    plot.save(buffer, format=form, width=6, height=4, dpi=80, verbose=False)
    data = buffer.getvalue()
    if form == "svg":                        # matplotlib writes the time and random ids into every svg
        text = re.sub(r"<metadata>.*?</metadata>", "", data.decode(), flags=re.S)
        data = re.sub(r'(id="|url\(#|href="#)[^")]*', r"\1", text).encode()
    out[form] = hashlib.sha256(data).hexdigest()
figure = plot.draw()                          # as HOME: the figure is drawn, then saved outside plotnine's own settings
buffer = io.BytesIO()
figure.savefig(buffer, format="png")
plt.close(figure)
out["drawn"] = hashlib.sha256(buffer.getvalue()).hexdigest()
differs = [k for k, v in matplotlib.rcParamsDefault.items() if k not in KEPT_SETTINGS and matplotlib.rcParams[k] != v]
print("RESULT" + json.dumps({"pictures": out, "differs": sorted(differs), "read": os.path.abspath(matplotlib.matplotlib_fname()),
                            "backend": dict.get(matplotlib.rcParams, "backend")}))
"""


def run(folder: Path, *args, **extra) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("MATPLOTLIBRC", "MPLBACKEND")}
    path = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    env.update(PYTHONPATH=path, MPLCONFIGDIR=str(folder / "config"), SOURCE_DATE_EPOCH="0", **extra)
    done = subprocess.run([sys.executable, "-c", WORKER, *args], cwd=folder / "start", env=env, capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.split("RESULT", 1)[1])


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    root = tmp_path_factory.mktemp("style")
    for name in ("start", "config", "named"):
        (root / name).mkdir()
    return root


@pytest.fixture(scope="module")
def clean(folder):
    return run(folder)


def test_without_a_style_file_the_library_draws_with_the_defaults(clean):
    assert clean["differs"] == []


@pytest.mark.parametrize("place", ["start", "config", "named"])
def test_a_style_file_changes_no_picture(folder, clean, place):
    file = folder / place / "matplotlibrc"
    file.write_text(STYLE)
    try:
        styled = run(folder, **({"MATPLOTLIBRC": str(file)} if place == "named" else {}))
    finally:
        file.unlink()
    assert Path(styled["read"]).resolve() == file.resolve(), "the file was not read: the test tries nothing"
    assert styled["differs"] == []
    assert styled["pictures"] == clean["pictures"]


def test_a_backend_line_of_a_style_file_changes_no_picture_of_a_program_that_chose_none(folder, clean):
    """The app's server chooses no backend: with `backend: svg` in a file the text was measured by another renderer."""
    file = folder / "start" / "matplotlibrc"
    file.write_text("backend: svg\n")
    try:
        styled = run(folder, "--no-choice")
    finally:
        file.unlink()
    assert styled["backend"] == "agg"
    assert styled["pictures"] == clean["pictures"]


def test_the_backend_the_program_chose_stays(folder, clean):
    file = folder / "start" / "matplotlibrc"
    file.write_text("backend: svg\n")
    try:
        styled = run(folder)                       # the worker calls matplotlib.use("Agg") after the file was read
    finally:
        file.unlink()
    assert clean["backend"].lower() == "agg" and styled["backend"].lower() == "agg"


def test_the_variable_mplbackend_stays(folder):
    assert run(folder, "--no-choice", MPLBACKEND="pdf")["backend"] == "pdf"
