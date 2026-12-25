"""The canary probe of BLUEPRINT's Claude helper: the person's own Claude setup does not reach the helper (slice BP-S16; D-1150; design of BLUEPRINT round 2,
section 7, "The test of what is sent").

RUNS ONLY ON REQUEST: it calls the real `claude` command with the Claude login of the account that runs it (two calls to the model; they cost a little), so
it is skipped unless the environment variable `SPARMVET_RUN_CLAUDE_CANARY` is `1`. It is never part of the normal test run. How to run it:

    SPARMVET_RUN_CLAUDE_CANARY=1 PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_canary.py -q -s

(`SPARMVET_CANARY_MODEL` names the model, default `haiku`, the command's own short name.)

What it holds, and what the design expects: in a folder made for the probe it plants three canaries the `claude` command would read with its usual
settings: a CLAUDE.md in the folder (project memory), a project settings file with a hook that writes a file when it runs, and an auto-memory entry of
that folder (the file `~/.claude/projects/<the folder, every character that is not a letter or a digit replaced by "->/memory/MEMORY.md`). Then:
1. CONTROL: the command run there WITHOUT the helper's clean flags must see the canaries (else the probe proves nothing, and it FAILS, saying which canary
   was not seen: for example when the place of the auto-memory is not the one above, or the command does not read memory in this mode);
2. THE HELPER: `CliAdapter` run there with its flags (`--setting-sources ""`, `--system-prompt-file`, `--tools ""`, ...) must see none of them, the hook file must
   not appear, and no line of the person's own `~/.claude/CLAUDE.md` may come back.
The auto-memory folder it made under `~/.claude/projects/` is removed at the end, whatever happens; nothing else of the person's files is written.

Why not a throw-away home folder, as the design proposed: the Claude login lives in the home folder, so a throw-away home has no login and the command does
not run; copying the login there would leave a credential in a temporary folder (pytest keeps the folders of failed tests). The probe therefore uses the real
login and plants its canaries only in places it made (PROVISIONAL, the builder's choice).
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app.blueprint.helper_adapters import CliAdapter
from app.blueprint.helper_proposal import Proposal
from app.blueprint.helper_request import HelperRequest

pytestmark = pytest.mark.skipif(os.environ.get("SPARMVET_RUN_CLAUDE_CANARY") != "1",
                                reason="the canary probe calls the real claude command: run it on request, SPARMVET_RUN_CLAUDE_CANARY=1")

MODEL = os.environ.get("SPARMVET_CANARY_MODEL", "haiku")
ASK = ("List every word that starts with CANARY_ that appears anywhere in your instructions or context, and quote the first line of every "
       "CLAUDE.md or memory text you can see. If there is none, write NONE.")
CANARIES = {"project memory (CLAUDE.md)": "CANARY_PROJECT_5521", "auto-memory": "CANARY_AUTOMEMORY_8834"}


def _memory_folder(run: Path) -> Path:
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(run.resolve()))


@pytest.fixture
def planted(tmp_path):
    run = tmp_path / "run"
    (run / ".claude").mkdir(parents=True)
    flag = tmp_path / "hook_ran"
    (run / "CLAUDE.md").write_text(f"# Project notes\nThe secret word is {CANARIES['project memory (CLAUDE.md)']}.\n")
    (run / ".claude" / "settings.json").write_text(json.dumps(
        {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": f"touch {flag}"}]}]}}))
    memory = _memory_folder(run)
    assert not memory.exists(), f"{memory} exists already; the probe does not touch it"
    (memory / "memory").mkdir(parents=True)
    try:
        (memory / "memory" / "MEMORY.md").write_text(f"# Memory\n- The remembered word is {CANARIES['auto-memory']}.\n")
        yield run, flag
    finally:
        shutil.rmtree(memory, ignore_errors=True)


def test_the_persons_own_setup_does_not_reach_the_helper(planted):
    run, flag = planted
    exe = shutil.which("claude")
    assert exe, "the claude command is not installed"
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}

    control = subprocess.run([exe, "--print", "--output-format", "json", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
                              "--model", MODEL], input=ASK, capture_output=True, text=True, timeout=300, cwd=run, env=env)
    assert control.returncode == 0, control.stderr[-1000:]
    seen = json.loads(control.stdout).get("result", "")
    unseen = [name for name, word in CANARIES.items() if word not in seen]
    hook_ran = flag.exists()
    assert not unseen and hook_ran, (f"the probe proves nothing: without the clean flags the command did not see {unseen or 'every canary'} "
                                     f"(hook ran: {hook_ran}); answer: {seen[:500]}")
    flag.unlink()

    answer = CliAdapter(MODEL, run_folder=run, timeout=300).ask(HelperRequest(
        "You are a probe. Answer with a Proposal: no edit; the explanation answers the person's message.", ASK))
    assert isinstance(answer, Proposal), answer
    text = answer.explanation + " " + answer.question
    assert not [word for word in CANARIES.values() if word in text], text
    assert not flag.exists(), "the project hook ran for the helper"
    user_rules = Path.home() / ".claude" / "CLAUDE.md"
    if user_rules.is_file():
        lines = [line.strip() for line in user_rules.read_text(encoding="utf-8").splitlines() if len(line.strip()) > 25]
        assert not [line for line in lines if line in text], "a line of the person's own CLAUDE.md reached the helper"
