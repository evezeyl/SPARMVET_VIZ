"""The gate of the `from:` rewrite (FROM-KEYWORD-FORMAT, slice S4; D-1469, 257.1): every table equals S0, every picture equals S0b, a dropped item is a difference.

`app/tests/golden/s0_old_form/` holds the records of S0 and S0b made from the recipes BEFORE the rewrite (the form with `target_dataset`, a tier 2 per table and
a tier 3 per plot). This script builds the same records from the recipes as they are now and compares, by the reviewed mapping
(`app/tests/golden/from_migration_mapping.yaml`), what must stay equal and lists the few fields that may change:

  - every recipe, plot, T1 table and T2 table of S0 must be there now (the list of S0 is compared with the list now, both ways: a plot or a table that was DROPPED or
    ADDED is a difference); the old T2 of a table is compared with the named T2 the mapping gives it (or with the T1 when the table had no T2);
  - rows, columns with their types and sha256 (row order kept) of every plot table and of every table are equal;
  - `reads.place` is unchanged, and `reads.table` is the place the plot's `from:` names (the mapping);
  - the named T2s that are new are exactly those the mapping takes from plot steps;
  - every Gallery example: place, table, plot, rows, columns, sha256 and the decoded picture pixels are equal;
  - every picture of a plot equals S0b pixel for pixel (the same list of plots); every component picture equals the one of its OLD name.
The comparison ENDS for a recipe whose data changed (Eve, 2026-12-25, item 529): such a recipe is named in `LEFT_OUT` with its reason, its frozen records are
not rewritten, and every recipe that is not named there is compared.
The comparison of the files themselves is `compare_*`; the build of the records is `golden_baseline.py`. Exit code 1 on any difference.

Usage:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_vs_s0.py [--no-pictures] [--old-dir app/tests/golden/s0_old_form]
"""
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OLD_DIR = "app/tests/golden/s0_old_form"
MAPPING = "app/tests/golden/from_migration_mapping.yaml"
TABLE_KEYS = ("rows", "columns", "sha256")
# The recipes that are no longer compared with S0 and S0b (Eve, 2026-12-25, item 529: the comparison ends for the recipes whose data change; figshare was added
# when its tables and figures were decided anew, items 656 and 671 to 683, its data unchanged). Key:
# "<set> <recipe id>"; value: why, in one plain line. One entry is enough to take a recipe out, of this comparison and of
# `app/tests/test_from_s0_mapping.py`. The list is pinned in `app/tests/test_golden_vs_s0.py`.
LEFT_OUT = {
    "testing/recipes figshare_integration": "its joins and its three figures were replaced (items 656 and 671 to 683: tests and genes no longer joined, column renamed, replicons left out)",
    "testing/recipes cgmlst_hamming": "its data files changed (testing/data/cgmlst_hamming/: 50 invented samples, item 527)",
    "testing/recipes 1_test_data_ST22_dummy": "its data files changed (testing/data/1_test_data_ST22_dummy/: the invented set), and its figures with items 528 and 531",
    "testing/recipes 3_test_no_joins": "it reads testing/data/1_test_data_ST22_dummy/test_data_MLST_results_20260307_105756.tsv, which changed with the demo data",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_dirty": "its data files changed (app/tests/equality/data/dirty/, made from the demo data); a copy of the demo recipe",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_dirty_no_null_text": "its data files changed (app/tests/equality/data/dirty/, made from the demo data); a copy of the demo recipe",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_emptied": "its data files changed (app/tests/equality/data/emptied/, made from the demo data); a copy of the demo recipe",
}
# Component pictures that moved on purpose after S0 (new name -> why); `test_golden_s0b_pictures.py` still checks their pixels.
CHANGED_COMPONENTS_AFTER_S0 = {
    "modif_theme_void": "the app's computed axis text drew y tick labels over a written theme_void; what the recipe writes wins (plot_config_cascade.md 6.1)",
    "plotnine_theme_void": "as modif_theme_void",
    "plotnine_geom_errorbar": "its example now maps columns the layer can show (the S0 picture was empty or cut); the ranges fill the axis",
    "plotnine_geom_linerange": "as plotnine_geom_errorbar",
    "plotnine_geom_ribbon": "as plotnine_geom_errorbar",
    "plotnine_scale_linetype": "its example now maps columns the layer can show (the S0 picture was empty or cut); lines, not points",
    "plotnine_scale_linetype_discrete": "as plotnine_scale_linetype",
    "plotnine_scale_linetype_identity": "as plotnine_scale_linetype",
    "plotnine_scale_linetype_manual": "as plotnine_scale_linetype",
    "plotnine_scale_x_discrete": "its example now maps columns the layer can show (the S0 picture was empty or cut); the points at their categories",
    "plotnine_scale_y_discrete": "as plotnine_scale_x_discrete",
}
# Components removed from the app after S0 (old name -> why). Only one whose record is a refusal is left out: a removed component that drew a
# picture stays a difference.
REMOVED_COMPONENTS_AFTER_S0 = {
    "guide_label": "it never drew: plotnine's guide_legend has no `labels`; a recipe that names it is refused (viz_factory.old_names)",
}
CHANGED_AFTER_S0 = {
    "testing/recipes 1_test_data_ST22_dummy": {
        "removed_plots": {"virulence_variants"},
        "new_plots": {"virulence_by_sequence_type"},
        "new_tables": {"Virulence_by_ST"},
        "new_t2": {"gene_share_by_st"},
    },
}
# D-0113 (a NaN identity or overlap is never a hit): the two DIRTY equality recipes read files that hold NaN hits on purpose, which S0 let through as hits: 2 ResFinder lines
# (sample 70113871, sul2 and aac(3)-VIa) and 1 PlasmidFinder line (sample 93342950, IncFIC(FII)). The excuse names each table and plot and HOW MANY ROWS it has fewer; its
# columns must be those of S0. Any other count or column is a difference. The values are held by from_s0_golden.json and the hand-written reference (app/tests/equality);
# S0 holds only a hash of each table, so they cannot be named row by row here.
_NAN_HITS = {"fewer_rows_tables": {"ResFinder": 2, "ResFinder_with_metadata": 2, "PlasmidFinder_with_metadata": 1}, "fewer_rows_plots": {"plasmid_by_country": 1}}
CHANGED_AFTER_S0.update({f"app/tests/equality/recipes 1_test_data_ST22_dummy_{kind}": _NAN_HITS for kind in ("dirty", "dirty_no_null_text")})
# A column that a decision ADDED to tables after S0 (D-0111, D-0112, 2026-12-23: the ResFinder accession is declared, so that equal hits can be ordered by it). A table
# of a recipe named here that differs from S0 is equal when the same table WITHOUT the column is equal to the record of S0: rows, columns, types, values and row order.
# S0 itself is never rewritten, and a table of S0 that already had the column is compared with it in place.
ADDED_AFTER_S0 = {label: ("accession",) for label in (
    "testing/recipes 1_test_data_ST22_dummy",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_dirty",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_dirty_no_null_text",
    "app/tests/equality/recipes 1_test_data_ST22_dummy_emptied",
)}
WITHOUT_ADDED = "without_added"      # the key of a record built now that holds the record of the table without the added columns

# The words of a table failure that a decision changed after S0 (D-1766: every message names a place as HOME does). Key: "<set> <recipe id>", then the table. Value: the start of
# the record of S0 and the start that the record built now must have instead. Everything after the start (the step, the column, the columns that are there) must be that of S0.
ERROR_WORDS_AFTER_S0 = {"testing/recipes/retest retest_bad_select_column": {
    "Genes_joined": ("TransformationError: The tier 1 of the table 'Genes' cannot be built: ", "TransformationError: T1: Genes (table) cannot be built: "),
}}


def same_failure(old: dict | None, new: dict | None, words: tuple[str, str] | None) -> bool:
    """A table that did not build at S0 and does not build now, for the same reason, told with the words of `words`. A record cuts an error at a fixed length, so the shorter new
    start leaves more of the reason: the reason of S0 must be the start of the reason now."""
    if words is None or not (isinstance(old, dict) and isinstance(new, dict) and set(old) == set(new) == {"error"}):
        return False
    was, now = words
    return old["error"].startswith(was) and new["error"].startswith(now) and new["error"][len(now):].startswith(old["error"][len(was):])


def _gb():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same_table(old: dict | None, new: dict | None) -> bool:
    if old is None or new is None:
        return False
    if "error" in old or "error" in new:
        return old == new
    return all(old.get(k) == new.get(k) for k in TABLE_KEYS)


def compare_recipe(set_name: str, rid: str, old: dict, new: dict | None, mapping: dict) -> list[str]:
    """The differences of one recipe."""
    label = f"{set_name} {rid}"
    if new is None:
        return [f"{label}: recipe of S0 not built now"]
    if "load" in old or "load" in new:
        return [] if old.get("load") == new.get("load") else [f"{label}: load outcome {old.get('load')} -> {new.get('load')}"]
    entry = mapping.get(f"{set_name}::{rid}", {})
    places = entry.get("places", {})
    from_of = {p: v["from"] for p, v in entry.get("plots", {}).items()}
    merged = {j: m["into"] for m in entry.get("join_merges", []) for j in m.get("tables", [])}
    t2_of = {p["take"]["tier2_of"]: pid for pid, p in places.items() if p.get("take", {}).get("tier2_of")}
    from_plot_steps = {pid for pid, p in places.items() if p.get("take", {}).get("plot") and p["kind"] == "named_t2"}
    out: list[str] = []

    def table_name(name: str) -> str:
        return merged.get(name, name)

    for table, rec in old.get("t1", {}).items():
        if same_failure(rec, new["t1"].get(table_name(table)), ERROR_WORDS_AFTER_S0.get(label, {}).get(table)):
            continue
        if not same_table(rec, new["t1"].get(table_name(table))):
            out.append(f"{label}: T1 of {table} differs or is not there")
    for table, rec in old.get("t2", {}).items():
        found = new["t2"].get(t2_of[table]) if table in t2_of else new["t1"].get(table_name(table))      # no tier 2 before: the T2 was the T1
        if not same_table(rec, found):
            out.append(f"{label}: T2 of {table} differs or is not there (named T2 {t2_of.get(table)})")
    old_tables = {table_name(t) for t in old.get("t1", {})}
    place_tables = {p["table"] for p in places.values()}      # the table of a named place is recorded too (its T1 is new as a record, not as a value)
    for table in sorted(set(new["t1"]) - old_tables - place_tables):
        out.append(f"{label}: T1 of {table} is new (not in S0)")
    expected_new = from_plot_steps | set(t2_of.values())
    for pid in sorted(set(new["t2"]) - expected_new):
        out.append(f"{label}: named T2 {pid} is new and the mapping does not take it from plot steps")
    for pid in sorted(expected_new - set(new["t2"])):
        out.append(f"{label}: named T2 {pid} of the mapping is not built")
    for plot in sorted(set(old.get("plots", {})) | set(new.get("plots", {}))):
        if old.get("plots", {}).get(plot) != new.get("plots", {}).get(plot):
            out.append(f"{label}: plot {plot} differs, was dropped or is new")
    for plot in sorted(set(old.get("reads", {})) | set(new.get("reads", {}))):
        o, n = old.get("reads", {}).get(plot), new.get("reads", {}).get(plot)
        if o is None or n is None or not same_table(o, n):
            out.append(f"{label}: table read by {plot} differs, was dropped or is new")
            continue
        if "place" not in o:
            continue
        if o["place"] != n["place"]:
            out.append(f"{label}: place of {plot} {o['place']} -> {n['place']}")
        if n["table"] != from_of.get(plot, o["table"]):
            out.append(f"{label}: {plot} reads place {n['table']}, the mapping says {from_of.get(plot, o['table'])}")
    return out


def compare_sets(old_baseline: dict, old_s0: dict, new_baseline: dict, new_s0: dict, mapping: dict) -> list[str]:
    out: list[str] = []
    pairs = [("testing/recipes", old_baseline["recipes"], new_baseline["recipes"])]
    for set_name, body in old_s0["sets"].items():
        pairs.append((set_name, body["recipes"], new_s0["sets"].get(set_name, {}).get("recipes", {})))
    for set_name, old_recipes, new_recipes in pairs:
        for rid in sorted(set(old_recipes) | set(new_recipes)):
            if f"{set_name} {rid}" in LEFT_OUT:
                continue
            if rid not in old_recipes:
                out.append(f"{set_name} {rid}: recipe is new (not in S0)")
                continue
            out += compare_recipe(set_name, rid, old_recipes[rid], new_recipes.get(rid), mapping)
    for name in sorted(set(old_s0["gallery"]) | set(new_s0.get("gallery", {}))):
        o, n = old_s0["gallery"].get(name), new_s0.get("gallery", {}).get(name)
        keys = ("plot", "place", "table", "rows", "columns", "sha256", "picture")
        if o is None or n is None or "error" in o or "error" in n:
            if o != n:
                out.append(f"gallery {name}: {'new' if o is None else 'not built now' if n is None else 'record differs'}")
        elif any(o[k] != n[k] for k in keys):
            out.append(f"gallery {name}: " + ", ".join(k for k in keys if o[k] != n[k]) + " differ")
    return out


def _unnamed(text: str, old_name: str, new_name: str) -> str:
    """An error text with the name of its component taken out (the new name first: it holds the old one), so that a renamed component can have the same error."""
    return text.replace(new_name, "X").replace(old_name, "X")[:90]      # the record keeps the first 160 characters, and a longer name moves the cut


def compare_pictures(old: dict, new: dict, old_names: dict) -> list[str]:
    out: list[str] = []
    for set_name in sorted(set(old["sets"]) | set(new["sets"])):
        o_set, n_set = old["sets"].get(set_name), new["sets"].get(set_name)
        if o_set is None or n_set is None:
            out.append(f"{set_name}: picture set missing")
            continue
        for rid in sorted(set(o_set["recipes"]) | set(n_set["recipes"])):
            if f"{set_name} {rid}" in LEFT_OUT:
                continue
            o, n = o_set["recipes"].get(rid), n_set["recipes"].get(rid)
            if o is None or n is None or "load" in o or "load" in n:
                if o != n:
                    out.append(f"{set_name} {rid}: recipe not drawn the same")
                continue
            for plot in sorted(set(o["pictures"]) | set(n["pictures"])):
                if o["pictures"].get(plot) != n["pictures"].get(plot):
                    out.append(f"{set_name} {rid} plot {plot}: picture differs, was dropped or is new")
    for name, rec in old.get("components", {}).items():
        new_name = old_names.get(name, name)
        if new_name in CHANGED_COMPONENTS_AFTER_S0 or (name in REMOVED_COMPONENTS_AFTER_S0 and "error" in rec):
            continue
        found = new.get("components", {}).get(new_name)
        if found is None:
            out.append(f"component {name}: not recorded under {new_name}")
        elif rec != found and not ("error" in rec and "error" in found and _unnamed(rec["error"], name, new_name) == _unnamed(found["error"], name, new_name)):
            out.append(f"component {name} -> {new_name}: picture differs")
    return out


def build_now(gb, with_pictures: bool) -> dict:
    old_cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        root = Path("testing/recipes")
        baseline = gb.build(root, gb.recipe_ids(root), with_plots=True)
        sets = gb.build_sets([Path(f) for f in ("testing/recipes/retest", "app/tests/equality/recipes", "app/tests/fixtures")], Path("assets/gallery_data"))
        found = {"baseline": baseline, "s0": sets}
        if with_pictures:
            found["pictures"] = gb.build_pictures([Path(f) for f in gb.PICTURE_SETS], drawings=1)
        return found
    finally:
        os.chdir(old_cwd)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--old-dir", default=OLD_DIR, help=f"the S0 and S0b records of the form before from: (default {OLD_DIR})")
    parser.add_argument("--mapping", default=MAPPING)
    parser.add_argument("--no-pictures", action="store_true", help="skip the drawing of the plot and component pictures (the tables and the Gallery are still compared)")
    args = parser.parse_args()
    from viz_factory.old_names import old_component_names
    gb = _gb()
    old_dir = ROOT / args.old_dir
    old = {name: json.loads((old_dir / f"{name}.json").read_text(encoding="utf-8")) for name in ("baseline", "from_s0_golden", "from_s0b_pictures")}
    mapping = yaml.safe_load((ROOT / args.mapping).read_text(encoding="utf-8"))["recipes"]
    found = build_now(gb, not args.no_pictures)
    lines = compare_sets(old["baseline"], old["from_s0_golden"], found["baseline"], found["s0"], mapping)
    if not args.no_pictures:
        lines += compare_pictures(old["from_s0b_pictures"], found["pictures"], old_component_names())
    for label, why in LEFT_OUT.items():
        print(f"not compared: {label}: {why}")
    for line in lines:
        print(line)
    print("equal to S0 and S0b" if not lines else f"{len(lines)} difference(s)")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
