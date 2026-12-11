# @deps
# provides: script:build_recipe_agent_instructions
# consumes: libs/blueprint_arch/src/blueprint_arch/recipe_agent.py (generated_text, GENERATED_FILE), app/shared/catalogues.py (checker_catalogs)
# consumed_by: app/tests/test_recipe_agent_instructions.py, config/ui/agents/recipe_agent.generated.md
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 7.1), .claude/knowledge/decision_ledger.md (D-1138, D-1141, D-1154)
# @end_deps
"""Make the generated parts of the recipe agent's instructions (structure and index): `config/ui/agents/recipe_agent.generated.md`.

The file is made from `recipe_spec.yaml`, the registries of actions and plot components (their one-line summaries) and the checker's rule of where an
action may go. Nothing in it is written by hand. Run this script after any change of the specification, of a registry entry's summary or description,
or of the checker's tier rule; a test (`app/tests/test_recipe_agent_instructions.py`) fails while the committed file differs from what this script makes.
Read the new file before you commit it: it is what the agent is told.

Examples:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/build_recipe_agent_instructions.py            # write the file
  PYTHONPATH=. ./.venv/bin/python assets/scripts/build_recipe_agent_instructions.py --check    # say whether the committed file is current (exit 1 if not)
  PYTHONPATH=. ./.venv/bin/python assets/scripts/build_recipe_agent_instructions.py --out tmpAI/x.md
"""
import argparse
import sys
from pathlib import Path

from app.shared.catalogues import checker_catalogs
from blueprint_arch.recipe_agent import GENERATED_FILE, generated_text

DEFAULT_OUT = Path("config/ui/agents") / GENERATED_FILE


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"the file to write or to check (default: {DEFAULT_OUT}, relative to the project root)")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when the file differs from what this script makes")
    args = parser.parse_args(argv)
    text = generated_text(checker_catalogs())
    if args.check:
        current = args.out.read_text(encoding="utf-8") if args.out.exists() else None
        if current == text:
            print(f"{args.out} is current.")
            return 0
        print(f"{args.out} is {'missing' if current is None else 'out of date'}: run this script without --check and read the result.", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out} ({len(text)} characters, {text.count(chr(10))} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
