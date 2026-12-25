"""Run a program so that the WHOLE tree of programs it starts ends with it (no Shiny).

Why: `subprocess.run(..., timeout=)` ends only the program it started. `quarto render` starts a headless Chrome and deno; after
a timeout, an error or a cancelled export they stayed alive and filled the memory (2026-12-18). Here the program starts in a
process group of its own (POSIX) and the group is ended at the end of the run, at a timeout and at any error. Windows has no
process groups of this kind: the program starts in a new process group (so the console signal does not reach this app) and the
tree is ended with `taskkill /T /F /PID`, the tool Windows ships for it.

The wait after the tree was ended has a limit too: a program that left the group (it started a session of its own) still holds the
output pipes open and would keep the caller waiting as long as it lives. Its output is then given up, and the caller gets the
error it would have got (`TimeoutExpired`).

Consumed by: app/handlers/export_handlers.py (the Quarto render), app/modules/app_versions.py (git describe), app/tests (the helpers that run `quarto render`).
If deleted: a render that hangs leaves its children running.

# @deps
# provides: function:run_group
# consumed_by: app/handlers/export_handlers.py, app/modules/app_versions.py, app/tests/test_program_run.py, app/tests/test_audit_steps_table.py, app/tests/test_export_names.py, app/tests/test_report_pdf_layout.py, app/tests/test_lineage_diagrams.py
# @end_deps
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from typing import Sequence

# PROVISIONAL: how long the output of an ended tree is waited for; an ended program closes its pipes at once.
AFTER_KILL_SECONDS = 5.0


def end_tree(proc: subprocess.Popen) -> None:
    """End the program and everything it started. Never raises: a tree that is already gone is the aim."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            pass
    try:
        proc.kill()
    except OSError:
        pass


def _collect(proc: subprocess.Popen) -> None:
    """Wait for an ended tree and read what is left of its output, for a limited time only."""
    try:
        proc.communicate(timeout=AFTER_KILL_SECONDS)
    except subprocess.TimeoutExpired:
        # a program outside the group holds a pipe. On Windows a thread of `communicate` is still reading it, and closing the pipe would wait for that thread.
        if sys.platform != "win32":
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
        try:
            proc.wait(timeout=AFTER_KILL_SECONDS)
        except subprocess.TimeoutExpired:
            pass


def run_group(args: Sequence[str], *, timeout: float | None = None, input: str | None = None,
              text: bool = True, encoding: str | None = None, errors: str | None = None, **kwargs) -> subprocess.CompletedProcess:
    """Like `subprocess.run` with captured output, but the whole tree of programs ends at the end, at a timeout (`TimeoutExpired`) and at any error."""
    if sys.platform == "win32":
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(args, stdin=subprocess.PIPE if input is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=text, encoding=encoding, errors=errors, **kwargs)
    try:
        out, err = proc.communicate(input=input, timeout=timeout)
    except BaseException:
        end_tree(proc)
        _collect(proc)
        raise
    else:
        # the program is done; what it left running (a browser it started) ends too
        end_tree(proc)
    return subprocess.CompletedProcess(args, proc.returncode, out, err)
