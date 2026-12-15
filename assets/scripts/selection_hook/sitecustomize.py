"""sitecustomize.py - records what a process runs and opens, for the browser test selection map. Inactive unless asked.

Python imports this file at start-up of EVERY interpreter that has this folder on its PYTHONPATH, so it also runs inside the `shiny run` subprocess that
`shiny.pytest.create_app_fixture` starts for a browser test. It does nothing unless the variable SPARMVET_SELECTION_DIR names a folder; then it
  1. starts `coverage` (config: COVERAGE_PROCESS_START, set by `assets/scripts/build_browser_map.py`) so that the lines the process executes are saved when it ends, and
  2. records the files the process opens for reading (audit event `open`), appended at once to `<folder>/reads.<pid>.txt` (one repository-relative path per line; the file
     exists from the start of the process, so `build_browser_map.py` knows which processes to wait for, and nothing is lost when a process is killed), so that a change of a data file
     (a recipe, an app features file, a script) can be tied to the tests that read it.
Nothing here changes what the process does. A failure to record is silent on purpose (a recorder must never break a test), and it is found afterwards: `build_browser_map.py`
marks a test file INCOMPLETE when a process that imported a file of the project (`touched.<pid>.txt`) left no coverage data, and the selection always selects an incomplete file.
"""
import os
import sys

_out = os.environ.get("SPARMVET_SELECTION_DIR")
_root = os.environ.get("SPARMVET_SELECTION_ROOT")

if _out and _root:
    _root = os.path.realpath(_root) + os.sep
    _skip = (".git/", ".venv/", "tmpAI/", "tmp/", "node_modules/")
    _seen = set()
    try:
        os.makedirs(_out, exist_ok=True)
        _fd = os.open(os.path.join(_out, f"reads.{os.getpid()}.txt"), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    except OSError:
        _fd = None

    _touched = []

    def _hook(event, args):
        if event != "open" or _fd is None:
            return
        path, mode = args[0], args[1]
        if not isinstance(path, str):
            return
        if mode and ("w" in str(mode) or "a" in str(mode) or "+" in str(mode)):
            return
        path = os.path.normpath(path if path.startswith("/") else os.path.abspath(path))
        if not path.startswith(_root):
            return
        if path.endswith((".py", ".pyc", ".so")):
            # The first read of a source file of the project (an import, or the script itself) is written down (`touched.<pid>.txt`). A process that never does it ran
            # no source of the project, so coverage had nothing to save: when it is also ended without saving (os._exit, SIGKILL) it is not a loss. A process that
            # touched the project and left no coverage data IS one, and `build_browser_map.py` marks the test file incomplete.
            if not _touched:
                _touched.append(True)
                try:
                    open(os.path.join(_out, f"touched.{os.getpid()}.txt"), "w", encoding="utf-8").close()
                except OSError:
                    pass
            return
        rel = path[len(_root):]
        if rel.startswith(_skip) or "/__pycache__/" in rel or rel in _seen:
            return
        _seen.add(rel)
        try:
            os.write(_fd, (rel + "\n").encode("utf-8", "surrogateescape"))
        except OSError:
            pass

    sys.addaudithook(_hook)
    try:
        import coverage
        coverage.process_startup()
    except Exception:
        pass
