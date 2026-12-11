#!/usr/bin/env python3
"""Audit: every recipe of every kind follows the recipe format (the check of the app, not a copy of it).

Runs, over the recipes that ship, the checks the headless gate runs: the recipe check (`check_recipe`), the full validate, the
data check (a recipe with example data), the set check of the plot ids (code X5) per deployment folder, per group of folders
shipped together and over the Gallery, and the Gallery examples as the app opens them. The walk, the expected refusals
(`EXPECTED_REFUSALS.yml` of a recipe folder) and the known exceptions are those of
`app/tests/test_every_recipe_follows_the_spec.py`; this file holds none of the rules and names no recipe.

Each recipe is listed with its errors and its advices. A recipe that exists to be refused (a planned fault of the retest) is
listed as expected when the check refuses it at the declared place for the declared reason; one that stops being refused, or is
refused for another reason, is a failure like any other. The exit code is 1 when anything fails, 0 otherwise.

Runs on the checkout this file is in. Needs the repository root on PYTHONPATH (`./scripts/run_audits.sh` sets it).

Usage:
  PYTHONPATH=. ./.venv/bin/python scripts/audit_recipe_check.py
  PYTHONPATH=. ./.venv/bin/python scripts/audit_recipe_check.py --output .claude/logs/audits/audit_recipe_check_2026-12-11.md
  PYTHONPATH=. ./.venv/bin/python scripts/audit_recipe_check.py --recipe testing/recipes/3_test_no_joins.yaml
"""
import argparse
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from app.shared.gate import checker_advices
from app.tests import test_every_recipe_follows_the_spec as walk


def _name(path: Path) -> str:
    """The path relative to the project; a recipe outside it (a scratch copy) keeps its full path."""
    return walk.rel(path) if walk.ROOT in Path(path).resolve().parents else str(path)


def _verdict(errors, check, path):
    """(status, text): status is PASS, EXPECTED or FAIL; the rules of the three outcomes are those of the walk."""
    entry = walk.REFUSALS.get((path, check))
    if entry:
        text = walk.refusal_verdict(errors, entry, path.name)
        return ("EXPECTED", entry["why"]) if text is None else ("FAIL", text)
    text = walk.excuse_verdict(errors, (_name(path), check) in walk.EXCUSED)
    return ("PASS", "") if text is None else ("FAIL", text)


def audit_recipe_file(path: Path, checks=walk.CHECKS):
    """[(check, status, text)] for one recipe file of a recipe folder, plus its advices as ("advice", ...)."""
    rows = []
    for check in checks:
        if check == "data_check" and not walk.has_example_data(path):
            continue
        status, text = _verdict(walk.run_check(check, path), check, path)
        rows.append((check, status, text))
    rows += [("advice", "ADVICE", str(a)) for a in checker_advices(path, "run")]
    return rows


def audit_gallery_example(path: Path):
    rows = []
    for check in ("recipe_check", "validate", "data_check"):
        with tempfile.TemporaryDirectory() as work:
            errors = walk.gallery_errors(path, check, Path(work))
        rows.append((check, "FAIL" if errors else "PASS", "\n".join(errors)))
    return rows


def audit_sets():
    """[(label, errors)] of the set check: each deployment folder, all folders shipped together, the Gallery."""
    rows = [(walk.rel(folder), walk.set_check_problems(walk.find_data_analysis_recipes(folder)))
            for _, folder in walk.deployment_recipe_folders()[0]]
    together = [p for d in sorted(x for x in [walk.RECIPES_ROOT, *walk.RECIPES_ROOT.iterdir()] if x.is_dir())
                for p in walk.find_data_analysis_recipes(d)]
    rows.append(("every folder under testing/recipes", walk.set_check_problems(together)))
    rows.append(("Gallery examples", walk.set_check_problems(walk.GALLERY_RECIPES)))
    return rows


def run(single=None):
    """The sections of the report: (heading, [(name, [(check, status, text)])]) and the number of failures."""
    sections, failures = [], 0

    def add(heading, entries):
        nonlocal failures
        sections.append((heading, entries))
        failures += sum(1 for _, rows in entries for _, status, _ in rows if status == "FAIL")

    if single:
        path = Path(single).resolve()
        add("Recipe", [(_name(path), audit_recipe_file(path))])
        return sections, failures
    add("Folders: empty or unreadable YAML files",
        [(walk.rel(f), [("not_empty", "FAIL" if m else "PASS", m)
                        for m in (walk.discovery_problems(f) or [""])]) for f in walk.FOLDERS])
    add("Recipes (the recipe folders of the project and of the deployments)",
        [(walk.rel(p), audit_recipe_file(p)) for p in walk.RECIPE_FILES])
    add("Gallery examples (as the app opens them)",
        [(p.parent.name, audit_gallery_example(p)) for p in walk.GALLERY_RECIPES])
    add("Set check: a plot id is unique over the recipes shipped together",
        [(label, [("set_check", "FAIL" if errors else "PASS", "\n".join(errors))]) for label, errors in audit_sets()])
    return sections, failures


def render(sections, failures):
    lines = ["# Audit Report: Recipe check over every recipe", f"Generated: {datetime.now().isoformat(timespec='seconds')}",
             "The checks are those of the app (`check_recipe`, validate, data check, set check); the walk is that of "
             "`app/tests/test_every_recipe_follows_the_spec.py`.", ""]
    for heading, entries in sections:
        lines += [f"## {heading}", ""]
        for name, rows in entries:
            marks = [s for _, s, _ in rows if s != "ADVICE"]
            state = "FAIL" if "FAIL" in marks else ("EXPECTED REFUSAL" if "EXPECTED" in marks else "PASS")
            lines.append(f"- `{name}`: {state}")
            for check, status, text in rows:
                if status != "PASS" and text:
                    lines.append(f"    - {check} [{status}]: " + text.replace("\n", "\n      "))
        lines.append("")
    lines += [f"## Result: {'FAIL' if failures else 'PASS'}", f"Failures: {failures}", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", help="write the markdown report to this file (default: print it)")
    parser.add_argument("--recipe", help="check this one recipe file only (path relative to the project root or absolute)")
    args = parser.parse_args(argv)
    single = args.recipe and (Path(args.recipe) if Path(args.recipe).is_absolute() else walk.ROOT / args.recipe)
    sections, failures = run(single)
    report = render(sections, failures)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
    else:
        print(report)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
