"""Migrate recipes to the `from:` form (FROM-KEYWORD-FORMAT, slice S3; name PROVISIONAL; design: `.claude/design/studies/from_keyword_2026-12/DESIGN.md` 11.4, 11.5).

What it does to each recipe file under the paths given, and to the tier and plot files it includes:
  - a joined table: `ingredients: [- dataset_id: X]` becomes `from: [X, ...]` (the order is kept);
  - the tier 2 of a table becomes a named tier 2 written inside its table (the name, the label and the `from` come from the reviewed mapping file);
  - the `tier3` of a plot becomes a named tier 3 written inside its table; the plot keeps only `from:` (`target_dataset` is gone);
  - two joined tables that have the same first level and that the mapping names are merged into one table with two named tier 2 (D-1462, D-1522);
  - the old name of a plot component is replaced by its new name; the table of old names is the one of `libs/viz_factory` (`viz_factory.old_names`).
Every repeat it finds (two tables with the same first level, two plots with the same own steps) is listed; it merges only what the mapping names.
A recipe it cannot place (a name is needed and the mapping gives none, the tier is something it does not know) is refused with the reason, never guessed,
and nothing of it is written. Comments, order and quoting stay as written (a text edit). A second run changes nothing.

Without --apply nothing is written: the script lists what it would do. --report writes the list to a NEW file under tmpAI/.
--apply is refused on the branches dev and main and when a target file is not a file of this project; every target is checked before the first write.
Eve's own recipes that are kept out of git (`app_surveillance*`) are skipped by name and never read.

Usage (from the project root):
  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py testing/recipes assets/gallery_data           # list only
  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py testing/recipes --apply
"""
import argparse
import subprocess
import sys
from pathlib import Path

import yaml

from utils.from_migration import migrate_recipe
from viz_factory.old_names import old_component_names

DEFAULT_MAPPING = "app/tests/golden/from_migration_mapping.yaml"
SKIPPED_PREFIX = "app_surveillance"
GALLERY_RECIPE = "data_analysis_recipe.yaml"


def is_recipe_file(path: Path) -> bool:
    """A recipe is a .yaml file with a top-level `id:` that is not an example-data file; the text is only searched, never loaded."""
    if path.suffix != ".yaml" or path.name.endswith(".data.yaml") or path.name.startswith(SKIPPED_PREFIX):
        return False
    if path.name == GALLERY_RECIPE:
        return True
    try:
        head = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return any(line.startswith("id:") for line in head.splitlines())


def find_recipes(roots, project: Path) -> list:
    found = []
    for root in roots:
        root = Path(root)
        files = [root] if root.is_file() else sorted(root.rglob("*.yaml"))
        for path in files:
            if SKIPPED_PREFIX in path.parts[-1] or any(SKIPPED_PREFIX in part for part in path.parts):
                continue
            if is_recipe_file(path):
                found.append(path)
    return found


def mapping_key(path: Path, project: Path) -> str:
    """`<folder>::<stem>`; a Gallery example is `assets/gallery_data::<example folder>`."""
    path = path.resolve()
    if path.name == GALLERY_RECIPE:
        folder, stem = path.parent.parent, path.parent.name
    else:
        folder, stem = path.parent, path.stem
    try:
        return f"{folder.relative_to(project.resolve()).as_posix()}::{stem}"
    except ValueError:
        return f"{folder.as_posix()}::{stem}"


def current_branch(project: Path) -> str:
    out = subprocess.run(["git", "-C", str(project), "symbolic-ref", "--short", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip()


def apply_refusal(targets, project: Path):
    """Why --apply must not write, or None. Nothing is written when any target fails (D-1485 safety checks as move_data_paths.py)."""
    branch = current_branch(project)
    if branch in ("dev", "main", ""):
        return f"REFUSED: --apply on the branch '{branch or '(none: a detached head or not a git working tree)'}'. Use a build branch or a copy."
    root = project.resolve()
    for target in targets:
        resolved = target.resolve()
        if target.is_symlink() or not resolved.is_file():
            return f"REFUSED: {target} is a link or not a file."
        try:
            resolved.relative_to(root)
        except ValueError:
            return f"REFUSED: {target} is outside the project."
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="recipe files, or folders searched for recipes")
    parser.add_argument("--mapping", default=DEFAULT_MAPPING, help=f"the reviewed mapping file (default {DEFAULT_MAPPING})")
    parser.add_argument("--project-root", default=".", help="the project root (default: the current folder)")
    parser.add_argument("--apply", action="store_true", help="write the new text; without it nothing is written")
    parser.add_argument("--report", help="write the list to this NEW file under tmpAI/")
    args = parser.parse_args(argv)
    project = Path(args.project_root)

    report_path = None
    if args.report:
        report_path = Path(args.report)
        resolved = report_path.resolve()
        if report_path.exists():
            print(f"REFUSED: the report file {report_path} exists; give a new file name.", file=sys.stderr)
            return 2
        try:
            resolved.relative_to((project.resolve() / "tmpAI"))
        except ValueError:
            print("REFUSED: the report file must be a new file under tmpAI/.", file=sys.stderr)
            return 2

    mapping_file = Path(args.mapping)
    mapping = (yaml.safe_load(mapping_file.read_text(encoding="utf-8")) or {}).get("recipes", {}) if mapping_file.exists() else {}
    old_components = old_component_names()

    lines, writes, refused, changed, unchanged, unnamed_all = [], {}, [], 0, 0, []
    recipes = find_recipes(args.paths, project)
    for path in recipes:
        out = migrate_recipe(path, mapping.get(mapping_key(path, project)), old_components)
        key = mapping_key(path, project)
        if out.refused:
            refused.append((path, out.refused))
            lines.append(f"REFUSED {path}: {out.refused}")
        elif out.files:
            changed += 1
            lines.append(f"CHANGES {path} ({len(out.files)} file(s))")
            lines.extend(f"    {note}" for note in out.notes)
            writes.update(out.files)
        else:
            unchanged += 1
        for repeat in out.repeats:
            lines.append(f"REPEAT  {path}: {repeat}")
        for need in out.unnamed:
            unnamed_all.append((key, need))
            lines.append(f"UNNAMED {path}: {need}")
    lines.append(f"{len(recipes)} recipe file(s): {changed} change, {unchanged} unchanged, {len(refused)} refused; {len(writes)} file(s) to write.")
    text = "\n".join(lines)
    print(text)
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text + "\n", encoding="utf-8")

    if not args.apply:
        return 0
    refusal = apply_refusal(list(writes), project)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    for target, new_text in writes.items():
        target.write_text(new_text, encoding="utf-8")
    print(f"written: {len(writes)} file(s).")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
