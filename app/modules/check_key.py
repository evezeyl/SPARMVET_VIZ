"""The keys under which `app.src.bootloader` keeps the result of a check of a recipe for one browser session (`app.shared.reuse.kept_result`): the CONTENT the check reads,
read from the disk when the key is made. A place or a date is never part of it, so the same bytes in another folder give the same key, and one changed byte gives another.

What a key does not hold is fixed for the life of the process (the app and its libraries, the registries, the folder of the app), or it does not enter a result that is
kept: only a result with no problem is kept, so no message about a file or a line of a recipe is ever told from a kept result.

# @deps
# provides: function:recipe_key, function:data_files_key
# consumes: app/modules/session_data.py (sha256_of, SessionFile)
# consumed_by: app/src/bootloader.py, app/tests/test_kept_recipe_checks.py
# @end_deps
"""
import os
from pathlib import Path
from typing import Mapping, Optional

from app.modules.session_data import SessionFile, sha256_of


def recipe_key(path: str, recipe_files: list[str]) -> Optional[tuple]:
    """(file name, hash of the bytes) of a recipe of ONE file, or None: nothing is kept for a recipe with `!include` files (what such a recipe may include depends on the
    folder it is in; the recipe a session of HOME runs is one flat file) or for a file that cannot be read. `recipe_files`: the files the loader reads for it."""
    entry = os.path.abspath(path)
    if recipe_files != [entry]:
        return None
    try:
        return Path(entry).name, sha256_of(Path(entry))
    except OSError:
        return None


def data_files_key(session_files: Mapping[str, SessionFile]) -> Optional[tuple]:
    """(table, hash of the bytes NOW on disk, suffix, the name the user knows the file by) of every table of the mapping, or None when a file cannot be read. The hash is
    never the one recorded when the file was copied in: a copy that changed since then has another key and is checked."""
    try:
        return tuple((table, sha256_of(f.path), tuple(Path(f.path).suffixes), f.original_name) for table, f in sorted(session_files.items()))
    except OSError:
        return None
