"""A copy of a shipped deployment file whose `user_data` is a fresh folder (TEST-ISOLATION-SHARED-FOLDERS).

WHY: a session keeps its own copy of the template and is found by template id plus main data (W2, D-0958, D-0999). A test that starts the app on a
shipped deployment file shares its `user_data` folder (`tmp/UI_TEST/user`, `tmp/DEMO/user`, `tmp/pipeline_test/user`) with every other run and may
reopen an old session that runs an old copy. Only `user_data` is changed: every other setting stays the file's own.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# Rule 8 (BP-S16c, D-1157; D-1300): a deployment with no `users` line counts as many; with the developer and qa app features the app then starts with the
# Claude helper OFF and says why (it is no longer refused). A test that is NOT about the helper and whose deployment stands for one person on one machine
# says so with ONE_USER, so that the helper stays on as it would for that person.
ONE_USER = {"users": "one"}


def with_fresh_user_data(deployment: str, work: Path) -> str:
    """Write a copy of the deployment file (a path relative to the repository) into `work` with `user_data` set to `work/user`; return its path."""
    text = (REPO / deployment).read_text(encoding="utf-8")
    text, n = re.subn(r'(?m)^(\s*user_data:\s*).*$', lambda m: f'{m.group(1)}"{work / "user"}/"', text)
    assert n == 1, f"{deployment} has no single user_data line"
    work.mkdir(parents=True, exist_ok=True)
    staged = work / Path(deployment).name
    staged.write_text(text, encoding="utf-8")
    return str(staged)
