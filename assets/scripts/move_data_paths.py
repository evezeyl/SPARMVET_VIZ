"""Move the data paths out of the recipes (slice W5; D-0967: a recipe holds no data path; D-1022: the example-data file `<template id>.data.yaml`).

For every recipe file under the folders given: the `path` of each `source` block (`source: {type: local_tsv, path: ...}`) is taken out of the recipe,
and the file it named is listed in the example-data file next to the recipe (`<file stem>.data.yaml`, holding `recipe_id` = the recipe's `id` and,
per table, the path to that file relative to the recipe's own folder, D-1148; the recipe wrote it relative to the project root). An example-data file that
already exists (slice W4b wrote one per shipped template) is reused when it lists exactly the same files; when it lists other files the script stops and
names them (nothing is written).

A Gallery example (`assets/gallery_data/<name>/data_analysis_recipe.yaml`) gets no example-data file: its data is the bundle's own `example_data.tsv`
(rules_gallery_standards.md section 1), which the Gallery reads by that rule; the script only checks that the path it removes named that file.

Only the `path` line (or the `path` item of a one-line `source: {...}`) is removed: comments, order and every other line stay as written. A `source:`
that is a column name (in `input_fields`) is never touched: a block is a data source only when it has `type: local_tsv` or `type: local_parquet`.
A source with a path in a file that is not a recipe (no `id:`; an included file) is named and nothing is written.

Without --apply nothing is written: the script lists what it would do. Run from the project root (the paths are relative to it).

Usage:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/move_data_paths.py            # list only
  PYTHONPATH=. ./.venv/bin/python assets/scripts/move_data_paths.py --apply    # write
"""
import argparse
import os
import re
import sys
from pathlib import Path

import yaml

DEFAULT_ROOTS = ("testing/recipes", "assets/gallery_data", "libs/transformer/tests/data",
                 "app/tests/equality/recipes", "app/tests/fixtures")
SOURCE_TYPES = ("local_tsv", "local_parquet")
GALLERY_RECIPE = "data_analysis_recipe.yaml"
GALLERY_DATA = "example_data.tsv"
SCHEMA_SECTIONS = ("data_schemas", "additional_datasets_schemas")


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)      # an !include is not followed: only the file's own text is moved


def _plain(text: str) -> str:
    return text[2:] if text.startswith("./") else text


def paths_of(raw: dict) -> dict:
    """{table: path as written} of the source blocks written in this file (the top-level `source` of a one-table recipe is the table of its id)."""
    found = {}
    for section in SCHEMA_SECTIONS:
        for table, body in ((raw or {}).get(section) or {}).items():
            source = body.get("source") if isinstance(body, dict) else None
            if isinstance(source, dict) and source.get("type") in SOURCE_TYPES and source.get("path"):
                found[table] = str(source["path"])
    meta = (raw or {}).get("metadata_schema")
    if isinstance(meta, dict) and isinstance(meta.get("source"), dict) and meta["source"].get("path"):
        found["metadata_schema"] = str(meta["source"]["path"])
    top = (raw or {}).get("source")
    if isinstance(top, dict) and top.get("type") in SOURCE_TYPES and top.get("path"):
        found[str(raw.get("id"))] = str(top["path"])
    return found


_FLOW = re.compile(r"(source:\s*\{)([^}]*)(\})")


def without_paths(text: str) -> str:
    """The text with the `path` of every data source removed (block style: the `path:` line inside a `source:` block that holds a `type: local_*`; flow
    style: the `path` item of `source: {...}`)."""
    lines = text.split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        flow = _FLOW.search(line)
        if flow and re.search(r"type:\s*(" + "|".join(SOURCE_TYPES) + r")", flow.group(2)):
            items = [item.strip() for item in flow.group(2).split(",")]
            kept = [item for item in items if not item.startswith("path:")]
            line = line[:flow.start(2)] + ", ".join(kept) + line[flow.end(2):]
            out.append(line)
            i += 1
            continue
        block = re.match(r"^(\s*)source:\s*(#.*)?$", line)
        if block:
            indent = len(block.group(1))
            body = []
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > indent):
                body.append(lines[j])
                j += 1
            if any(re.match(r"^\s*type:\s*(" + "|".join(SOURCE_TYPES) + r")\s*(#.*)?$", b) for b in body):
                body = [b for b in body if not re.match(r"^\s*path:", b)]
            out.append(line)
            out.extend(body)
            i = j
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def plan(roots) -> tuple:
    """(actions, problems): one action per recipe file that holds a data path, and the problems that stop the run (nothing is written when there is one)."""
    from utils.example_data import example_data_file_of, is_example_data_file, read_example_data
    actions, problems = [], []
    for root in roots:
        for path in sorted(Path(root).rglob("*.yaml")):
            if is_example_data_file(path):
                continue
            text = path.read_text(encoding="utf-8")
            try:
                raw = yaml.load(text, Loader=_Loader)
            except yaml.YAMLError as exc:
                problems.append(f"{path}: not readable YAML ({exc}); not moved")
                continue
            if not isinstance(raw, dict):
                continue
            found = paths_of(raw)
            if not found:
                continue
            if not raw.get("id"):
                problems.append(f"{path}: holds data paths ({', '.join(found)}) but is not a recipe (no id): move them by hand")
                continue
            if path.name == GALLERY_RECIPE and path.parent.parent.name == "gallery_data":
                wrong = {t: p for t, p in found.items() if Path(_plain(p)) != path.parent / GALLERY_DATA}
                if wrong:
                    problems.append(f"{path}: a Gallery example must read its own {GALLERY_DATA}; it names {wrong}")
                    continue
                actions.append((path, None, found, "gallery"))
                continue
            listing = example_data_file_of(path)
            if listing.is_file():
                read = read_example_data(listing, str(raw["id"]), None)
                listed = {t: e.text for t, e in read.entries.items()}
                same_files = {t: e.path.resolve() for t, e in read.entries.items() if e.path is not None} == {t: Path(_plain(p)).resolve() for t, p in found.items()}
                if read.problems or not same_files:
                    problems.append(f"{path}: its example-data file {listing.name} lists other files than the recipe: {listed} against {found}")
                    continue
                actions.append((path, listing, found, "reused"))
            else:
                actions.append((path, listing, found, "written"))
    return actions, problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Move the data paths of the recipes into their example-data files (slice W5, D-0967, D-1022).",
                                     epilog="Run from the project root. Without --apply nothing is written.")
    parser.add_argument("--roots", nargs="*", default=list(DEFAULT_ROOTS), help=f"folders searched for recipe files (default {' '.join(DEFAULT_ROOTS)})")
    parser.add_argument("--apply", action="store_true", help="write the example-data files and remove the paths from the recipes")
    args = parser.parse_args(argv)
    from utils.example_data import example_data_text
    actions, problems = plan(args.roots)
    for problem in problems:
        print(f"PROBLEM {problem}")
    for path, listing, found, what in actions:
        print(f"{'gallery ' if what == 'gallery' else ''}{path}: {len(found)} path(s) -> {listing.name if listing else 'the bundle file ' + GALLERY_DATA} ({what})")
    if problems:
        print(f"{len(problems)} problem(s): nothing written")
        return 1
    if not args.apply:
        print(f"{len(actions)} recipe file(s) to change; run with --apply to write")
        return 0
    edits = []
    for path, listing, found, what in actions:
        new = without_paths(path.read_text(encoding="utf-8"))
        left = paths_of(yaml.load(new, Loader=_Loader))
        if left:
            print(f"PROBLEM {path}: the paths of {sorted(left)} could not be removed from the text; nothing written")
            return 1
        edits.append((path, listing, found, what, new))
    for path, listing, found, what, new in edits:
        if what == "written":
            raw = yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)
            from_recipe = {t: os.path.relpath(Path(_plain(p)).resolve(), listing.parent.resolve()) for t, p in found.items()}
            listing.write_text(example_data_text(str(raw["id"]), from_recipe), encoding="utf-8")
        path.write_text(new, encoding="utf-8")
    print(f"{len(actions)} recipe file(s) changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
