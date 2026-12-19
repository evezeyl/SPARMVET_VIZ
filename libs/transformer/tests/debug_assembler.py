#!/usr/bin/env python3
# @deps
# provides: script:debug_assembler
# mirrors: app/modules/orchestrator.py
# consumes: libs/utils/src/utils/id_completion.py, libs/ingestion/src/ingestion/ingestor.py, libs/transformer/src/transformer/data_wrangler.py, libs/transformer/src/transformer/data_assembler.py, libs/utils/src/utils/config_loader.py (full-pipeline data analysis recipes only)
# consumed_by: libs/viz_factory/tests/debug_gallery.py, libs/transformer/tests/test_debug_assembler.py
# doc: .claude/rules/rules_agent_role_bioscientist.md#7
# @end_deps
import argparse
import os
import sys
import yaml
import polars as pl
from pathlib import Path
from typing import Dict
from datetime import datetime

# ADR-016: Use Package-First Authority (Editable Installs)
# Ensure project root is in sys.path for fallback
project_root = Path(__file__).resolve().parent.parent.parent.parent
# if str(project_root) not in sys.path:
# STRICT BAN: sys.path.append / sys.path.insert are explicitly forbidden. Rely on pip install -e.

try:
    from ingestion.ingestor import ingest
    from utils.example_data import example_data_file_of, read_example_data
    from utils.config_loader import ConfigManager
    from transformer.data_wrangler import DataWrangler
    from transformer.data_assembler import DataAssembler
    from transformer.anchor import write_anchor
    from utils.id_completion import complete_table, participants, read_ids, union_of
    from utils.recipe_tiers import plot_entries
except ImportError as e:
    print(
        f"❌  ERROR: [Layer 2 Runner] Core imports failed. Check .venv install. {e}")
    sys.exit(1)


def run_assembler_debug(data_analysis_recipe_path: str, base_override: str = None, tmp_dir: str = None):
    """
    Consolidated Assembly Layer Debugger (ADR 012 / ADR 018).
    Orchestrates Layer 1 (Wrangler) and Layer 2 (Assembler) execution.
    """
    print(f"\n[{'='*60}]")
    print(f" 🏗️  LAYER 2 ASSEMBLY DEBUGGER (Consolidated)")
    print(f"[{'='*60}]\n")

    # 1. Load Data Analysis Recipe
    # Full pipeline data analysis recipes use !include directives → require ConfigManager.
    # Partial test data analysis recipes (no !include) use yaml.safe_load directly.
    try:
        data_analysis_recipe_text = Path(data_analysis_recipe_path).read_text(encoding="utf-8")
        if "!include" in data_analysis_recipe_text:
            config_manager = ConfigManager(data_analysis_recipe_path)
            data_analysis_recipe = config_manager.raw_config
        else:
            data_analysis_recipe = yaml.safe_load(data_analysis_recipe_text) or {}
    except Exception as e:
        print(f"  └── ❌ Data analysis recipe Error: Failed to load {data_analysis_recipe_path}. {e}")
        sys.exit(1)

    assemblies = data_analysis_recipe.get("joins", {})
    if not assemblies:
        print("  └── ❌ Error: No 'joins' found in data analysis recipe.")
        return

    # 2. The data files: those the example-data file of the recipe lists (W5: the recipe names no data file, D-0967, D-1022), relative to the base (default: the recipe's own folder, D-1148)
    base = base_override
    listing = read_example_data(example_data_file_of(data_analysis_recipe_path), str(data_analysis_recipe.get("id") or Path(data_analysis_recipe_path).stem), None, base=base,
                                allowed=None if base is None else (Path.cwd(), base))      # a base named on the command line is the caller's own folder (D-1596)
    print(f"  └── 📥 Data files: {listing.file.name} (paths relative to {base or 'the folder of the recipe'})")

    # 3. Identify all available schemas in data analysis recipe
    all_schemas = {}
    all_schemas.update(data_analysis_recipe.get("data_schemas", {}))
    # metadata_schema is a single block
    if "metadata_schema" in data_analysis_recipe:
        all_schemas["metadata_schema"] = data_analysis_recipe["metadata_schema"]
    all_schemas.update(data_analysis_recipe.get("additional_datasets_schemas", {}))

    # Global cache for all materialized assemblies in this run (ADR-024)
    assembly_results_cache: Dict[str, pl.LazyFrame] = {}

    # 4. Ingest all schemas upfront (mirrors the orchestrator: the declared types, `strip` and `null_values` are applied
    #    by the ingestion itself, then the tier-1 steps of the dataset). A failure stops the run: nothing is skipped.
    #    Before any step, every table that takes part in the completion of the ids gets a line for each entity id it lacks and its marker column
    #    (`utils.id_completion`, the same calls as `app.shared.build.read_table`): a recipe step may read a marker column, as the shipped ResFinder does.
    missing = {ds_id: (listing.entries[ds_id].problem if ds_id in listing.entries else "not listed") for ds_id in all_schemas
               if ds_id not in listing.entries or not listing.entries[ds_id].usable}
    if missing:
        raise SystemExit(f"  └── ❌ No data file for {missing} in {listing.file.name}")
    read_plain: Dict[str, pl.LazyFrame] = {ds_id: ingest(listing.entries[ds_id].path, ds_id, ds_schema) for ds_id, ds_schema in all_schemas.items()}
    parts = participants(data_analysis_recipe)
    if parts:
        read = [read_ids(read_plain[p.table], p) for p in parts]
        union = union_of(read)
        own_ids = {t.table: t.ids for t in read}
        for p in parts:
            read_plain[p.table] = complete_table(read_plain[p.table], p, union, own_ids[p.table])
    ingredients: Dict[str, pl.LazyFrame] = {}
    for ds_id, ds_schema in all_schemas.items():
        rules = DataWrangler.tier_steps(ds_schema, "tier1")
        ingredients[ds_id] = DataWrangler().run(read_plain[ds_id], rules)

    # Output folder: the same for the joins and the source tables (step 6)
    if tmp_dir:
        out_root = Path(tmp_dir)
    else:
        lineage_id = Path(data_analysis_recipe_path).stem
        date_str = datetime.now().strftime("%Y-%m-%d")
        out_root = project_root / f"tmpAI/{date_str}/{lineage_id}"

    # 5. Assembly Execution Loop
    for assembly_id, assembly_info in assemblies.items():
        print(f"\n[ASSEMBLY: {assembly_id}]")

        # a) Build ordered ingredient dict from assembly's ingredients list
        ingredients_list = assembly_info.get("ingredients", [])
        ingredient_ids = [
            item.get("dataset_id") if isinstance(item, dict) else item
            for item in ingredients_list
            if (item.get("dataset_id") if isinstance(item, dict) else item)
        ]
        # a join that names a schema the recipe does not have fails here (KeyError names it), as in the orchestrator
        assembly_ingredients = {ds_id: ingredients[ds_id] for ds_id in ingredient_ids}

        # b) Execute Assembly (Layer 2: Relational step list)
        # tier_steps reads the tiers of the join the same way as the orchestrator
        steps = DataWrangler.tier_steps(assembly_info, "tier1")

        # A step that names an ingredient the join does not hold fails in the assembler (no step is skipped).
        filtered_steps = steps

        tmp_root = out_root
        tmp_root.mkdir(parents=True, exist_ok=True)
        intermediate_parquet = str(tmp_root / f"EVE_assembly_{assembly_id}.parquet")

        print(f"  └── 🏗️  Assembling using step list: {len(filtered_steps)} steps.")

        assembler = DataAssembler(assembly_ingredients, recipe_id=Path(data_analysis_recipe_path).stem, join_id=assembly_id)
        consolidated_lf = assembler.assemble(filtered_steps)
        # the Tier 1 result, before the tier-2 steps and the contract
        # the same call as the orchestrator: a refused `validate` of a join is explained in plain words (join_diagnosis)
        write_anchor(consolidated_lf, intermediate_parquet, decision_hash="debug_assembler", join_checks=assembler.join_checks)
        tier2 = DataWrangler.tier_steps(assembly_info, "tier2")
        if tier2:
            print(f"  └── 🌿 Tier 2: {len(tier2)} steps.")
            consolidated_lf = DataWrangler().run(consolidated_lf, tier2)

        # d) Collect and persist the contracted result for downstream use.
        # - Parquet: consumed by debug_gallery.py (viz rendering audit)
        # - TSV:     human-readable audit export (open in spreadsheet)
        # Both hold the published columns: the last step of tier 1 is the polars_select of the join.
        contracted_parquet = str(tmp_root / f"EVE_contracted_{assembly_id}.parquet")
        contracted_tsv = str(tmp_root / f"EVE_contracted_{assembly_id}.tsv")

        df = consolidated_lf.collect()
        df.write_parquet(contracted_parquet)
        df.write_csv(contracted_tsv, separator="\t")

        print(f"  └── 💾 Contracted parquet: {contracted_parquet}")
        print(f"  └── 📄 Contracted TSV (audit): {contracted_tsv}")

        # Cache contracted result for downstream assemblies in this run
        assembly_results_cache[assembly_id] = df.lazy()

        # e) Inspection
        print(f"\n  [ASSEMBLY PREVIEW: {assembly_id}]")
        print(f"  └── Final Schema: {df.schema}")
        print(df.head(5))
        print(f"  └── ✅ Final: {len(df.columns)} columns, {len(df)} rows.")


    # 6. Source tables that a plot reads directly (its target_dataset is a data_schema, not a join): the gallery looks for
    #    their contracted file under the join's name (debug_gallery.resolve_data). What the plot reads is the table after its
    #    tier 1 (above) and its tier 2; a plot's own tier 3 is not applied here. A join with the same name is written in step 5.
    direct = []
    for plot_id, entry in plot_entries(data_analysis_recipe).items():
        target = entry.get("target_dataset") if isinstance(entry, dict) else None
        if target and target in all_schemas and target not in assemblies and target not in direct:
            direct.append(target)
    out_root.mkdir(parents=True, exist_ok=True)
    for table in direct:
        table_lf = ingredients[table]
        tier2 = DataWrangler.tier_steps(all_schemas[table], "tier2")
        if tier2:
            table_lf = DataWrangler().run(table_lf, tier2)
        df = table_lf.collect()
        df.write_parquet(out_root / f"EVE_contracted_{table}.parquet")
        df.write_csv(out_root / f"EVE_contracted_{table}.tsv", separator="\t")
        print(f"\n[SOURCE TABLE: {table}] (read directly by a plot): {df.height} rows, {len(df.columns)} columns")

    print(f"\n[{'='*60}]")
    print(f" ✅ ALL ASSEMBLY STEPS COMPLETE.")
    print(f"[{'='*60}]\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Consolidated Assembly Layer Debugger (ADR 012/018)")
    parser.add_argument("--data-analysis-recipe", required=True,
                        help="Path to pipeline data analysis recipe YAML.")
    parser.add_argument(
        "--base", help="The folder the paths of the example-data file are relative to (default: the folder of the recipe).")
    parser.add_argument(
        "--tmp", default=None,
        help="Output directory for parquet/TSV files (default: <project_root>/tmp/).")
    parser.add_argument(
        "--output", default=None,
        help="Output path (file or directory). If a file path is given, the parent "
             "directory is used as the output directory. Overrides --tmp.")

    args = parser.parse_args()
    # --output takes precedence; resolve to directory if a file path was given
    out = args.output or args.tmp
    if out:
        p = Path(out)
        out = str(p.parent) if p.suffix else str(p)
    run_assembler_debug(args.data_analysis_recipe, args.base, out)
