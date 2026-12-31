#!/usr/bin/env python3
# @deps
# provides: script:build_browser_map
# consumes: assets/scripts/list_browser_tests.py, assets/scripts/selection_hook/sitecustomize.py, assets/scripts/selection_hook/page_coverage.py, assets/scripts/selection_page.py, the `coverage` package
# consumed_by: assets/scripts/select_browser_tests.py (reads the map this script writes), .claude/rules/rules_verification_testing.md (section 8), .claude/rules/rules_toolchain.md
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""build_browser_map.py - the NIGHTLY browser run, and the map it records: which source files each browser test file ran (ledger D-0798).

It runs every browser test file (the list of `list_browser_tests.py`) in a process of its own, one after the other, under the `qa` app features, and records for each file
  - the lines of every project source file that the test process and the app process it started (`shiny run`, a subprocess) EXECUTED (Python `coverage`, started in
    every interpreter by `assets/scripts/selection_hook/sitecustomize.py` through COVERAGE_PROCESS_START), and
  - for each page script of `app/src/www/`, the functions the browser ran (the pytest plugin `selection_hook/page_coverage.py`; ledger D-1937), and
  - the non-Python files (recipes, app features, deployment, scripts, scripts' data) that those processes OPENED for reading (an audit hook of the same hook file).
While it runs, the map is written after each file to `browser_map.unfinished.json` beside it (marked unfinished) and renamed at the end, so that a stopped run keeps
what finished and the older map stays.
The result is one JSON map: `tmpAI/test_selection/browser_map.json` in the main checkout (git-ignored scratch; a generated file, never edited, never a record). The
map holds the commit it was made at. `select_browser_tests.py` reads it to say which browser test files a change can affect.

The run is also the nightly full browser run: it prints each file's result, lists the files that failed on standard output at the end, and exits with 1 when any failed
(a failure found at night stops new merges until it is fixed, D-0798). A failed file keeps its record but is marked, and the selection always selects a marked file.

Run it on `dev`, in a clean checkout, when nothing else heavy runs (`.claude/workflows/eve-test-env.md`: at most one heavy task on the machine; check `cat /proc/loadavg`):
  ./.venv/bin/python assets/scripts/build_browser_map.py
  ./.venv/bin/python assets/scripts/build_browser_map.py --files app/tests/test_shiny_smoke.py --map tmpAI/test_selection/one_file_map.json   # one file, a partial map
The `coverage` package must be installed in the interpreter that runs this script (a test extra of pyproject.toml): `uv pip install -e ".[test]"`. It slows the run down
(measured: see `.claude/rules/rules_verification_testing.md` section 8). A dirty checkout is refused (the map would hold lines of no commit); `--allow-dirty` overrides.
"""
import argparse
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MAP_FORMAT = 1
HERE = Path(__file__).resolve().parent
HOOK_DIR = HERE / "selection_hook"
INCLUDE = ("app", "libs", "assets", "scripts")
FILE_TIMEOUT = 3600.0       # seconds one test file may take; the longest seen took about 2000


def _load_page():
    spec = importlib.util.spec_from_file_location("selection_page", HERE / "selection_page.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_lbt():
    spec = importlib.util.spec_from_file_location("list_browser_tests", HERE / "list_browser_tests.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["list_browser_tests"] = module
    spec.loader.exec_module(module)
    return module


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def main_checkout(root: Path) -> Path:
    """The main checkout of the repository the folder belongs to (a git worktree shares its `.git` with it): where the one map lives."""
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent


def default_map_path(root: Path) -> Path:
    return main_checkout(root) / "tmpAI" / "test_selection" / "browser_map.json"


def ranges(lines) -> List[List[int]]:
    """A sorted set of line numbers as [[first, last], ...]: the map stays small."""
    out: List[List[int]] = []
    for n in sorted(lines):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


def write_rcfile(path: Path, root: Path, data_file: Path) -> None:
    include = "\n".join(f"    {root}/{p}/*" for p in INCLUDE)
    path.write_text(
        "[run]\nparallel = True\nsigterm = True\nbranch = False\n"
        f"data_file = {data_file}\ninclude =\n{include}\nomit =\n    */site-packages/*\n    {root}/.venv/*\n    */__pycache__/*\n",
        encoding="utf-8")


def read_coverage(folder: Path, root: Path) -> Dict[str, List[List[int]]]:
    """Every `.coverage.*` file of a folder (one per process: the test process and the app it started) merged into {relative path: line ranges}."""
    import coverage
    merged: Dict[str, set] = {}
    prefix = str(root) + os.sep
    for data_path in sorted(folder.glob(".coverage.*")):
        data = coverage.CoverageData(basename=str(data_path), suffix=False)
        data.read()
        for name in data.measured_files():
            if not name.startswith(prefix):
                continue
            merged.setdefault(name[len(prefix):], set()).update(data.lines(name) or ())
    return {name: ranges(lines) for name, lines in sorted(merged.items()) if lines}


def read_reads(folder: Path) -> List[str]:
    found = set()
    for path in sorted(folder.glob("reads.*.txt")):
        try:
            found.update(line for line in path.read_text(encoding="utf-8", errors="surrogateescape").splitlines() if line)
        except OSError:
            continue
    return sorted(found)


def read_page_record(folder: Path, root: Path, page) -> Tuple[Optional[Dict[str, list]], Dict[str, list]]:
    """(functions each page script ran, every function of it) from the `js.<pid>.json` files of `page_coverage.py`, as line ranges. The first is None (not recorded)
    when no page was recorded, no page script was seen, or a record may be short or cannot be read."""
    ran: Dict[str, set] = {}
    known: Dict[str, set] = {}
    pages, problems = 0, []
    for path in sorted(folder.glob("js.*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append(f"{path.name} cannot be read")
            continue
        pages += data["pages"]
        problems += data["problems"]
        for key, into in (("ran", ran), ("all", known)):
            for script, spans in data[key].items():
                if page.is_page_script(script) and (root / script).is_file():
                    source = (root / script).read_bytes().decode("utf-8")
                    into.setdefault(script, set()).update(map(tuple, page.function_lines(source, spans)))
                else:
                    problems.append(f"{script} is not a page script of this checkout")
    as_lists = lambda found: {name: [list(x) for x in sorted(spans)] for name, spans in sorted(found.items())}
    if problems:
        print(f"  page record not used ({'; '.join(sorted(set(problems)))})", file=sys.stderr)
    return (None if problems or not pages else as_lists(ran)), as_lists(known)


def process_tree(pid: int) -> List[int]:
    """The process, its descendants, and every process of the session it started (Linux, /proc)."""
    parents: Dict[int, Tuple[int, int]] = {}
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[1].split()
        except OSError:
            continue
        if fields[0] != "Z":
            parents[int(stat.parent.name)] = (int(fields[1]), int(fields[3]))        # (parent, session)
    found = {p for p, (_, session) in parents.items() if session == pid} | {pid}
    while True:
        more = {p for p, (parent, _) in parents.items() if parent in found} - found
        if not more:
            return sorted(found)
        found |= more


def end_tree(proc: subprocess.Popen) -> None:
    """End a test run and the processes it started, and no other: the list is taken while they still have their parents, then SIGKILL."""
    pids = process_tree(proc.pid)
    for p in pids:
        try:
            os.kill(p, signal.SIGKILL)
        except OSError:
            pass
    proc.wait()


def recorded_pids(folder: Path) -> List[int]:
    """The processes that started a recording (the hook creates `reads.<pid>.txt` at start)."""
    return sorted(int(p.name.split(".")[1]) for p in folder.glob("reads.*.txt") if p.name.split(".")[1].isdigit())


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:                                        # a zombie (ended, not yet collected by its parent) is not running
        return Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split(")")[-1].split()[0] != "Z"
    except OSError:
        return True


def wait_for_processes(pids: List[int], seconds: float = 90.0) -> List[int]:
    """Wait until the recorded processes have ended: the app is told to stop by the test fixture AFTER pytest has returned its result, and coverage saves its data only
    when the process ends (found 2026-11-29: reading too early lost the whole app side). Returns the pids still alive after `seconds` (they get SIGTERM first, then the wait goes on)."""
    deadline = time.time() + seconds
    termed = False
    while time.time() < deadline:
        left = [p for p in pids if alive(p)]
        if not left:
            return []
        if not termed and time.time() > deadline - seconds / 2:
            for p in left:
                try:
                    os.kill(p, signal.SIGTERM)
                except OSError:
                    pass
            termed = True
        time.sleep(0.5)
    return [p for p in pids if alive(p)]


def incomplete_reason(folder: Path, pids: List[int], still_alive: List[int]) -> Optional[str]:
    """Why the record of a test file may be short, or None: a process that did not end, or one that left no coverage data."""
    if not pids:
        return "no process recorded anything (the hook did not run)"
    if still_alive:
        return f"process(es) {still_alive} did not end, their coverage data is not saved"
    have = {int(p.name.split(".pid")[1].split(".")[0]) for p in folder.glob(".coverage.*") if ".pid" in p.name}
    # a process that never imported a file of the project (the hook writes `touched.<pid>.txt` at the first one) ran no source to measure: killed early (os._exit,
    # SIGKILL) it saves no file, and that is not a loss (found 2026-12-15: launchers and probes of a test run, 6 to 27 per file, marked three files incomplete)
    touched = {int(p.name.split(".")[1]) for p in folder.glob("touched.*.txt") if p.name.split(".")[1].isdigit()}
    missing = [p for p in pids if p not in have and p in touched]
    return f"process(es) {missing} left no coverage data" if missing else None


def summary_problem(log_text: str) -> Optional[str]:
    """Why a pytest run that exited 0 may still have a SHORT record, read from its last summary line (`5 passed, 1 skipped in 3.2s`): a test that was skipped, expected to
    fail, deselected or not collected did not run its code, so the lines recorded for the file lack what it would have run (found by the review of 2026-11-29: exit 0 was taken for clean).
    None when every test passed (an unexpected pass is not short and is not listed)."""
    summary = ""
    for line in log_text.splitlines():
        if re.search(r"\d+ (passed|failed|skipped|xfailed|xpassed|deselected|error|errors)\b", line) and re.search(r" in [\d.]+s", line):
            summary = line
    if not summary:
        return "no pytest summary line was found in the log"
    counts = {kind: int(n) for n, kind in re.findall(r"(\d+) (passed|failed|skipped|xfailed|xpassed|deselected|errors?)\b", summary)}
    short = {k: v for k, v in counts.items() if k in ("skipped", "xfailed", "deselected", "failed", "error", "errors") and v}
    if not counts.get("passed"):
        short["passed"] = 0
    return "pytest reported " + ", ".join(f"{v} {k}" for k, v in short.items()) if short else None


def run_one(root: Path, test_file: str, work: Path, app_features: str, extra: List[str], file_timeout: float = FILE_TIMEOUT) -> dict:
    folder = work / test_file.replace("/", "__")
    if folder.exists():
        for old in folder.iterdir():
            old.unlink()
    folder.mkdir(parents=True, exist_ok=True)
    rc = folder / "coverage.rc"
    write_rcfile(rc, root, folder / ".coverage")
    inherited = os.environ.get("PYTHONPATH")
    env = {**os.environ,
           "SPARMVET_APP_FEATURES": app_features,
           "COVERAGE_PROCESS_START": str(rc),
           "SPARMVET_SELECTION_DIR": str(folder),
           "SPARMVET_SELECTION_ROOT": str(root),
           "PYTHONPATH": str(HOOK_DIR) + (os.pathsep + inherited if inherited else "")}
    started = time.time()
    with open(folder / "pytest.log", "w", encoding="utf-8") as log:
        # a session of its own: the run and everything it starts can be found and ended, and nothing else
        proc = subprocess.Popen([sys.executable, "-m", "pytest", test_file, "-q", "-p", "no:cacheprovider", "-p", "page_coverage", *extra],
                                cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        over = False
        try:
            proc.wait(timeout=file_timeout)
        except subprocess.TimeoutExpired:
            over = True
            end_tree(proc)
        except BaseException:                   # the map run is stopped: its test run must not live on
            end_tree(proc)
            raise
    seconds = round(time.time() - started, 1)
    pids = recorded_pids(folder)
    still = wait_for_processes(pids)
    problem = incomplete_reason(folder, pids, still)
    if problem is None and proc.returncode == 0:
        problem = summary_problem((folder / "pytest.log").read_text(encoding="utf-8", errors="replace"))
    status = "passed" if proc.returncode == 0 else f"exit {proc.returncode}"
    if problem:
        status = f"incomplete: {problem}" + ("" if proc.returncode == 0 else f" ({status})")
    js, js_functions = read_page_record(folder, root, _load_page())
    try:
        files = read_coverage(folder, root)
    except Exception as e:                      # a killed process may leave a half-written data file
        files, status = {}, f"incomplete: the coverage data cannot be read ({type(e).__name__}) ({status})"
    if over:
        status, js = f"failed: over the time limit of {file_timeout:.0f} s, ended", None
    return {"status": status, "exit": 124 if over else proc.returncode, "seconds": seconds, "files": files, "reads": read_reads(folder),
            "js": js, "js_functions": js_functions}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=".", help="the checkout to run in (default: the current folder)")
    parser.add_argument("--map", help="where to write the map (default: tmpAI/test_selection/browser_map.json of the main checkout)")
    parser.add_argument("--work-dir", help="where the raw records and the pytest logs go (default: tmpAI/test_selection/runs/<utc date and time> next to the map)")
    parser.add_argument("--files", nargs="+", help="only these browser test files (a PARTIAL map: the others are then 'not in the map' and always selected)")
    parser.add_argument("--app-features", default="qa", help="SPARMVET_APP_FEATURES of the run (default: qa, as the browser tests require)")
    parser.add_argument("--allow-dirty", action="store_true", help="make the map from a checkout with uncommitted changes (it then holds the lines of no commit: not for the nightly)")
    parser.add_argument("--pytest-arg", action="append", default=[], help="an extra argument for every pytest run (repeat it)")
    parser.add_argument("--file-timeout", type=float, default=FILE_TIMEOUT, help=f"seconds one test file may take; then it is ended and counted as failed (default {FILE_TIMEOUT:.0f})")
    args = parser.parse_args(argv)

    root = Path(args.project_root).resolve()
    try:
        import coverage  # noqa: F401
    except ImportError:
        print("The package `coverage` is not installed in this interpreter. Install the test extras: uv pip install -e \".[test]\"", file=sys.stderr)
        return 2
    dirty = git(root, "status", "--porcelain", "--untracked-files=no")
    if dirty and not args.allow_dirty:
        print("The checkout has uncommitted changes; the map would hold the lines of no commit. Commit them, or pass --allow-dirty.\n" + dirty, file=sys.stderr)
        return 2
    lbt = _load_lbt()
    browser, _ = lbt.classify(root)
    wanted = sorted(str(p) for p in browser)
    if args.files:
        unknown = [f for f in args.files if f not in wanted]
        if unknown:
            print(f"Not browser test files of this project: {unknown}", file=sys.stderr)
            return 2
        wanted = sorted(args.files)
    map_path = Path(args.map) if args.map else default_map_path(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    work = Path(args.work_dir) if args.work_dir else map_path.parent / "runs" / stamp
    work.mkdir(parents=True, exist_ok=True)

    tests: Dict[str, dict] = {}
    failed: List[str] = []
    incomplete: List[str] = []
    began = time.time()
    js_functions: Dict[str, set] = {}
    commit = git(root, "rev-parse", "HEAD")
    map_path.parent.mkdir(parents=True, exist_ok=True)
    unfinished_path = map_path.with_suffix(".unfinished.json")       # the older map stays in use until this run has finished

    def write_map(unfinished: bool) -> None:
        result = {"format": MAP_FORMAT, "commit": commit, "dirty": bool(dirty), "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "unfinished": unfinished, "partial": bool(args.files), "app_features": args.app_features, "total_seconds": round(time.time() - began, 1), "tests": tests,
                  "js_functions": {name: [list(x) for x in sorted(spans)] for name, spans in sorted(js_functions.items())}}
        tmp = map_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
        tmp.replace(unfinished_path)

    def stop(*_):
        raise SystemExit("the map run was stopped; what finished is in the .unfinished.json beside the map")
    previous = signal.signal(signal.SIGTERM, stop)
    try:
        write_map(True)
        for i, test_file in enumerate(wanted, 1):
            record = run_one(root, test_file, work, args.app_features, args.pytest_arg, args.file_timeout)
            for script, spans in record.pop("js_functions").items():
                js_functions.setdefault(script, set()).update(map(tuple, spans))
            tests[test_file] = record
            write_map(True)
            print(f"[{i}/{len(wanted)}] {test_file}: {record['status']} in {record['seconds']} s, {len(record['files'])} source files, {len(record['reads'])} data files read",
                  file=sys.stderr, flush=True)
            if record["exit"] != 0:
                failed.append(test_file)
            elif record["status"] != "passed":
                incomplete.append(f"{test_file}: {record['status']}")
        write_map(False)
        unfinished_path.replace(map_path)
    finally:
        signal.signal(signal.SIGTERM, previous)
    print(f"map written: {map_path} (commit {commit[:8]}, {len(tests)} files, {round(time.time() - began, 1)} s); logs: {work}", file=sys.stderr)
    for f in failed:
        print(f"FAILED {f}")
    for f in incomplete:
        print(f"INCOMPLETE (passed, but the record may be short; always selected) {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
