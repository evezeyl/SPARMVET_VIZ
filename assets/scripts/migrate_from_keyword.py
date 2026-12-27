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
Every new text is read again and compared with the plan before anything is written (the same tables, the same steps in the places, every plot once with its
`from:`, every comment); a recipe that fails is refused whole. Tables or plots written in flow style `{...}` are refused (write them in block style first). A
file that two recipes include and that would get two different new texts refuses both recipes. Windows line ends stay. With --apply every file is written
beside itself as a temporary file first, then moved into place (the included files first, the recipe last); an interrupted run is finished by the next run; the
originals are copied beside the files (`<name>.before-from`) unless --no-backup.

Two keys stay as written and the recipe check still refuses them afterwards; change them by hand: `ui_label` on a column of `input_fields` (FD01: rename the column
key, the file's header goes in `original_name`, or write `description`) and `labels` on a joined table (J01: give the column its short name in the step that makes it).

A recipe that is kept out of git (`app_surveillance*`) is skipped by name and never opened in a normal run. To migrate ONE such file the person names it:
  --only FILE --include-private [--mapping HER_MAPPING.yaml]       (first without --apply: the old and the new text are shown side by side)

A recipe that needs names and has no mapping is refused with the command that writes a starter mapping:
  --only FILE [--include-private] --write-mapping NEW_FILE.yaml    (proposed ids and labels, the steps in words; never overwrites a file)

Usage (from the project root):
  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py testing/recipes assets/gallery_data           # list only
  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py testing/recipes --apply
  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py --only testing/recipes/app_surveillance.yaml --include-private [--apply]
"""
import argparse
import difflib
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import yaml

from utils.from_migration import (PENDING_SUFFIX, NotPlaced, finish_pending, included_files, migrate_recipe, pending_file, pending_problem, read_manifest,
                                  sha_of, starter_mapping, write_problem, write_run)
from utils.text_encoding import text_by_bytes
from viz_factory.old_names import old_component_names

DEFAULT_MAPPING = "app/tests/golden/from_migration_mapping.yaml"
PRIVATE_PREFIX = "app_surveillance"
GALLERY_RECIPE = "data_analysis_recipe.yaml"
SKIP_DIRS = {".git", ".claude", "tmpAI", "tmp", ".venv", "node_modules", "USER_DIRECTORY"}      # never searched for recipes (M-3, N-2)
COMMAND = "PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py"


def is_private(path: Path) -> bool:
    return any(PRIVATE_PREFIX in part for part in Path(path).parts)


def walk_files(root: Path, suffix: str) -> list:
    """The files under `root` whose name ends in `suffix`, sorted; the folders of SKIP_DIRS are not entered."""
    found = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        found.extend(Path(folder) / n for n in sorted(names) if n.endswith(suffix))
    return found


def is_recipe_file(path: Path, unreadable=None) -> bool:
    """A recipe is a .yaml file with a top-level `id:` that is not an example-data file; the text is only searched, never loaded, and it is read BY BYTES (a
    byte order mark or another encoding never hides a recipe). A file that cannot be read is added to `unreadable` (when given). A private file is not
    opened here: `find_recipes` and `main` decide on its NAME before this is called."""
    if path.suffix != ".yaml" or path.name.endswith(".data.yaml"):
        return False
    if path.name == GALLERY_RECIPE:
        return True
    try:
        head = text_by_bytes(path.read_bytes())
    except OSError:
        if unreadable is not None:
            unreadable.append(path)
        return False
    return any(line.startswith("id:") for line in head.splitlines())


def find_recipes(roots, project: Path, skipped=None, unreadable=None) -> list:
    """The recipe files under the roots; a private file is only NAMED in `skipped` (when given), never opened."""
    found = []
    for root in roots:
        root = Path(root)
        files = [root] if root.is_file() else sorted(root.rglob("*.yaml"))
        for path in files:
            if is_private(path):
                if skipped is not None and not path.name.endswith(".data.yaml"):
                    skipped.append(path)
                continue
            if is_recipe_file(path, unreadable):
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
    out = subprocess.run(["git", "-C", str(project), "symbolic-ref", "--short", "HEAD"], capture_output=True, text=True, encoding="utf-8")
    return out.stdout.strip()


def apply_refusal(targets, project: Path, private_ok: bool = False):
    """Why --apply must not write, or None. Nothing is written when any target fails (the checks of move_data_paths.py). A private recipe is not in git, so
    for it (--only --include-private) the branch does not matter: its protection is the backup beside the file."""
    branch = current_branch(project)
    if not private_ok and branch in ("dev", "main", ""):
        return f"REFUSED: --apply on the branch '{branch or '(none: a detached head or not a git working tree)'}'. Use a build branch or a copy."
    root = project.resolve()
    for target in targets:
        resolved = target.resolve()
        if target.is_symlink() or not resolved.is_file():
            return f"REFUSED: {target} is a link or not a file."
        if not private_ok:
            try:
                resolved.relative_to(root)
            except ValueError:
                return f"REFUSED: {target} is outside the project."
    return None


def search_roots(outcomes: dict, project: Path) -> list:
    """The folders searched for other recipes: the project root, and the folder of a recipe of the run that lies outside of it."""
    roots = [project.resolve()]
    for folder in sorted({Path(p).resolve().parent for p in outcomes}):
        if not any(folder == r or r in folder.parents for r in roots):
            roots.append(folder)
    return roots


def private_folder(path: Path, root: Path) -> str:
    """The first folder with a private name on the way to `path` (relative to `root`): what is said in a NOT CHECKED line instead of the name of a file."""
    parts = path.relative_to(root).parts
    first = next(i for i, part in enumerate(parts) if PRIVATE_PREFIX in part)
    return Path(*parts[:first + 1]).as_posix()


def shared_include_problems(outcomes: dict, project: Path = Path(".")) -> tuple:
    """({recipe: why it is refused}, notes). A file that a recipe of the run includes and that the run rewrites must be right for EVERY recipe that includes
    it: every recipe under the project root (not the folders of SKIP_DIRS: `.git`, `.claude`, `tmpAI`, `tmp`, `.venv`, `node_modules`, `USER_DIRECTORY`) is searched, BY BYTES, for other recipes that include
    it. One outside the run refuses the recipe (both must be named in one command); one inside the run must plan exactly the same new text for it, or both are
    refused. A private recipe is opened only when the person names it (--only FILE --include-private): one that is not named is listed in a NOT CHECKED line
    instead; a fragment in a private folder is never named, but its number and the private folder are said in a NOT CHECKED line (N-1). A recipe that cannot be read is listed in a NOT CHECKED line too. One line says which
    folder was searched."""
    written = {}
    for path, out in outcomes.items():
        if out.refused is None:
            for target in out.files:
                if Path(target).resolve() != Path(path).resolve():
                    written.setdefault(os.path.realpath(target), []).append(path)
    if not written:
        return {}, []
    in_run = {Path(p).resolve(): p for p in outcomes}
    others, not_opened, unreadable, fragments, private_folders = [], [], [], 0, []
    roots = search_roots(outcomes, project)
    for root in roots:
        for candidate in walk_files(root, ".yaml"):
            if candidate.resolve() in in_run or candidate.name.endswith(".data.yaml"):
                continue
            if is_private(candidate.relative_to(root)):
                if PRIVATE_PREFIX in candidate.name:                # a recipe by its own name; a fragment inside a private folder is not named
                    not_opened.append(candidate)
                else:
                    fragments += 1
                    folder = private_folder(candidate, root)
                    if folder not in private_folders:
                        private_folders.append(folder)
                continue
            if is_recipe_file(candidate, unreadable) and candidate not in others:
                others.append(candidate)
    includes = {p: included_files(p) for p in list(outcomes) + others}
    refused, notes = {}, []
    for target, writers in sorted(written.items()):
        name = Path(target).name
        for other in others:
            if target in includes[other]:
                for path in writers:
                    refused.setdefault(path, f"the included file {name} is rewritten, and the recipe {other} includes it too but is not in this run: "
                                             f"name both recipes in one command (--only {path} --only {other}), so that both are right afterwards; nothing was written")
        for path in outcomes:
            if path in writers or target not in includes[path]:
                continue
            out = outcomes[path]
            mine = {os.path.realpath(t): x for t, x in out.files.items()} if out.refused is None else {}
            texts = {outcomes[w].files[next(t for t in outcomes[w].files if os.path.realpath(t) == target)] for w in writers}
            if target not in mine or {mine[target]} != texts:
                why = (f"the included file {name} is rewritten for {', '.join(Path(w).name for w in writers)} and is included by {Path(path).name} too, which "
                       f"{'is refused' if out.refused else 'does not get the same new text for it'}: both would not be right afterwards; nothing was written")
                for each in writers + [path]:
                    refused.setdefault(each, why)
    names = sorted(Path(t).name for t in written)
    listed = f"{len(names)} included file(s) this run rewrites ({', '.join(names[:3])}{', ...' if len(names) > 3 else ''})"
    notes.append(f"SEARCHED for other recipes that include a rewritten file: {', '.join(str(r) for r in roots)} (everything below it, but NOT these folders, which were left "
                 f"out: {', '.join(sorted(SKIP_DIRS))}). A recipe outside it was NOT checked, and neither was one in a folder that was left out.")
    where = ', '.join(private_folders)
    if not_opened:
        notes.append(f"NOT CHECKED: the private recipe(s) {', '.join(p.name for p in not_opened)} were not opened (a private recipe is opened only when you "
                     f"name it with --only FILE --include-private), so it was not checked whether they include one of the {listed}; if one does, name it with --only too"
                     + (f" ({fragments} other file(s) in the private folder(s) {where} were not opened either: a recipe among them was NOT checked; if one includes "
                        f"one of these files, name it with --only FILE --include-private)" if fragments else ""))
    elif fragments:
        notes.append(f"NOT CHECKED: {fragments} file(s) in the private folder(s) {where} were not opened, so it was not checked whether a recipe among them includes one "
                     f"of the {listed}; if one does, name it with --only FILE --include-private")
    if unreadable:
        notes.append(f"NOT CHECKED: the recipe(s) {', '.join(p.name for p in unreadable)} cannot be read, so it was not checked whether they include one of the "
                     f"{listed}; make them readable and run again")
    return refused, notes


def real(path) -> str:
    return os.path.realpath(str(path))


def mapping_digest(recipes, mapping: dict, project: Path) -> str:
    """The sha256 of the mapping entries of the recipes named: what an interrupted run was planned from."""
    entries = {mapping_key(r, project): mapping.get(mapping_key(r, project)) for r in recipes}
    return hashlib.sha256(json.dumps(entries, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def command_tokens(args) -> list:
    """The command as the person typed it (without --apply and --show): the same words finish an interrupted run."""
    tokens = [t for name in (args.only or []) for t in ("--only", name)] + list(args.paths)
    if args.include_private:
        tokens.append("--include-private")
    if args.mapping:
        tokens += ["--mapping", args.mapping]
    if args.project_root != ".":
        tokens += ["--project-root", args.project_root]
    return tokens


def interrupted_runs(recipes, project: Path, private_ok: bool) -> list:
    """[(holder recipe, manifest, why it cannot be read or None)] of every interrupted run that holds a recipe named now, or a file such a recipe includes.
    The whole project is searched (not the folders of SKIP_DIRS): the manifest of a run over several recipes lies beside the first."""
    named = {real(r) for r in recipes}
    wanted = set(named)
    for recipe in recipes:
        wanted |= included_files(recipe)
    holders = {real(pending_file(r)): pending_file(r) for r in recipes if pending_file(r).exists()}
    roots = search_roots({r: None for r in recipes}, project)
    for root in roots:
        for found in walk_files(root, PENDING_SUFFIX):
            if is_private(found.relative_to(root)) and not private_ok:
                continue
            holders.setdefault(real(found), found)
    runs = []
    for found in holders.values():
        holder = Path(str(found)[:-len(PENDING_SUFFIX)])
        plan, problem = read_manifest(holder)
        if problem:
            if real(holder) in named:
                runs.append((holder, None, problem))
        elif ({real(x) for x in plan["recipes"]} | {real(t["path"]) for t in plan["targets"]}) & wanted:
            runs.append((holder, plan, None))
    return runs


def quoted(tokens) -> str:
    return " ".join(shlex.quote(str(t)) for t in tokens)


def interrupted_refusal(holder: Path, plan: dict, now: list, mapping_changed: bool) -> list:
    """The lines for a command that is not the one of the interrupted run: what changed, the step that finishes the old run and the step that goes back."""
    old_names = [Path(r).name for r in plan["recipes"]]
    now_names = [Path(r).name for r in now]
    changed = []
    if {real(r) for r in plan["recipes"]} != {real(r) for r in now}:
        changed.append(f"this command names {', '.join(now_names)}")
    if mapping_changed:
        changed.append("your mapping has changed since")
    old_command = quoted([t for r in plan["recipes"] for t in ("--only", r)] + (["--include-private"] if any(is_private(Path(r)) for r in plan["recipes"]) else []))
    lines = [f"REFUSED: an earlier run over {', '.join(old_names)} was interrupted ({pending_file(holder).name}) and is not finished: {' and '.join(changed)}. "
             f"Nothing was written.",
             f"  To finish the old run exactly as it was planned (your mapping file is not read), type:\n      {COMMAND} {old_command} --finish-interrupted --apply",
             "  To go back and start again with the new command: type these lines, then your command:"]
    for target in plan["targets"]:
        path, copy = Path(target["path"]), Path(target["backup"]) if target["backup"] else None
        if sha_of(path) == target["new_sha256"]:
            if copy is not None and sha_of(copy) == target["original_sha256"]:
                lines.append(f"      cp -p {shlex.quote(str(copy))} {shlex.quote(str(path))}")
            else:
                lines.append(f"      # {path.name} is already new and has no copy of its original beside it: it cannot be put back by a command")
    lines.append(f"      rm {shlex.quote(str(pending_file(holder)))}")
    return lines


def finish_interrupted(recipes, project: Path, private_ok: bool, apply: bool) -> int:
    """`--finish-interrupted`: finish the interrupted run that holds the recipes named, as it was planned; the mapping file is not read."""
    runs = interrupted_runs(recipes, project, private_ok)
    if not runs:
        print("REFUSED: no interrupted run was found for the recipes named. Nothing was done.", file=sys.stderr)
        return 2
    for holder, plan, read_problem in runs:
        problem = read_problem or pending_problem(holder)
        if problem:
            print(f"REFUSED {holder}: an interrupted write is waiting and cannot be finished: {problem}")
            return 1
        if not apply:
            print(f"PENDING {holder}: an interrupted write of {len(plan['recipes'])} recipe(s) is waiting; every file was checked: add --apply to finish it.")
            continue
        try:
            print(f"finished the interrupted write of {holder.name}: {len(finish_pending(holder))} file(s)")
        except NotPlaced as refusal_text:
            print(f"REFUSED {holder}: {refusal_text}", file=sys.stderr)
            return 2
    return 0


def load_mapping(name, project: Path):
    """(the `recipes` of the mapping file, None) or ({}, one plain line). A file that is named must exist and must be YAML of the right shape."""
    given = name is not None
    path = Path(name) if given else Path(project) / DEFAULT_MAPPING
    if not path.is_file():
        return ({}, f"REFUSED: the mapping file {path} does not exist (check the name and run from the project root). Nothing was done.") if given else ({}, None)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f"line {mark.line + 1}, column {mark.column + 1}" if mark else "a place it cannot read"
        return ({}, f"REFUSED: {path} is not valid YAML: {where}: {getattr(exc, 'problem', None) or str(exc).splitlines()[0]}. Nothing was done.")
    except (OSError, UnicodeDecodeError) as exc:
        return ({}, f"REFUSED: {path} cannot be read ({exc.__class__.__name__}). Nothing was done.")
    recipes = (data or {}).get("recipes") if isinstance(data, dict) else None
    if not isinstance(recipes, dict):
        return ({}, f"REFUSED: {path} has no `recipes:` mapping at the top. Nothing was done.")
    return (recipes, None)


def side_by_side(old: str, new: str, name: str, width: int = 78, context: int = 1) -> list:
    """The changed places of a file, the old text on the left and the new on the right."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    out = [f"--- {name}: old (left) | new (right) ---"]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            if i2 - i1 > 2 * context:
                keep = [(i1 + k, j1 + k) for k in range(context)] + [None] + [(i2 - context + k, j2 - context + k) for k in range(context)]
            else:
                keep = [(i1 + k, j1 + k) for k in range(i2 - i1)]
            for pair in keep:
                out.append("   ..." if pair is None else f"   {old_lines[pair[0]][:width].ljust(width)} | {new_lines[pair[1]][:width]}")
            continue
        mark = {"replace": "~", "delete": "-", "insert": "+"}[tag]
        for k in range(max(i2 - i1, j2 - j1)):
            left = old_lines[i1 + k] if i1 + k < i2 else ""
            right = new_lines[j1 + k] if j1 + k < j2 else ""
            out.append(f" {mark} {left[:width].ljust(width)} | {right[:width]}")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="recipe files, or folders searched for recipes")
    parser.add_argument("--only", action="append", help="migrate exactly this recipe file; give it again for each recipe that shares an included file "
                                                         "(--only A.yaml --only B.yaml)")
    parser.add_argument("--include-private", action="store_true", help="with --only: allow the one private recipe (kept out of git) to be migrated")
    parser.add_argument("--mapping", default=None, help=f"the reviewed mapping file; it must exist when you name it (default {DEFAULT_MAPPING}, used when it exists)")
    parser.add_argument("--project-root", default=".", help="the project root (default: the current folder)")
    parser.add_argument("--apply", action="store_true", help="write the new text; without it nothing is written")
    parser.add_argument("--write-mapping", metavar="FILE", help="with --only: write a STARTER mapping for that one recipe to this NEW file (a proposal for every place that needs a name), then stop")
    parser.add_argument("--show", action="store_true", help="show the old and the new text side by side (always on with --only)")
    parser.add_argument("--finish-interrupted", action="store_true", help="with --apply: finish the interrupted run that holds the recipes named, exactly as it was "
                                                                          "planned (the mapping file is not read)")
    parser.add_argument("--no-backup", action="store_true", help="with --apply: do not copy the originals beside the files (they are in git)")
    parser.add_argument("--report", help="write the list to this NEW file under tmpAI/")
    args = parser.parse_args(argv)
    project = Path(args.project_root)
    if args.include_private and not args.only:
        print("REFUSED: --include-private needs --only FILE: the private recipes are named one by one, by you.", file=sys.stderr)
        return 2
    if args.only and args.paths:
        print("REFUSED: give --only FILE or paths, not both.", file=sys.stderr)
        return 2
    if not args.only and not args.paths:
        print("REFUSED: give the paths to search, or --only FILE.", file=sys.stderr)
        return 2

    if args.write_mapping and (not args.only or len(args.only) != 1):
        print("REFUSED: --write-mapping needs one --only FILE: a starter mapping is written for one recipe.", file=sys.stderr)
        return 2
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

    skipped: list = []
    unread: list = []
    if args.only:
        recipes = []
        for name in args.only:
            only = Path(name)
            if is_private(only) and not args.include_private:
                print(f"SKIPPED {only.name}: a private recipe is never opened in a normal run. To migrate this one file, run:\n"
                      f"  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py --only {only} --include-private --mapping <your mapping file>")
                return 0
            if not only.is_file():
                print(f"REFUSED: {only} is not a file.", file=sys.stderr)
                return 2
            if only not in recipes:
                recipes.append(only)
    else:
        recipes = find_recipes(args.paths, project, skipped, unread)
    if unread:
        print(f"NOT CHECKED: {', '.join(p.name for p in unread)} cannot be read, so it is not known whether it is a recipe.")
    for path in skipped:
        print(f"SKIPPED {path.name}: a private recipe is never opened in a normal run. To migrate this one file, run:\n"
              f"  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py --only {path} --include-private --mapping <your mapping file>")

    if args.write_mapping:
        target = Path(args.write_mapping)
        if target.exists():
            print(f"REFUSED: {target} exists; this never overwrites a file. Give a new file name.", file=sys.stderr)
            return 2
        try:
            text, _ = starter_mapping(recipes[0], mapping_key(recipes[0], project))
        except (NotPlaced, yaml.YAMLError) as exc:
            print(f"REFUSED: {recipes[0]} cannot be read for a starter mapping: {str(exc).splitlines()[0]}", file=sys.stderr)
            return 2
        if text is None:
            print(f"{recipes[0].name} needs no name: nothing was written. Run the migration without --write-mapping.")
            return 0
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "x", encoding="utf-8") as handle:
            handle.write(text)
        print(f"written: {target}. Open it, check every PROPOSAL, fill every why: '' (or delete the line), then run:\n"
              f"  PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py --only {recipes[0]}"
              + (" --include-private" if args.include_private else "") + f" --mapping {target}")
        return 0

    private_ok = bool(args.only and args.include_private)
    if args.finish_interrupted:
        return finish_interrupted(recipes, project, private_ok, args.apply)
    mapping, refusal = load_mapping(args.mapping, project)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    for recipe in (recipes if args.only and args.mapping else []):
        if mapping_key(recipe, project) not in mapping:
            print(f"REFUSED: {args.mapping} has no entry for {mapping_key(recipe, project)} (the key is the folder and the file name, relative to the project root: "
                  f"run from the project root). Its keys: {sorted(mapping) or 'none'}. Nothing was done.", file=sys.stderr)
            return 2
    old_components = old_component_names()

    lines, outcomes, refused, changed, unchanged = [], {}, [], 0, 0
    digest = mapping_digest(recipes, mapping, project)
    pending, finishing, held = [], [], set()                  # pending: the recipe files of an interrupted run; finishing: its manifests that can be finished
    for holder, plan, read_problem in interrupted_runs(recipes, project, private_ok):
        if plan is None:
            refused.append((holder, read_problem))
            lines.append(f"REFUSED {holder}: an interrupted write is waiting and cannot be finished: {read_problem}")
            held.add(real(holder))
            pending.append(holder)
            continue
        same_recipes = {real(r) for r in plan["recipes"]} == {real(r) for r in recipes}
        then = (plan.get("meta") or {}).get("mapping_digest")
        new_mapping = then is not None and then != mapping_digest([Path(r) for r in plan["recipes"]], mapping, project)
        if not same_recipes or new_mapping:
            refusal_lines = interrupted_refusal(holder, plan, recipes, new_mapping)
            print("\n".join(refusal_lines))
            return 1 if args.apply else 0
        problem = pending_problem(holder)
        for r in plan["recipes"]:
            held.add(real(r))
            pending.append(Path(r))
        if problem:
            refused.append((holder, problem))
            lines.append(f"REFUSED {holder}: an interrupted write is waiting and cannot be finished: {problem}")
        else:
            finishing.append(holder)
            lines.append(f"PENDING {holder}: an interrupted write of {len(plan['recipes'])} recipe(s) is waiting; every file was checked: --apply finishes it "
                         f"(nothing else is done to these recipes now)")
    for path in recipes:
        if real(path) in held:
            continue
        out = migrate_recipe(path, mapping.get(mapping_key(path, project)), old_components)
        if out.refused is None and out.files:
            problem = write_problem(out.files, backup=not args.no_backup, originals=out.originals)
            if problem:
                out.refused, out.files = problem, {}
        outcomes[path] = out
    shared, shared_notes = shared_include_problems(outcomes, project)
    for path, why in shared.items():
        outcomes[path].refused, outcomes[path].files = why, {}
    # a file included by two recipes that would get two different texts: both recipes are refused
    texts: dict = {}
    for path, out in outcomes.items():
        if out.refused is None:
            for target, text in out.files.items():
                texts.setdefault(target, {}).setdefault(text, []).append(path)
    for target, versions in texts.items():
        if len(versions) > 1:
            for owners in versions.values():
                for path in owners:
                    outcomes[path].refused = f"the included file {target.name} would get two different new texts from {len({o for v in versions.values() for o in v})} recipes; migrate them one at a time with a mapping that agrees"
                    outcomes[path].files = {}
    for path, out in outcomes.items():
        if out.refused:
            refused.append((path, out.refused))
            lines.append(f"REFUSED {path}: {out.refused}")
        elif out.files:
            changed += 1
            lines.append(f"CHANGES {path} ({len(out.files)} file(s))")
            lines.extend(f"    {note}" for note in out.notes)
            if args.show or args.only:
                for target in out.order:
                    old = target.read_bytes().decode("utf-8").replace("\r\n", "\n")
                    lines.extend(side_by_side(old, out.files[target].replace("\r\n", "\n"), target.name))
        else:
            unchanged += 1
        for lost in out.not_carried:
            lines.append(f"NOT CARRIED OVER {path.name}: {lost} (the mapping replaced this text; copy it by hand if you want it kept)")
        for repeat in out.repeats:
            lines.append(f"REPEAT  {path}: {repeat}")
        for need in out.unnamed:
            lines.append(f"UNNAMED {path}: {need}")
        if out.unnamed:
            lines.append(f"    To get a starter mapping with proposed names, run:\n      PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py --only {path}"
                         + (" --include-private" if is_private(path) else "") + f" --write-mapping {path.with_suffix('')}.mapping.yaml")
    lines.extend(shared_notes)
    writes = {t: x for out in outcomes.values() if out.refused is None for t, x in out.files.items()}
    apply_problem = apply_refusal(list(writes) + list(pending), project, private_ok) if (writes or pending) else None
    if apply_problem and not args.apply:
        lines.append(f"WITH --apply: {apply_problem}")
    lines.append(f"{len(recipes)} recipe file(s): {changed} change, {unchanged} unchanged, {len(refused)} refused, {len(pending)} pending; {len(writes)} file(s) to write.")
    text = "\n".join(lines)
    print(text)
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text + "\n", encoding="utf-8")

    if not args.apply:
        return 0
    if apply_problem:
        print(apply_problem, file=sys.stderr)
        return 2
    for holder in finishing:
        try:
            print(f"finished the interrupted write of {holder.name}: {len(finish_pending(holder))} file(s)")
        except NotPlaced as refusal_text:
            print(f"REFUSED {holder}: {refusal_text}", file=sys.stderr)
            return 2
    items = [(path, out.files, out.order, out.originals) for path, out in outcomes.items() if out.refused is None and out.files]
    if items:                                                          # the whole run is ONE write with ONE manifest (M-2)
        try:
            write_run(items, backup=not args.no_backup, meta={"command": command_tokens(args), "mapping_digest": digest}, named=recipes)
        except NotPlaced as refusal_text:
            print(f"REFUSED {items[0][0]}: {refusal_text}", file=sys.stderr)
            return 2
    kept = [f"{path.name}" for path, _ in refused]
    if writes:
        print(f"written: {len(writes)} file(s)" + ("" if args.no_backup else "; the originals are beside them as <name>.before-from") + ".")
    elif refused:
        print("nothing was written: every recipe named was refused (the reasons are above); the files are as they were.")
    else:
        print("nothing to write: nothing needed a change (an earlier run may have done it already).")
    if writes and kept:
        print(f"not written (refused, left as they were): {', '.join(kept)}.")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
