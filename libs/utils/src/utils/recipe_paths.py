"""The paths an example-data file may name: shape and project (PA01) and containment (PA02), pure functions.

A path of an example-data file is read by the engine from wherever the file says. A file from outside could name `/etc/passwd` or
`../../../secrets.tsv`. PA01: the shape rule refuses an absolute path, a home folder, a URL and an empty or non-text path; a parent
folder (`..`) is allowed (D-1156) because a path starts at the folder of the recipe (D-1148), but the file it resolves to must lie
inside the project (`project_problems`, symbolic links followed). PA02: containment refuses a path that resolves outside the roots
the caller allows. The checker is pure: the caller (the app, a test) passes the project and the roots, this module never reads the
deployment.

# @deps
# provides: function:shape_problems, function:project_problems, function:containment_problems
# consumed_by: libs/utils/tests/test_recipe_paths.py
# doc: .claude/design/recipe_format_spec.md (section 15; checks PA01, PA02; decision DEC30)
# @end_deps
"""
import os
import re
from pathlib import Path, PureWindowsPath
from typing import Iterable, List, Optional, Union

_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")


def shape_problems(path) -> List[str]:
    """Why a path is refused by its shape, as 'what is wrong. Fix: what to write'; an empty list means the shape is fine. A parent folder (`..`) is a fine shape (D-1156);
    where the path leads is judged by `project_problems`."""
    if not isinstance(path, str) or not path.strip():
        return ["the path is empty or is not text. Fix: write a relative path, for example data/a.tsv"]
    if "\x00" in path:
        return ["the path contains a null character. Fix: write a plain path"]
    if _URL.match(path):
        return [f"{path!r} is a URL. Fix: a recipe names a file of the project, not an address"]
    if path.startswith("~"):
        return [f"{path!r} starts with ~ (a home folder). Fix: write a relative path, for example data/a.tsv"]
    windows = PureWindowsPath(path)
    if path.startswith("/") or path.startswith("\\") or windows.is_absolute() or windows.drive:
        return [f"{path!r} is an absolute path. Fix: write a relative path, for example data/a.tsv"]
    return []


def project_problems(path: str, *, base: Union[str, Path], project: Union[str, Path, Iterable[Union[str, Path]]]) -> List[str]:
    """Why `path` (relative to `base`) leaves the project (D-1156): the file it resolves to, symbolic links followed, is not inside the project folder (or inside any of the folders
    when several are given). A path may go up to a parent folder (`../data/a.tsv`) as long as it stays inside. An empty list means it stays inside."""
    folders = [project] if isinstance(project, (str, Path)) else list(project)
    resolved = Path(os.path.realpath(Path(base) / path))
    for folder in folders:
        root = Path(os.path.realpath(folder))
        if resolved == root or root in resolved.parents:
            return []
    return [f"{path!r} goes outside the project. Fix: keep the data file inside the project, for example in a data folder next to the recipe"]


def containment_problems(path: str, roots: Optional[Iterable[Union[str, Path]]], *, base: Union[str, Path]) -> List[str]:
    """Why `path` (relative to `base`) does not lie inside one of `roots`; no roots means no containment was asked for."""
    if roots is None:
        return []
    allowed = [Path(os.path.realpath(r)) for r in roots]
    resolved = Path(os.path.realpath(Path(base) / path))
    for root in allowed:
        if resolved == root or root in resolved.parents:
            return []
    return [f"{path!r} resolves outside the folders this deployment allows. Fix: put the file under one of: "
            + ", ".join(str(r) for r in allowed)]
