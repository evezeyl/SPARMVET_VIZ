"""The figures HOME shows and the export writes, for a shipped recipe, are the same with and without a `matplotlibrc` in the start folder.

The other two places matplotlib reads the file from are tried in `libs/viz_factory/tests/test_style_file_of_the_computer.py`. The pictures
are drawn by `app/tests/style_file_probe.py`, in a process of its own for each setup (matplotlib reads the file once, at its first import).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_style_file_changes_no_figure.py -q
"""
import io
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

from app.tests.subprocess_env import app_env

PROBE = Path(__file__).with_name("style_file_probe.py")
STYLE = "savefig.facecolor: red\nsavefig.bbox: tight\nsavefig.pad_inches: 1.0\nfigure.facecolor: green\ntext.hinting: none\n"


def draw(folder: Path, out: str) -> dict:
    env = app_env(MPLCONFIGDIR=str(folder / "config"))
    env.pop("MATPLOTLIBRC", None)
    done = subprocess.run([sys.executable, str(PROBE), str(folder / out)], cwd=folder / "start", env=env, capture_output=True, text=True, timeout=900)
    assert done.returncode == 0, done.stderr[-3000:]
    return {p.name: p.read_bytes() for p in sorted((folder / out).iterdir()) if p.suffix in (".png", ".svg")}


def comparable(name: str, data: bytes):
    """What is compared: an export picture holds the time of the export (and an svg random ids), so it is not compared byte by byte."""
    if name.endswith(".svg"):
        text = re.sub(r"<(\w+:)?metadata\b.*?</(\w+:)?metadata>", "", data.decode(), flags=re.S)
        return re.sub(r'(id="|url\(#|href="#)[^")]*', r"\1", text)
    if name.startswith("home_"):
        return data
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    return image.size, image.tobytes()


def test_a_style_file_in_the_start_folder_changes_no_figure_of_home_or_of_the_export(tmp_path):
    for name in ("start", "config"):
        (tmp_path / name).mkdir()
    clean = draw(tmp_path, "clean")
    (tmp_path / "start" / "matplotlibrc").write_text(STYLE)
    styled = draw(tmp_path, "styled")
    assert {name.split("_")[0] for name in clean} == {"home", "export"} and any(name.endswith(".svg") for name in clean)
    assert sorted(styled) == sorted(clean)
    assert [name for name in clean if comparable(name, styled[name]) != comparable(name, clean[name])] == []
