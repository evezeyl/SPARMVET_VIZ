"""The worktree step of the brief templates makes a worker run the code of its own worktree.

A worktree has no `.venv` and the shared one points at the main checkout, so a worker that skips the step tests other
code than the one it changed. The lines are taken from the page itself and run, with no `PYTHONPATH` of the caller.
"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / ".claude" / "workflows" / "brief_templates.md"


def _step() -> str:
    section = PAGE.read_text(encoding="utf-8").split("## The worktree step")[1].split("\n## ")[0]
    return re.search(r"```bash\n(.*?)```", section, re.S).group(1)


def test_the_step_of_the_page_imports_the_code_of_the_checkout_it_runs_in():
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH" and not k.startswith("GIT_")}
    done = subprocess.run(["bash", "-ec", _step()], cwd=ROOT, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    paths = done.stdout.split()
    assert len(paths) == 2 and all(Path(p).resolve().is_relative_to(ROOT.resolve()) for p in paths), paths


def test_every_brief_that_runs_tests_carries_the_step_and_no_venv_of_its_own():
    briefs = PAGE.read_text(encoding="utf-8").split("## T1.")[1]
    assert "./.venv" not in briefs.split("## T3.")[0]
    assert briefs.split("## T3.")[0].count("The worktree step") == 2
