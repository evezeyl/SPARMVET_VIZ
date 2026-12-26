#!/usr/bin/env python3
# @deps
# provides: script:list_browser_tests
# consumes: every test_*.py of the project (read with ast, never run)
# consumed_by: .claude/rules/rules_verification_testing.md (section 8), .claude/rules/rules_toolchain.md, app/tests/test_list_browser_tests.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""list_browser_tests.py - the one agreed list of the browser test files of the project.

A browser test starts the app and drives it with Playwright; it is slow and runs one process at a time, so the headless run must leave it out and the browser
run must hold exactly those files. Three builders once guessed the list by hand and their headless totals differed by dozens of tests: this script decides, by
reading every `test_*.py` with `ast` (nothing is imported or run), and prints the same answer to everyone.

A file is a BROWSER file when any of these holds:
  1. a test or a fixture of it asks for the fixture `page`, `shiny_app`, `browser` or `context` (an annotation must name a Playwright or Shiny type: `page: Path` is a
     file). The same word elsewhere asks for nothing: an argument of a plain function, a name given by `parametrize` (not `indirect`), and a name for which the file has a
     fixture of its own that asks for no browser (a stand-in);
  2. it takes a browser inside a function: `import playwright`, `importorskip` or `import_module` of it, or `getfixturevalue` / `usefixtures` of a name of rule 1;
  3. it calls `create_app_fixture`;
  4. one level of helpers: it imports a browser fixture by name (`shiny_app`, `page`, ...) or imports, from another file of the project (a helper such as `browser_view` or `gate_stage`, `conftest`, or another test file),
     a function that takes one of those arguments, or imports such a helper module and calls `module.function(...)` of it.
A string or a comment that only holds the word "page" or "playwright" does not count, and `find_spec("playwright")` only asks whether the library is there.
Every other test file is HEADLESS.

Usage:
  python assets/scripts/list_browser_tests.py                       # the two counts and what decided
  python assets/scripts/list_browser_tests.py --browser             # the browser files, one per line (for `pytest $(...)`)
  python assets/scripts/list_browser_tests.py --headless-ignores    # `--ignore=<file>` for every browser file, on one line (for the headless run)
The files are paths relative to the project root; the counts go to standard error when a list is printed. No path is fixed: `--project-root` (default: the
current folder).
"""
import argparse
import ast
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

BROWSER_ARGS = {"page", "shiny_app", "browser", "context"}
SKIP_DIRS = {".venv", ".git", "node_modules", "__pycache__", ".pytest_cache", "build", "dist", "tmp", "tmpAI", ".claude", "site-packages"}


def _skipped(path: Path, root: Path) -> bool:
    return any(part in SKIP_DIRS or part.endswith(".egg-info") for part in path.relative_to(root).parts[:-1])


def _tree(path: Path) -> Optional[ast.Module]:
    try:
        return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return None


def _is_browser_type(annotation: Optional[ast.expr]) -> bool:
    """No annotation counts (a fixture request); an annotation must name a Playwright or Shiny type: `page: Path` is a file, not a browser page."""
    if annotation is None:
        return True
    text = ast.unparse(annotation)
    return any(word in text for word in ("Page", "Browser", "Context", "ShinyAppProc"))


def _arguments(node) -> List[ast.arg]:
    return node.args.posonlyargs + node.args.args + node.args.kwonlyargs


def _browser_arguments(node) -> Set[str]:
    return {x.arg for x in _arguments(node) if x.arg in BROWSER_ARGS and _is_browser_type(x.annotation)}


def _functions(tree: ast.Module) -> list:
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _browser_functions(tree: ast.Module) -> Set[str]:
    """Names of the functions of a module that take a browser argument: what a file that imports one of them gets."""
    return {node.name for node in _functions(tree) if _browser_arguments(node)}


def _decorator_name(decorator: ast.expr) -> str:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    return target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")


def _parametrized(node) -> Set[str]:
    """The argument names that `parametrize` gives values to: they are values, not fixtures, except those named by `indirect`."""
    given: Set[str] = set()
    for d in node.decorator_list:
        if not (isinstance(d, ast.Call) and _decorator_name(d) == "parametrize" and d.args):
            continue
        first = d.args[0]
        if isinstance(first, ast.Constant):
            names = {n.strip() for n in str(first.value).split(",")}
        else:
            names = {e.value for e in getattr(first, "elts", []) if isinstance(e, ast.Constant)}
        for k in d.keywords:
            if k.arg == "indirect":
                if isinstance(k.value, ast.Constant) and k.value.value:
                    names = set()
                else:
                    names -= {e.value for e in getattr(k.value, "elts", []) if isinstance(e, ast.Constant)}
        given |= names
    return given


def _asked_by_tests(tree: ast.Module) -> Optional[str]:
    """The first browser fixture a test or a fixture of the module asks for, as `name (function)`, or None."""
    functions = _functions(tree)
    fixtures = [n for n in functions if any(_decorator_name(d) == "fixture" for d in n.decorator_list)]
    # a fixture of the file takes the place of the one of the same name outside it; asking for its own name goes outward again
    stand_ins = {n.name for n in fixtures if n.name in BROWSER_ARGS and not _browser_arguments(n)}
    for node in functions:
        if not (node.name.startswith("test") or node in fixtures):
            continue
        asked = _browser_arguments(node) - _parametrized(node)
        asked -= stand_ins - ({node.name} if node in fixtures else set())
        if asked:
            return f"{sorted(asked)[0]} ({node.name})"
    return None


def _takes_a_browser_inside(node: ast.Call, name: Optional[str]) -> Optional[str]:
    """`importorskip("playwright...")`, `import_module("playwright...")`, `getfixturevalue("page")`, `usefixtures("page")`."""
    texts = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    if name in ("importorskip", "import_module") and any(t.split(".")[0] == "playwright" for t in texts):
        return "it imports playwright"
    if name in ("getfixturevalue", "usefixtures"):
        for t in texts:
            if t in BROWSER_ARGS:
                return f"it asks for the fixture {t} by name"
    return None


def _module_file(module: str, level: int, here: Path, root: Path) -> Optional[Path]:
    """The project file a module name stands for: dotted from the root, relative to the importing file, or a sibling file (the tests folder is on the path)."""
    parts = module.split(".") if module else []
    candidates: List[Path] = []
    if level:
        base = here.parent
        for _ in range(level - 1):
            base = base.parent
        candidates.append(base.joinpath(*parts))
    else:
        candidates.append(root.joinpath(*parts))
        candidates.append(here.parent.joinpath(*parts))
    for c in candidates:
        for option in (c.with_suffix(".py"), c / "__init__.py"):
            if parts and option.is_file():
                return option
    return None


class Classifier:
    """Reads files once and decides; `why(path)` is the reason a file is a browser file, or None."""

    def __init__(self, root: Path):
        self.root = root
        self._trees: Dict[Path, Optional[ast.Module]] = {}
        self._funcs: Dict[Path, Set[str]] = {}

    def tree(self, path: Path) -> Optional[ast.Module]:
        if path not in self._trees:
            self._trees[path] = _tree(path)
        return self._trees[path]

    def funcs(self, path: Path) -> Set[str]:
        if path not in self._funcs:
            t = self.tree(path)
            self._funcs[path] = _browser_functions(t) if t else set()
        return self._funcs[path]

    def why(self, path: Path) -> Optional[str]:
        tree = self.tree(path)
        if tree is None:
            return None
        direct = _asked_by_tests(tree)
        if direct:
            return f"it asks for the browser fixture {direct}"
        helper_modules: Dict[str, Path] = {}      # local name -> helper file (`import x as y`, `from pkg import module`)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] == "playwright":
                        return "it imports playwright"
                    target = _module_file(alias.name, 0, path, self.root)
                    if target and target != path:
                        helper_modules[alias.asname or alias.name.split(".")[-1]] = target
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module.split(".")[0] == "playwright":
                    return "it imports playwright"
                source = _module_file(module, node.level, path, self.root)
                for alias in node.names:
                    if source and source != path and alias.name in BROWSER_ARGS:
                        return f"it imports the fixture {alias.name} from {source.name}"
                    if source and source != path and alias.name in self.funcs(source):
                        return f"it imports {alias.name} from {source.name}, which takes a browser argument"
                    sub = _module_file((module + "." if module else "") + alias.name, node.level, path, self.root)
                    if sub and sub != path:
                        helper_modules[alias.asname or alias.name] = sub
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
            if name == "create_app_fixture":
                return "it calls create_app_fixture"
            inside = _takes_a_browser_inside(node, name)
            if inside:
                return inside
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in helper_modules:
                if f.attr in self.funcs(helper_modules[f.value.id]):
                    return f"it calls {f.value.id}.{f.attr}, which takes a browser argument"
        return None


def test_files(root: Path) -> List[Path]:
    return sorted(p for p in root.rglob("test_*.py") if p.is_file() and not _skipped(p, root))


def classify(root: Path) -> Tuple[Dict[Path, str], List[Path]]:
    """`({browser file: reason}, [headless files])`, both relative to `root`, sorted."""
    root = root.resolve()
    c = Classifier(root)
    browser: Dict[Path, str] = {}
    headless: List[Path] = []
    for path in test_files(root):
        reason = c.why(path)
        if reason:
            browser[path.relative_to(root)] = reason
        else:
            headless.append(path.relative_to(root))
    return browser, headless


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=".", help="the project folder to read (default: the current folder)")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--browser", action="store_true", help="print the browser test files, one per line")
    what.add_argument("--headless-ignores", action="store_true", help="print `--ignore=<file>` for every browser file, on one line")
    args = parser.parse_args(argv)
    root = Path(args.project_root)
    if not root.is_dir():
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    browser, headless = classify(root)
    counts = f"{len(browser)} browser files, {len(headless)} headless files ({len(browser) + len(headless)} test files)"
    if args.browser:
        print("\n".join(str(p) for p in browser))
        print(counts, file=sys.stderr)
    elif args.headless_ignores:
        print(" ".join(f"--ignore={p}" for p in browser))
        print(counts, file=sys.stderr)
    else:
        print(counts)
        for p, why in browser.items():
            print(f"  browser: {p}  ({why})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
