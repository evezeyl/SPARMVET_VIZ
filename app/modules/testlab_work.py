"""Where TEST_LAB's "Prepare and check files" keeps its working copies (slice TL9b, Eve 2026-12-20, answer 289.6): a folder of its own in the app folder of the user folder, on disk,
never the system's temporary folder (that is memory on some machines).

It is made like HOME's intake folder (`session_data.intake_owner_prefix`, a random token; `session_data.clean_intake` removes the folders of a process that is gone, run by the bootloader at
start; the model removes its own folder when the browser session ends). The composition root (`server.py`) builds the settings from here; `app/testlab` imports nothing of `app.modules`.

The path budget (D-1165, `utils.path_length`): the longest path the app writes below the user folder is `SPARMVET-VIZ_APP/testlab_work/<owner and token>/out_<n>/<file name>`. What is left of the budget
for the file name is `name_budget()`; on Windows a file name longer than that is refused when it is added, with the sentence of `words.name_too_long_for_path`.

# @deps
# provides: constant:WORK_FOLDER_KEY, function:sweep, function:name_budget, function:settings_values, function:longest_scratch_name
# consumes: app/modules/app_root.py, app/modules/session_data.py, app/modules/session_manager.py, libs/utils/src/utils/path_length.py
# consumed_by: app/src/server.py, app/src/bootloader.py, app/tests/test_testlab_work.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from app.modules import session_data
from app.modules.app_root import APP_ROOT_NAME
from app.modules.session_manager import INTAKE_TOKEN_HEX
from utils import path_length

WORK_FOLDER_KEY = "testlab_work"            # the key in `app_root.FOLDERS`: one folder for each browser session of Prepare, removed at its end, swept at start
OUTPUT_FOLDER_ROOM = len("out_9999")         # the model's output folder is `out_<number of decisions so far>`

# the longest owner part a Windows process can have (a pid up to 2**32, a creation time far in the future), as in `app/tests/test_runtime_paths.py`
LONGEST_SCRATCH_NAME = session_data.intake_owner_prefix(2**32 - 1, "z" * 8) + "0" * INTAKE_TOKEN_HEX


def longest_scratch_name() -> str:
    return LONGEST_SCRATCH_NAME


def name_budget() -> int:
    """How many characters of the budget are left for the name of one file: the budget less `SPARMVET-VIZ_APP/testlab_work/<the longest scratch folder name>/out_9999/`."""
    fixed = len("/".join((APP_ROOT_NAME, WORK_FOLDER_KEY, LONGEST_SCRATCH_NAME, "x" * OUTPUT_FOLDER_ROOM))) + 1
    return path_length.USER_DATA_RELATIVE_BUDGET - fixed


def settings_values(work_folder: Path) -> dict:
    """The fields of `TestLabSettings` that say where the working copies go: `work_folder`, a folder name that starts with this process's owner part (so the sweep can tell whose it is), and the name
    budget. A plain dict: HOME's files import nothing of `app.testlab` (rule T3), so `server.py` (the composition root) builds the settings with it."""
    return {"scratch_parent": Path(work_folder), "scratch_prefix": session_data.intake_owner_prefix(), "name_budget": name_budget()}


_OWN_FORM = re.compile(r"^p[0-9a-z]+-[0-9a-z?]+-[0-9a-f]{%d}$" % INTAKE_TOKEN_HEX)    # what `settings_values` and the model name a folder: owner part + token


def sweep(work_root: Path) -> list[str]:
    """Remove the working folders of a process that is gone (the bootloader runs it at start). Only a child that has the form the app gives its folders is judged; anything else in the folder
    (a file, a folder of another name: not ours) is left where it is and ONE line says so, so that nothing the user put there is deleted. Returns the names removed."""
    root = Path(work_root)
    removed: list[str] = []
    if not root.is_dir():
        return removed
    foreign: list[str] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or not _OWN_FORM.match(child.name):
            foreign.append(child.name)
            continue
        if session_data.intake_owner_alive(child.name):
            continue
        shutil.rmtree(child, ignore_errors=True)
        removed.append(child.name)
    if foreign:
        print(f"[Bootloader] TEST_LAB's working folder {root} holds {len(foreign)} item(s) that are not its own working folders and were left alone: " + ", ".join(foreign[:5]) + (", ..." if len(foreign) > 5 else "") + ".")
    return removed
