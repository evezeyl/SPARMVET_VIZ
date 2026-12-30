"""What an audit could not look at. A check that passed over a file did not check it: the file is named and the
audit ends with exit 2, after it has shown what the other files gave.

# @deps
# provides: class:NotChecked
# consumed_by: scripts/audit_deps_verify.py, scripts/audit_docs_sync.py, assets/scripts/audit_old_words.py, assets/scripts/audit_uml_model.py
# @end_deps
"""
import sys
from pathlib import Path


class NotChecked:
    """The files and folders one run of an audit could not look at, with why."""

    def __init__(self):
        self.entries: dict[str, str] = {}

    def add(self, what: str | Path, why: object) -> None:
        self.entries.setdefault(str(what), str(why))

    def read(self, path: Path) -> str | None:
        """The text of the file, or None when it cannot be read as UTF-8 text; it is then recorded."""
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            self.add(path, exc)
            return None

    def __bool__(self) -> bool:
        return bool(self.entries)

    def report_lines(self) -> list[str]:
        """The section of a markdown report; empty when everything was read."""
        if not self.entries:
            return []
        return ["## NOT CHECKED (the result below does not cover these)", "",
                *[f"- `{what}`: {why}" for what, why in sorted(self.entries.items())], ""]

    def tell(self) -> None:
        for what, why in sorted(self.entries.items()):
            print(f"COULD NOT CHECK: {what}: {why}", file=sys.stderr)
