"""A staged recipe in the tracked recipe folder (Blueprint tests) is told apart by its owner and never survives its run.

The name is `zz_gg_p<pid>_<hex>`: two files or workers never share one, a run removes the leftovers of runs
whose process is gone and never touches those of a live process, and `conftest.py` fails the session of a process that
leaves one behind.
"""
import os
import subprocess
import sys

import pytest

from app.tests import gate_stage as g


@pytest.fixture(autouse=True)
def _stage_in_a_tmp_folder(tmp_path, monkeypatch):
    """WHY: these tests write staged and junk recipe files on purpose. In the shipped `testing/recipes` they are visible, for as long as the test runs, to every
    other worker that globs that folder (`-n 4`: 171 false failures were seen). The logic they guard (names, owner, removal) does not depend on the folder."""
    folder = tmp_path / "recipes"
    folder.mkdir()
    monkeypatch.setattr(g, "STAGE_DIR", folder)
    return folder


def _dead_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


def test_each_stage_has_its_own_name(tmp_path):
    first = g.stage(blueprint=True)
    name_one = g.STAGE
    try:
        assert (g.STAGE_DIR / f"{name_one}.yaml").exists()
        assert f"_p{os.getpid()}_" in name_one
        assert g.own_leftovers()
    finally:
        g.unstage()
    g.stage(blueprint=True)
    try:
        assert g.STAGE != name_one
    finally:
        g.unstage()
    assert not g.own_leftovers()
    assert first.name == "deployment.yaml"


def test_leftovers_of_a_dead_run_are_removed_and_a_live_one_is_kept():
    dead, live = _dead_pid(), os.getppid()
    paths = []
    for pid in (dead, live):
        name = f"{g.STAGE_PREFIX}_p{pid}_deadbeef"
        (g.STAGE_DIR / f"{name}.yaml").write_text("id: x\n")
        (g.STAGE_DIR / name).mkdir()
        paths += [g.STAGE_DIR / f"{name}.yaml", g.STAGE_DIR / name]
    try:
        removed = g.remove_dead_leftovers()
        assert {p.name for p in removed} == {f"{g.STAGE_PREFIX}_p{dead}_deadbeef.yaml", f"{g.STAGE_PREFIX}_p{dead}_deadbeef"}
        assert not paths[0].exists() and not paths[1].exists()
        assert paths[2].exists() and paths[3].exists()
    finally:
        for path in paths:
            g.remove_path(path)


def test_a_failed_run_leaves_nothing(tmp_path):
    try:
        with g.running_app(tmp_path, blueprint=True):
            raise RuntimeError("the test failed")
    except RuntimeError:
        pass
    assert not g.own_leftovers()


def test_the_end_of_session_guard_sees_a_leak():
    leak = g.STAGE_DIR / f"{g.STAGE_PREFIX}_p{os.getpid()}_00000000.yaml"
    leak.write_text("id: x\n")
    try:
        assert g.own_leftovers() == [leak]
    finally:
        leak.unlink()


def test_the_staging_tests_write_nothing_into_the_shipped_recipe_folder(_stage_in_a_tmp_folder):
    """The folder the tests of this file stage in is not the shipped one, so a worker that globs `testing/recipes` never sees their files."""
    assert g.STAGE_DIR == _stage_in_a_tmp_folder and g.STAGE_DIR != g.PIPELINES
    g.stage(blueprint=True)
    try:
        assert not list(g.PIPELINES.glob(f"{g.STAGE_PREFIX}_p{os.getpid()}_*"))
        assert list(g.STAGE_DIR.glob(f"{g.STAGE_PREFIX}_p{os.getpid()}_*"))
    finally:
        g.unstage()


def test_the_staged_recipe_id_fits_the_path_budget_even_with_the_longest_pid():
    """D-1117, D-1120: the gate refuses a recipe whose stored names pass the budget on every system; a staged id that is too long makes HOME drop the recipe and every browser test that stages it time out."""
    from app.modules.name_budget import name_problem

    raw = g.shipped_recipe_raw(g.SOURCE)
    longest_id = f"{g.STAGE_PREFIX}_p{4194304}_{'f' * 8}"            # the highest pid of a 64-bit Linux (pid_max 4194304)
    assert name_problem(raw, longest_id) is None, name_problem(raw, longest_id)
    assert name_problem(raw, longest_id + "x" * 20) is not None      # the check can fail: 20 more characters pass the budget
