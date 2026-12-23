"""Write, or check, the comments beside each flag in the app features files and the deployment template (question 331).

Why: the person who writes an app features file should see, beside each flag, what it requires of the other flags (for example "if on: comparison_mode_enabled,
session_management_enabled and export_enabled must be on"). The lines are NOT typed by hand: they come from the tables of `AppFeaturesValidator`
(`app/modules/app_features_validator.py`: `flag_comment_lines`, `deployment_comment_block`), the same tables the validator and the Bootloader use to enforce the
rules, so a comment cannot say something the app does not enforce. When a rule changes, run this script with --apply; `app/tests/test_flag_comments.py` fails
until the files equal the generated lines.

What it changes: only comment lines. In `config/app_features/*.yaml` the lines that start with "  # rule, if " above each flag of the `flags:` block; in
`config/deployment/templates/deployment_template.yaml` the block "App features flags locked by the deployment". No value is touched. The comment words are PROVISIONAL.

Examples:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/flag_comments.py --check          # exit 1 and name each file that differs
  PYTHONPATH=. ./.venv/bin/python assets/scripts/flag_comments.py --apply          # write the comment lines
  PYTHONPATH=. ./.venv/bin/python assets/scripts/flag_comments.py --check --root /path/to/another/checkout

Exit code: 0 when every file is as generated (or was written), 1 when --check finds a difference, 2 for a wrong argument.
"""
import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

from app.modules.app_features_validator import deployment_comment_block, flag_comment_lines

MARK = "  # rule, if "
DEPLOYMENT_REL = "config/deployment/templates/deployment_template.yaml"
APP_FEATURES_REL = "config/app_features"
BLOCK_HEAD = "# ─── App features flags locked by the deployment (optional) ───────────────────"
BEFORE_BLOCK = "# ─── Runtime ─"


def rewrite_app_features(text: str) -> str:
    """The text of an app features file with the rule comments above each flag of its `flags:` block as generated (old ones removed first)."""
    out: List[str] = []
    inside = False
    for line in text.split("\n"):
        if line.startswith(MARK):
            continue
        if line.startswith("flags:"):
            inside = True
        elif line and not line.startswith((" ", "#")):
            inside = False
        m = re.match(r"^  (\w+):", line)
        if inside and m:
            out += ["  # " + t for t in flag_comment_lines(m.group(1))]
        out.append(line)
    return "\n".join(out)


def deployment_block() -> str:
    """The block of the deployment template, header included, followed by one blank line."""
    return BLOCK_HEAD + "\n" + "\n".join(deployment_comment_block()) + "\n\n"


def rewrite_deployment(text: str) -> str:
    """The text of the deployment template with the generated block in place (replaced when there, else put before the Runtime section)."""
    if BLOCK_HEAD in text:
        start = text.index(BLOCK_HEAD)
        end = text.index("\n\n", start) + 2
        return text[:start] + deployment_block() + text[end:]
    at = text.index(BEFORE_BLOCK)
    return text[:at] + deployment_block() + text[at:]


def targets(root: Path) -> List[Tuple[Path, "callable"]]:
    files = [(p, rewrite_app_features) for p in sorted((root / APP_FEATURES_REL).glob("*.yaml"))]
    return files + [(root / DEPLOYMENT_REL, rewrite_deployment)]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="change nothing; exit 1 and name each file whose comments differ from the generated ones")
    mode.add_argument("--apply", action="store_true", help="write the generated comment lines into the files")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2], help="project root holding config/ (default: this checkout)")
    args = parser.parse_args(argv)
    differ = []
    for path, rewrite in targets(args.root):
        old = path.read_text(encoding="utf-8")
        new = rewrite(old)
        if new != old:
            differ.append(path)
            if args.apply:
                path.write_text(new, encoding="utf-8")
    for path in differ:
        print(("written: " if args.apply else "differs: ") + str(path))
    if differ and args.check:
        print("Run with --apply to write the generated comments.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
