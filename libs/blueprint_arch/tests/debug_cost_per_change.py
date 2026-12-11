"""Measure the cost of one change in a BLUEPRINT draft session (design of BLUEPRINT round 2, 6.1; slice S12; D-1144 asks for it).

Imports a recipe into a draft session in a scratch folder (the original is only read), then applies N edits of a value in the
main file and N edits of a value in an included fragment, each written at once, and times the parts of one change:
  - compute and check the edit (`utils.recipe_edit.change_for`: the text edit, re-read, compared with the intended recipe),
  - write the file and the journal line, each forced to disk (`Journal.commit`),
  - read the recipe again with the session's cache (only the changed file, and the main file, parsed again),
  - read the recipe again with no cache (the whole recipe, for comparison with 6.1),
  - the check in the build profile (`check_recipe`, no catalogues: as measured in 6.1).
Prints the median and the largest of each, in milliseconds. The preview of a table is slice S13's and is not measured here.

Run (from the project root):
  PYTHONPATH=<root and every lib's src> ./.venv/bin/python libs/blueprint_arch/tests/debug_cost_per_change.py --help
"""
from __future__ import annotations

import argparse
import shutil
import statistics
import time
from pathlib import Path

import yaml

from blueprint_arch.draft_session import DraftStore
from utils.recipe_check import check_recipe
from utils.recipe_edit import SetValue, include_places
from utils.recipe_loader import load_recipe


def _fragment_value(raw: dict, places: dict) -> tuple:
    """The path (in the resolved recipe) of a text value that sits in an included fragment read at one place only."""
    for file, where in places.items():
        if len(where) != 1:
            continue
        value = raw
        for part in where[0]:
            value = value[part]
        if isinstance(value, dict):
            for key, inner in value.items():
                if isinstance(inner, str):
                    return tuple(where[0]) + (key,)
    raise SystemExit("no text value in a fragment read at one place")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--recipe", default="testing/recipes/1_test_data_ST22_dummy.yaml", help="the recipe to import (default: the demo recipe)")
    parser.add_argument("--edits", type=int, default=10, help="edits per series (default 10)")
    parser.add_argument("--work", default="tmpAI/blueprint_cost", help="scratch folder, emptied first (default tmpAI/blueprint_cost)")
    args = parser.parse_args()

    work = Path(args.work)
    shutil.rmtree(work, ignore_errors=True)
    store = DraftStore(work)
    session = store.import_recipe(args.recipe).session
    raw, _ = session.recipe()
    files = 1 + len(include_places(session.recipe_file))
    lines = len(session.recipe_file.read_text(encoding="utf-8").splitlines())
    series = {"a value in the main file": ("info", "ui_label"),
              "a value in a fragment": _fragment_value(raw, include_places(session.recipe_file))}
    print(f"recipe {Path(args.recipe).name}: {files} files, main file {lines} lines; {args.edits} edits per series\n")
    for title, path in series.items():
        times = {"compute and check the edit": [], "write file and journal (fsync)": [], "read again, session cache": [],
                 "read again, no cache (6.1)": [], "check (build profile)": []}
        parsed_before = session.read_cache.parsed
        for i in range(args.edits):
            t0 = time.perf_counter()
            change = session.change(SetValue(path, f"Label {i}"))
            t1 = time.perf_counter()
            session.commit(change)
            t2 = time.perf_counter()
            raw, _ = session.recipe()
            t3 = time.perf_counter()
            load_recipe(session.recipe_file, include_root=session.recipe_folder)
            t4 = time.perf_counter()
            check_recipe(raw, profile="build", file_stem=session.recipe_id)
            t5 = time.perf_counter()
            for key, a, b in zip(times, (t0, t1, t2, t3, t4), (t1, t2, t3, t4, t5)):
                times[key].append((b - a) * 1000)
        changed = change.files[0].file.relative_to(session.recipe_folder).as_posix()
        print(f"edits of {title} (file {changed}); included files parsed again per change: "
              f"{(session.read_cache.parsed - parsed_before) / args.edits:.1f}")
        for key, values in times.items():
            print(f"  {key:34s} median {statistics.median(values):7.1f} ms   largest {max(values):7.1f} ms")
        total = sum(statistics.median(v) for k, v in times.items() if k != "read again, no cache (6.1)")
        print(f"  {'total with the cache':34s} median {total:7.1f} ms\n")
    print(yaml.safe_dump({"session": session.id, "journal changes": len(session.changes())}, sort_keys=False))


if __name__ == "__main__":
    main()
