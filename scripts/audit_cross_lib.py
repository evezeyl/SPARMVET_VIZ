#!/usr/bin/env python3
"""Audit: ADR-011 cross-lib violation scan.

Detects peer-to-peer imports between domain libraries in libs/.
Each domain library must only import from libs/utils/ (Tier 1 base) or stdlib.
Importing from another domain library (e.g. transformer → ingestion) is a
Two-Tier Dependency Model violation (ADR-011, ADR-016).

Usage:
  .venv/bin/python scripts/audit_cross_lib.py
  .venv/bin/python scripts/audit_cross_lib.py --output .claude/logs/audits/audit_cross_lib.md
  .venv/bin/python scripts/audit_cross_lib.py --project-root /path/to/project --output report.md
"""
import argparse
import ast
import sys
from datetime import datetime
from pathlib import Path


# The libraries are read from the folder, never from a typed list: a new one is judged from its first day.
# libs/utils is the Tier 1 base: any library may import it, and it imports no other library.
TIER1_BASE = "utils"

# Pairs that are used and allowed. None today: rules_runtime_environment.md section 4 lets test_lab use another
# domain library, but no code of it does; add the pair here together with the import.
ALLOWED: set[tuple[str, str]] = set()

# Known existing violations (tech debt — do not remove entries until fixed)
KNOWN_VIOLATIONS: set[tuple[str, str]] = set()


def packages_of(libs_dir: Path) -> dict[str, str]:
    """{importable package name: the library folder that holds it}."""
    found = {}
    for package in libs_dir.glob("*/src/*"):
        if package.is_dir() and package.name != "__pycache__" and not package.name.endswith(".egg-info"):
            found[package.name] = package.parent.parent.name
    return found


def find_project_root(start: Path) -> Path:
    for parent in [start] + list(start.parents):
        if (parent / "CLAUDE.md").exists() or (parent / ".venv").exists():
            return parent
    return start


def _is_type_checking_block(node: ast.AST) -> bool:
    """Return True if node is an `if TYPE_CHECKING:` or `if typing.TYPE_CHECKING:` block."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    return (
        (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or
        (isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING")
    )


def extract_imports(filepath: Path) -> list[tuple[int, str]]:
    """Return (line_number, module_string) for runtime imports only.

    Imports inside `if TYPE_CHECKING:` blocks are excluded — they never execute
    at runtime and are not ADR-011 violations (consumes_typeonly: pattern).
    """
    tree = ast.parse(filepath.read_text(encoding="utf-8"), filename=str(filepath))

    # Collect line numbers of imports that live inside TYPE_CHECKING blocks.
    type_checking_lines: set[int] = set()
    for node in ast.walk(tree):
        if _is_type_checking_block(node):
            for child in ast.walk(node):
                if isinstance(child, (ast.Import, ast.ImportFrom)):
                    type_checking_lines.add(child.lineno)

    results = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if node.lineno not in type_checking_lines:
                for alias in node.names:
                    results.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            if node.lineno not in type_checking_lines and node.module and not node.level:
                results.append((node.lineno, node.module))
    return results


def lib_from_path(path: Path, libs_dir: Path) -> str | None:
    """Return the library name (e.g. 'transformer') for a file inside libs/."""
    try:
        rel = path.relative_to(libs_dir)
        return rel.parts[0]
    except ValueError:
        return None


def scan(project_root: Path) -> list[dict]:
    libs_dir = project_root / "libs"
    packages = packages_of(libs_dir)
    if not packages:
        raise FileNotFoundError(f"no library package under {libs_dir}")
    violations = []

    for py_file in sorted(libs_dir.rglob("*.py")):
        from_lib = lib_from_path(py_file, libs_dir)
        if from_lib not in packages.values():
            continue
        # Skip tests/ and assets/ — these are not library production code.
        # Tests are bundled with the lib but may import peers for integration
        # testing; assets/ are helper scripts, not importable lib modules.
        rel_parts = py_file.relative_to(libs_dir / from_lib).parts
        if rel_parts and rel_parts[0] in ("tests", "assets", "build"):      # build/: the copy a package build leaves (git-ignored)
            continue

        for lineno, module in extract_imports(py_file):
            to_lib = packages.get(module.split(".")[0])
            if to_lib is None or to_lib in (from_lib, TIER1_BASE) or (from_lib, to_lib) in ALLOWED:
                continue

            is_known = (from_lib, to_lib) in KNOWN_VIOLATIONS
            violations.append({
                "file": str(py_file.relative_to(project_root)),
                "line": lineno,
                "from_lib": from_lib,
                "to_lib": to_lib,
                "import": module,
                "severity": "KNOWN_DEBT" if is_known else "BLOCKER",
            })

    return violations


def render_report(violations: list[dict], project_root: Path) -> str:
    now = datetime.now().isoformat(timespec="seconds")
    new_violations = [v for v in violations if v["severity"] == "BLOCKER"]
    known = [v for v in violations if v["severity"] == "KNOWN_DEBT"]

    lines = [
        "# Audit Report: ADR-011 Cross-Lib Violation Scan",
        f"Generated: {now}",
        f"Project root: {project_root}",
        f"Rule: ADR-011 / ADR-016 — Two-Tier Dependency Model",
        "",
    ]

    if not violations:
        lines += ["## Result: ✅ PASS", "", "No cross-lib violations found.", ""]
    else:
        status = "❌ FAIL" if new_violations else "⚠️ KNOWN DEBT ONLY"
        lines += [
            f"## Result: {status}",
            f"",
            f"- New violations (blockers): {len(new_violations)}",
            f"- Known tech-debt violations: {len(known)}",
            "",
        ]

    if new_violations:
        lines += ["## ❌ New Violations (must fix before merge)", ""]
        for v in new_violations:
            lines += [
                f"### {v['file']}:{v['line']}",
                f"- **From:** `{v['from_lib']}`",
                f"- **Imports:** `{v['to_lib']}` via `{v['import']}`",
                f"- **Fix:** Remove or reroute this import. Domain libs must not import from peers.",
                f"  - If you need shared logic, move it to `libs/utils/`.",
                f"  - If this is orchestration, move the call to `app/`.",
                "",
            ]

    if known:
        lines += ["## ⚠️ Known Tech-Debt Violations (tracked, do not expand)", ""]
        for v in known:
            lines += [
                f"- `{v['file']}:{v['line']}` — `{v['from_lib']}` → `{v['to_lib']}` (`{v['import']}`)",
            ]
        lines += ["", "These are tracked in tasks.md. Do not add new violations to this category.", ""]

    lines += [
        "## References",
        "- `.claude/rules/rules_runtime_environment.md §4` — Two-Tier Dependency Model",
        "- `.claude/knowledge/architecture_decisions.md` ADR-011, ADR-016",
        "- `.claude/tasks/tasks.md` — `ADR-011 cross-lib violations` tech-debt block",
    ]

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=None, help="Project root directory (default: auto-detect)")
    parser.add_argument("--output", default=None, help="Write report to this file (default: stdout only)")
    args = parser.parse_args()

    project_root = Path(args.project_root) if args.project_root else find_project_root(Path(__file__).resolve().parent)
    try:
        violations = scan(project_root)
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        print(f"COULD NOT CHECK: {exc}", file=sys.stderr)
        return 2
    report = render_report(violations, project_root)

    print(report)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        print(f"\nReport written to: {output_path}", file=sys.stderr)

    new_violations = [v for v in violations if v["severity"] == "BLOCKER"]
    return 1 if new_violations else 0


if __name__ == "__main__":
    sys.exit(main())
