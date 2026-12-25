"""A file that is too large is refused BEFORE it is sent: the browser names the files and their sizes first, and the app answers no to that question.

Shiny has no setting for the largest upload (checked in shiny 1.10.0). The browser asks `uploadInit` with the name and size of every file before it sends a byte, and
shiny lets an app replace that answer (`session.set_message_handler`). Shiny's own answer is read from a private attribute of the session, so this file depends on the
shiny version: when that attribute is not there or has another form, the session starts without this check, with one warning in the log, and `app/tests/test_upload_limit.py` checks shiny's form. The sizes are
the browser's own words, so this is not the only guard: every reader asks the size of the file on disk again before it reads it (`app/shared/file_check.size_refusal`,
the limits of an imported zip).

A zip is a session or a bundle and has the limits of the import of zips; every other file is a data file (`utils.size_limits`).

# @deps
# provides: function:install, function:refusal_of
# consumes: libs/utils/src/utils/size_limits.py (file_refusal), shiny (Session.set_message_handler, the uploadInit message)
# consumed_by: app/src/server.py
# doc: .claude/design/current_limits.md, docs/deployment/deployment_guide.qmd
# @end_deps
"""
from __future__ import annotations

import logging
from typing import Callable

from shiny import reactive
from shiny.types import SafeException

from utils.size_limits import file_refusal, in_mb

MESSAGE = "uploadInit"
# PROVISIONAL words: the progress bar of the upload box is one short line; the whole sentence is shown beside it (`on_refused`)
BAR_WORDS = "Not uploaded: the file is too large."


def refusal_of(files: list, zip_bytes: int) -> str | None:
    """The sentence for the first file of `files` (the browser's `{name, size}`) that is too large, else None. `zip_bytes`: the most a zip file may be."""
    for info in files:
        name, size = str(info.get("name", "")), info.get("size") or 0
        if name.lower().endswith(".zip"):
            if size > zip_bytes:
                return (f"The file '{name}' is too large: it is {in_mb(size)}, and the app accepts a zip file of at most {in_mb(zip_bytes)}. Nothing was sent. "
                        "Whoever set up the app can change the limit: `session_import.max_zip_mb` in the deployment file.")
        elif (refused := file_refusal(name, size)) is not None:
            return f"{refused[0]} Nothing was sent. {refused[1]}"
    return None


def install(session, *, zip_bytes: int, on_refused: Callable[[str], None]) -> None:
    """Put the check in front of shiny's answer to `uploadInit` for this session. `on_refused` shows the whole sentence to the user."""
    handlers = getattr(session, "_message_handlers", None)
    entry = handlers.get(MESSAGE) if isinstance(handlers, dict) else None
    if not (isinstance(entry, tuple) and entry and callable(entry[0])):
        # an app that does not open would be worse: the size on disk is still asked before a file is read
        logging.getLogger(__name__).warning("This version of shiny has another upload handler: a file that is too large is refused after it is sent, not before.")
        return
    shiny_answer = entry[0]

    async def answer(files: list):
        refused = refusal_of(files, zip_bytes)
        if refused is not None:
            on_refused(refused)
            await reactive.flush()      # the Alerts panel shows the line now, not at the next thing the user does
            raise SafeException(BAR_WORDS)
        return await shiny_answer(files)

    session.set_message_handler(MESSAGE, answer)
