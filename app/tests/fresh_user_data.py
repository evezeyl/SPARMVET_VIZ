"""A copy of a shipped deployment file whose `user_data` is a fresh folder (TEST-ISOLATION-SHARED-FOLDERS).

WHY: a session keeps its own copy of the template and is found by template id plus main data (W2, D-0958, D-0999). A test that starts the app on a
shipped deployment file shares its `user_data` folder (`tmp/UI_TEST/user`, `tmp/DEMO/user`, `tmp/pipeline_test/user`) with every other run and may
reopen an old session that runs an old copy. Only `user_data` is changed: every other setting stays the file's own.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# Rule 8 (BP-S16c, D-1157): a deployment with no `users` line counts as many, and the developer and qa app features allow the Claude login, so the app is
# refused at start. A test that is NOT about the helper and whose deployment stands for one person on one machine says so with ONE_USER; a test deployment
# that stands for a pipeline or a server keeps no `users` line and turns the helper off with `claude_helper="off"` of `with_fresh_user_data`.
ONE_USER = {"users": "one"}
HELPER_OFF_OVERRIDE = "app_features_override:\n  blueprint_agent_enabled: false\n"


def with_fresh_user_data(deployment: str, work: Path, claude_helper: str | None = None) -> str:
    """Write a copy of the deployment file (a path relative to the repository) into `work` with `user_data` set to `work/user`; return its path.

    `claude_helper="off"` also writes the deployment's own override that turns the BLUEPRINT helper off (for a deployment with no `users` line that a
    test starts with the developer or qa app features: Rule 8 would refuse the start); the file must not have an `app_features_override` already.
    """
    text = (REPO / deployment).read_text(encoding="utf-8")
    text, n = re.subn(r'(?m)^(\s*user_data:\s*).*$', lambda m: f'{m.group(1)}"{work / "user"}/"', text)
    assert n == 1, f"{deployment} has no single user_data line"
    if claude_helper == "off":
        assert not re.search(r"(?m)^app_features_override:", text), f"{deployment} has an app_features_override already"
        text = text.rstrip("\n") + "\n\n" + HELPER_OFF_OVERRIDE
    else:
        assert claude_helper is None, claude_helper
    work.mkdir(parents=True, exist_ok=True)
    staged = work / Path(deployment).name
    staged.write_text(text, encoding="utf-8")
    return str(staged)
