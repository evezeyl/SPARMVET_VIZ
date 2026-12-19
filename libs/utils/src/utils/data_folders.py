"""Where a data file named by an example-data list or a pipeline may lie (D-1596, Eve 2026-12-19): one function judges a path, every reader of such a list uses it.

The rule: a data file must lie in the project folder (the folder of the app itself, that holds `app/` and `libs/`, and the deployment's `project_root`; NOT the folder the app happens to be started from), in a folder the deployment file already names (its `locations`), or in the folder that holds the pipeline data file (named
by the operator, never by a recipe). A path outside is refused with one plain line that names it. A recipe or a list cannot widen this: the allowed folders are handed in by the
caller (the app builds them in one place, `folders_from`, called by the bootloader); this library reads no deployment file. A relative path starts at the folder the reader names (the
recipe's own folder, D-1148) and is judged by where it really ends, after `..` and links are followed; `~` is judged the same way, so it works only when the folder it leads to is allowed.

Windows (judged by `PureWindowsPath`, so the same rules run on Linux in the tests): another drive is outside; a network path (`\\\\server\\share`) is outside unless a listed folder is
on the same share; capital and small letters are the same; `\\` separates folders. What cannot be tested on Linux: the real `realpath` of a Windows link or junction and a real drive
letter; only the comparison of the resolved texts is tested.

# @deps
# provides: function:is_within, function:judge_data_path, function:default_data_folders, function:refusal_line, constant:SUGGESTION_WITH_IMPORT, constant:SUGGESTION_WITHOUT_IMPORT
# consumed_by: libs/utils/src/utils/example_data.py, app/src/bootloader.py, libs/utils/tests/test_data_folders.py
# doc: .claude/knowledge/decision_ledger.md (D-1596, D-1148, D-1225), .claude/design/recipe_format_spec.md (section 15)
# @end_deps
"""
from __future__ import annotations

import os
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Iterable, Optional, Sequence, Union

# PROVISIONAL words; no final full stop: the callers add theirs. Two forms: Data Import is named only when this app has it
SUGGESTION_WITH_IMPORT = "Suggestion: put the file in the project folder, or load it with Data Import"
SUGGESTION_WITHOUT_IMPORT = "Suggestion: put the file in the project folder, or ask the person who runs this app to allow its folder"
OUTSIDE_SUGGESTION = SUGGESTION_WITHOUT_IMPORT


def _pure(text: str, windows: bool):
    return PureWindowsPath(text) if windows else PurePosixPath(text)


def is_within(path: Union[str, Path], folder: Union[str, Path], *, windows: Optional[bool] = None) -> bool:
    """True when the resolved text `path` is `folder` or lies under it. Both are compared as given: the caller resolves links first (`os.path.realpath`). `windows`: judge as
    Windows does (None: the system the app runs on): drive letters, network shares and case are then taken into account; a path on another drive is not within."""
    windows = (os.name == "nt") if windows is None else windows
    child, parent = _pure(str(path), windows), _pure(str(folder), windows)
    if windows and (child.drive.lower() != parent.drive.lower()):
        return False
    try:
        return child == parent or child.is_relative_to(parent)
    except ValueError:
        return False


def default_data_folders() -> tuple:
    """The allowed folders when the caller names none: the project folder, that is the folder the app runs from (a script without a deployment)."""
    return (Path(os.getcwd()),)


def judge_data_path(real: Union[str, Path], allowed: Optional[Iterable[Union[str, Path]]] = None, *, windows: Optional[bool] = None) -> bool:
    """True when the data file at `real` (already resolved: links followed, `..` taken out) lies in one of the `allowed` folders (None: `default_data_folders`). Each allowed
    folder is resolved here, so a link in the list of folders cannot hide the real place."""
    folders = default_data_folders() if allowed is None else tuple(allowed)
    return any(is_within(real, os.path.realpath(f), windows=windows) for f in folders if str(f).strip())


def refusal_line(shown: str, *, import_offered: bool = False) -> str:
    """The one plain line for a refused data file (PROVISIONAL words): it names the path and what the user can do; Data Import is named only when this app has it."""
    way = SUGGESTION_WITH_IMPORT if import_offered else SUGGESTION_WITHOUT_IMPORT
    return f"the data file '{shown}' lies outside the folders this app may read. {way}"


def folders_from(app_folder: Union[str, Path], project_root: Union[str, Path, None], locations: Optional[dict], pipeline_data: Union[str, Path, None] = None) -> tuple:
    """The allowed folders of a deployment, in one place: the project folder (`app_folder`, the folder of the app itself that holds `app/` and `libs/`, and the deployment's
    `project_root` when it names another), every folder of the resolved `locations` (the keys the deployment file already has; none is made up here) and the folder that holds the
    pipeline data file. The folder the app was started from is NOT added. Duplicates and empty values are left out; the order is kept."""
    out: list = []
    for item in [app_folder, project_root, *(locations or {}).values(), Path(pipeline_data).parent if pipeline_data else None]:
        if item is not None and str(item).strip() and Path(item) not in out:
            out.append(Path(item))
    return tuple(out)
