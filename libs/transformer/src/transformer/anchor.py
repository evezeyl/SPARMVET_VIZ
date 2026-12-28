# engine: python-polars (the stored tier tables, written and read as Parquet through Polars)
"""Tier 1 and Tier 2 anchors on disk: written and read by the engine, never named in a recipe.

`sink_parquet` and `scan_parquet` used to be recipe actions. A recipe that writes to a path of its choice is a way to
overwrite any file, so they are engine functions now: the orchestrator calls them with paths it builds from the `cache`
location (spec DEC42, section 15).

# @deps
# provides: function:write_anchor, function:read_anchor, function:read_anchor_if_key, function:open_anchor, function:remove_orphan_temporaries, function:remove_tables_of_other_version, function:remove_tables_without_separator
# consumed_by: app/modules/orchestrator.py, app/src/bootloader.py
# doc: .claude/design/recipe_format_spec.md (DEC42), .claude/knowledge/architecture_decisions.md (ADR-024, ADR-031, ADR-089)
# @end_deps
"""
import hashlib
import os
import re
import tempfile
import time
from typing import Callable, Dict, List, Optional, Tuple

import polars as pl
from polars.exceptions import PanicException

from transformer.join_diagnosis import explain_validation_error
from utils.durable_io import fsync_file
from utils.errors import TransformationError
from utils.path_length import path_problem

# A temporary file of a write in progress is named `.<8 hex of the table's file name>.<random>.tmp` (short on purpose: a stored table's name holds the recipe id, the table id and the plot id,
# and the temporary name must not repeat all of it: Windows stops a path at 260 characters, D-1115). One older than this is a leftover of a
# writer that was killed (a table written takes seconds; the file is only created when the table is complete in memory). The long form of earlier versions,
# `.<table>.parquet.<random>.tmp`, is still recognised, so that its leftovers are removed.
ORPHAN_AGE_SECONDS = 600
_TEMPORARY_NAME = re.compile(r"^\.(?:[0-9a-f]{8}\.[^.]+|.+\.parquet\..+)\.tmp$")


def temporary_prefix(table_file_name: str) -> str:
    """The start of the name of the temporary files of the writes of one table: `.<first 8 hex characters of the hash of the table's file name>.`."""
    return "." + hashlib.sha256(str(table_file_name).encode("utf-8")).hexdigest()[:8] + "."


def remove_orphan_temporaries(folder, table_file_name: Optional[str] = None, max_age: float = ORPHAN_AGE_SECONDS,
                              now: Optional[float] = None) -> List[str]:
    """Delete the temporary files that a killed writer left in a store folder; returns the names removed.

    Only files named like the temporary files of `write_anchor` and older than `max_age` seconds are touched, so the file
    of a write in progress (another process) is never removed. With `table_file_name` only the leftovers of that table.
    A temporary file is a hidden `.tmp` file: nothing that lists `*.parquet` reads it as a table.
    """
    removed: List[str] = []
    if not os.path.isdir(folder):
        return removed
    now = time.time() if now is None else now
    prefixes = (temporary_prefix(table_file_name), f".{table_file_name}.") if table_file_name else None
    for name in os.listdir(folder):
        if not _TEMPORARY_NAME.match(name) or (prefixes and not name.startswith(prefixes)):
            continue
        full = os.path.join(folder, name)
        try:
            if now - os.stat(full).st_mtime >= max_age:
                os.unlink(full)
                removed.append(name)
        except FileNotFoundError:
            continue
        except OSError as exc:
            print(f"[anchor] could not remove the leftover temporary file {full}: {exc}")
    return removed


# The footer key that `write_anchor` writes beside the caller's own: the content key the table was stored under. It is read back after the rename, to tell
# whether the file in place is still the one just written. Every key of this app in a footer starts with `FOOTER_PREFIX`, which is how the sweeps know their own tables.
FOOTER_PREFIX = "sparmvet_"
STORED_KEY_META = "sparmvet_stored_key"


def _written_by_the_app(footer) -> bool:
    return any(str(name).startswith(FOOTER_PREFIX) for name in footer)


def remove_tables_of_other_version(folder, version_meta_key: str, version: str, stored_versions: Optional[list] = None) -> List[str]:
    """Delete every stored table of `folder` whose footer does not carry `version` under `version_meta_key`; returns the names removed.

    A stored table is a Parquet file whose footer holds a key of this app (`write_anchor` writes them all with the prefix `sparmvet_`).
    A table written before the version mark existed carries none and is removed too: it was made with another cache version and
    its key can never match again, so it could only take space and, one day, be served by a bug (D-0240, remove what a change made
    invalid when the change is detected). Left alone: a Parquet file with no such key (not one of ours), a file that cannot be
    read (named on the console, the user may want it), a hidden temporary file of a writer, and anything that is not `*.parquet`.
    `stored_versions`: a list that gets the version mark of each removed table (None: no mark), for the notice to the user.
    """
    removed: List[str] = []
    if not os.path.isdir(folder):
        return removed
    for name in sorted(os.listdir(folder)):
        full = os.path.join(folder, name)
        if name.startswith(".") or not name.endswith(".parquet") or not os.path.isfile(full):
            continue
        try:
            footer = pl.read_parquet_metadata(full)
        except (OSError, pl.exceptions.PolarsError) as exc:
            print(f"[anchor] {full} cannot be read and was left in place: {exc}")
            continue
        if _written_by_the_app(footer) and footer.get(version_meta_key) != version:
            try:
                os.unlink(full)
                removed.append(name)
                if stored_versions is not None:
                    stored_versions.append(footer.get(version_meta_key))
            except FileNotFoundError:
                continue
            except OSError as exc:
                print(f"[anchor] could not remove the stored table {full} of another cache version: {exc}")
    return removed


def remove_tables_without_separator(folder, separator: str) -> List[str]:
    """Delete every stored table of `folder` whose file name does not hold `separator`; returns the names removed.

    The stored tables carry the id of their recipe in their name, `<recipe id><separator><table>` (D-0771). A table of the older naming (`<table>.parquet`) belongs
    to no recipe and cannot be named by any: it is removed when it is found, as a table of another cache version is (the app builds it again when a recipe is opened).
    Only a table that carries a key of this app is ours: a Parquet file with no such key, a file that cannot be read, a hidden temporary file and anything
    that is not `*.parquet` are left alone.
    """
    removed: List[str] = []
    if not os.path.isdir(folder):
        return removed
    for name in sorted(os.listdir(folder)):
        full = os.path.join(folder, name)
        if name.startswith(".") or not name.endswith(".parquet") or separator in name or not os.path.isfile(full):
            continue
        try:
            footer = pl.read_parquet_metadata(full)
        except (OSError, pl.exceptions.PolarsError) as exc:
            print(f"[anchor] {full} cannot be read and was left in place: {exc}")
            continue
        if _written_by_the_app(footer):
            try:
                os.unlink(full)
                removed.append(name)
            except FileNotFoundError:
                continue
            except OSError as exc:
                print(f"[anchor] could not remove the stored table {full} of the older naming: {exc}")
    return removed


def open_anchor(path) -> Tuple[Dict[str, str], pl.LazyFrame]:
    """(the key-value metadata of the footer, a lazy scan) of ONE open file.

    The key and the content come from the same file, even when another process replaces the file by name right after
    (the open handle keeps the file it opened). Reading the key by name and then scanning by name can give the key of one
    file and the content of the next (STALE-KEY-STORE-1). The handle stays open as long as the scan is alive.
    """
    handle = open(path, "rb")
    try:
        footer = pl.read_parquet_metadata(handle)
        handle.seek(0)
        return dict(footer), pl.scan_parquet(handle)
    except BaseException:
        handle.close()
        raise


def read_anchor_if_key(path, meta_key: str, key: str) -> Optional[pl.LazyFrame]:
    """The stored table when the key in its footer is `key`; None when it is missing, unreadable or has another key.

    Never reused by file name alone (ADR-089): the key is read from the very file that is then scanned.
    """
    try:
        footer, scan = open_anchor(path)
    except (OSError, pl.exceptions.PolarsError):
        return None
    return scan if footer.get(meta_key) == key else None


def write_anchor(lf: pl.LazyFrame, path, key: Optional[str] = None, metadata: Optional[Dict[str, str]] = None,
                 join_checks: Optional[list] = None, still_valid: Optional[Callable[[], bool]] = None) -> pl.LazyFrame:
    """Write the table as Parquet and return a lazy scan of the written file.

    With a `key` the file carries it (`sparmvet_stored_key`, and any extra `metadata`, text to text) in its footer, written by
    Polars itself: a table converted to Arrow and written with pyarrow can hold categorical columns that Polars cannot
    read back (issue #10, 2026-11-06). The key and the table are one file, so they can never be seen apart.

    The file is written under a temporary name in the same folder and renamed over the target in one step (STALE-KEY-STORE-1):
    another session that reads the stored table sees the old file or the new one, never a half-written one (a reader of a
    file rewritten in place was killed by the operating system, signal SIGBUS). The temporary file is only created when the
    table is complete in memory, and leftovers of killed writers of this table are removed first (`remove_orphan_temporaries`).

    `still_valid` (with a `key`): called once the file is complete, just before the rename. When it returns False
    the inputs the key was made from changed while the table was built; the table is NOT stored (the key would not say
    what the file holds) and the caller gets the table in memory.

    The returned scan is of the file just written (the same open file the key is read from), or, when another process
    replaced it at once, of the table in memory: it is never the content of another writer.

    `join_checks` (the assembler's `join_checks`) lets a refused `validate` of a join be explained in plain words after Polars raised it.
    """
    path = str(path)
    too_long = path_problem(path, "a stored table")
    if too_long:
        raise TransformationError(too_long, tip="the stored table is named after the recipe id, the table id and the plot id: a shorter id, or a shorter folder, makes it fit")
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    remove_orphan_temporaries(folder, os.path.basename(path))
    temporary = None
    try:
        try:
            frame = lf.collect() if key else None
            handle, temporary = tempfile.mkstemp(prefix=temporary_prefix(os.path.basename(path)), suffix=".tmp", dir=folder)
            os.close(handle)
            if key:
                frame.write_parquet(temporary, metadata={STORED_KEY_META: str(key),
                                                         **{str(k): str(v) for k, v in (metadata or {}).items()}})
            else:
                lf.sink_parquet(temporary)
        except pl.exceptions.ComputeError as exc:
            explained = explain_validation_error(exc, join_checks)
            if explained is None:
                raise
            raise explained from exc
        except PanicException as exc:
            # The plan of every step runs here, so this is where a Rust panic of Polars shows. A `PanicException` is a `BaseException`:
            # it passes every `except Exception` of the engine and the app (ADR-104). Only this class is caught; KeyboardInterrupt and SystemExit pass.
            raise TransformationError(
                f"Polars stopped while it computed the table stored at {path}, on the input of one of the steps ({str(exc).strip()[:120]})",
                tip="Check the durations and lists written in the steps of this join and the data they work on; the actions refuse the cases they know "
                    "before Polars runs, so this one is new: report it with the recipe") from exc
        if still_valid is not None and not still_valid():
            return frame.lazy() if frame is not None else pl.scan_parquet(temporary).collect().lazy()
        # mkstemp makes the file private (0600); the stored table keeps the mode of the file it replaces (0644 for a new one).
        os.chmod(temporary, os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644)
        fsync_file(temporary)          # opened for update: a read-only handle gives EBADF on Windows
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
    if frame is None:
        return pl.scan_parquet(path)
    try:
        footer, scan = open_anchor(path)
    except (OSError, pl.exceptions.PolarsError):
        return frame.lazy()
    return scan if footer.get(STORED_KEY_META) == str(key) else frame.lazy()


def read_anchor(path) -> pl.LazyFrame:
    """A lazy scan of an anchor; a missing file fails and names the path."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Parquet anchor not found: {path}")
    return pl.scan_parquet(path)
