# @deps
# provides: function:write_export_copy, function:export_copy_notice, constant:EXPORTS_KEY
# consumes: app/modules/app_root.py (FOLDERS: the folder `exports`), libs/utils/src/utils/durable_io.py, libs/utils/src/utils/portable_names.py (nfc, is_portable_char)
# consumed_by: app/handlers/export_handlers.py, app/handlers/session_handlers.py, app/tests/test_export_copy.py
# doc: .claude/knowledge/decision_ledger.md (D-1095, D-1100)
# @end_deps
"""Every export is also written to the exports folder inside the user data folder (D-1095, D-1100; slice CONTAINER-PATHS-1).

Why: a person who runs the app as a service (a container, a server, a Galaxy tool) reaches the files of the app through ONE writable place, the user data folder; the download of
the browser is a copy that lands on her computer, not on the server. So when an export is complete the app writes the same bytes to `<user data>/SPARMVET-VIZ_APP/exports/<the name of
the download>` too, and the browser download stays (D-1100: there is no separate exports folder setting).

The bytes are written to a temporary file and moved into place, so a folder that is read by another program never holds half a file. A name that already exists is never overwritten:
a number is added before the extension (the names carry the second of the export, so this is rare). A copy that cannot be written is told in one plain sentence and never stops the
download (D-0581: nothing blocks).

Pure: no Shiny. If deleted: exports reach only the browser.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Optional, Tuple

from utils import portable_names
from utils.durable_io import fsync_dir, fsync_file

EXPORTS_KEY = "exports"                  # the key in `app_root.FOLDERS`


def _free_name(folder: Path, name: str) -> str:
    """`name`, or `name` with `_2`, `_3` ... before the extension when a file of that name exists."""
    stem, dot, extension = name.rpartition(".") if "." in name else (name, "", "")
    candidate, number = name, 1
    while (folder / candidate).exists() or (folder / candidate).is_symlink():
        number += 1
        candidate = f"{stem}_{number}{dot}{extension}"
    return candidate


def write_export_copy(folder: Path, name: str, data: bytes) -> Tuple[Optional[Path], Optional[str]]:
    """Write `data` as `name` in `folder` (made when missing). Returns (the path written, None), or (None, one plain sentence) when it cannot be written. Never raises."""
    # letters stay (the Nordic ones too, D-1279); any other character but the dot becomes `_`; the name is written in NFC (D-1283)
    safe = "".join(c if (portable_names.is_portable_char(c) or c == ".") else "_" for c in portable_names.nfc(Path(str(name)).name)).strip(".") or "export"
    temporary = None
    try:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / _free_name(folder, safe)
        temporary = folder / f".{secrets.token_hex(4)}.tmp"
        with open(temporary, "wb") as handle:
            handle.write(data)
        fsync_file(temporary)
        os.replace(temporary, target)
        temporary = None
        fsync_dir(folder)
        return target, None
    except OSError as error:
        return None, export_copy_notice(folder, error)
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def export_copy_notice(folder, error) -> str:
    """The one sentence when the copy on the server cannot be written (PROVISIONAL words)."""
    reason = getattr(error, "strerror", None) or str(error)
    return (f"The export was handed to your browser, but its copy could not be written in {folder} ({reason}). "
            "Suggestion: check that the user data folder can be written and has room, then export again.")
