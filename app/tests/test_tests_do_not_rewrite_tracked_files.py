"""A test run must not change a tracked file of the gallery folder.

The app rewrites `assets/gallery_data/gallery_index.json` at start when it differs from what the examples give (DEC48). The generated deployment of the tests
(`app/tests/conftest.py`) therefore points at a copy of the folder. These tests check that, and that a changed example rewrites the copy and not the tracked file.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
TRACKED = REPO / "assets" / "gallery_data"


def _status() -> str:
    return subprocess.run(["git", "status", "--porcelain", "--", "assets/gallery_data"], cwd=REPO, capture_output=True, text=True, timeout=60, check=True).stdout


# taken when the file is collected, before any test of the run has started the app or the bootloader
STATUS_AT_START = _status()


def _gallery_location() -> Path:
    config = yaml.safe_load(Path(os.environ["SPARMVET_DEPLOYMENT"]).read_text(encoding="utf-8"))
    return Path(config["locations"]["gallery"])


def test_the_generated_deployment_points_at_a_copy_of_the_gallery():
    location = _gallery_location().resolve()
    assert location != TRACKED.resolve() and TRACKED.resolve() not in location.parents
    assert location.name == "gallery_data"      # the stored paths of the index start with the folder name
    assert (location / "gallery_index.json").is_file()


def test_a_changed_example_rewrites_the_copy_and_not_the_tracked_index():
    from app.src.bootloader import Bootloader

    copy = _gallery_location()
    recipe = copy / "bar_simple" / "data_analysis_recipe.yaml"
    index = copy / "gallery_index.json"
    saved = recipe.read_text(encoding="utf-8"), index.read_text(encoding="utf-8")
    tracked_before = (TRACKED / "gallery_index.json").read_bytes()
    try:
        assert "ui_label: Bar Simple\n" in saved[0]
        recipe.write_text(saved[0].replace("ui_label: Bar Simple\n", "ui_label: Bar Simple probe\n"), encoding="utf-8")
        Bootloader()
        assert "Bar Simple probe" in index.read_text(encoding="utf-8")      # the copy's index was rewritten: the check did run
        assert (TRACKED / "gallery_index.json").read_bytes() == tracked_before
    finally:
        recipe.write_text(saved[0], encoding="utf-8")
        index.write_text(saved[1], encoding="utf-8")


def test_the_run_so_far_left_the_tracked_gallery_folder_as_it_was():
    if STATUS_AT_START:
        pytest.skip(f"the gallery folder already had changes before the run, so a change by the run cannot be told: {STATUS_AT_START.strip()}")
    assert _status() == "", f"a test changed a tracked file of assets/gallery_data:\n{_status()}"
