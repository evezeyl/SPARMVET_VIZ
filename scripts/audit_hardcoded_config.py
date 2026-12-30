#!/usr/bin/env python3
"""Audit: Hardcoded configuration and path violations (ADR-048, ADR-031, ADR-053).

Detects three classes of hardcoding that make the app fragile or deployment-specific:

  1. ABSOLUTE PATHS in app/ and libs/ Python code — any string literal matching
     /home/, /etc/, /usr/, /var/, /mnt/ etc. will break on a different machine or
     inside a Galaxy/IRIDA container.

  2. DIRECT LOCATION READS bypassing the bootloader — code reading locations directly
     from a deployment dict (e.g. `deployment["locations"]["raw_data"]`) instead of calling
     `bootloader.get_location("raw_data")`. The bootloader runs connector.resolve_paths()
     which normalises and validates locations; bypassing it silently uses unvalidated paths.

  3. APP_FEATURES NAME STRING COMPARISONS in runtime UI code — if/elif chains like
     `if app features == "developer"` break silently when a custom app features file is deployed.
     All gating must use `bootloader.is_enabled(flag)`. (ADR-053)

  4. HARDCODED ENV VAR READS for deployment config outside bootloader — e.g.
     `os.environ.get("SPARMVET_APP_FEATURES")` in handler files. Bootloader owns this.

  5. HARDCODED INTERPRETER PATH — `python3` or `/usr/bin/python` used as a subprocess
     call in app/ or libs/ code instead of the `.venv` Python. (rules_runtime_environment.md)

Scan scope: app/, libs/ and assets/scripts/ Python source files. Excludes: scripts/,
tests/, tmpAI/, tmp/, config/ (deployments are allowed to have relative paths).
A scanned folder that is missing or holds no file, or a file that cannot be read, ends with exit 2: not checked.

Usage:
  .venv/bin/python scripts/audit_hardcoded_config.py
  .venv/bin/python scripts/audit_hardcoded_config.py --output .claude/logs/audits/audit_hardcoded_config.md
  .venv/bin/python scripts/audit_hardcoded_config.py --project-root /path/to/project --output report.md
"""
import argparse
import ast
import re
import sys
from datetime import datetime
from pathlib import Path


# ── Scan scope ────────────────────────────────────────────────────────────────
# Directories to scan (relative to project root)
SCAN_DIRS = ["app", "libs", "assets/scripts"]
# Subdirectories to skip (matched against any path component)
SKIP_DIRS = {"tests", "tmpAI", "tmp", "__pycache__", ".venv", "archives", "build"}
# Files to skip entirely
SKIP_FILES = {
    "bootloader.py",       # owns deployment/app features/env-var reads — intentional
    "connector.py",        # owns location resolution — intentional
    "local.py",  # filesystem connector — reads raw_data etc by design
    "filesystem.py",       # filesystem connector implementation — reads deployment locations by design
    "galaxy.py",           # Galaxy connector implementation — reads deployment locations by design
    "galaxy_connector.py", # Galaxy connector variant
    "irida.py",            # IRIDA connector implementation
    "base.py",             # connector base class — may read deployment dict
    "renamed_keys.py",     # inspects the raw deployment keys on purpose, to refuse old names (ADR-091)
}

# ── Detection patterns ────────────────────────────────────────────────────────

# 1. Absolute path patterns — strings that look like absolute filesystem paths
#    Captured as string literals (single or double quoted)
ABSOLUTE_PATH_PATTERNS = [
    (re.compile(r'["\']\/home\/[^"\']+["\']'),   "Absolute /home/ path"),
    (re.compile(r'["\']\/etc\/[^"\']+["\']'),    "Absolute /etc/ path"),
    (re.compile(r'["\']\/usr\/[^"\']+["\']'),    "Absolute /usr/ path"),
    (re.compile(r'["\']\/var\/[^"\']+["\']'),    "Absolute /var/ path"),
    (re.compile(r'["\']\/mnt\/[^"\']+["\']'),    "Absolute /mnt/ path"),
    (re.compile(r'["\']\/opt\/[^"\']+["\']'),    "Absolute /opt/ path"),
    (re.compile(r'["\']\/data\/[^"\']+["\']'),   "Absolute /data/ path"),
    (re.compile(r'["\']\/srv\/[^"\']+["\']'),    "Absolute /srv/ path"),
    (re.compile(r'["\']\/galaxy\/[^"\']+["\']'), "Absolute /galaxy/ path"),
]

# 2. Direct location reads — accessing locations dict without bootloader
DIRECT_LOCATION_PATTERNS = [
    (re.compile(r'deployment\s*\[\s*["\']locations["\']'),
     "Direct deployment['locations'] read — use bootloader.get_location(key) instead"),
    (re.compile(r'locations\s*\[\s*["\'](?:raw_data|data_analysis_recipes|cache|user_data|gallery)["\']'),
     "Direct locations[key] read — use bootloader.get_location(key) instead"),
    (re.compile(r'\.get\s*\(\s*["\']locations["\']'),
     "deployment.get('locations') read — use bootloader.get_location(key) instead"),
]

# 3. App features name string comparisons in runtime code (ADR-053)
APP_FEATURES_NAME_PATTERNS = [
    (re.compile(r'\bapp_features\s*==\s*["\']'),
     "App features name string comparison — use bootloader.is_enabled(flag) instead (ADR-053)"),
    (re.compile(r'\bapp_features\s+in\s*\('),
     "App features name in-tuple comparison — use bootloader.is_enabled(flag) instead (ADR-053)"),
    (re.compile(r'\bapp_features\s+in\s*\['),
     "App features name in-list comparison — use bootloader.is_enabled(flag) instead (ADR-053)"),
    (re.compile(r'SPARMVET_APP_FEATURES.*=='),
     "SPARMVET_APP_FEATURES env-var string comparison — bootloader owns app features resolution"),
]

# 4. Env var reads for deployment config outside bootloader
ENV_VAR_PATTERNS = [
    (re.compile(r'os\.environ(?:\.get)?\s*\(\s*["\']SPARMVET_APP_FEATURES["\']'),
     "Direct SPARMVET_APP_FEATURES env-var read — bootloader owns app features resolution"),
    (re.compile(r'os\.environ(?:\.get)?\s*\(\s*["\']SPARMVET_DEPLOYMENT["\']'),
     "Direct SPARMVET_DEPLOYMENT env-var read — bootloader owns deployment resolution"),
]

# 5. Hardcoded Python interpreter in subprocess calls
INTERPRETER_PATTERNS = [
    (re.compile(r'subprocess.*["\']python3["\']'),
     "Hardcoded 'python3' in subprocess — use bootloader.get_python_path() or deployment runtime.python_interpreter"),
    (re.compile(r'subprocess.*["\']\/usr\/bin\/python'),
     "Hardcoded /usr/bin/python in subprocess — use venv interpreter path"),
    (re.compile(r'subprocess.*["\']\/usr\/bin\/env python'),
     "Hardcoded /usr/bin/env python in subprocess — use venv interpreter path"),
]

# ── Paths inside a test container ─────────────────────────────────────────────
# These scripts name folders that exist inside the container or sandbox they start, not on this computer.
# Only a path that starts with one of these, in this file, is accepted; any other path is a finding.
_IMAGE_PATHS = ("/usr/local", "/data/user", "/data/recipes", "/data/gallery")
CONTAINER_PATHS: dict[str, tuple[tuple[str, ...], str]] = {
    "assets/scripts/sandbox_linux.py": (("/home/tester", "/home/{USER}", "/usr/bin:/bin"),
                                        "the user 'tester' of the test containers and the PATH given to them"),
    "assets/scripts/smoke_release_image.py": (_IMAGE_PATHS, "folders of the container image and its mounts"),
    "assets/scripts/smoke_release_apptainer.py": (_IMAGE_PATHS, "folders of the container image and its mounts"),
}


def inside_a_container(rel: str, quoted: str) -> bool:
    """True when the quoted path is one this file may name: the whole prefix, not a longer folder name."""
    path = quoted[1:-1]
    for prefix in CONTAINER_PATHS.get(rel, ((), ""))[0]:
        if path.startswith(prefix) and path[len(prefix):len(prefix) + 1] in ("", "/", "\\", " "):
            return True
    return False


# ── Known-debt exceptions ─────────────────────────────────────────────────────
# File+line fragments that are known acceptable hardcodings or pre-existing debt.
# Format: (file_substring, pattern_description_substring)
KNOWN_DEBT: list[tuple[str, str]] = [
    # Bootloader intentionally reads SPARMVET_APP_FEATURES and SPARMVET_DEPLOYMENT
    ("bootloader.py", "SPARMVET_"),
    # Connector legitimately accesses deployment['locations']
    ("connector.py", "locations"),
    # local resolves raw_data etc. by design
    ("local.py", "locations"),
]


def find_project_root(start: Path) -> Path:
    for parent in [start] + list(start.parents):
        if (parent / "CLAUDE.md").exists() or (parent / ".venv").exists():
            return parent
    return start


def should_skip(path: Path, project_root: Path) -> bool:
    if path.name in SKIP_FILES:
        return True
    for part in path.relative_to(project_root).parts:
        if part in SKIP_DIRS:
            return True
    return False


def is_known_debt(filepath: str, reason: str) -> bool:
    for file_frag, reason_frag in KNOWN_DEBT:
        if file_frag in filepath and reason_frag in reason:
            return True
    return False


def scan_file(path: Path, project_root: Path) -> list[dict]:
    violations = []
    text = path.read_text(encoding="utf-8")

    rel = str(path.relative_to(project_root))
    lines = text.splitlines()

    all_pattern_groups = [
        ("absolute_path",   ABSOLUTE_PATH_PATTERNS,   "BLOCKER"),
        ("direct_location", DIRECT_LOCATION_PATTERNS, "BLOCKER"),
        ("app_features_name",    APP_FEATURES_NAME_PATTERNS,     "BLOCKER"),
        ("env_var",         ENV_VAR_PATTERNS,          "BLOCKER"),
        ("interpreter",     INTERPRETER_PATTERNS,      "BLOCKER"),
    ]

    for category, patterns, default_sev in all_pattern_groups:
        for patt, reason in patterns:
            for lineno, line in enumerate(lines, start=1):
                stripped = line.strip()
                # Skip pure comment lines (Python # comments)
                if stripped.startswith("#"):
                    continue
                if category == "absolute_path":
                    # every path of the line is judged: an accepted one must not hide another
                    if all(inside_a_container(rel, m.group(0)) for m in patt.finditer(line)):
                        continue
                elif not patt.search(line):
                    continue

                severity = default_sev
                if is_known_debt(rel, reason):
                    severity = "KNOWN_DEBT"

                violations.append({
                    "file": rel,
                    "line": lineno,
                    "category": category,
                    "severity": severity,
                    "reason": reason,
                    "snippet": stripped[:120],
                })

    return violations


def scan(project_root: Path) -> list[dict]:
    violations = []
    for scan_dir in SCAN_DIRS:
        base = project_root / scan_dir
        files = [f for f in sorted(base.rglob("*.py")) if not should_skip(f, project_root)]
        if not files:
            raise FileNotFoundError(f"no Python file to scan in {base}")
        for py_file in files:
            violations += scan_file(py_file, project_root)
    return violations


def render_report(violations: list[dict], project_root: Path) -> str:
    now = datetime.now().isoformat(timespec="seconds")
    blockers = [v for v in violations if v["severity"] == "BLOCKER"]
    debt = [v for v in violations if v["severity"] == "KNOWN_DEBT"]

    lines = [
        "# Audit Report: Hardcoded Configuration & Path Violations",
        f"Generated: {now}",
        f"Project root: {project_root}",
        "Rule: ADR-048 (deployment), ADR-031 (bootloader), ADR-053 (no app features name checks)",
        "",
    ]

    status = "❌ FAIL" if blockers else ("⚠️ PASS (known debt only)" if debt else "✅ PASS")
    lines += [f"## Result: {status}", ""]
    lines += [
        f"- Blockers (must fix): {len(blockers)}",
        f"- Known-debt (tracked): {len(debt)}",
        "",
    ]

    if blockers:
        # Group by category for readability
        categories = {
            "absolute_path":   ("❌ Absolute Path Strings", "Replace with bootloader.get_location(key) or a relative path resolved at runtime."),
            "direct_location": ("❌ Direct Location Dict Reads", "Call bootloader.get_location(key) — never read locations from the deployment dict directly."),
            "app_features_name":    ("❌ App features Name String Comparisons", "Replace with bootloader.is_enabled('flag_name'). See ADR-053 and rules_app_features_flags.md §Anti-Pattern."),
            "env_var":         ("❌ Direct Env-Var Reads for Deployment Config", "Bootloader owns SPARMVET_APP_FEATURES and SPARMVET_DEPLOYMENT resolution. Never read these in handler code."),
            "interpreter":     ("❌ Hardcoded Python Interpreter", "Use the venv Python path from bootloader or subprocess with sys.executable from the active venv."),
        }
        for cat, (heading, fix_advice) in categories.items():
            cat_violations = [v for v in blockers if v["category"] == cat]
            if not cat_violations:
                continue
            lines += [f"## {heading}", "", f"**Fix:** {fix_advice}", ""]
            for v in cat_violations:
                lines += [
                    f"### `{v['file']}:{v['line']}`",
                    f"- **Reason:** {v['reason']}",
                    f"- **Code:** `{v['snippet']}`",
                    "",
                ]

    if debt:
        lines += ["## ⚠️ Known-Debt Violations (expected, tracked)", ""]
        for v in debt:
            lines += [
                f"- `{v['file']}:{v['line']}` [{v['category']}]: {v['reason']}",
            ]
        lines += [""]

    lines += [
        "## Scan Scope",
        f"- Directories scanned: {', '.join(SCAN_DIRS)}",
        f"- Skipped dirs: {', '.join(sorted(SKIP_DIRS))}",
        f"- Skipped files: {', '.join(sorted(SKIP_FILES))}",
        *[f"- Accepted in `{name}`: paths under {', '.join(prefixes)} ({why})"
          for name, (prefixes, why) in CONTAINER_PATHS.items()],
        "",
        "## References",
        "- `ADR-048` — Deployment & Connector Abstraction",
        "- `ADR-031` — Bootloader owns path and app features resolution",
        "- `ADR-053` — No app features name string comparisons in runtime code",
        "- `.claude/rules/rules_runtime_environment.md §1` — venv enforcement",
        "- `.claude/rules/rules_app_features_flags.md §Anti-Pattern` — is_enabled() pattern",
        "- `testing/deployments/local.yaml` — reference for allowed location keys",
    ]

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=None, help="Project root (default: auto-detect)")
    parser.add_argument("--output", default=None, help="Write report to this file (default: stdout)")
    args = parser.parse_args()

    project_root = Path(args.project_root) if args.project_root else find_project_root(Path(__file__).resolve().parent)
    try:
        violations = scan(project_root)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"COULD NOT CHECK: {exc}", file=sys.stderr)
        return 2
    report = render_report(violations, project_root)

    print(report)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        print(f"\nReport written to: {output_path}", file=sys.stderr)

    blockers = [v for v in violations if v["severity"] == "BLOCKER"]
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
