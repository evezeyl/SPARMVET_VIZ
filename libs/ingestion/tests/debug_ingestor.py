#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# ADR-016: Use Package-First Authority (Editable Installs)
project_root = Path(__file__).resolve().parent.parent.parent.parent
# if str(project_root) not in sys.path:
# STRICT BAN: sys.path.append / sys.path.insert are explicitly forbidden. Rely on pip install -e.

try:
    from ingestion.ingestor import ingest
    from utils.config_loader import ConfigManager
    from utils.example_data import example_data_file_of, read_example_data
except ImportError as e:
    print(f"❌ ERROR: Ingestion imports failed. Check .venv install. {e}")
    sys.exit(1)


def test_ingestion(data_analysis_recipe_path: str, base: str | None = None):
    """
    A developer utility for the Ingestion layer.
    It reads the data files the example-data file of the recipe lists (`<recipe id>.data.yaml`, next to it; W5: the recipe names no data file,
    D-0967, D-1022), relative to `base` (default: the recipe's own folder, D-1148), and compares the columns to the declared `input_fields`.
    It DOES NOT execute data wrangling (Transformer layer).
    """
    print(f"\n[{'*'*40}]")
    print(f" TESTING INGESTION LAYER")
    print(f"[{'*'*40}]\n")

    try:
        config = ConfigManager(data_analysis_recipe_path)
    except Exception as e:
        print(f"❌ Failed to load data analysis recipe configuration: {e}")
        sys.exit(1)

    schemas = config.get_data_schemas()
    if not schemas:
        print("❌ No 'data_schemas' found in the configuration.")
        sys.exit(1)

    listing = read_example_data(example_data_file_of(data_analysis_recipe_path), str(config.raw_config.get("id")), None, base=base, project=Path.cwd())
    for problem in listing.problems:
        print(f"⚠️ {problem}")

    for dataset_name, definitions in schemas.items():
        print(f"\n[{dataset_name.upper()}]")

        # 1. Use the official Ingestor to load the data
        try:
            entry = listing.entries.get(dataset_name)
            if entry is None or not entry.usable:
                print(f"  └── ⚠️ no usable file in the example-data file: {entry.problem if entry else 'not listed'}")
                continue
            lf = ingest(entry.path, dataset_name, definitions)
            print(f"  └── 📥 Successfully ingested {entry.path.name}")
        except FileNotFoundError as e:
            print(f"  └── ⚠️ {e}")
            continue
        except Exception as e:
            print(f"  └── ❌ {e}")
            continue

        # ADR-013: Map and validate against 'input_fields'
        fields_schema = definitions.get(
            "input_fields") or definitions.get("fields") or {}
        raw_cols = lf.columns
        print(
            f"  └── Found {len(raw_cols)} columns on disk vs {len(fields_schema)} declared in YAML.")

        # 3. Preview Data (Raw)
        print("\n  [RAW INGESTED PREVIEW:]")
        print(lf.head(5).collect())
        print("\n" + "-"*40)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test Dashboard Ingestion.")
    parser.add_argument("--yaml", type=str, required=True,
                        help="Path to the master data analysis recipe YAML file.")
    parser.add_argument("--base", type=str, default=None,
                        help="The folder the paths of the example-data file are relative to (default: the folder of the recipe).")

    args = parser.parse_args()
    test_ingestion(args.yaml, args.base)
