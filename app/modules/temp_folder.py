"""A temporary folder that a late helper process cannot turn into a failed export (D4 of the Windows retest, 2026-12-08).

What the user needs: the export of a report (HTML, PDF or Word) always arrives once the report is rendered. On Windows a helper that Quarto started (the headless browser of the diagram,
the PDF engine, an antivirus scan) may still hold a file of the temporary folder for a moment after the render returned; deleting the folder then fails with `PermissionError`
([WinError 32], "being used by another process"), and `tempfile.TemporaryDirectory` raises that error at the end of its `with` block, after the report was made and before it was handed
over: the download never came. The folder is only scratch, so a deletion that does not work yet is tried again for a few seconds, and if it still does not work the folder is left to the
system's own cleaning of its temporary folder (a line is printed): the export itself is never cancelled for it.

Pure: no Shiny. Consumed by: app/handlers/export_handlers.py. If deleted: the export is cancelled again by a folder that cannot be deleted at once.
"""
from __future__ import annotations

# @deps
# provides: function:temporary_folder, function:remove_folder
# consumed_by: app/handlers/export_handlers.py, app/modules/session_import.py, app/tests/test_temp_folder.py
# @end_deps

import contextlib
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterator

RETRIES = 10                  # 10 tries 0.5 s apart: a helper that is still closing its files has had 5 seconds
PAUSE_SECONDS = 0.5


def remove_folder(folder, *, retries: int = RETRIES, pause: float = PAUSE_SECONDS, sleep: Callable[[float], None] = time.sleep,
                  remove: Callable[..., None] | None = None, say: Callable[[str], None] = print) -> bool:
    """Delete `folder` and everything in it; True when it is gone. A folder that is in use (`PermissionError`, `OSError`) is tried again `retries` times, `pause` seconds apart; when it
    still cannot be deleted a line says so and False is returned: nothing is raised, the folder is scratch."""
    remove = remove or shutil.rmtree          # looked up here, so that a test can replace it
    path = Path(folder)
    last: BaseException | None = None
    for attempt in range(max(1, retries)):
        try:
            remove(path)
            return True
        except FileNotFoundError:
            return True
        except OSError as error:
            last = error
            if attempt + 1 < max(1, retries):
                sleep(pause)
    say(f"[export] the temporary folder {path} could not be deleted yet ({getattr(last, 'strerror', None) or last}); it is left to the system's own cleaning.")
    return not path.exists()


@contextlib.contextmanager
def temporary_folder(**retry) -> Iterator[str]:
    """Like `tempfile.TemporaryDirectory()` (yields the path as text), but the deletion at the end never raises for a folder that is still in use: see `remove_folder`. `retry` is
    passed to `remove_folder` (tests)."""
    try:
        path = tempfile.mkdtemp()
    except OSError as error:
        # D-1553: a scratch folder that cannot be made is told with its place and its real cause (never as a missing Quarto or a failed render)
        from app.shared.write_failure import WriteFailure
        raise WriteFailure("The scratch folder the app needs for this action", tempfile.gettempdir(), error) from error
    try:
        yield path
    finally:
        remove_folder(path, **retry)
