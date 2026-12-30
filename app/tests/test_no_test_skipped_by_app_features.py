"""No test is skipped only because the run is under `qa` (the app features of every test run).

Why: the tests before a merge and the whole browser list run with `SPARMVET_APP_FEATURES=qa`. A test that is skipped there guards nothing, while everybody believes it does.
A test that needs another setup starts its own app with it (`create_app_fixture(..., env=...)` or a process of its own).

How: the source of every `app/tests/test_*.py` is read. Module values that come from `SPARMVET_APP_FEATURES` are computed as under `qa`; each `skipif` condition and each
`if ...: pytest.skip(...)` that uses one of them must be false. A condition that cannot be computed is reported too.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_test_skipped_by_app_features.py -q

# @deps
# consumes: app/tests/*.py (read as text)
# @end_deps
"""
import ast
from pathlib import Path
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parent
VARIABLE = "SPARMVET_APP_FEATURES"
# "file.py: condition" -> why this test may be skipped under qa
ALLOWED: dict[str, str] = {}


class _Module:
    """The values of a test module that can be computed from its source, and which of them depend on the app features of the run."""

    def __init__(self, path: Path, folder: Path, cache: dict):
        self.tree = ast.parse(path.read_text(encoding="utf-8"))
        self.values = {"os": SimpleNamespace(environ={VARIABLE: "qa"}, getenv=lambda key, default=None: "qa" if key == VARIABLE else default)}
        self.dependent: set[str] = set()
        cache[path.name] = self
        for node in self.tree.body:
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app.tests."):
                other = folder / f"{node.module.split('.')[-1]}.py"
                if other.is_file():
                    source = cache.get(other.name) or _Module(other, folder, cache)
                    for alias in node.names:
                        if alias.name in source.values:
                            self.values[alias.asname or alias.name] = source.values[alias.name]
                        if alias.name in source.dependent:
                            self.dependent.add(alias.asname or alias.name)
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if self.depends(node.value):
                    self.dependent.add(name)
                try:
                    self.values[name] = self.compute(node.value)
                except Exception:          # a value that needs the running test (a path, a fixture): not one a condition can be read from
                    pass

    def depends(self, node: ast.AST) -> bool:
        return any((isinstance(n, ast.Constant) and n.value == VARIABLE) or (isinstance(n, ast.Name) and n.id in self.dependent) for n in ast.walk(node))

    def compute(self, node: ast.AST):
        builtins = {"set": set, "frozenset": frozenset, "tuple": tuple, "list": list, "str": str, "bool": bool}
        return eval(compile(ast.Expression(body=node), "<condition>", "eval"), {"__builtins__": builtins}, dict(self.values))  # noqa: S307  (our own test sources)


def _skip_conditions(tree: ast.AST):
    """(line, condition) of every `skipif` mark and of every `if` whose body calls `pytest.skip`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "skipif" and node.args:
            yield node.lineno, node.args[0]
        if isinstance(node, ast.If) and any(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and ast.unparse(s.value.func) == "pytest.skip" for s in node.body):
            yield node.lineno, node.test


def skipped_under_qa(folder: Path) -> list[str]:
    cache: dict = {}
    found = []
    for path in sorted(folder.glob("test_*.py")):
        module = cache.get(path.name) or _Module(path, folder, cache)
        for line, condition in _skip_conditions(module.tree):
            if not module.depends(condition):
                continue
            key = f"{path.name}: {ast.unparse(condition)}"
            try:
                skipped = bool(module.compute(condition))
            except Exception as error:
                found.append(f"{key} (line {line}; cannot be computed: {error})")
                continue
            if skipped and key not in ALLOWED:
                found.append(f"{key} (line {line})")
    return found


def test_no_test_of_the_app_is_skipped_only_because_the_run_is_under_qa():
    assert skipped_under_qa(TESTS) == [], "these run in no usual test run: start an app of their own with the app features they need"


def test_the_guard_finds_each_way_of_skipping(tmp_path):
    (tmp_path / "test_base.py").write_text('import os\nLAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")\nFULL = {"developer", "qa"}\n')
    (tmp_path / "test_cases.py").write_text(
        "import os\nimport pytest\nfrom app.tests.test_base import FULL, LAUNCH\n"
        'GHOST = LAUNCH != "qa"\nNEEDS_GHOST = pytest.mark.skipif(not GHOST, reason="x")\n'
        "@pytest.mark.skipif(LAUNCH not in FULL, reason='runs under qa')\ndef test_a(): pass\n"
        "@pytest.mark.skipif(LAUNCH != 'pipeline-static', reason='x')\ndef test_b(): pass\n"
        "def test_c():\n    if LAUNCH == 'qa':\n        pytest.skip('x')\n"
        "@pytest.mark.skipif(os.getenv('SPARMVET_APP_FEATURES') != 'developer', reason='x')\ndef test_d(): pass\n")
    found = skipped_under_qa(tmp_path)
    assert sorted(f.split(" (line")[0].split(": ", 1)[1] for f in found) == sorted(["not GHOST", "LAUNCH != 'pipeline-static'", "os.getenv('SPARMVET_APP_FEATURES') != 'developer'", "LAUNCH == 'qa'"])
