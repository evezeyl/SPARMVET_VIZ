# engine: python-polars (builds the tables of every shipped recipe to compare them before and after a change of how data files are named)
"""Join identity of the shipped recipes (slice W5: the recipe holds no data path; D-0967 to D-0970).

Records, for every shipped data analysis template (the folders below) and every Gallery example, what must NOT move when the data
paths leave the recipes and go to the example-data files (`<template id>.data.yaml`, D-1022):

- the joins: for every join, its `from:` tables in order and its join steps (action, right table, keys, kind);
- which tables read the same file: the groups of tables whose data files have the same content (D-0969: by the content, never the path);
- the rows: the Tier 1 and Tier 2 table of every table and join, and the table of every plot (rows, ordered columns and types, a content
  hash; the record of `golden_baseline.py`);
- the keys of the stored tables (the Tier 1 key of each table, the key of each named T2 and T3, the key of the place each plot reads), split into their labelled parts (`E`, `rC`, `dC`, `s2`, `s3`, `a1`...).

The baseline was recorded on `dev` at 37a19997, BEFORE slice W5, when the recipes still named their files (`source.path`). The check
after W5 compares everything except the part `rC` of a key (the definition of a table: it holds the recipe text of the table, and the
text changed: its `source` lost its `path`) and the part `E` (the engine versions, which move with an upgrade, not with W5). A key that
holds "NOFILE" is refused (D-0970). Every table must have a file, so the baseline holds none.

The baseline was made with commit 6eebaadd, whose script read `source.path`; that version does not run on dev (it builds `DataOrchestrator(folder)` without the data folder), so regenerate the baseline only with a script of the new form.

The golden was regenerated for the `from:` format (FROM-FINISH, 2026-12-20) and compared with the one of `dev`: the Gallery record is equal; the groups of tables
that read one file and the list of tables with a file are equal in all 9 templates; the rows, ordered columns, types and hash of every plot (33) and of every
table of tier 1 that exists in both are equal; the joins differ only in the key (`ingredients` is now `from`); the old tier 2 records of tables are now records of
the named tier 2 places, each with the same hash as the old record it replaces (11 of 13; `one_row_per_sample` and `plasmid_counts` are steps that were written
in the plots and are now named places, the plots keep their hash); the part `E` and `rC` of the keys differ by design (versions, recipe text) and the keys are
now listed by place (`places`) instead of by plot.

The content hash depends on the Polars version (recorded): regenerate when Polars changes and say why in the commit.

Usage (from the project root; the data paths are relative to it):
  PYTHONPATH=. ./.venv/bin/python assets/scripts/join_identity.py --out app/tests/golden/join_identity.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/join_identity.py --check app/tests/golden/join_identity.json
"""
import argparse
import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
# the demo recipes were removed from the repository; the cgMLST recipe now lives in testing/recipes (D-0882: USER_DIRECTORY data is not in git)
TEMPLATE_FOLDERS = ("testing/recipes", "testing/recipes/retest")
GALLERY = "assets/gallery_data"
from utils import action_names  # noqa: E402 - the names of the join actions are read from the one list (stage 0, D-0458)

JOIN_ACTIONS = (action_names.JOIN, action_names.JOIN_ASOF, action_names.JOIN_WHERE)
# The parts of a key that W5 may change: rC (the recipe text of the table) and E (the engine versions; they move with an upgrade, not with W5).
PARTS_NOT_COMPARED = ("rC", "E")


def _golden():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def template_ids(folder: Path) -> list[str]:
    from utils.example_data import example_data_file_of, is_example_data_file
    # a template with no example-data file names no data: there are no rows and no data keys to record (D-1022)
    return sorted(p.stem for p in folder.glob("*.yaml") if not is_example_data_file(p) and example_data_file_of(p).is_file())


def joins_of(raw: dict) -> dict:
    """{join: {"from": [the tables of the join, in order], "steps": [the join steps, only the keys that decide the join]}}."""
    out = {}
    for name, body in (raw.get("joins") or {}).items():
        steps = ((body or {}).get("tier1") or {}).get("steps") or []
        kept = []
        for step in steps:
            if isinstance(step, dict) and step.get("action") in JOIN_ACTIONS:
                kept.append({k: step.get(k) for k in ("action", "right_ingredient", "on", "left_on", "right_on", "how", "by", "strategy", "predicates")
                             if step.get(k) is not None})
        out[name] = {"from": list((body or {}).get("from") or []), "steps": kept}
    return out


def same_file_groups(file_hashes: dict) -> list[list[str]]:
    """The groups of tables whose files have the same content (two or more tables), sorted."""
    groups: dict[str, list[str]] = {}
    for table, sha in file_hashes.items():
        groups.setdefault(sha, []).append(table)
    return sorted(sorted(g) for g in groups.values() if len(g) > 1)


def key_parts(key: str) -> dict:
    """{label: part} of a key made of labelled parts joined by dots (`E-...`, `rC-...`)."""
    parts = {}
    for piece in key.split("."):
        label, _, _ = piece.partition("-")
        parts.setdefault(label, []).append(piece)
    return parts


def keys_record(keys) -> dict:
    return {"tier1": {t: key_parts(k) for t, k in sorted(keys.tier1_keys.items())},
            "places": {t: key_parts(k) for t, k in sorted(keys.place_keys.items())},
            "plots": {p: key_parts(k) for p, k in sorted(keys.plot_keys.items())},
            "raw": sorted(list(keys.tier1_keys.values()) + list(keys.place_keys.values()) + list(keys.plot_keys.values()))}


def template_record(recipe_id: str, folder: Path) -> dict:
    """Joins, the groups of tables that read the same file, the keys and the rows of one template."""
    from utils.table_keys import clear_data_analysis_recipe_cache, dataset_file_hashes, load_data_analysis_recipe
    from app.modules.orchestrator import DataOrchestrator
    gb = _golden()
    clear_data_analysis_recipe_cache()
    record: dict = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            raw = load_data_analysis_recipe(folder / f"{recipe_id}.yaml").raw
    except BaseException as exc:  # noqa: BLE001 - a template that cannot load is part of the record
        return {"load": gb.error_record(exc)}
    record["joins"] = joins_of(raw)
    orchestrator = DataOrchestrator(folder)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            hashes = dataset_file_hashes(orchestrator.get_source_files(recipe_id))
            keys = orchestrator.compute_data_analysis_recipe_keys(recipe_id)
        record["tables_with_a_file"] = sorted(hashes)
        record["same_file"] = same_file_groups(hashes)
        record["keys"] = keys_record(keys)
    except BaseException as exc:  # noqa: BLE001
        record["keys"] = gb.error_record(exc)
    record["rows"] = gb.build_recipe(recipe_id, folder, with_plots=True)
    return record


def gallery_record(example_dir: Path) -> dict:
    """The table the plot of a Gallery example reads (by the app's path, `gallery_examples.example_table`)."""
    from app.modules.gallery_examples import example_table
    gb = _golden()
    work = Path(tempfile.mkdtemp(prefix="join_identity_gallery_"))
    try:
        return gb.table_record(example_table(example_dir, work))
    except BaseException as exc:  # noqa: BLE001
        return gb.error_record(exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build() -> dict:
    templates = {}
    for folder in TEMPLATE_FOLDERS:
        for rid in template_ids(ROOT / folder):
            templates[f"{folder}/{rid}"] = template_record(rid, ROOT / folder)
    gallery = {d.name: gallery_record(d) for d in sorted((ROOT / GALLERY).iterdir()) if (d / "data_analysis_recipe.yaml").is_file()}
    return {"polars": pl.__version__, "templates": templates, "gallery": gallery}


def _without(parts: dict) -> dict:
    return {label: value for label, value in parts.items() if label not in PARTS_NOT_COMPARED}


def differences(expected: dict, found: dict) -> list[str]:
    """One line per difference; empty when the joins, the groups of tables that read one file, the rows and the compared key parts are the same."""
    gb = _golden()
    out: list[str] = []
    if expected.get("polars") != found.get("polars"):
        out.append(f"Polars version differs: baseline {expected.get('polars')}, now {found.get('polars')} (hashes may move)")
    for name in sorted(set(expected["templates"]) | set(found["templates"])):
        exp, got = expected["templates"].get(name), found["templates"].get(name)
        if exp is None or got is None:
            out.append(f"{name}: {'new now' if exp is None else 'not built now'}")
            continue
        if "load" in exp or "load" in got:
            if exp.get("load") != got.get("load"):
                out.append(f"{name}: load outcome differs: {exp.get('load')} -> {got.get('load')}")
            continue
        for what in ("joins", "same_file", "tables_with_a_file"):
            if exp.get(what) != got.get(what):
                out.append(f"{name}: {what} differ: {exp.get(what)} -> {got.get(what)}")
        ek, gk = exp.get("keys", {}), got.get("keys", {})
        if "error" in ek or "error" in gk:
            if ek != gk:
                out.append(f"{name}: keys: {ek.get('error', 'built')} -> {gk.get('error', 'built')}")
        else:
            for tier in ("tier1", "places", "plots"):
                for table in sorted(set(ek.get(tier, {})) | set(gk.get(tier, {}))):
                    a, b = ek.get(tier, {}).get(table), gk.get(tier, {}).get(table)
                    if a is None or b is None or _without(a) != _without(b):
                        out.append(f"{name}: key {tier} {table}: parts differ: {_without(a or {})} -> {_without(b or {})}")
        rows_diff = gb.differences({"polars": found.get("polars"), "recipes": {name: exp["rows"]}},
                                   {"polars": found.get("polars"), "recipes": {name: got["rows"]}})
        out.extend(rows_diff)
    for name in sorted(set(expected["gallery"]) | set(found["gallery"])):
        if expected["gallery"].get(name) != found["gallery"].get(name):
            out.append(f"gallery {name}: {gb.describe_change(expected['gallery'].get(name), found['gallery'].get(name))}")
    return out


def nofile_keys(found: dict) -> list[str]:
    """Every key that holds "NOFILE" (a table without a file, D-0970: there is no such state)."""
    return [f"{name}: {key}" for name, rec in found["templates"].items() for key in (rec.get("keys") or {}).get("raw", []) if "NOFILE" in key]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Record or check the joins, the tables that read one file, the rows and the keys of the shipped templates and Gallery examples (slice W5).",
        epilog="Run from the project root. Without --check the record is written to --out; with --check it is compared and the exit code is 1 on any difference.")
    parser.add_argument("--out", help="write the record to this JSON file")
    parser.add_argument("--check", help="compare with this JSON file")
    args = parser.parse_args()
    if not args.out and not args.check:
        parser.error("give --out or --check")
    found = build()
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {args.out}: {len(found['templates'])} templates, {len(found['gallery'])} Gallery examples")
    if args.check:
        diff = differences(json.loads(Path(args.check).read_text(encoding="utf-8")), found) + [f"NOFILE in a key: {k}" for k in nofile_keys(found)]
        for line in diff:
            print(line)
        print("identical" if not diff else f"{len(diff)} difference(s)")
        return 1 if diff else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
