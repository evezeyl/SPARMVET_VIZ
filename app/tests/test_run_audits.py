"""`scripts/run_audits.sh` must never move a branch or run on a tree that is not the committed `dev`.

It used to switch to `dev` in whatever tree it ran, also for `--help` or a typing mistake, which can move the branch of
another session. Each test runs a copy of the script in its own small repository, with a stand-in for Python that only
writes down what it was asked to run.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LOG = ".claude/logs/audits/audit_old.md"


def _interpreter_of(script: str) -> str:
    """The interpreter the script starts, relative to the project root, read from its own PYTHON= line."""
    found = re.findall(r'^PYTHON="\$\{PROJECT_ROOT\}/([^"$]+)"$', script, re.MULTILINE)
    if len(found) != 1 or ".." in found[0]:
        pytest.fail('scripts/run_audits.sh must hold one line PYTHON="${PROJECT_ROOT}/<path>": this test puts its '
                    "stand-in for Python at that path")
    return found[0]


def _git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          check=True, capture_output=True, text=True, env=env).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts" / "run_audits.sh", tmp_path / "scripts" / "run_audits.sh")
    relative = _interpreter_of((ROOT / "scripts" / "run_audits.sh").read_text())
    python = tmp_path / relative
    python.parent.mkdir(parents=True)
    python.write_text(f'#!/bin/sh\necho "$1" >> "{tmp_path}/calls.log"\necho "$3" >> "{tmp_path}/outputs.log"\n'
                      'echo report > "$3"\n')
    python.chmod(0o755)
    (tmp_path / ".gitignore").write_text(f"{Path(relative).parts[0]}/\ncalls.log\noutputs.log\n.claude/logs/audits/\n")
    _git(tmp_path, "init", "-q", "-b", "dev")
    assert Path(_git(tmp_path, "rev-parse", "--show-toplevel")).resolve() == tmp_path.resolve()
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "start")
    return tmp_path


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run([str(repo / "scripts" / "run_audits.sh"), *args], capture_output=True, text=True, env=env)


def _calls(repo: Path) -> list[str]:
    log = repo / "calls.log"
    return log.read_text().split() if log.exists() else []


def _state(repo: Path) -> tuple[str, str]:
    return _git(repo, "branch", "--show-current"), _git(repo, "status", "--porcelain")


@pytest.mark.parametrize("word", ["--help", "-h"])
def test_help_runs_nothing_and_leaves_the_branch(repo, word):
    _git(repo, "checkout", "-qb", "other")
    before = _state(repo)
    done = _run(repo, word)
    assert done.returncode == 0 and "Usage:" in done.stdout
    assert _calls(repo) == [] and _state(repo) == before


@pytest.mark.parametrize("args", [["wensday"], ["--hepl"], [""], [], ["friday", "sunday"]])
def test_an_unknown_word_or_none_is_refused(repo, args):
    before = _state(repo)
    done = _run(repo, *args)
    assert done.returncode != 0 and "complete" not in done.stdout
    assert _calls(repo) == [] and _state(repo) == before


def test_another_branch_is_refused_with_one_line_and_not_left(repo):
    _git(repo, "checkout", "-qb", "other")
    before = _state(repo)
    done = _run(repo, "friday")
    assert done.returncode != 0 and "'other'" in done.stderr and len(done.stderr.strip().splitlines()) == 1
    assert _calls(repo) == [] and _state(repo) == before


@pytest.mark.parametrize("path", ["new_file.txt", ".gitignore"])
def test_a_tree_with_changes_is_refused(repo, path):
    with open(repo / path, "a") as handle:
        handle.write("# changed\n")
    before = _state(repo)
    done = _run(repo, "friday")
    assert done.returncode != 0 and "not committed" in done.stderr
    assert _calls(repo) == [] and _state(repo) == before


def test_a_clean_dev_runs_the_audit_and_earlier_reports_do_not_count_as_changes(repo):
    (repo / LOG).parent.mkdir(parents=True)
    (repo / LOG).write_text("an earlier report\n")
    done = _run(repo, "friday")
    assert done.returncode == 0, done.stderr
    assert _calls(repo) == ["scripts/audit_task_drift.py"]


def test_one_report_for_each_check_in_a_folder_that_need_not_exist(repo):
    folder = (repo / LOG).parent
    assert not folder.exists()
    assert _run(repo, "friday").returncode == 0
    assert _run(repo, "friday").returncode == 0
    assert folder.is_dir()
    assert (repo / "outputs.log").read_text().split() == [str(folder / "audit_task_drift.md")] * 2


@pytest.mark.parametrize("body", [
    "exit 1\n",                      # a crash of Python: status 1, no report
    "exit 2\n",                      # the script says it could not look
    'echo half > "$3"\nexit 2\n',
    "exit 0\n",                      # ends well and writes nothing
])
def test_a_check_that_could_not_run_is_not_read_as_done(repo, body):
    (repo / _interpreter_of((repo / "scripts" / "run_audits.sh").read_text())).write_text("#!/bin/sh\n" + body)
    report = repo / ".claude/logs/audits/audit_task_drift.md"
    report.parent.mkdir(parents=True)
    report.write_text("Status: PROCESSED, an earlier run\n")
    done = _run(repo, "friday")
    assert done.returncode == 4 and "could not run" in done.stderr
    assert "COULD NOT RUN" in report.read_text() and "PROCESSED" not in report.read_text()


def test_a_check_that_could_not_look_at_everything_keeps_what_it_found(repo):
    (repo / _interpreter_of((repo / "scripts" / "run_audits.sh").read_text())).write_text(
        '#!/bin/sh\necho "found in the other files" > "$3"\nexit 2\n')
    done = _run(repo, "friday")
    text = (repo / ".claude/logs/audits/audit_task_drift.md").read_text()
    assert done.returncode == 4 and "COULD NOT RUN IN FULL" in text and "found in the other files" in text


def test_findings_do_not_change_the_exit_of_the_run(repo):
    (repo / _interpreter_of((repo / "scripts" / "run_audits.sh").read_text())).write_text(
        '#!/bin/sh\necho found > "$3"\nexit 1\n')
    assert _run(repo, "friday").returncode == 0


def test_the_reports_are_not_in_git():
    path = ".claude/logs/audits/audit_task_drift.md"
    assert subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "--no-index", path]).returncode == 0


@pytest.mark.parametrize("script", ["", 'PYTHON="python3"\n', 'PYTHON="/usr/bin/python3"\n',
                                    'PYTHON="${PROJECT_ROOT}/../python"\n', 'PYTHON="${OTHER}/python"\n'])
def test_a_script_without_the_expected_python_line_fails_the_test(script):
    with pytest.raises(pytest.fail.Exception, match="must hold one line"):
        _interpreter_of(script)


def test_every_audit_the_runner_names_exists():
    text = (ROOT / "scripts" / "run_audits.sh").read_text()
    lines = [line.split() for line in text.splitlines() if line.strip().startswith("run_audit audit_")]
    assert lines
    for words in lines:
        folder = words[3] if len(words) > 3 else "scripts"
        assert (ROOT / folder / words[1]).is_file(), words[1]
