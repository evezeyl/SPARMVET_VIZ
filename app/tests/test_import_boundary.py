"""The import boundary of BLUEPRINT and HOME (D-1136; design round 2, section 1.6; slice BP-S1).

BLUEPRINT is built without importing HOME, and HOME imports nothing of BLUEPRINT. Rules, all read with `ast` (also imports inside
a function), none by text search:
1. the BLUEPRINT code (`app/blueprint/` and `libs/blueprint_arch/src`, the old code is retired, BP-S21) imports nothing of `app.modules`, `app.handlers` or `app.src`;
2. `app/shared/` imports nothing of `app.modules`, `app.handlers` or `app.src`;
3. HOME's files import nothing of BLUEPRINT; ALLOWED_HOME_IMPORTS is empty since BP-S21 (an entry that matches no import is stale and fails);
5. (BP-S21) no file of HOME's tree names the retired old screen (`wrangle_studio`, `WrangleStudio`, `blueprint_handlers`): a grep test of the names;
7. no file under `libs/<lib>/tests` (debug scripts included) imports `app`: a library test uses only libraries; a test that needs the app lives in `app/tests`;
4. `libs/utils` imports no other library of the repository; a domain library imports only utils (the `test_lab` exception kept,
   `rules_runtime_environment.md` section 4).
6. (BP-S16b, D-1143, D-1146, D-1152) the Claude helper is off without touching building: the building files of `app/blueprint/` (every file that is not `helper_*.py`)
   import none of the `helper_*` modules, and the packages `anthropic` and `keyring` are imported only where they are used: `anthropic` in `helper_adapters.py`, `keyring` in
   `helper_access.py` (so a deployment or a person that switches the helper off never loads them);
TEST_LAB (design round 4, section 2.3; slice TL0) adds four rules, named T1 to T4 so that they are not mixed with the four above:
T1. `app/testlab/` and `libs/test_lab/` import nothing of `app.modules`, `app.handlers` or `app.src`;
T2. `libs/test_lab` imports only utils of the repository's libraries (rule 4 above, which keeps the named exception unused);
T3. HOME's files import nothing of `test_lab` or `app.testlab`, except the entries of ALLOWED_TESTLAB_IMPORTS, each removed by TL10;
    the composition root may import `app.testlab`; a stale entry fails;
T4. with `test_lab_enabled` off, neither `test_lab` nor `app.testlab` is in `sys.modules` after the app is imported (ADR-071).
Relative imports are resolved against the file's package and judged by the same rules. An import under `if TYPE_CHECKING:` counts
in rules 1 to 3 (the design says no import at all) and is skipped in rule 4 (`rules_runtime_environment.md` section 4: a
TYPE_CHECKING-only import in a library is not a Clear Lines violation).
The checker is a function of a root folder and a configuration, so each rule is shown to fail on a small tree the test builds.

# @deps
# doc: .claude/knowledge/decision_ledger.md (D-1136), .claude/rules/rules_runtime_environment.md (section 4)
# @end_deps
"""
import ast
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[2]

# every folder whose name starts with "." (.git, .claude, .venv, ...) is skipped in the walk below, so none is named here
NOT_WALKED = {"tests", "venv", "worktrees", "tmpAI", "tmp", "archives", "EVE_WORK", "__pycache__",
              "node_modules", "build", "dist", "site-packages"}

# what is BLUEPRINT's code, seen from HOME (rule 3)
BLUEPRINT_MODULES = ("blueprint_arch", "app.blueprint")
# HOME's side that BLUEPRINT's new code and the shared package may not import (rules 1 and 2)
HOME_MODULES = ("app.modules", "app.handlers", "app.src")
NEW_BLUEPRINT_DIRS = ("app/blueprint", "libs/blueprint_arch/src")
SHARED_DIRS = ("app/shared",)
# the composition root wires every user space, so it may import the new BLUEPRINT package: server.py wires its server part, ui.py mounts its screen (BP-S18)
COMPOSITION_ROOT = {"app/src/server.py": ("app.blueprint",), "app/src/ui.py": ("app.blueprint",)}
# libraries a library may import besides utils: the named exception of test_lab
LIBRARY_EXCEPTIONS = {"test_lab": ("id_reconciliation", "ingestion")}

# (HOME file, imported module, the slice that removes it): empty since BP-S21
ALLOWED_HOME_IMPORTS: Tuple[Tuple[str, str, str], ...] = ()


# library test files that still import `app` (found 2026-12-22 by rule 7, NOT decided, each is a task to move or rebuild with libs only); a stale entry fails
ALLOWED_LIBRARY_TEST_APP_IMPORTS: Tuple[str, ...] = (
    "libs/ingestion/tests/test_cut_and_ragged_files.py",
    "libs/transformer/tests/test_check_agrees_with_the_build.py",
    "libs/utils/tests/test_data_folders.py",
    "libs/utils/tests/test_formula_column_exponent.py",
    "libs/utils/tests/test_key_drop.py",
    "libs/utils/tests/test_yaml_readers.py",
    "libs/utils/tests/test_yaml_shortcuts.py",
    "libs/viz_factory/tests/test_missing_values_order.py",
    "libs/viz_gallery/tests/debug_gallery_ui_logic.py",
)


# TEST_LAB (rules T1 to T4)
TESTLAB_DIRS = ("app/testlab", "libs/test_lab/src")
TESTLAB_MODULES = ("test_lab", "app.testlab", "app.modules.test_lab_studio", "app.handlers.test_lab_handlers")
NEW_TESTLAB_APP_DIR = "app/testlab"
TESTLAB_COMPOSITION_ROOT = {"app/src/server.py": ("app.testlab",)}
# (HOME file, imported module, the slice that removes it): the old TEST_LAB code that HOME's tree still imports, from the grep of 2026-12-10
ALLOWED_TESTLAB_IMPORTS: Tuple[Tuple[str, str, str], ...] = (
    ("app/src/server.py", "app.modules.test_lab_studio", "TL10"),
    ("app/src/server.py", "app.handlers.test_lab_handlers", "TL10"),
    ("app/handlers/test_lab_handlers.py", "test_lab", "TL10"),
    ("app/handlers/test_lab_handlers.py", "app.modules.test_lab_studio", "TL10"),
    ("app/modules/test_lab_studio.py", "test_lab", "TL10"),
)


def source_files(root: Path, top: str) -> List[Path]:
    """Every .py file under `root/top` that is not in a folder that is not walked."""
    start = root / top
    found: List[Path] = []
    if not start.is_dir():
        return found
    for folder, dirs, files in os.walk(start):
        dirs[:] = sorted(d for d in dirs if d not in NOT_WALKED and not d.startswith(".") and not d.endswith(".egg-info"))
        found += [Path(folder) / name for name in sorted(files) if name.endswith(".py")]
    return found


def _package_of(relative: str) -> List[str]:
    """The dotted package of a file, from its path under the root: `libs/<lib>/src/` is not part of it."""
    parts = relative.split("/")[:-1]
    if parts[:1] == ["libs"] and len(parts) >= 3 and parts[2] == "src":
        parts = parts[3:]
    return parts


def _type_checking_lines(tree: ast.AST) -> Set[int]:
    """The lines of every statement inside an `if TYPE_CHECKING:` (or `typing.TYPE_CHECKING`) body."""
    lines: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            test = node.test
            name = test.id if isinstance(test, ast.Name) else getattr(test, "attr", None)
            if name == "TYPE_CHECKING":
                for statement in node.body:
                    lines.update(range(statement.lineno, (statement.end_lineno or statement.lineno) + 1))
    return lines


def imported_modules(path: Path, root: Optional[Path] = None, type_checking: bool = True) -> Dict[str, int]:
    """{module name: first line} for every import of the file, at any depth. `from a import b` also gives `a.b`, because `b` may be
    a module. A relative import is resolved against the package of the file (needs `root`). With `type_checking=False` the imports
    under `if TYPE_CHECKING:` are left out."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    skip = set() if type_checking else _type_checking_lines(tree)
    package = _package_of(path.relative_to(root).as_posix()) if root is not None else []
    found: Dict[str, int] = {}
    for node in ast.walk(tree):
        if node.__class__ in (ast.Import, ast.ImportFrom) and node.lineno in skip:
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.setdefault(alias.name, node.lineno)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                if root is None or node.level - 1 > len(package):
                    continue
                base = package[: len(package) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if not module:
                continue
            found.setdefault(module, node.lineno)
            for alias in node.names:
                found.setdefault(f"{module}.{alias.name}", node.lineno)
    return found


def one_per_line(used: Optional[Dict[str, int]], prefixes: Optional[Sequence[str]] = None) -> List[Tuple[str, int]]:
    """One (module, line) per source line, so that `from a import b` is reported once. With `prefixes`, the entry that matches them is kept."""
    best: Dict[int, str] = {}
    for module, line in sorted((used or {}).items(), key=lambda kv: (kv[1], len(kv[0]))):
        if prefixes is not None and not is_in(module, prefixes):
            continue
        best.setdefault(line, module)
    return sorted((m, l) for l, m in best.items())


def is_in(module: str, prefixes: Sequence[str]) -> bool:
    """True when `module` is one of the prefixes or lies under one of them."""
    return any(module == p or module.startswith(p + ".") for p in prefixes)


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _read(root: Path, path: Path, problems: List[str], type_checking: bool = True) -> Optional[Dict[str, int]]:
    try:
        return imported_modules(path, root, type_checking)
    except SyntaxError as error:
        problems.append(f"{_rel(root, path)}: the file cannot be read as Python ({error.msg}, line {error.lineno}), so its imports cannot be checked.")
        return None


def new_code_problems(root: Path, dirs: Sequence[str], rule: str) -> List[str]:
    """Rules 1 and 2: the files under `dirs` import nothing of HOME's side."""
    problems: List[str] = []
    for top in dirs:
        for path in source_files(root, top):
            used = _read(root, path, problems)
            for module, line in one_per_line(used, HOME_MODULES):
                if is_in(module, HOME_MODULES):
                    problems.append(f"{_rel(root, path)}:{line}: imports {module} (rule {rule}). This code must not import HOME's modules, handlers or "
                                    "server; take the value as an argument, or move the piece it needs into a library that both import.")
    return problems


def home_problems(root: Path, allowed: Sequence[Tuple[str, str, str]]) -> List[str]:
    """Rule 3: HOME's files import nothing of BLUEPRINT outside the allow-list; a stale entry fails."""
    return _home_side_problems(root, allowed, BLUEPRINT_MODULES, set(), NEW_BLUEPRINT_DIRS + SHARED_DIRS,
                               COMPOSITION_ROOT, "3", "BLUEPRINT's code")


def home_testlab_problems(root: Path, allowed: Sequence[Tuple[str, str, str]]) -> List[str]:
    """Rule T3: HOME's files import nothing of TEST_LAB outside the allow-list; a stale entry fails."""
    return _home_side_problems(root, allowed, TESTLAB_MODULES, set(), (NEW_TESTLAB_APP_DIR,), TESTLAB_COMPOSITION_ROOT, "T3", "TEST_LAB's code")


def _home_side_problems(root: Path, allowed: Sequence[Tuple[str, str, str]], forbidden: Sequence[str], skipped: Set[str],
                        skipped_dirs: Sequence[str], composition_root: Dict[str, Tuple[str, ...]], rule: str, what: str) -> List[str]:
    problems: List[str] = []
    allowed_pairs = {(f, m) for f, m, _ in allowed}
    matched: Set[Tuple[str, str]] = set()
    for path in source_files(root, "app"):
        relative = _rel(root, path)
        if relative in skipped or any(relative.startswith(d + "/") for d in skipped_dirs):
            continue
        used = _read(root, path, problems)
        for module, line in one_per_line(used, forbidden):
            if not is_in(module, forbidden):
                continue
            if is_in(module, composition_root.get(relative, ())):
                continue
            hit = [pair for pair in allowed_pairs if pair[0] == relative and is_in(module, (pair[1],))]
            if hit:
                matched.update(hit)
                continue
            problems.append(f"{relative}:{line}: HOME imports {module}, which is {what} (rule {rule}). Move what it needs into a library "
                            "(libs/utils) that both import; do not add an entry to the allow-list without the slice that removes it.")
    for file, module, slice_ in sorted(allowed):
        if (file, module) not in matched:
            problems.append(f"{file}: the allow-list names the import of {module} (removed in {slice_}), but the file no longer imports it. "
                            "Remove the entry (stale).")
    return problems


# `wrangle_studio_enabled` is the retired flag that `app/modules/renamed_keys.py` must still name to refuse it, so it is not a name of the screen
OLD_SCREEN_NAMES = re.compile(r"\bwrangle_studio\b(?!_enabled)|\bWrangleStudio\b|\bblueprint_handlers\b")


def old_screen_name_problems(root: Path) -> List[str]:
    """Rule 5: no Python file of HOME's tree (`app/`, outside the tests) names the retired old screen."""
    problems: List[str] = []
    for path in source_files(root, "app"):
        for number, text in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            found = OLD_SCREEN_NAMES.search(text)
            if found:
                problems.append(f"{_rel(root, path)}:{number}: names {found.group(0)} (rule 5). The old BLUEPRINT screen was removed in BP-S21.")
    return problems


# the packages of the Claude helper and the one file that may import each (rule 6)
HELPER_PREFIX = "app.blueprint.helper_"
HELPER_PACKAGES = {"anthropic": "app/blueprint/helper_adapters.py", "keyring": "app/blueprint/helper_access.py"}


def helper_problems(root: Path) -> List[str]:
    """Rule 6: the building files of app/blueprint import no helper module; anthropic and keyring are imported only in their one file."""
    problems: List[str] = []
    for path in source_files(root, "app/blueprint"):
        relative = _rel(root, path)
        if Path(relative).name.startswith("helper_"):
            continue
        used = _read(root, path, problems)
        seen_lines: Set[int] = set()
        for module, line in sorted((used or {}).items(), key=lambda kv: (kv[1], len(kv[0]))):
            if module.startswith(HELPER_PREFIX) and line not in seen_lines:
                seen_lines.add(line)
                problems.append(f"{relative}:{line}: imports {module} (rule 6). The building code must not import the Claude helper: it must work with the helper off.")
    for top in ("app", "libs", "assets", "release", "scripts"):
        for path in source_files(root, top):
            relative = _rel(root, path)
            used = _read(root, path, problems, type_checking=False)
            for package, only in HELPER_PACKAGES.items():
                for module, line in sorted((used or {}).items(), key=lambda kv: kv[1]):
                    if (module == package or module.startswith(package + ".")) and relative != only:
                        problems.append(f"{relative}:{line}: imports {module} (rule 6). {package} is imported only in {only}, so that it is loaded only when it is used.")
                        break
    return problems


def library_problems(root: Path, exceptions: Optional[Dict[str, Tuple[str, ...]]] = None) -> List[str]:
    """Rule 4: utils imports no other library; a domain library imports only utils (and its named exception)."""
    problems: List[str] = []
    libs_dir = root / "libs"
    if not libs_dir.is_dir():
        return problems
    packages: Dict[str, str] = {}
    for lib in sorted(p.name for p in libs_dir.iterdir() if p.is_dir()):
        for pkg in (libs_dir / lib / "src").glob("*"):
            if pkg.is_dir() and not pkg.name.endswith(".egg-info"):
                packages[pkg.name] = lib
    for lib in sorted(set(packages.values())):
        allowed = {lib, "utils", *(LIBRARY_EXCEPTIONS if exceptions is None else exceptions).get(lib, ())}
        for path in source_files(root, f"libs/{lib}/src"):
            used = _read(root, path, problems, type_checking=False)
            for module, line in one_per_line(used):
                owner = packages.get(module.split(".")[0])
                if owner and owner not in allowed:
                    problems.append(f"{_rel(root, path)}:{line}: the library {lib} imports {module} of the library {owner} (rule 4). "
                                    "A library imports only libs/utils" + (" (and its named exception)." if lib in LIBRARY_EXCEPTIONS else "."))
    return problems


def library_test_problems(root: Path, allowed: Sequence[str] = ALLOWED_LIBRARY_TEST_APP_IMPORTS) -> List[str]:
    """Rule 7: no file under `libs/<lib>/tests` imports `app` (any depth, also under TYPE_CHECKING). A library and its tests must run without the app
    (`rules_runtime_environment.md` section 4); a test that needs the app belongs in `app/tests`."""
    problems: List[str] = []
    libs_dir = root / "libs"
    if not libs_dir.is_dir():
        return problems
    hit: Set[str] = set()
    for lib in sorted(p.name for p in libs_dir.iterdir() if p.is_dir()):
        tests = libs_dir / lib / "tests"
        for folder, dirs, files in os.walk(tests):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not d.startswith("."))
            for name in sorted(files):
                if not name.endswith(".py"):
                    continue
                path = Path(folder) / name
                used = _read(root, path, problems)
                for module, line in one_per_line(used, ("app",)):
                    if _rel(root, path) in allowed:
                        hit.add(_rel(root, path))
                        continue
                    problems.append(f"{_rel(root, path)}:{line}: the test of the library {lib} imports {module} (rule 7). "
                                    "A library test uses only libs; if it needs the app, move it to app/tests.")
    for entry in allowed:
        if entry not in hit:
            problems.append(f"{entry}: listed in ALLOWED_LIBRARY_TEST_APP_IMPORTS but imports no app module any more (rule 7); remove the entry.")
    return problems


def all_problems(root: Path, allowed: Sequence[Tuple[str, str, str]] = ALLOWED_HOME_IMPORTS) -> List[str]:
    return (new_code_problems(root, NEW_BLUEPRINT_DIRS, "1") + new_code_problems(root, SHARED_DIRS, "2")
            + home_problems(root, allowed) + old_screen_name_problems(root) + library_problems(root) + library_test_problems(root) + helper_problems(root))


def all_testlab_problems(root: Path, allowed: Sequence[Tuple[str, str, str]] = ALLOWED_TESTLAB_IMPORTS) -> List[str]:
    return new_code_problems(root, TESTLAB_DIRS, "T1") + home_testlab_problems(root, allowed)


# --- the real tree ---------------------------------------------------------------------------------------------------------------

def test_repository_respects_the_boundary():
    problems = all_problems(REPO)
    assert not problems, "\n".join(problems)


def test_repository_respects_the_testlab_boundary():
    problems = all_testlab_problems(REPO)
    assert not problems, "\n".join(problems)


def test_testlab_allow_list_rows_name_tl10_and_no_duplicates():
    pairs = [(f, m) for f, m, _ in ALLOWED_TESTLAB_IMPORTS]
    assert len(pairs) == len(set(pairs))
    assert all(s == "TL10" for _, _, s in ALLOWED_TESTLAB_IMPORTS)


def test_ruleT4_flag_off_loads_no_testlab_module():
    """ADR-071: with test_lab_enabled off, importing the app puts neither test_lab nor app.testlab in sys.modules."""
    import subprocess
    import sys
    from app.tests.subprocess_env import app_env
    code = ("import sys, app.src.main\n"
            "print('LOADED', sorted(m for m in sys.modules if m.split('.')[0] == 'test_lab' or m == 'app.testlab' or m.startswith('app.testlab.')))")
    result = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=300,
                            env=app_env(SPARMVET_APP_FEATURES="standalone", SPARMVET_DATA_ANALYSIS_RECIPE="1_test_data_ST22_dummy"))
    line = [l for l in result.stdout.splitlines() if l.startswith("LOADED")]
    assert line, f"the app did not import:\n{result.stdout[-1500:]}\n{result.stderr[-1500:]}"
    assert line[0] == "LOADED []", line[0]


def test_allow_list_entries_name_real_slices_and_no_duplicates():
    pairs = [(f, m) for f, m, _ in ALLOWED_HOME_IMPORTS]
    assert len(pairs) == len(set(pairs))
    assert all(s.strip() for _, _, s in ALLOWED_HOME_IMPORTS)
    assert ALLOWED_HOME_IMPORTS == (), "BP-S21: the allow-list of HOME's imports of BLUEPRINT is empty"


# --- each rule fails on a planted tree ---------------------------------------------------------------------------------------------

def _tree(tmp_path: Path, files: Dict[str, str]) -> Path:
    for name, text in files.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return tmp_path


def test_rule1_new_blueprint_code_importing_home_fails(tmp_path):
    root = _tree(tmp_path, {"app/blueprint/a.py": "from app.modules import x\n",
                            "app/blueprint/b.py": "def f():\n    import app.handlers.home_theater\n",
                            "app/blueprint/c.py": "from app.src import server\n",
                            "app/blueprint/d.py": "from app import modules\n",
                            "app/blueprint/ok.py": "import utils\nfrom . import a\n"})
    problems = new_code_problems(root, NEW_BLUEPRINT_DIRS, "1")
    assert any("a.py:1" in p for p in problems)
    assert any("b.py:2" in p for p in problems)
    assert any("c.py:1" in p for p in problems)
    assert any("d.py:1" in p for p in problems)
    assert not any("ok.py" in p for p in problems)


def test_rule6_building_code_importing_the_helper_or_a_helper_package_elsewhere_fails(tmp_path):
    root = _tree(tmp_path, {"app/blueprint/preview.py": "from app.blueprint.helper_adapters import CliAdapter\n",
                            "app/blueprint/export.py": "def f():\n    import app.blueprint.helper_access\n",
                            "app/blueprint/check.py": "from app.blueprint import helper_request\n",
                            "app/blueprint/helper_adapters.py": "import anthropic\nfrom app.blueprint.helper_request import x\n",
                            "app/blueprint/helper_access.py": "def f():\n    import keyring\n",
                            "app/blueprint/fine.py": "import json\n",
                            "app/handlers/other.py": "import anthropic\n",
                            "libs/x/src/x/k.py": "from keyring import errors\n"})
    problems = helper_problems(root)
    for needle in ("preview.py:1", "export.py:2", "check.py:1", "other.py:1", "k.py:1"):
        assert any(needle in p for p in problems), (needle, problems)
    assert not any(p.startswith(("app/blueprint/helper_", "app/blueprint/fine.py")) for p in problems), problems
    assert len(problems) == 5, problems


def test_rule5_a_name_of_the_old_screen_in_home_fails(tmp_path):
    root = _tree(tmp_path, {"app/handlers/home_theater.py": "def f(wrangle_studio):\n    return 1\n",
                            "app/modules/a.py": "# see blueprint_handlers\n", "app/modules/ok.py": "import utils\n", "app/modules/renamed.py": "OLD = 'wrangle_studio_enabled'\n"})
    problems = old_screen_name_problems(root)
    assert len(problems) == 2 and any("home_theater.py:1" in p for p in problems) and any("a.py:1" in p for p in problems)
    assert old_screen_name_problems(_tree(tmp_path / "clean", {"app/modules/ok.py": "import utils\n"})) == []


def test_rule2_shared_code_importing_home_fails(tmp_path):
    root = _tree(tmp_path, {"app/shared/a.py": "from app.modules.orchestrator import DataOrchestrator\n", "app/shared/ok.py": "import polars\n"})
    problems = new_code_problems(root, SHARED_DIRS, "2")
    assert len(problems) == 1 and "a.py:1" in problems[0]


def test_rule3_home_importing_blueprint_fails_in_every_form(tmp_path):
    root = _tree(tmp_path, {"app/modules/a.py": "import blueprint_arch\n",
                            "app/modules/b.py": "def f():\n    from blueprint_arch.x import y\n",
                            "app/modules/c.py": "from app import blueprint\n",
                            "app/modules/d.py": "from app.blueprint.x import y\n",
                            "app/modules/ok.py": "import utils\n"})
    problems = home_problems(root, ())
    for name in "abcd":
        assert any(f"{name}.py" in p for p in problems), name
    assert not any("ok.py" in p for p in problems)


def test_rule3_allow_list_lets_a_listed_import_pass_and_fails_a_stale_entry(tmp_path):
    root = _tree(tmp_path, {"app/modules/a.py": "from blueprint_arch.schema_registry import f\n"})
    assert home_problems(root, (("app/modules/a.py", "blueprint_arch.schema_registry", "S5"),)) == []
    problems = home_problems(root, (("app/modules/a.py", "blueprint_arch.schema_registry", "S5"),
                                    ("app/modules/gone.py", "blueprint_arch.schema_registry", "S5")))
    assert len(problems) == 1 and "stale" in problems[0] and "gone.py" in problems[0]
    # the import was removed from the file: the entry is stale
    (root / "app/modules/a.py").write_text("import utils\n", encoding="utf-8")
    assert any("stale" in p for p in home_problems(root, (("app/modules/a.py", "blueprint_arch.schema_registry", "S5"),)))


def test_rule3_the_composition_root_may_import_the_blueprint_package(tmp_path):
    root = _tree(tmp_path, {"app/src/server.py": "from app.blueprint import wire\n",
                            "app/modules/other.py": "from app.blueprint import wire\n"})
    problems = home_problems(root, ())
    assert len(problems) == 1 and "other.py" in problems[0]


def test_rule4_libraries_import_only_utils(tmp_path):
    files = {}
    for lib in ("utils", "transformer", "ingestion", "test_lab", "connector"):
        files[f"libs/{lib}/src/{lib}/__init__.py"] = ""
    files["libs/utils/src/utils/a.py"] = "import transformer\n"
    files["libs/transformer/src/transformer/a.py"] = "import ingestion\n"
    files["libs/transformer/src/transformer/ok.py"] = "import utils\nfrom utils import x\n"
    files["libs/test_lab/src/test_lab/ok.py"] = "import ingestion\n"
    files["libs/test_lab/src/test_lab/bad.py"] = "from connector import c\n"
    problems = library_problems(_tree(tmp_path, files))
    assert any("utils/a.py:1" in p for p in problems)
    assert any("transformer/a.py:1" in p for p in problems)
    assert any("test_lab/bad.py:1" in p for p in problems)
    assert not any("ok.py" in p for p in problems)


def test_rule7_a_library_test_importing_app_fails(tmp_path):
    files = {"libs/utils/tests/test_a.py": "def test_x():\n    from app.shared.gate import SHOWN_ADVICES\n",
             "libs/utils/tests/sub/test_b.py": "import app\n",
             "libs/utils/tests/test_ok.py": "from utils import x\nimport application_like\n",
             "app/tests/test_c.py": "from app.shared import gate\n"}
    problems = library_test_problems(_tree(tmp_path, files), allowed=())
    assert any("tests/test_a.py:2" in p for p in problems)
    assert any("sub/test_b.py:1" in p for p in problems)
    assert not any("test_ok.py" in p or "test_c.py" in p for p in problems)


def test_rule7_allow_list_lets_a_listed_file_pass_and_fails_a_stale_entry(tmp_path):
    root = _tree(tmp_path, {"libs/utils/tests/test_a.py": "import app\n", "libs/utils/tests/test_b.py": "import utils\n"})
    assert library_test_problems(root, allowed=("libs/utils/tests/test_a.py",)) == []
    stale = library_test_problems(root, allowed=("libs/utils/tests/test_a.py", "libs/utils/tests/test_b.py"))
    assert len(stale) == 1 and "test_b.py" in stale[0] and "remove the entry" in stale[0]


def test_unreadable_file_is_reported_not_skipped(tmp_path):
    root = _tree(tmp_path, {"app/shared/a.py": "def (:\n"})
    assert "cannot be read as Python" in "\n".join(new_code_problems(root, SHARED_DIRS, "2"))


def test_relative_imports_are_resolved_and_judged(tmp_path):
    root = _tree(tmp_path, {"app/blueprint/a.py": "from .. import modules\n",
                            "app/blueprint/b.py": "from ..modules import x\n",
                            "app/blueprint/sub/c.py": "from ...handlers import y\n",
                            "app/blueprint/ok.py": "from . import a\nfrom .a import z\n"})
    problems = new_code_problems(root, NEW_BLUEPRINT_DIRS, "1")
    assert any("a.py:1" in p for p in problems)
    assert any("b.py:1" in p for p in problems)
    assert any("c.py:1" in p for p in problems)
    assert not any("ok.py" in p for p in problems)


def test_relative_import_of_blueprint_from_home_fails(tmp_path):
    root = _tree(tmp_path, {"app/modules/a.py": "from .. import blueprint\n"})
    assert any("a.py:1" in p for p in home_problems(root, ()))


def test_type_checking_import_counts_in_rules_1_to_3_not_in_rule_4(tmp_path):
    guarded = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from {m} import x\n"
    root = _tree(tmp_path, {"app/blueprint/a.py": guarded.format(m="app.modules"),
                            "app/modules/b.py": guarded.format(m="blueprint_arch"),
                            "libs/utils/src/utils/__init__.py": "",
                            "libs/transformer/src/transformer/__init__.py": "",
                            "libs/transformer/src/transformer/c.py": guarded.format(m="ingestion"),
                            "libs/ingestion/src/ingestion/__init__.py": "",
                            "libs/ingestion/src/ingestion/d.py": "import transformer\n"})
    assert any("a.py:3" in p for p in new_code_problems(root, NEW_BLUEPRINT_DIRS, "1"))
    assert any("b.py:3" in p for p in home_problems(root, ()))
    problems = library_problems(root)
    assert not any("c.py" in p for p in problems)
    assert any("d.py" in p for p in problems)


# --- TEST_LAB rules T1 to T4 on planted trees ------------------------------------------------------------------------------------

def test_ruleT1_testlab_code_importing_home_fails(tmp_path):
    root = _tree(tmp_path, {"app/testlab/a.py": "from app.modules import x\n",
                            "app/testlab/b.py": "def f():\n    import app.handlers.home_theater\n",
                            "app/testlab/c.py": "from ..src import server\n",
                            "libs/test_lab/src/test_lab/d.py": "from app.src import server\n",
                            "libs/test_lab/src/test_lab/e.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from app.modules import y\n",
                            "app/testlab/ok.py": "import utils\nfrom app.shared import notices\nfrom . import a\n"})
    problems = new_code_problems(root, TESTLAB_DIRS, "T1")
    for needle in ("a.py:1", "b.py:2", "c.py:1", "d.py:1", "e.py:3"):
        assert any(needle in p for p in problems), needle
    assert not any("ok.py" in p for p in problems)


def test_ruleT2_testlab_library_imports_only_utils_when_the_exception_is_unused(tmp_path):
    files = {f"libs/{lib}/src/{lib}/__init__.py": "" for lib in ("utils", "test_lab", "transformer", "viz_factory", "blueprint_arch", "connector")}
    for i, lib in enumerate(("transformer", "viz_factory", "blueprint_arch", "connector")):
        files[f"libs/test_lab/src/test_lab/m{i}.py"] = f"import {lib}\n"
    files["libs/test_lab/src/test_lab/ok.py"] = "import utils\n"
    problems = library_problems(_tree(tmp_path, files))
    for i in range(4):
        assert any(f"m{i}.py:1" in p for p in problems), i
    assert not any("ok.py" in p for p in problems)


def test_ruleT3_home_importing_testlab_fails_in_every_form(tmp_path):
    root = _tree(tmp_path, {"app/modules/a.py": "import test_lab\n",
                            "app/modules/b.py": "def f():\n    from test_lab.reading import x\n",
                            "app/modules/c.py": "from app import testlab\n",
                            "app/handlers/d.py": "from app.testlab.screen import y\n",
                            "app/modules/e.py": "from .. import testlab\n",
                            "app/modules/f.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import test_lab\n",
                            "app/testlab/own.py": "from test_lab import x\n",
                            "app/modules/ok.py": "import utils\n"})
    problems = home_testlab_problems(root, ())
    for name in "abcdef":
        assert any(f"/{name}.py" in p for p in problems), name
    assert not any("ok.py" in p or "own.py" in p for p in problems)


def test_ruleT3_allow_list_composition_root_and_stale_entry(tmp_path):
    root = _tree(tmp_path, {"app/src/server.py": "from app.testlab import wire\nfrom app.modules.test_lab_studio import S\n",
                            "app/modules/a.py": "from app.testlab import wire\n"})
    problems = home_testlab_problems(root, ())
    assert len(problems) == 2 and any("server.py:2" in p for p in problems) and any("a.py" in p for p in problems)
    ok = (("app/src/server.py", "app.modules.test_lab_studio", "TL10"), ("app/modules/a.py", "app.testlab", "TL10"))
    assert home_testlab_problems(root, ok) == []
    stale = home_testlab_problems(root, ok + (("app/modules/gone.py", "test_lab", "TL10"),))
    assert len(stale) == 1 and "stale" in stale[0] and "gone.py" in stale[0]
