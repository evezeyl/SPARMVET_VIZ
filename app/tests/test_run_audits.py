"""`scripts/run_audits.sh` must never move a branch or run on a tree that is not the committed `dev`.

It used to switch to `dev` in whatever tree it ran, also for `--help` or a typing mistake, which can move the branch of
another session. Each test runs a copy of the script in its own small repository, with a stand-in for Python that only
writes down what it was asked to run.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LOG = ".claude/logs/audits/audit_old_2026-01-01.md"


def _git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          check=True, capture_output=True, text=True, env=env).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts" / "run_audits.sh", tmp_path / "scripts" / "run_audits.sh")
    python = tmp_path / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/sh\necho "$1" >> "$(dirname "$0")/../../calls.log"\n')
    python.chmod(0o755)
    (tmp_path / ".gitignore").write_text(".venv/\ncalls.log\n")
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
    (repo / path).write_text(".venv/\ncalls.log\n# changed\n")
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


def test_every_audit_the_runner_names_exists():
    text = (ROOT / "scripts" / "run_audits.sh").read_text()
    lines = [line.split() for line in text.splitlines() if line.strip().startswith("run_audit audit_")]
    assert lines
    for words in lines:
        folder = words[3] if len(words) > 3 else "scripts"
        assert (ROOT / folder / words[1]).is_file(), words[1]
