"""No decision number, ADR number, item number or task code in what a user reads (D-1701).

A user cannot look these numbers up. Comments and docstrings keep them: the test reads
the strings of `app/` and `libs/` from the syntax tree (every string that is not a
docstring or a bare string statement) and the documentation pages, without their HTML
comments. Recipe check codes (S10, J16, ...) are known to a user and are not matched.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]

DECISION = re.compile(r"\bD-\d{4}\b")
OTHER = re.compile(
    r"\bADR[- ]?\d{2,3}[a-z]?\b"
    r"|\bDEC\d+\b"
    r"|\b[Ii]tem \d{2,3}\b"
    r"|\b(?:BP|ES|FLOW|TL)-[A-Z]*\d+\b"
    r"|\b[Ss]lice (?:[A-Z]\d*|\d+[a-z]?)\b"
    r"|\bW[1-9]\b(?=[;,)])"
    r"|\b(?:[A-Z]{2,}-){2,}[A-Z0-9]+\b"
)

# Pages about the code, the builds or the project: they may name ADRs and task codes.
# A decision number (D-nnnn) is not allowed on any page of the book, developer or not.
DEVELOPER_PAGES = {
    "docs/appendix/AI_and_development_process.qmd": "history of the development",
    "docs/appendix/DashBoard_Architect_v1.qmd": "history of the architecture",
    "docs/appendix/Unknowns_and_Expansion.qmd": "open design points",
    "docs/appendix/audit_benchmarks_st22.qmd": "developer benchmarks",
    "docs/appendix/running_helper_scripts.qmd": "developer scripts",
    "docs/appendix/test_lab_rationale.qmd": "design rationale",
    "docs/appendix/viz_factory_rationale.qmd": "design rationale",
    "docs/deployment/dependencies.qmd": "register of dependencies for release makers",
    "docs/deployment/release_howto.qmd": "how release makers build",
    "docs/reference/debugging_pipelines.qmd": "developer guide",
    "docs/reference/decorator_testing.qmd": "developer guide",
    "docs/reference/developer_how_to.qmd": "developer guide",
    "docs/reference/development_rules.qmd": "developer rules",
    "docs/reference/testing.qmd": "developer guide",
    "docs/reference/ui_style_guide.qmd": "developer guide",
    "docs/workflows/audit_scripts.qmd": "repository audit scripts",
    "docs/workflows/blueprint_architect.qmd": "the parts of the code of BLUEPRINT",
    "docs/workflows/test_lab_sdk.qmd": "the library of TEST_LAB",
    "docs/workflows/transformer_integrity.qmd": "developer test suites",
    "docs/workflows/visualisation_factory.qmd": "the parts of the plot library",
}
# The one list of what may match the patterns and is not a number of ours.
ALLOWED = {"YYYY-MM-DD": "the way a date is written", "YYYY-MM-DD-HH": "a date format"}
DEVELOPER_FOLDERS = ("docs/foundations/", "docs/vision/", "docs/presentations/")


def _strings(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bare = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in bare:
            yield node.lineno, node.value


def code_findings(path: Path) -> list[str]:
    return [f"{path.name}:{line}: {m.group(0)}"
            for line, text in _strings(path)
            for pattern in (DECISION, OTHER)
            for m in pattern.finditer(text) if m.group(0) not in ALLOWED]


def spec_findings(value, where="") -> list[str]:
    """The specification file: its values reach the messages and the forms. The key
    `decision` is the record of who removed a key; no message prints it."""
    if isinstance(value, dict):
        return [hit for key, item in value.items() if key != "decision"
                for hit in spec_findings(item, f"{where}.{key}")]
    if isinstance(value, list):
        return [hit for item in value for hit in spec_findings(item, where)]
    if not isinstance(value, str):
        return []
    return [f"{where}: {m.group(0)}" for pattern in (DECISION, OTHER) for m in pattern.finditer(value)]


def page_findings(text: str, developer: bool) -> list[str]:
    # Blank the comments, keeping the line numbers.
    shown = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    patterns = (DECISION,) if developer else (DECISION, OTHER)
    return [f"{number}: {m.group(0)}"
            for number, line in enumerate(shown.splitlines(), 1)
            for pattern in patterns
            for m in pattern.finditer(line) if m.group(0) not in ALLOWED]


def _code_files() -> list[Path]:
    return sorted(p for top in ("app", "libs") for p in (ROOT / top).rglob("*.py")
                  if "tests" not in p.relative_to(ROOT).parts)


def _pages() -> list[Path]:
    docs = ROOT / "docs"
    found = [p for suffix in ("*.qmd", "*.md", "*.yaml") for p in docs.rglob(suffix)]
    return sorted(p for p in found
                  if not {"_site", "UML", ".quarto"} & set(p.relative_to(docs).parts))


def test_no_number_in_a_string_of_the_code():
    found = [f"{p.relative_to(ROOT).parent}/{hit}" for p in _code_files() for hit in code_findings(p)]
    assert not found, "\n".join(found)


def test_no_number_in_the_specification_of_a_recipe():
    spec = ROOT / "libs/utils/src/utils/recipe_spec.yaml"
    found = spec_findings(yaml.safe_load(spec.read_text(encoding="utf-8")))
    assert not found, "\n".join(found)


def test_no_number_on_a_documentation_page():
    found = []
    for page in _pages():
        name = page.relative_to(ROOT).as_posix()
        developer = name in DEVELOPER_PAGES or name.startswith(DEVELOPER_FOLDERS)
        found += [f"{name}:{hit}" for hit in page_findings(page.read_text(encoding="utf-8"), developer)]
    assert not found, "\n".join(found)


# The files the app reads and shows as they are: the help of each user space (`home_theater.py`), and per Gallery
# example its guidance page and its recipe, shown with its comments (`gallery_handlers.py`), and the recipes that ship, with their fragments and example-data files.
SHOWN_AS_TEXT = ("app/src/help/*.md", "assets/gallery_data/*/example_meta.md", "assets/gallery_data/*/data_analysis_recipe.yaml", "testing/recipes/**/*.yaml")
# The comments of the demo recipe are rewritten in a change of their own; remove this exclusion with it.
NOT_YET = "1_test_data_ST22_dummy"


def test_no_number_in_a_file_the_app_shows_as_text():
    found = []
    for pattern in SHOWN_AS_TEXT:
        files = sorted(f for f in ROOT.glob(pattern) if not f.relative_to(ROOT).as_posix().startswith(f"testing/recipes/{NOT_YET}"))
        assert files, pattern
        found += [f"{p.relative_to(ROOT).as_posix()}:{hit}" for p in files
                  for hit in page_findings(p.read_text(encoding="utf-8"), developer=False)]
    assert not found, "\n".join(found)


def test_the_developer_pages_named_here_exist():
    assert not [name for name in DEVELOPER_PAGES if not (ROOT / name).is_file()]


@pytest.mark.parametrize("source, hits", [
    ('def f():\n    """Explains D-1234."""\n    return 1  # D-1234\n', 0),
    ('MESSAGE = "a plot holds no steps (D-1426)"\n', 1),
    ('MESSAGE = "built in slice W6 (W5)"\n', 2),
    ('n = 3\nMESSAGE = f"{n} rows (ADR-090)"\n', 1),
    ('MESSAGE = "see LEGACY-FLAT-PLOTS-1, item 310 and DEC37"\n', 3),
    ('MESSAGE = "refused by check J16 and S10, UTF-8, SHA-256"\n', 0),
])
def test_the_reader_of_the_code(tmp_path, source, hits):
    module = tmp_path / "m.py"
    module.write_text(source, encoding="utf-8")
    assert len(code_findings(module)) == hits


def test_the_reader_of_a_page():
    text = "<!-- D-1234 -->\nRefused (D-1234, ADR-090).\n"
    assert page_findings(text, developer=False) == ["2: D-1234", "2: ADR-090"]
    assert page_findings(text, developer=True) == ["2: D-1234"]
