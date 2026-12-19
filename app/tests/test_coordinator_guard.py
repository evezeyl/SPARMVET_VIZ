"""The hook `.claude/hooks/coordinator_guard.py` keeps a coordinator session to its role.

Rules tested: edits outside tmpAI/ are refused, Bash that runs work or writes files is refused, an Agent call that would
run on Fable is refused, and a session that is not in coordinator mode or a call from a worker is not affected.
There is no check of the brief any more (D-0791, Eve 2026-11-29: briefs no longer quote decisions); a test below
proves that an agent call is not refused for what its brief holds.
The hook runs as the harness runs it: a process that reads one JSON object on stdin; exit 2 is a refusal.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".claude/hooks/coordinator_guard.py"
SESSION = "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def project(tmp_path):
    (tmp_path / "tmpAI" / "coordinator").mkdir(parents=True)
    (tmp_path / "tmpAI" / "coordinator" / SESSION).write_text("")
    return tmp_path


def run(project, tool, tool_input, session=SESSION, agent_id=None, raw=None):
    payload = {"session_id": session, "cwd": str(project), "tool_name": tool, "tool_input": tool_input}
    if agent_id:
        payload["agent_id"] = agent_id
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    result = subprocess.run([sys.executable, str(HOOK)], input=raw if raw is not None else json.dumps(payload),
                            capture_output=True, text=True, env=env)
    return result.returncode, result.stderr


def agent(project, kind, prompt="", **extra):
    return run(project, "Agent", {"subagent_type": kind, "prompt": prompt, **extra})


def test_edit_outside_tmpai_is_refused_and_inside_is_allowed(project):
    assert run(project, "Edit", {"file_path": str(project / "app" / "x.py")})[0] == 2
    assert run(project, "Write", {"file_path": str(project / "tmpAI" / "note.md")})[0] == 0


def test_bash_that_runs_work_or_writes_files_is_refused_and_git_is_allowed(project):
    assert run(project, "Bash", {"command": "./.venv/bin/python -m pytest app/tests"})[0] == 2
    assert run(project, "Bash", {"command": "sed -i 's/a/b/' app/x.py"})[0] == 2
    assert run(project, "Bash", {"command": "echo x > app/x.txt"})[0] == 2
    assert run(project, "Bash", {"command": "git status --short"})[0] == 0


def test_agent_models_the_coordinator_may_start(project):
    assert agent(project, "scout")[0] == 0
    assert agent(project, "scribe")[0] == 0
    assert agent(project, "builder", "brief")[0] == 0
    assert agent(project, "builder", "brief", model="sonnet")[0] == 0
    assert agent(project, "general-purpose", "brief", model="haiku")[0] == 0
    assert agent(project, "general-purpose", "brief")[0] == 2   # would run on Fable
    assert agent(project, "fork", "brief")[0] == 2
    assert agent(project, "builder", "brief", model="opus")[0] == 2
    assert agent(project, "builder", "brief", model="fable")[0] == 2
    assert agent(project, "panel-user", "q", model="opus")[0] == 0


def test_the_security_viewpoint_is_a_worker_like_the_other_panel_agents(project):
    assert agent(project, "panel-security", "q")[0] == 0
    assert agent(project, "panel-security", "q", model="sonnet")[0] == 0
    assert agent(project, "panel-security", "q", model="fable")[0] == 2


def test_a_brief_is_not_checked_for_decisions_any_more(project):
    # D-0791: no Decisions block, no decision number, no NONE-CHECKED line is asked of any brief
    for kind in ("builder", "builder-opus", "reviewer", "scout", "scribe", "panel-architect"):
        assert agent(project, kind, "just the task, no decisions quoted")[0] == 0, kind
    assert agent(project, "general-purpose", "no block", model="sonnet")[0] == 0
    assert run(project, "Task", {"subagent_type": "general-purpose", "model": "haiku", "prompt": ""})[0] == 0


def test_a_session_that_is_not_in_coordinator_mode_is_not_affected(project):
    assert run(project, "Edit", {"file_path": "app/x.py"}, session="another-session")[0] == 0
    assert run(project, "Agent", {"subagent_type": "general-purpose", "prompt": "x"}, session="another-session")[0] == 0
    assert run(project, "Edit", {"file_path": "app/x.py"}, session="")[0] == 0


def test_a_call_from_a_worker_passes_and_bad_input_fails_open(project):
    assert run(project, "Edit", {"file_path": "app/x.py"}, agent_id="a1")[0] == 0
    assert run(project, "Agent", {"subagent_type": "general-purpose", "prompt": "x"}, agent_id="a1")[0] == 0
    assert run(project, "Edit", {}, raw="not json")[0] == 0


def test_the_hook_holds_no_decision_check_any_more():
    text = HOOK.read_text(encoding="utf-8")
    for gone in ("brief_problem", "NONE_CHECKED", "DECISION_EXEMPT", "Decisions"):
        assert gone not in text, gone


# --- work is decided by the program of a command, not by a word in a branch name or a path (Eve, 2026-11-28) ---

@pytest.mark.parametrize("command", [
    "git log --oneline task/cline-ruff-gate",
    "git merge task/cline-ruff-gate",
    "git diff dev..task/cline-pt011-match -- app/tests/test_audit_run.py",
    "git worktree add ../x_wt_pytest -b task/pytest-fixes dev",
    "git status --short && git log -3 --format=%s .claude/test_quality_register.md",
    "ls app/tests | grep audit_run",
])
def test_a_word_of_work_in_a_branch_name_or_a_path_is_not_work(project, command):
    assert run(project, "Bash", {"command": command})[0] == 0, command


@pytest.mark.parametrize("command", [
    "./.venv/bin/ruff check libs app",
    "ruff check .",
    "git status && ./.venv/bin/python -m pytest app/tests",
    "cd app; pytest -q",
    "PYTHONPATH=. ./.venv/bin/python assets/scripts/audit_uml_model.py --project-root .",
    "./scripts/run_audits.sh all",
    "bash -c 'pytest -q'",
    "git log | xargs ruff",
    "uv pip install -e .",
    "timeout 600 pytest app/tests",
    "quarto render docs",
])
def test_the_program_of_work_is_still_refused(project, command):
    assert run(project, "Bash", {"command": command})[0] == 2, command



MONITOR = "assets/scripts/machine_monitor.py"


@pytest.mark.parametrize("command", [
    f"./.venv/bin/python {MONITOR}",
    f"./.venv/bin/python {MONITOR} --leftovers",
    f"PYTHONPATH=. ./.venv/bin/python {MONITOR}",
    f"PYTHONPATH=. ./.venv/bin/python ./{MONITOR} --leftovers",
    f"../../../.venv/bin/python {MONITOR} --leftovers",
    f"./.venv/bin/python {MONITOR}; git status",
])
def test_the_machine_monitor_may_run_from_bash(project, command):
    assert run(project, "Bash", {"command": command})[0] == 0


@pytest.mark.parametrize("command", [
    "./.venv/bin/python assets/scripts/other_script.py",
    f"./.venv/bin/python assets/scripts/other_script.py {MONITOR}",
    f"./.venv/bin/python -c 'import os' {MONITOR}",
    "./.venv/bin/python -c 'print(1)'",
    f"./.venv/bin/python /tmp/elsewhere/{MONITOR}",
    f"./.venv/bin/python ../other/{MONITOR}",
    f"./.venv/bin/python -m {MONITOR}",
    f"./.venv/bin/python {MONITOR}; ./.venv/bin/python -m pytest app/tests",
    f"./.venv/bin/python {MONITOR} && ./.venv/bin/python assets/scripts/other_script.py",
    f"./.venv/bin/python {MONITOR} | ./.venv/bin/python assets/scripts/other_script.py",
    f"./.venv/bin/python {MONITOR} > app/out.txt",
    f"./.venv/bin/python {MONITOR} | tee app/out.txt",
    f"./.venv/bin/python {MONITOR} && pytest",
])
def test_nothing_else_comes_in_with_the_machine_monitor(project, command):
    assert run(project, "Bash", {"command": command})[0] == 2


def test_the_monitor_output_may_go_to_tmpai(project):
    assert run(project, "Bash", {"command": f"./.venv/bin/python {MONITOR} > tmpAI/status.txt"})[0] == 0
