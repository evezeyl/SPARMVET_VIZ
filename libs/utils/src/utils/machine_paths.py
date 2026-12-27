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

_WINDOWS = re.compile(r"[A-Za-z]:|\\\\")
PROJECT_FOLDER = "the project folder"
OTHER_FOLDER = "a folder of the computer that runs the app"

_END = r"(?=$|[/\\'\"\s:;,)\]}>}<&|?#]|\.(?:\s|$))"      # what may follow a folder: a longer name (`/home/jdoe2`) is another folder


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
    found_paths: list[tuple] = []      # (quote, rest, is_inside) of each path found, in the order they are replaced by a mark
    for root in sorted(roots, key=len, reverse=True):
        windows = bool(_WINDOWS.match(root))      # Windows reads a name in any letter case
        if (root.lower() if windows else root) not in (text.lower() if windows else text):
            continue

        def mark(found: re.Match, is_inside: bool = roots[root]) -> str:
            rest = (found.group("quoted") if found.group("quote") else found.group("plain")) or ""
            found_paths.append((found.group("quote") or "", rest.replace("\\\\", "/").replace("\\", "/").strip("/"), is_inside))
            return f"\x00{len(found_paths) - 1}\x00"

        escaped = re.escape(root)
        # in quotes the whole rest belongs to the path (a name may hold spaces); without quotes it ends at the first space
        pattern = rf"(?:(?P<quote>['\"]){escaped}(?P<quoted>(?:[/\\][^'\"\n]*)?)(?P=quote)|(?<![\w.~-]){escaped}{_END}(?P<plain>(?:[/\\]+[^\s/\\'\"<>|:;,()\[\]{{}}&?#]*)*))"
        text = re.sub(pattern, mark, text, flags=re.IGNORECASE if windows else 0)

    # two files outside the project with one name are kept apart by their last folder
    by_name: dict[str, set] = {}
    for _, rest, is_inside in found_paths:
        if rest and not is_inside:
            by_name.setdefault(rest.rstrip(".").rsplit("/", 1)[-1], set()).add(rest.rstrip("."))

    def shown(mark: re.Match) -> str:
        quote, rest, is_inside = found_paths[int(mark.group(1))]
        if not rest:
            return f"{quote}{PROJECT_FOLDER if is_inside else OTHER_FOLDER}{quote}"
        if is_inside:
            return f"{quote}{rest}{quote}"
        parts = rest.split("/")
        twice = len(by_name[parts[-1].rstrip(".")]) > 1
        return f"{quote}{'/'.join(parts[-2:] if twice else parts[-1:])}{quote}"

    return re.sub("\x00(\\d+)\x00", shown, text)
