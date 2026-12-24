"""Links of any kind: a symbolic link, or a Windows junction, which `is_symlink()` does not see. The app never removes or
reads through either: what a link points to is not the app's own."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Union


def is_any_link(path: Union[str, Path]) -> bool:
    path = Path(path)
    return path.is_symlink() or path.is_junction()


def files_below(folder: Union[str, Path]) -> List[Path]:
    """Every file below `folder`, sorted, without entering a linked folder of any kind (`Path.rglob` enters a junction)."""
    found: List[Path] = []
    for here, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if not is_any_link(Path(here) / name)]
        found += [path for name in files if (path := Path(here) / name).is_file()]
    return sorted(found)
