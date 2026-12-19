"""The start-up scan of recipe files (`Bootloader._recipe_files`) follows the same border as the loader (check T11).

The scan opens and lists only regular files inside the project root the loader uses; a target outside, a link to outside and a
pipe are not opened. The loader itself still reports T11 for them and does not wait on a pipe.
"""
import os
import signal

import pytest

from app.src.bootloader import Bootloader
from utils.recipe_loader import load_recipe

needs_fifo = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes here")


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "proj"
    (root / "recipes").mkdir(parents=True)
    (root / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "outside.yaml").write_text("secret: 1\n", encoding="utf-8")
    return root


def recipe(root, include_line, name="r"):
    path = root / "recipes" / f"{name}.yaml"
    path.write_text(f"info:\n  ui_label: x\nthing: !include {include_line}\n", encoding="utf-8")
    return path


def scan(path):
    return [os.path.realpath(f) for f in Bootloader._recipe_files(str(path))]


def codes(path):
    return [p.code for p in load_recipe(path)[1]]


class Hung(BaseException):
    """Not an OSError or an Exception: the code under test cannot swallow it."""


def with_limit(seconds):
    """A time limit of its own: a fault that waits on a pipe fails the test and never hangs the suite."""
    def on_alarm(*_):
        raise Hung("waited on a pipe")
    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(seconds)


def test_an_absolute_target_is_not_listed_and_the_loader_reports_t11(project, tmp_path):
    path = recipe(project, str(tmp_path / "outside.yaml"))
    assert os.path.realpath(tmp_path / "outside.yaml") not in scan(path)
    assert "T11" in codes(path)


def test_a_target_above_the_root_is_not_listed(project, tmp_path):
    path = recipe(project, "../../outside.yaml")
    assert os.path.realpath(tmp_path / "outside.yaml") not in scan(path)
    assert "T11" in codes(path)


def test_a_link_to_outside_is_resolved_before_the_border_is_judged(project, tmp_path):
    os.symlink(tmp_path / "outside.yaml", project / "recipes" / "link.yaml")
    path = recipe(project, "link.yaml")
    listed = scan(path)
    assert os.path.realpath(tmp_path / "outside.yaml") not in listed
    assert not any(f.endswith("link.yaml") for f in listed)
    assert "T11" in codes(path)


def test_a_link_inside_the_mirrored_folder_that_leads_outside_is_not_read(project, tmp_path):
    path = recipe(project, "other.yaml")
    mirrored = project / "recipes" / "r"
    mirrored.mkdir()
    os.symlink(tmp_path / "outside.yaml", mirrored / "leak.yaml")
    (mirrored / "own.yaml").write_text("a: 1\n", encoding="utf-8")
    listed = scan(path)
    assert not any(f.endswith("outside.yaml") for f in listed)
    assert any(f.endswith("own.yaml") for f in listed)


def test_a_missing_file_inside_the_root_stays_in_the_list(project):
    path = recipe(project, "later.yaml")
    assert any(f.endswith("later.yaml") for f in scan(path))
    (project / "recipes" / "later.yaml").write_text("a: 1\n", encoding="utf-8")
    assert any(f.endswith("later.yaml") for f in scan(path))


def test_a_fragment_outside_the_recipe_folder_but_inside_the_root_is_listed(project):
    (project / "shared").mkdir()
    (project / "shared" / "frag.yaml").write_text("deeper: !include ../more.yaml\n", encoding="utf-8")
    (project / "more.yaml").write_text("a: 1\n", encoding="utf-8")
    path = recipe(project, "../shared/frag.yaml")
    listed = scan(path)
    assert any(f.endswith(os.path.join("shared", "frag.yaml")) for f in listed)
    assert any(f.endswith("more.yaml") for f in listed)
    assert "T11" not in codes(path)


@needs_fifo
def test_a_named_pipe_is_not_opened_by_the_scan_and_the_loader_does_not_wait(project):
    os.mkfifo(project / "recipes" / "pipe.yaml")
    path = recipe(project, "pipe.yaml")
    with_limit(5)
    try:
        listed = scan(path)
        found = codes(path)
    finally:
        signal.alarm(0)
    assert "T11" in found
    assert not any(f.endswith("pipe.yaml") for f in listed)


@needs_fifo
def test_a_named_pipe_in_the_mirrored_folder_is_not_opened(project):
    path = recipe(project, "other.yaml")
    mirrored = project / "recipes" / "r"
    mirrored.mkdir()
    os.mkfifo(mirrored / "pipe.yaml")
    with_limit(5)
    try:
        listed = scan(path)
    finally:
        signal.alarm(0)
    assert not any(f.endswith("pipe.yaml") for f in listed)
