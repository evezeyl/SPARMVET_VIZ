"""The tests of a process keep their sessions and cache in a folder of their own, not in the shared `tmp/UI_TEST/`.

Why: browser tests of different files seeded and deleted sessions in one folder; a delete-all of one file emptied the
sessions another file had just seeded (found in parallel runs). `conftest.py` points the process at a copy of the local
deployment with its own `user_data` and `cache`.
"""
import os
import shutil
from pathlib import Path

import pytest
import yaml

from app.tests.conftest import GENERATED_MARK, REPO

# these tests check the deployment file that conftest.py generates; a person who runs the tests with a SPARMVET_DEPLOYMENT of their own keeps it
uses_generated_deployment = pytest.mark.skipif(
    os.environ.get("SPARMVET_DEPLOYMENT") != os.environ.get(GENERATED_MARK) or not os.environ.get(GENERATED_MARK),
    reason="SPARMVET_DEPLOYMENT was set by the person running the tests, so the test deployment is not used; "
           "run without it to check the folders of the test process")


@uses_generated_deployment
def test_the_process_has_a_deployment_with_state_folders_of_its_own():
    deployment = os.environ.get("SPARMVET_DEPLOYMENT")
    assert deployment, "conftest.py sets a deployment for the process when the caller sets none"
    locations = yaml.safe_load(Path(deployment).read_text(encoding="utf-8"))["locations"]
    shared = (REPO / "tmp" / "UI_TEST").resolve()
    for key in ("user_data",):
        folder = Path(locations[key]).resolve()
        assert shared not in folder.parents and folder != shared, (key, folder)
        assert folder.is_dir(), (key, folder)


def _own_folder() -> Path:
    deployment = Path(os.environ["SPARMVET_DEPLOYMENT"])
    return deployment.parent


@uses_generated_deployment
def test_the_state_folder_is_named_after_the_worker():
    """Under pytest-xdist the folder is the worker's id (`gw0`, ...), without xdist it is `main-<pid>` of the process.

    Also records the folder in the file named by SPARMVET_RECORD_STATE_FOLDER when set (used by the test below).
    """
    folder = _own_folder()
    assert folder.parent == __import__("app.tests.conftest", fromlist=["x"]).BROWSER_STATE, folder
    assert folder.name == os.environ.get("PYTEST_XDIST_WORKER", f"main-{os.getpid()}"), folder
    record = os.environ.get("SPARMVET_RECORD_STATE_FOLDER")
    if record:
        with open(record, "a", encoding="utf-8") as out:
            out.write(f"{os.environ.get('PYTEST_XDIST_WORKER', 'main')} {folder}\n")


@uses_generated_deployment
def test_two_workers_get_different_state_folders(tmp_path):
    """Run the test above on two real xdist workers (`--dist each`): the folders must differ.

    The workers inherit the controller's SPARMVET_DEPLOYMENT; on a conftest that trusts it every worker keeps the
    controller's `main` folder and the two lines name the same folder.
    """
    import subprocess
    import sys

    record = tmp_path / "folders.txt"
    env = dict(_inner_env(tmp_path / "state"), SPARMVET_RECORD_STATE_FOLDER=str(record))
    target = f"{Path(__file__)}::test_the_state_folder_is_named_after_the_worker"
    result = subprocess.run([sys.executable, "-m", "pytest", target, "-n", "2", "--dist", "each", "-q", "-p", "no:cacheprovider"],
                            cwd=REPO, env=env, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-1000:]
    lines = record.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2, lines
    assert len({line.split(" ", 1)[1] for line in lines}) == 2, lines


def test_a_deployment_chosen_by_the_caller_is_kept(tmp_path, monkeypatch):
    """A SPARMVET_DEPLOYMENT that is not the generated one (no matching mark) is respected."""
    from app.tests import conftest

    chosen = tmp_path / "mine.yaml"
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(chosen))
    monkeypatch.setenv(conftest.GENERATED_MARK, str(tmp_path / "other.yaml"))
    conftest._own_state_deployment()
    assert os.environ["SPARMVET_DEPLOYMENT"] == str(chosen)
    monkeypatch.delenv(conftest.GENERATED_MARK)
    conftest._own_state_deployment()
    assert os.environ["SPARMVET_DEPLOYMENT"] == str(chosen)


def test_a_process_without_xdist_gets_a_folder_named_by_its_pid_and_two_processes_get_two_folders():
    from app.tests import conftest

    assert conftest._state_folder_name({}, pid=111) == "main-111"
    assert conftest._state_folder_name({}, pid=222) == "main-222"
    assert conftest._state_folder_name({"PYTEST_XDIST_WORKER": "gw3"}, pid=111) == "gw3"
    assert conftest._state_folder_name({"PYTEST_XDIST_WORKER": ""}, pid=5) == "main-5"


def test_two_real_processes_get_two_folders_and_a_child_app_reads_its_parents_folder(tmp_path):
    """Two pytest processes started at once name two folders; the folder a process generated is the one its environment hands to a child (the app the test starts)."""
    import subprocess
    import sys

    code = ("import os; from app.tests import conftest; "
            "print(os.environ['SPARMVET_DEPLOYMENT']); "
            "import subprocess, sys; "
            "print(subprocess.run([sys.executable, '-c', 'import os; print(os.environ[\"SPARMVET_DEPLOYMENT\"])'], capture_output=True, text=True).stdout.strip())")
    env = {k: v for k, v in os.environ.items() if k not in ("SPARMVET_DEPLOYMENT", GENERATED_MARK, "PYTEST_XDIST_WORKER")}
    env["PYTHONPATH"] = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    procs = [subprocess.Popen([sys.executable, "-c", code], cwd=REPO, env=env, stdout=subprocess.PIPE, text=True) for _ in range(2)]
    outs = [p.communicate(timeout=120)[0].split() for p in procs]
    assert all(len(o) == 2 and o[0] == o[1] for o in outs), outs               # the child gets the parent's deployment, so the same folder
    assert outs[0][0] != outs[1][0], outs
    assert all(f"main-{p.pid}" in o[0] for p, o in zip(procs, outs)), (outs, [p.pid for p in procs])
    assert not any(Path(o[0]).parent.exists() for o in outs), "the folder of a process that ended is gone"


def test_a_dead_processs_folder_is_cleaned_and_a_living_ones_is_not(tmp_path):
    import subprocess
    import sys

    from app.tests import conftest

    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    (tmp_path / f"main-{gone.pid}" / "user").mkdir(parents=True)
    (tmp_path / f"main-{os.getpid()}" / "user").mkdir(parents=True)                # the test process itself: alive
    living = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        (tmp_path / f"main-{living.pid}" / "user").mkdir(parents=True)
        (tmp_path / "gw0").mkdir()                                                   # another name: never touched
        (tmp_path / "blueprint_map_app").mkdir()
        removed = conftest._remove_dead_state_folders(tmp_path, own_pid=os.getpid() + 999999)
        assert removed == [f"main-{gone.pid}"], removed
        assert sorted(p.name for p in tmp_path.iterdir()) == sorted(["blueprint_map_app", "gw0", f"main-{living.pid}", f"main-{os.getpid()}"])
    finally:
        living.kill()
        living.wait()


def test_a_run_folder_is_inside_the_state_folder_of_the_process_and_named_by_pid():
    from app.tests import conftest

    folder = conftest.own_run_folder("some_scratch")
    assert folder.parent == conftest.BROWSER_STATE / conftest._state_folder_name(), folder
    assert folder.name == f"some_scratch-p{os.getpid()}", folder
    assert conftest.own_run_folder("some_scratch") == folder
    assert conftest.own_run_folder("other") != folder


def test_two_runs_at_the_same_time_get_two_run_folders_and_a_folder_goes_with_its_process(tmp_path):
    """Two processes ask for the folder of the same name at once: the paths differ, each is under a state folder of its own and
    is removed when its process ends (an old fixed `tmpAI/<name>` was shared, and its leftover changed the next run)."""
    import subprocess
    import sys

    code = ("from app.tests import conftest; f = conftest.own_run_folder('shared_name'); f.mkdir(parents=True); (f / 'x.txt').write_text('x'); print(f, flush=True); "
            "import sys; sys.stdin.readline()")
    env = {k: v for k, v in os.environ.items() if k not in ("SPARMVET_DEPLOYMENT", GENERATED_MARK, "PYTEST_XDIST_WORKER")}
    env["PYTHONPATH"] = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    procs = [subprocess.Popen([sys.executable, "-c", code], cwd=REPO, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for _ in range(2)]
    try:
        folders = [Path(p.stdout.readline().strip()) for p in procs]
        assert folders[0] != folders[1], folders
        assert all((f / "x.txt").is_file() for f in folders), "both exist at the same time, neither removed the other's"
        assert all(f"p{p.pid}" in f.name for p, f in zip(procs, folders)), (folders, [p.pid for p in procs])
    finally:
        for p in procs:
            p.communicate(input="\n", timeout=120)
    assert not any(f.parent.exists() for f in folders), "the folder of a process that ended is gone"


def test_the_run_folder_removes_itself_when_its_parent_stays(tmp_path):
    """A process with a worker name of its own (xdist `gw0` ...): its run folder and its state folder both go with it."""
    import subprocess
    import sys

    from app.tests import conftest

    worker = f"gwtest{os.getpid()}"
    parent = conftest.BROWSER_STATE / worker
    code = "from app.tests import conftest; f = conftest.own_run_folder('own_removal'); f.mkdir(parents=True); (f / 'x.txt').write_text('x'); print(f, flush=True)"
    env = {k: v for k, v in os.environ.items() if k not in ("SPARMVET_DEPLOYMENT", GENERATED_MARK)}
    env["PYTEST_XDIST_WORKER"] = worker
    env["PYTHONPATH"] = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    try:
        out = subprocess.run([sys.executable, "-c", code], cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
        folder = Path(out.stdout.strip().splitlines()[-1])
        assert folder.parent == parent, (folder, out.stderr[-500:])
        assert not folder.exists(), "the run folder went with its process"
        assert not parent.exists(), "the worker's state folder went with its process too"
    finally:
        shutil.rmtree(parent, ignore_errors=True)


def test_a_killed_workers_run_folder_is_swept_and_a_living_ones_is_not(tmp_path):
    import subprocess
    import sys

    from app.tests import conftest

    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    living = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        (tmp_path / "gw0" / f"x-p{gone.pid}").mkdir(parents=True)
        (tmp_path / "gw0" / f"x-p{living.pid}").mkdir()
        (tmp_path / "gw0" / f"x-p{os.getpid()}").mkdir()
        (tmp_path / "gw0" / "plain").mkdir()                                      # no pid in the name: never touched
        (tmp_path / "gw1" / f"y-p{gone.pid}").mkdir(parents=True)
        (tmp_path / f"main-{gone.pid}" / f"z-p{gone.pid}").mkdir(parents=True)    # the main-<pid> sweep owns these
        removed = conftest._remove_dead_run_folders(tmp_path, own_pid=os.getpid() + 999999)
        assert sorted(removed) == sorted([f"gw0/x-p{gone.pid}", f"gw1/y-p{gone.pid}"]), removed
        assert (tmp_path / "gw0" / f"x-p{living.pid}").is_dir() and (tmp_path / "gw0" / "plain").is_dir()
        assert (tmp_path / f"main-{gone.pid}" / f"z-p{gone.pid}").is_dir()
    finally:
        living.kill()
        living.wait()


def test_the_blueprint_folder_variable_is_set_for_a_module_and_put_back(tmp_path):
    """Modules that start a BLUEPRINT test app get the variable from conftest for themselves only (the helper module used to leave its folder in it for the next module)."""
    import subprocess
    import sys

    (tmp_path / "test_a_one.py").write_text("import os\nBLUEPRINT_FOLDER = '/one'\ndef test_a():\n    assert os.environ['SPARMVET_TEST_BLUEPRINT_FOLDER'] == '/one'\n    os.environ['SPARMVET_TEST_BLUEPRINT_FOLDER'] = '/leaked'\n")
    (tmp_path / "test_b_two.py").write_text("import os\nBLUEPRINT_FOLDER = '/two'\ndef test_b():\n    assert os.environ['SPARMVET_TEST_BLUEPRINT_FOLDER'] == '/two'\n")
    (tmp_path / "test_b_zz_without.py").write_text("import os\ndef test_without():\n    assert 'SPARMVET_TEST_BLUEPRINT_FOLDER' not in os.environ      # a module with no BLUEPRINT_FOLDER, after one that set it: only the restore removes it\n")
    (tmp_path / "test_c_none.py").write_text("import os\nBLUEPRINT_FOLDER = None\ndef test_c():\n    assert 'SPARMVET_TEST_BLUEPRINT_FOLDER' not in os.environ\n")
    (tmp_path / "conftest.py").write_text("from app.tests.conftest import _blueprint_folder_env  # noqa\n")
    env = {k: v for k, v in os.environ.items() if k not in ("SPARMVET_DEPLOYMENT", GENERATED_MARK, "PYTEST_XDIST_WORKER", "SPARMVET_TEST_BLUEPRINT_FOLDER")}
    env["PYTHONPATH"] = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    result = subprocess.run([sys.executable, "-m", "pytest", str(tmp_path), "-q", "-p", "no:cacheprovider", "--rootdir", str(tmp_path)], cwd=REPO, env=env, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0 and "4 passed" in result.stdout, result.stdout[-1500:] + result.stderr[-500:]


def test_a_state_folder_is_removed_only_inside_the_browser_state_folder(tmp_path):
    from app.tests import conftest

    base = tmp_path / "browser_state"
    (base / "gw0" / "user").mkdir(parents=True)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (base / "gw1").symlink_to(outside, target_is_directory=True)
    (base / "gw2" / "deep").mkdir(parents=True)
    assert conftest._remove_own_state_folder(base / "gw0", base=base) is True and not (base / "gw0").exists()
    assert conftest._remove_own_state_folder(base / "gw1", base=base) is False and outside.is_dir()   # a link is never followed
    assert conftest._remove_own_state_folder(base / "gw2" / "deep", base=base) is False               # not directly inside the base
    assert conftest._remove_own_state_folder(base / "gone", base=base) is False


def _inner_env(root):
    """The environment of a nested pytest run: no PYTEST_XDIST_* / PYTEST_CURRENT_TEST of the outer worker, no generated deployment, and a state root of its own."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PYTEST_XDIST_") and k not in ("PYTEST_CURRENT_TEST", "SPARMVET_DEPLOYMENT", GENERATED_MARK)}
    env["SPARMVET_TEST_BROWSER_STATE"] = str(root)
    return env


def test_a_nested_run_never_removes_the_outer_workers_folder(tmp_path):
    """Run this file under `-n 2` and, inside it, a nested `-n 2` run: the outer worker's own folder must still exist afterwards."""
    import subprocess
    import sys

    from app.tests import conftest

    mine = Path(os.environ["SPARMVET_DEPLOYMENT"]).parent if os.environ.get("SPARMVET_DEPLOYMENT") else None
    target = f"{Path(__file__)}::test_the_state_folder_is_named_after_the_worker"
    result = subprocess.run([sys.executable, "-m", "pytest", target, "-n", "2", "-q", "-p", "no:cacheprovider"],
                            cwd=REPO, env=_inner_env(tmp_path / "inner"), capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-1000:]
    assert not list((tmp_path / "inner").glob("gw[0-9]*")), "the inner workers took their own folders with them"
    if mine is not None and mine.parent == conftest.BROWSER_STATE:
        assert mine.is_dir(), f"the outer worker's folder {mine} is gone"


def test_the_folders_of_real_xdist_workers_are_gone_after_the_run(tmp_path):
    """A real run with `-n 2` leaves no `gw*` folder behind (they stayed after every headless run before)."""
    import subprocess
    import sys

    target = f"{Path(__file__)}::test_the_state_folder_is_named_after_the_worker"
    root = tmp_path / "state"
    before = set()
    result = subprocess.run([sys.executable, "-m", "pytest", target, "-n", "2", "-q", "-p", "no:cacheprovider"],
                            cwd=REPO, env=_inner_env(root), capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-1000:]
    after = {p.name for p in root.glob("gw[0-9]*")}
    assert after <= before, after - before
