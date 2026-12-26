"""
@deps
provides: function:without_machine_paths
consumed_by: app/handlers/export_handlers.py, libs/utils/tests/test_machine_paths.py
doc: .claude/design/export_specification.md
@end_deps

A text that leaves this computer (a file of an export) names no folder of it: a path below a folder of the project is written from that folder, any other path under a named folder keeps only its
last name. The full path stays in the log of the app, which the caller writes. PROVISIONAL words. A recipe's own page hides paths with words instead (`recipe_guide_view`).
"""
from __future__ import annotations

import os
import re
from pathlib import Path, PureWindowsPath
from typing import Iterable

PROJECT_FOLDER = "the project folder"
OTHER_FOLDER = "a folder of this computer"

_END = r"(?=$|[/\\'\"\s:;,)\]}>}<&|?#]|\.(?:\s|$))"      # what may follow a folder: a longer name (`/home/ann2`) is another folder


def _spellings(folder) -> set[str]:
    """The ways a folder is written in a message: as it is, resolved (a link), with forward slashes, and with the doubled backslashes of a Python `repr`."""
    found = set()
    for text in (os.fspath(folder), os.path.realpath(os.fspath(folder))):
        if len((PureWindowsPath if "\\" in text else Path)(text).parts) >= 2:      # never the top folder itself
            text = text.rstrip("/\\")
            found |= {text, text.replace("\\", "/"), text.replace("\\", "\\\\")}
    return found


def without_machine_paths(text: str, inside: Iterable = (), outside: Iterable = ()) -> str:
    """`text` without the folders named. `inside`: folders of the project (a path below one is written from it); `outside`: other folders of this computer (only the last name is kept)."""
    roots: dict[str, bool] = {}
    for folders, is_inside in ((outside, False), (inside, True)):
        for folder in folders:
            if folder:
                for spelling in _spellings(folder):
                    roots[spelling] = is_inside
    for root in sorted(roots, key=len, reverse=True):
        if root not in text:
            continue

        def shown(found: re.Match, is_inside: bool = roots[root]) -> str:
            rest = (found.group("quoted") if found.group("quote") else found.group("plain")) or ""
            rest = rest.replace("\\\\", "/").replace("\\", "/").strip("/")
            quote = found.group("quote") or ""
            if not rest:
                return f"{quote}{PROJECT_FOLDER if is_inside else OTHER_FOLDER}{quote}"
            return f"{quote}{rest if is_inside else rest.rsplit('/', 1)[-1]}{quote}"

        escaped = re.escape(root)
        # in quotes the whole rest belongs to the path (a name may hold spaces); without quotes it ends at the first space
        text = re.sub(rf"(?:(?P<quote>['\"]){escaped}(?P<quoted>(?:[/\\][^'\"\n]*)?)(?P=quote)|(?<![\w.~-]){escaped}{_END}(?P<plain>(?:[/\\]+[^\s/\\'\"<>|:;,()\[\]{{}}&?#]*)*))", shown, text)
    return text
