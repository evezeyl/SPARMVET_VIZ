"""Load one data analysis recipe as the app loads it (with its `!include` files) and print what it holds.

Printed: every table with its number of declared fields, the steps of its tier 1 and its named places of tier 2 and
tier 3; then every group with its plots and the place each plot reads. It checks nothing (the recipe check does,
`scripts/audit_recipe_check.py`). Exit code 1 with one line when the recipe cannot be loaded.

Example:
  PYTHONPATH=. ./.venv/bin/python libs/utils/tests/debug_config_loader.py --yaml testing/recipes/1_test_data_ST22_dummy.yaml
"""
import argparse
import sys

from utils.config_loader import ConfigManager

_TABLE_SECTIONS = ("data_schemas", "additional_datasets_schemas", "joins")


def _table_lines(name: str, table: dict) -> list[str]:
    fields = table.get("input_fields")
    what = f"{len(fields)} input fields, " if fields is not None else ""
    lines = [f"  {name}: {what}{len((table.get('tier1') or {}).get('steps') or [])} tier 1 steps"]
    for tier in ("tier2", "tier3"):
        for place, entry in (table.get(tier) or {}).items():
            lines.append(f"    {tier} {place}: from {entry.get('from')}, {len(entry.get('steps') or [])} steps")
    return lines


def recipe_lines(raw: dict) -> list[str]:
    """The lines to print for a loaded recipe (`ConfigManager.raw_config`)."""
    lines = []
    for section in _TABLE_SECTIONS:
        lines.append(f"{section}:")
        for name, table in (raw.get(section) or {}).items():
            lines.extend(_table_lines(name, table))
    if raw.get("metadata_schema"):
        lines.append("metadata:")
        lines.extend(_table_lines("metadata_schema", raw["metadata_schema"]))
    lines.append("analysis_groups:")
    for group, entry in (raw.get("analysis_groups") or {}).items():
        lines.append(f"  {group}:")
        lines.extend(f"    {plot}: from {spec.get('from')}" for plot, spec in (entry.get("plots") or {}).items())
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--yaml", required=True, help="path of the recipe file")
    args = parser.parse_args(argv)
    try:
        manager = ConfigManager(args.yaml)
    except (Exception, SystemExit) as error:
        print(f"Cannot load {args.yaml}: {error}", file=sys.stderr)
        return 1
    print("\n".join(recipe_lines(manager.raw_config)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
