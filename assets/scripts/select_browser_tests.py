#!/usr/bin/env python3
# @deps
# provides: script:select_browser_tests
# consumes: assets/scripts/selection_page.py, assets/scripts/list_browser_tests.py (the list of browser files), the map written by assets/scripts/build_browser_map.py, git
# consumed_by: .claude/rules/rules_verification_testing.md (section 8), .claude/rules/rules_toolchain.md, .claude/workflows/agent_dispatch_howto.md, app/tests/test_select_browser_tests.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""select_browser_tests.py - which browser test files a change can affect (ledger D-0798; what runs before a merge: `.claude/rules/rules_verification_testing.md` section 8).

  ./.venv/bin/python assets/scripts/select_browser_tests.py --affected-by dev..HEAD            # the files to run, one per line (stdout); the reasons go to stderr
  PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest $(./.venv/bin/python assets/scripts/select_browser_tests.py --affected-by dev..HEAD 2>/dev/null) -q

Run it in the checkout that holds HEAD of the range (a branch's worktree, or `dev`). `--affected-by BASE` alone compares BASE with the working tree
(uncommitted changes and new files count too).

THE METHOD. A coverage MAP is made by the nightly run on `dev` (`build_browser_map.py`): for every browser test file, the lines of each source file that the test process and
the app process it started executed, and the data files they opened. The selection takes the OLD side of the diff (the map's coordinates) and asks, for each changed file:
  - a Python file the map knows, changed in lines the map can place: the tests that executed the changed function (a function body, or the signature of an undecorated
    function); a changed module-level constant, the tests that executed a function whose body names it (`git grep -w` at BASE; a name used at module level, an `import ... as`,
    or named nowhere else gives every test that ran the file); a NEW undecorated function, plain constant or import selects nothing (it does nothing until a changed line uses it,
    and that line is its own change); any other change at module level, in a class body, at a decorator, or a deleted file selects every test that ran the file. A change that
    leaves the syntax tree unchanged (comments, blank lines, formatting) selects nothing. A file that has also changed since the map was made is placed at file level, because
    its line numbers are not the map's. A change that lies wholly inside module, class or function docstrings (the tree without them is the same) selects nothing, like a
    comment change, unless code in the same folder or below reads docstrings at run time (`__doc__`, `getdoc`, `cleandoc`: help text built from them): then it is placed as code. A change
    of code and a docstring together is placed as before. What happens at import time (a name error, a registration) is the smoke set's and the headless suite's to catch.
  - a Python file the map does not know (a new file, or one no browser test ran): the tests that ran a file in the same folder (a file under a `tests` folder that no browser test ran cannot affect one).
  - a data file (recipe, app features, deployment, an asset): the tests that opened it, and the tests that opened a file that names it, and the tests whose source names it; when nothing
    is known about it, the WHOLE list. Documents (docs, .claude, README, .qmd, ...) affect no browser test and select nothing.
Conservative rules, in this order, all written here and tested:
  1. No map, a map of a run that did not finish, a map made from a dirty checkout, a map of another format, a map older than --max-age-days, a map whose commit is not an ancestor of BASE: the WHOLE list, with a warning.
  2. A browser test file that changed, and a browser test file that is not in the map, or was not clean in the map run (it failed there: its record may be short): selected.
  3. The WHOLE list for: `app/tests/conftest.py`, `app/tests/subprocess_env.py`, and a change of `app/src/ui.py`, `app/src/server.py` or `app/src/bootloader.py` outside a
     function body (the core of the app that every browser test runs). A change inside a function body of those three files is placed by the map.
  Page files, the style sheet and pyproject.toml (ledger D-1937; `selection_page.py`):
     - a script of `app/src/www/`: each changed place is put in the smallest page function that holds it, and the tests that ran that function (recorded by the map run) are
       selected, with every test file whose page record is missing. The WHOLE list when the place is in no function, no test ran the function, the map has no record of the
       script, the script changed since the map was made, is new or deleted; and for every other file of the web folder (vendored files too).
     - `config/ui/theme.css`: only paint changes (colours, outline, shadow, corner radius) select the browser tests that read style or geometry; anything else (a rule or
       declaration that can hide, move, resize or cover, a changed selector, a file that cannot be read) the WHOLE list. Comments and spacing only: nothing.
     - `pyproject.toml`: only descriptive keys of [project], [tool.ruff] or comments select nothing; every other change the WHOLE list.
  4. The SMOKE set, always (SMOKE below, with the reason of each).
When in doubt the script selects more, never less. It cannot see what no browser test ran; the nightly full run on `dev` is the backstop (D-0798).
Exit status: 0 (the list is printed), 2 (bad arguments or a range git cannot read).
"""
import argparse
import ast
import functools
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

HERE = Path(__file__).resolve().parent
MAP_FORMAT = 1
MAX_AGE_DAYS_DEFAULT = 7

# The files that every run of the app starts with: a change is placed by the map only inside a function body (rule 3).
CORE_APP_FILES = ("app/src/ui.py", "app/src/server.py", "app/src/bootloader.py")
# A change of these selects the whole list (rule 3).
WHOLE_LIST_FILES = ("app/tests/conftest.py", "app/tests/subprocess_env.py")
PAGE_PREFIX = "app/src/www/"
STYLE_SHEET = "config/ui/theme.css"
# Always run (rule 4), with the reason of each.
SMOKE: Dict[str, str] = {
    "app/tests/test_shiny_smoke.py": "the app starts, HOME renders, the filter form and the data preview work (named by Eve, D-0798)",
    "app/tests/test_every_app_features_starts.py": "every shipped app features file starts the app and renders HOME (named by Eve, D-0798)",
    "app/tests/test_demo_walk_audit.py": "the demo recipe walked in Audit mode from opening to export (named by Eve, D-0798)",
    "app/tests/test_export_download.py": "a real export download: the one file that reads the whole path from data to the bundle the user keeps (proposed)",
    "app/tests/test_opening_browser.py": "the opening of a recipe (build of every table, a proof draw of every plot) in the real app (proposed)",
}
# Cannot affect a browser test: nothing is selected for them.
IGNORED_PREFIXES = (".claude/", "docs/", "FOR_EVE/", "tmpAI/", "tmp/", ".github/")
ROOT_IGNORED = {"LICENSE", "Makefile", ".gitignore", "SPARMVET_VIZ.code-workspace", "DEPLOYMENT_CHECKLIST.md", "ruff.toml", "manifest.json", "CLAUDE.md"}   # files of the root only
IGNORED_SUFFIXES = (".qmd",)


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


page = _load("selection_page")


class GitError(Exception):
    pass


def git(root: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    if check and done.returncode != 0:
        raise GitError(done.stderr.strip() or f"git {' '.join(args)} failed")
    return done.stdout


def default_map_path(root: Path) -> Path:
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip())
    return common.parent / "tmpAI" / "test_selection" / "browser_map.json"


# ---------------------------------------------------------------- the change

def changed_files(root: Path, base: str, head: Optional[str]) -> List[Tuple[str, str]]:
    """[(status, path)] of the change from `base` to `head`; `head` None means the working tree (tracked changes and untracked files). Status: A, M or D (renames are a D and an A)."""
    args = ["diff", "--name-status", "--no-renames", "-z", base] + ([head] if head else [])
    parts = git(root, *args).split("\0")
    found = [(parts[i], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]
    if head is None:
        untracked = [p for p in git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0") if p]
        found += [("A", p) for p in untracked]
    return sorted((s[0], p) for s, p in found)


def hunks(root: Path, base: str, head: Optional[str], path: str) -> List[Tuple[int, int, int, int, int]]:
    """The changed places of a file as (old first, old last, new first, new count, old count). A pure insertion (old count 0) after old line n has no old lines: it is
    reported as the lines n and n+1 (its two neighbours)."""
    args = ["diff", "-U0", "--no-renames", base] + ([head] if head else []) + ["--", path]
    out: List[Tuple[int, int, int, int, int]] = []
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", git(root, *args), re.M):
        start, count = int(m.group(1)), int(m.group(2)) if m.group(2) is not None else 1
        new_start, new_count = int(m.group(3)), int(m.group(4)) if m.group(4) is not None else 1
        out.append((start, start + count - 1, new_start, new_count, count) if count > 0 else (start, start + 1, new_start, new_count, 0))
    return out


@functools.lru_cache(maxsize=None)
def working_text(root: str, path: str, limit: int = 2_000_000) -> Optional[str]:
    """A file of the working tree as text, or None (missing, too large, not text); cached for the run of the script (`select` empties the cache first)."""
    try:
        full = Path(root) / path
        return full.read_text(encoding="utf-8") if full.stat().st_size <= limit else None
    except (OSError, UnicodeDecodeError):
        return None


def file_at(root: Path, ref: Optional[str], path: str, limit: int = 2_000_000) -> Optional[str]:
    try:
        if ref is None:
            return working_text(str(root), path, limit)
        return git(root, "show", f"{ref}:{path}")
    except (OSError, UnicodeDecodeError, GitError):
        return None


def same_syntax(old: Optional[str], new: Optional[str]) -> bool:
    """True when both parse and have the same syntax tree: only comments, blank lines or layout changed (a docstring is part of the tree, so a changed docstring is a change)."""
    if old is None or new is None:
        return False
    try:
        return ast.dump(ast.parse(old)) == ast.dump(ast.parse(new))
    except SyntaxError:
        return False


def _without_docstrings(source: str) -> Optional[str]:
    """The syntax tree of a file as text with the module, class and function docstrings removed (None when it does not parse)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                node.body = node.body[1:] or [ast.Pass()]
    return ast.dump(tree)


def only_docstrings_changed(old: Optional[str], new: Optional[str]) -> bool:
    """True when both parse and differ only in module, class or function docstrings (the code, with the docstrings removed, is the same tree)."""
    if old is None or new is None:
        return False
    a, b = _without_docstrings(old), _without_docstrings(new)
    return a is not None and a == b


DOC_READERS = r"__doc__|getdoc|cleandoc"


def docstrings_are_read(root: Path, base: str, path: str) -> bool:
    """True when code in the folder of `path` (or below) reads docstrings at run time (`__doc__`, `inspect.getdoc`, `cleandoc`): a docstring there may be help text, so a
    change to it is code. A git failure counts as True (when in doubt, select more)."""
    folder = str(PurePosixPath(path).parent)
    done = subprocess.run(["git", "-C", str(root), "grep", "-l", "-E", DOC_READERS, base, "--", folder + "/"], capture_output=True, text=True, encoding="utf-8")
    if done.returncode == 1 and not done.stderr.strip():
        return False                # no match
    return True                     # a match, or an error


class Func(NamedTuple):
    start: int           # the `def` line
    body: int            # first line of the body
    end: int             # last line
    decorated: bool


def functions(source: str) -> Optional[List[Func]]:
    """Every function and method of a file (None when the file does not parse)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    return [Func(n.lineno, n.body[0].lineno, n.end_lineno, bool(n.decorator_list)) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.body]


def function_of(funcs: List[Func], first: int, last: int) -> Optional[Func]:
    """The innermost function that holds ALL the changed lines from its `def` line to its end, when the change is in its body, or in its signature and it has no decorator.
    A decorator registers at import, so a change at a decorated function's signature is not placed here. None: module level, a class body, a decorator, or across functions."""
    inside = [f for f in funcs if f.start <= first and last <= f.end]
    if not inside:
        return None
    f = max(inside, key=lambda x: x.start)
    return f if first >= f.body or not f.decorated else None


def top_statements(source: str, first: int, last: int) -> Optional[List[ast.stmt]]:
    """The module-level statements that touch the lines first..last (None when the file does not parse)."""
    try:
        return [n for n in ast.parse(source).body if n.end_lineno >= first and n.lineno <= last]
    except SyntaxError:
        return None


def assigned_names(stmts: List[ast.stmt]) -> Optional[Set[str]]:
    """The names a run of plain module-level assignments binds, or None when a statement is anything else (a call at module level, a class, a loop, an item assignment...)."""
    names: Set[str] = set()
    for n in stmts:
        if not isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            return None
        targets = n.targets if isinstance(n, ast.Assign) else [n.target]
        for t in targets:
            for sub in ast.walk(t):
                if isinstance(sub, (ast.Attribute, ast.Subscript, ast.Starred)):
                    return None
            names.update(sub.id for sub in ast.walk(t) if isinstance(sub, ast.Name))
        if n.value is not None and any(isinstance(x, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr)) for x in ast.walk(n.value)):
            return None
    return names or None


def inert_new_definitions(new_source: str, first: int, count: int) -> bool:
    """True when the inserted lines (new file lines first .. first+count-1) are only whole module-level statements that do nothing until a CHANGED line uses them: undecorated
    functions, plain assignments of constants (no call), and absolute or relative imports of named things. Their names must be bound once in the new file (else a new binding
    shadows an old one). A decorated function registers at import, a class or a method can override, a call has effects: none of those are inert."""
    try:
        tree = ast.parse(new_source)
    except SyntaxError:
        return False
    last = first + count - 1
    touched = [n for n in tree.body if n.end_lineno >= first and n.lineno <= last]
    if not touched:
        return False        # the lines are blank or comments between statements
    bound: Dict[str, int] = {}
    for n in tree.body:         # every name a module-level statement binds (over-counted on purpose: a clash only makes the answer "not inert")
        names = [n.name] if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else []
        for sub in ast.walk(n):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                names.append(sub.id)
            elif isinstance(sub, (ast.Import, ast.ImportFrom)):
                names += [(al.asname or al.name).split(".")[0] for al in sub.names]
        for name in names:
            bound[name] = bound.get(name, 0) + 1
    for n in touched:
        if n.lineno < first or n.end_lineno > last:
            return False    # the inserted lines are only a part of the statement
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if n.decorator_list or bound.get(n.name, 0) != 1:
                return False
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            if any(al.name == "*" for al in n.names) or any(bound.get((al.asname or al.name).split(".")[0], 0) != 1 for al in n.names):
                return False
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            names = assigned_names([n])
            if not names or any(bound.get(x, 0) != 1 for x in names):
                return False
        else:
            return False
    return True


# ---------------------------------------------------------------- the map

class Map:
    def __init__(self, data: dict):
        self.data = data
        self.tests: Dict[str, dict] = data["tests"]
        self.ran: Dict[str, List[str]] = {}         # source file -> tests that executed any line of it
        for test, rec in self.tests.items():
            for f in rec.get("files", {}):
                self.ran.setdefault(f, []).append(test)
        self.reads: Dict[str, List[str]] = {}       # data file -> tests that opened it
        for test, rec in self.tests.items():
            for f in rec.get("reads", ()):
                self.reads.setdefault(f, []).append(test)

    def ran_lines(self, path: str, first: int, last: int) -> List[str]:
        """Tests that executed any line between `first` and `last` of `path`."""
        out = []
        for test in self.ran.get(path, ()):
            for a, b in self.tests[test]["files"][path]:
                if a <= last and first <= b:
                    out.append(test)
                    break
        return out

    def ran_folder(self, folder: str) -> List[str]:
        return sorted({t for f, ts in self.ran.items() if str(PurePosixPath(f).parent) == folder for t in ts})

    def read_folder(self, folder: str) -> List[str]:
        return sorted({t for f, ts in self.reads.items() if str(PurePosixPath(f).parent) == folder for t in ts})


def map_problem(data: Optional[dict], root: Path, base: str, max_age_days: int, now: Optional[datetime] = None) -> Optional[str]:
    """Why the map cannot be used (rule 1), or None."""
    if data is None:
        return "there is no map"
    if data.get("format") != MAP_FORMAT or "tests" not in data:
        return f"the map has format {data.get('format')!r}, this script reads {MAP_FORMAT}"
    if data.get("unfinished"):
        return "the map is of a run that did not finish"
    if data.get("dirty"):
        return "the map was made from a checkout with uncommitted changes (its lines belong to no commit)"
    created = datetime.fromisoformat(data["created"])
    if (now or datetime.now(timezone.utc)) - created > timedelta(days=max_age_days):
        return f"the map is older than {max_age_days} days (made {data['created']})"
    commit = data.get("commit", "")
    if git(root, "cat-file", "-t", f"{commit}^{{commit}}", check=False).strip() != "commit":
        return f"the map's commit {commit[:8]} is not in this repository"
    if subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, base], capture_output=True).returncode != 0:
        return f"the map's commit {commit[:8]} is not an ancestor of {base} (the map is not of this line of work)"
    return None


# ---------------------------------------------------------------- the selection

class Result:
    def __init__(self, browser: List[str]):
        self.browser = browser
        self.browser_set: Set[str] = set(browser)
        self.reasons: Dict[str, List[str]] = {}
        self.whole: Optional[str] = None
        self.notes: List[str] = []

    def add(self, tests, why: str) -> None:
        for t in tests:
            if t in self.browser_set:
                self.reasons.setdefault(t, []).append(why)

    def everything(self, why: str) -> None:
        if self.whole is None:
            self.whole = why

    def selected(self) -> List[str]:
        return sorted(self.browser) if self.whole else sorted(self.reasons)


def is_ignored(path: str) -> bool:
    name = PurePosixPath(path).name
    return (path.startswith(IGNORED_PREFIXES) or path in ROOT_IGNORED or name == "README.md" or path.endswith(IGNORED_SUFFIXES)
            or (name.endswith(".md") and not path.startswith(("app/", "config/", "assets/", "libs/viz_gallery/"))))


def reference_tests(root: Path, mp: Map, path: str, browser: List[str]) -> List[str]:
    """Tests tied to a data file by NAME: a test that opened a file whose text names it, and a test whose source names it. The base name must have 4 or more characters."""
    name = PurePosixPath(path).name
    if len(name) < 4:
        return []
    found: Set[str] = set()
    for opened, tests in mp.reads.items():
        if opened == path:
            continue
        text = file_at(root, None, opened)
        if text and (path in text or name in text):
            found.update(tests)
    for test in browser:
        text = file_at(root, None, test)
        if text and (path in text or name in text):
            found.add(test)
    return sorted(found)


def select(root: Path, base: str, head: Optional[str], mp: Optional[Map], browser: List[str], changes: List[Tuple[str, str]], drifted: Set[str]) -> Result:
    """The browser files a change can affect, with the reason of each (rules 2, 3 and the method of the module docstring). `mp` is a usable map (rule 1 is the caller's)."""
    working_text.cache_clear()
    res = Result(browser)
    for status, path in changes:
        if status != "D" and path in res.browser_set:
            res.add([path], f"the test file itself changed ({path})")
    if mp is not None:
        for test in browser:
            rec = mp.tests.get(test)
            if rec is None:
                res.add([test], "not in the map (a new browser test, or the map is partial)")
            elif rec.get("status") != "passed":
                res.add([test], f"it was not clean in the map run ({rec.get('status')}): its record may be short")
    for status, path in changes:
        if path in WHOLE_LIST_FILES:
            res.everything(f"{path} changed: it affects every browser test and no map can place it")
            continue
        if path.startswith(PAGE_PREFIX):
            _select_page(root, base, head, mp, res, status, path, drifted)
            continue
        if path == STYLE_SHEET:
            _select_style(root, base, head, res, status, path)
            continue
        if path == "pyproject.toml":
            if status == "M" and page.pyproject_only_text(file_at(root, base, path), file_at(root, head, path)):
                res.notes.append(f"{path}: only descriptive keys, ruff settings or comments changed: nothing selected")
            else:
                res.everything(f"{path} changed in dependencies, test settings, the build or a key this script does not know")
            continue
        if is_ignored(path) or mp is None:
            continue
        if path.endswith(".py"):
            _select_python(root, base, head, mp, res, status, path, drifted)
        else:
            _select_data(root, mp, res, status, path, browser)
    return res


def _select_page(root: Path, base: str, head: Optional[str], mp: Optional[Map], res: Result, status: str, path: str, drifted: Set[str]) -> None:
    def whole(why: str) -> None:
        res.everything(f"{path} changed: {why}")

    if mp is None:
        return whole("there is no usable map")
    if status != "M" or not page.is_page_script(path):
        return whole("only a changed script of the app itself can be placed (not a new, deleted, vendored or other file)")
    if path in drifted:
        return whole("it also changed since the map was made, so its line numbers are not the map's")
    functions_of_script = mp.data.get("js_functions", {}).get(path)
    if not functions_of_script:
        return whole("the map has no record of its functions")
    placed = []
    for first, last, *_ in hunks(root, base, head, path):
        func = page.function_holding(functions_of_script, first, last)
        if func is None:
            return whole(f"old lines {first}-{last} are in no function (top level, or the first or last line of one)")
        tests = [t for t, rec_ in mp.tests.items() if func in ((rec_.get("js") or {}).get(path) or [])]
        if not tests:
            return whole(f"no browser test ran the function of old lines {func[0]}-{func[1]}")
        placed.append((tests, f"{path} old lines {first}-{last}: the tests that ran the page function of lines {func[0]}-{func[1]}"))
    for tests, why in placed:
        res.add(tests, why)
    res.add([t for t in res.browser if (mp.tests.get(t) or {}).get("js") is None], f"{path}: what this test runs in the page is not recorded")


def _select_style(root: Path, base: str, head: Optional[str], res: Result, status: str, path: str) -> None:
    old, new = file_at(root, base, path), file_at(root, head, path) if status == "M" else None
    if old is not None and new is not None:
        before, after = page.css_without_paint(old), page.css_without_paint(new)
        if before is not None and before == after:
            if page.css_bare(old) == page.css_bare(new):
                res.notes.append(f"{path}: only comments or spacing changed: nothing selected")
            else:
                res.add([t for t in res.browser if page.reads_layout(root, t)], f"{path}: only paint changed: the tests that read style or geometry")
            return
    res.everything(f"{path} changed in a way that can hide, move, resize or cover an element (or it cannot be read)")


def _constant_users(root: Path, base: str, mp: Map, drifted: Set[str], path: str, names: Set[str], own: Tuple[int, int]) -> Tuple[Optional[Set[str]], List[str]]:
    """Tests that can USE a changed module-level constant: those that ran a function body (anywhere in the map) in which its name appears (`git grep -w` at BASE, so it also
    finds a string, a `module.NAME`, an `import NAME`'s uses); a use at module level (a comment or a docstring is none), an `import ... as`, and a file that also changed since the map give every test that ran that file.
    None when nothing else names the constant (a lookup by `dir(module)` or `globals()` would not show): the caller then takes every test that ran the file."""
    found: Set[str] = set()
    why: List[str] = []
    named = False
    for name in sorted(names):
        out = git(root, "grep", "-n", "-w", "-I", "-e", name, base, "--", "*.py", check=False)
        for row in out.splitlines():
            parts = row.split(":", 3)
            if len(parts) < 4:
                continue
            _, file, line_no, text = parts
            line_no = int(line_no)
            if file not in mp.ran or (file == path and own[0] <= line_no <= own[1]):
                continue
            named = True
            if file in drifted:
                found.update(mp.ran[file])
                why.append(f"{name} is named in {file}:{line_no}, a file that also changed since the map: every test that ran it")
                continue
            source = file_at(root, base, file)
            funcs = functions(source) if source is not None else None
            func = function_of(funcs, line_no, line_no) if funcs is not None else None
            if func is not None:
                found.update(mp.ran_lines(file, func.body, func.end))
                continue
            stmts = top_statements(source, line_no, line_no) if source is not None else None
            if stmts is not None and not stmts:
                continue        # a comment or a blank line between statements: no code
            if stmts and all((isinstance(n, (ast.Import, ast.ImportFrom)) and not any(al.asname for al in n.names))
                             or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)) for n in stmts):
                continue        # an import only binds the name (its uses are found as names in the functions); a docstring is text
            found.update(mp.ran[file])
            why.append(f"{name} is used at module level in {file}:{line_no}: every test that ran that file")
    return (found if named else None), why


def _select_python(root: Path, base: str, head: Optional[str], mp: Map, res: Result, status: str, path: str, drifted: Set[str]) -> None:
    is_test = "tests" in PurePosixPath(path).parts
    if path not in mp.ran:
        if is_test:
            return                  # a file of a `tests` folder that no browser test ran cannot affect one
        folder = str(PurePosixPath(path).parent)
        found = mp.ran_folder(folder)
        res.add(found, f"{path} is not in the map ({'new' if status == 'A' else 'no browser test ran it'}): the tests that ran a file of {folder}/")
        if not found:
            res.notes.append(f"{path}: no browser test ran it or a file of its folder: nothing selected")
        return
    old = file_at(root, base, path)
    new = file_at(root, head, path) if status != "D" else None
    if status != "D" and same_syntax(old, new):
        res.notes.append(f"{path}: only comments or layout changed: nothing selected")
        return
    if status != "D" and only_docstrings_changed(old, new):
        if not docstrings_are_read(root, base, path):
            res.notes.append(f"{path}: only docstrings changed and no code of its folder reads docstrings: nothing selected")
            return
        res.notes.append(f"{path}: only docstrings changed, but code of its folder reads docstrings (__doc__, getdoc, cleandoc): placed as code")
    funcs = functions(old) if old is not None and status != "D" and path not in drifted else None
    if funcs is None:
        why = "deleted" if status == "D" else ("it also changed since the map was made, so its line numbers are not the map's" if path in drifted else "its old text does not parse")
        res.add(mp.ran[path], f"{path}: {why}: every test that ran the file")
        if path in CORE_APP_FILES:
            res.everything(f"{path} could not be placed (a core file of the app that every browser test runs)")
        return
    for first, last, new_first, new_count, old_count in hunks(root, base, head, path):
        func = function_of(funcs, first, last)
        if func is not None:
            where = "a function body" if first >= func.body else "the signature of an undecorated function"
            res.add(mp.ran_lines(path, func.body, func.end), f"{path} old lines {first}-{last} are in {where} ({func.body}-{func.end}): the tests that ran it")
            continue
        pure_insertion = old_count == 0
        if pure_insertion and new is not None and inert_new_definitions(new, new_first, new_count):
            res.notes.append(f"{path}: new function, constant or import at new lines {new_first}-{new_first + new_count - 1}: inert until a changed line uses it")
            continue
        stmts = top_statements(old, first, last)
        names = assigned_names(stmts) if stmts and not pure_insertion else None
        if names and path not in CORE_APP_FILES:
            users, why = _constant_users(root, base, mp, drifted, path, names, (min(s.lineno for s in stmts), max(s.end_lineno for s in stmts)))
            if users is not None:
                res.add(sorted(users), f"{path} old lines {first}-{last} change the constant(s) {sorted(names)}: the tests that ran a function that names them")
                for w in why:
                    res.notes.append(f"{path}: {w}")
                continue
        if path in CORE_APP_FILES:
            res.everything(f"{path} changed outside a function body (old lines {first}-{last}): every browser test runs it")
        res.add(mp.ran[path], f"{path} old lines {first}-{last} are at module level, in a class body or a decorator: every test that ran the file")


def _select_data(root: Path, mp: Map, res: Result, status: str, path: str, browser: List[str]) -> None:
    tests = set(mp.reads.get(path, ()))
    why = [f"{path} was opened by {len(tests)} test file(s)"] if tests else []
    if status == "A":
        near = mp.read_folder(str(PurePosixPath(path).parent))
        if near:
            tests.update(near)
            why.append("new file: the tests that opened a file of its folder")
    refs = reference_tests(root, mp, path, browser)
    if refs:
        tests.update(refs)
        why.append(f"{len(refs)} test file(s) name it or open a file that names it")
    if tests:
        res.add(sorted(tests), f"{path}: " + "; ".join(why))
    else:
        res.everything(f"{path} is a data file that no browser test is known to open or name: nothing says it cannot matter")


# ---------------------------------------------------------------- the command line

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--affected-by", required=True, metavar="BASE[..HEAD]",
                        help="the change to judge: BASE..HEAD (two git refs), or BASE alone for the working tree against BASE; the checkout must hold HEAD")
    parser.add_argument("--project-root", default=".", help="the checkout (default: the current folder)")
    parser.add_argument("--map", help="the map (default: tmpAI/test_selection/browser_map.json of the main checkout)")
    parser.add_argument("--max-age-days", type=int, default=MAX_AGE_DAYS_DEFAULT, help=f"a map older than this is not used (default {MAX_AGE_DAYS_DEFAULT})")
    parser.add_argument("--no-smoke", action="store_true", help="leave the fixed smoke set out (for reading the reasons only; a merge check never uses it)")
    args = parser.parse_args(argv)

    root = Path(args.project_root).resolve()
    spec = args.affected_by
    base, _, head = spec.partition("..")
    head = head or None
    try:
        git(root, "rev-parse", "--verify", f"{base}^{{commit}}")
        if head:
            git(root, "rev-parse", "--verify", f"{head}^{{commit}}")
            checked_out = git(root, "rev-parse", "HEAD").strip()
            if git(root, "rev-parse", head).strip() != checked_out:
                print(f"warning: the checkout holds {checked_out[:8]}, not {head}: the list of browser files is read from the checkout", file=sys.stderr)
        changes = changed_files(root, base, head)
    except GitError as e:
        print(f"git cannot read the range {spec}: {e}", file=sys.stderr)
        return 2

    browser = sorted(str(p) for p in _load("list_browser_tests").classify(root)[0])
    map_path = Path(args.map) if args.map else default_map_path(root)
    data = None
    if map_path.is_file():
        try:
            data = json.loads(map_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
    problem = map_problem(data, root, base, args.max_age_days)
    mp = None if problem else Map(data)
    drifted: Set[str] = set()
    if mp is not None:
        drifted = {p for p in git(root, "diff", "--name-only", "--no-renames", "-z", data["commit"], base).split("\0") if p}

    res = select(root, base, head, mp, browser, changes, drifted)
    if problem:
        res.everything(f"{problem}: the whole list (build the map: assets/scripts/build_browser_map.py)")
        print(f"WARNING: {problem}. Selecting the WHOLE browser list.", file=sys.stderr)
    chosen = set(res.selected())
    if not args.no_smoke:
        for f, why in SMOKE.items():
            if f in browser:
                res.reasons.setdefault(f, []).append(f"smoke set: {why}")
                chosen.add(f)
            else:
                print(f"warning: the smoke file {f} is not a browser test file of this checkout", file=sys.stderr)
    print("\n".join(sorted(chosen)))
    if res.whole:
        print(f"whole list: {res.whole}", file=sys.stderr)
    for test in sorted(chosen):
        for why in res.reasons.get(test, []) if not res.whole else []:
            print(f"  {test}: {why}", file=sys.stderr)
    for note in res.notes:
        print(f"  note: {note}", file=sys.stderr)
    print(f"selected {len(chosen)} of {len(browser)} browser files for {spec} ({len(changes)} changed files; map: {data['commit'][:8] if mp else 'not used'})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
