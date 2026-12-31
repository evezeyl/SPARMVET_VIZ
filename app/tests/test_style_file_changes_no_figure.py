"""The figures HOME shows and the export writes, for a shipped recipe, are the same with and without a `matplotlibrc` in the start folder,
and whatever backend the variable MPLBACKEND of the computer names. The pictures of the Gallery script's path are tried with that variable too.

The other two places matplotlib reads the file from are tried in `libs/viz_factory/tests/test_style_file_of_the_computer.py`. The pictures
are drawn by `app/tests/style_file_probe.py`, in a process of its own for each setup (matplotlib reads the file once, at its first import).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_style_file_changes_no_figure.py -q
"""
import hashlib
import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from app.tests.subprocess_env import app_env

PROBE = Path(__file__).with_name("style_file_probe.py")
ROOT = Path(__file__).resolve().parents[2]
STYLE = "savefig.facecolor: red\nsavefig.bbox: tight\nsavefig.pad_inches: 1.0\nfigure.facecolor: green\ntext.hinting: none\n"


def environment(folder: Path, **extra) -> dict:
    env = app_env(MPLCONFIGDIR=str(folder / "config"), SOURCE_DATE_EPOCH="1000000000")   # one time for every run; before 1980 a zip cannot hold it
    env.pop("MATPLOTLIBRC", None)
    env.pop("MPLBACKEND", None)
    env.update(extra)
    return env


def run(folder: Path, command: list, **extra) -> None:
    done = subprocess.run([sys.executable, *command], cwd=folder / "start", env=environment(folder, **extra), capture_output=True, text=True, timeout=900)
    assert done.returncode == 0, done.stderr[-3000:]


def draw(folder: Path, out: str, **extra) -> dict:
    run(folder, [str(PROBE), str(folder / out)], **extra)
    return {p.name: p.read_bytes() for p in sorted((folder / out).iterdir()) if p.suffix in (".png", ".svg", ".pdf")}


def comparable(name: str, data: bytes):
    """What is compared: an export picture holds the time of the export (and an svg random ids), so it is not compared byte by byte."""
    if name.endswith(".svg"):
        text = re.sub(r"<(\w+:)?metadata\b.*?</(\w+:)?metadata>", "", data.decode(), flags=re.S)
        return re.sub(r'(id="|url\(#|href="#)[^")]*', r"\1", text)
    if name.endswith(".pdf"):
        return re.sub(rb"/CreationDate \([^)]*\)", b"", data)
    if name.startswith("home_"):
        return data
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    return image.size, image.tobytes()


def changed(clean: dict, other: dict) -> list:
    assert sorted(other) == sorted(clean)
    return [name for name in clean if comparable(name, other[name]) != comparable(name, clean[name])]


@pytest.fixture(scope="module")
def folder(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("figures")
    for name in ("start", "config"):
        (root / name).mkdir()
    return root


@pytest.fixture(scope="module")
def clean(folder) -> dict:
    pictures = draw(folder, "clean")
    assert {name.split("_")[0] for name in pictures} == {"home", "export"}
    assert {Path(name).suffix for name in pictures} == {".png", ".svg", ".pdf"}
    return pictures


def test_a_style_file_in_the_start_folder_changes_no_figure_of_home_or_of_the_export(folder, clean):
    file = folder / "start" / "matplotlibrc"
    file.write_text(STYLE)
    try:
        styled = draw(folder, "styled")
    finally:
        file.unlink()
    assert changed(clean, styled) == []


@pytest.mark.parametrize("backend", ["svg", "pdf"])
def test_the_variable_mplbackend_changes_no_figure_of_home_or_of_the_export(folder, clean, backend):
    assert changed(clean, draw(folder, backend, MPLBACKEND=backend)) == []


@pytest.mark.parametrize("backend", ["svg", "pdf"])
def test_the_variable_mplbackend_changes_no_picture_of_the_gallery_script(folder, backend):
    script = ROOT / "assets" / "scripts" / "gallery_previews.py"
    hashes = []
    for out, extra in ((f"gallery_clean_{backend}", {}), (f"gallery_{backend}", {"MPLBACKEND": backend})):
        env = environment(folder, **extra)
        done = subprocess.run([sys.executable, str(script), "--only", "bar_simple", "--out", str(folder / out)], cwd=ROOT, env=env,
                              capture_output=True, text=True, timeout=900)
        assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
        hashes.append(hashlib.sha256((folder / out / "bar_simple.png").read_bytes()).hexdigest())
    assert hashes[0] == hashes[1]
