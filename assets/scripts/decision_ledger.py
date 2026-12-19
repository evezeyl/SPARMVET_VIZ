"""Read the decision ledger of Eve's numbered decisions and check that cited numbers exist.

The ledger is `.claude/knowledge/decision_ledger.md`. Every decision is one line that starts with
its number and has ten fields separated by " | " (the layout is explained at the top of that file):

  D-0001 | date | area | decision | source | taken by | status | relation | her words and evidence | old key

Only a line taken by EVE is DECIDED. A line taken by an AGENT is PROVISIONAL. A line whose
record does not say who decided is NOT-STATED. A line that holds a plan the review session relayed, which she has not said in her own words, is
taken by REVIEW SESSION and is RELAYED (not decided until she confirms it). A brief that starts a builder or a reviewer quotes the numbers
it depends on (`.claude/workflows/decision_compliance.md`); the hook `.claude/hooks/coordinator_guard.py`
reads them with `read_ledger` of this file, so there is one reading function, and accepts only the numbers of lines that are DECIDED and
taken by EVE (D-0159).

Why: one source of truth for what Eve decided, readable by a script, so that a brief cannot cite
a decision that does not exist.

Examples:
  ./.venv/bin/python assets/scripts/decision_ledger.py list
  ./.venv/bin/python assets/scripts/decision_ledger.py list --status PROVISIONAL
  ./.venv/bin/python assets/scripts/decision_ledger.py check D-0001 D-0108
  ./.venv/bin/python assets/scripts/decision_ledger.py check --decided D-0001 D-0108   (the hook's rule: only lines she decided)
  ./.venv/bin/python assets/scripts/decision_ledger.py --ledger /path/to/other_ledger.md check D-0001
  ./.venv/bin/python assets/scripts/decision_ledger.py add --area "HOME" --decision "..." --source "channel block M1" --taken-by EVE --evidence "her words" --dry-run

`add` writes ONE new line after the last decision line: the next free number, today's date unless --date, the status that
follows from "taken by" (EVE is DECIDED, AGENT is PROVISIONAL, NOT STATED is NOT-STATED, REVIEW SESSION is RELAYED), and the
counts of the first "**Total N: ...**" sentence of the header recomputed from the lines. A field that holds " | " or a line
break, an empty field, an unknown "taken by" or status, or a status that does not follow from "taken by" is refused and nothing
is written. The file is replaced atomically, and only after the new text read back without error. `--dry-run` prints the line and
the new counts and writes nothing. The prose of the header (the history of what was added) is not written by this command.

Several sessions may write the ledger: a real `add` holds an exclusive file lock (flock, the way `run_capped.py` locks) over
read, number, write and replace, so two adds at the same moment get two numbers. The lock is a separate file in the temporary
folder named from the real path of the ledger (not the ledger itself, because the replace changes its inode), so it holds across
worktrees only as far as they write the same file. It waits at most `LOCK_WAIT_SECONDS` (30), then refuses and names the lock
file. `--dry-run` takes no lock. Where there is no `fcntl` (Windows) there is NO lock: two adds at the same moment can then take
the same number and the second write replaces the first, so add one line at a time there.
"""
import argparse
import contextlib
import datetime
import hashlib
import os
import re
import sys
import tempfile
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # no fcntl (Windows): there is no lock there, see the module text
    fcntl = None

DEFAULT_LEDGER = Path(__file__).resolve().parents[2] / ".claude" / "knowledge" / "decision_ledger.md"
NUMBER = re.compile(r"D-\d{4}")
LINE = re.compile(r"^D-\d{4} \| ")
FIELDS = ("number", "date", "area", "decision", "source", "taken_by", "status", "relation", "evidence", "old_key")
TAKEN_BY = {"EVE", "AGENT", "NOT STATED", "REVIEW SESSION"}
STATUS = {"DECIDED", "PROVISIONAL", "NOT-STATED", "RELAYED"}
STATUS_OF_TAKEN_BY = {"EVE": "DECIDED", "AGENT": "PROVISIONAL", "NOT STATED": "NOT-STATED", "REVIEW SESSION": "RELAYED"}
LOCK_WAIT_SECONDS = 30.0
TOTAL = re.compile(r"\*\*Total (\d+): EVE (\d+), AGENT (\d+), NOT STATED (\d+), REVIEW SESSION (\d+)\.\*\*")


def read_ledger(path: Path) -> dict:
    """Return {number: {field: text}} for every decision line of the ledger.

    Raises FileNotFoundError when the file is missing and ValueError (naming the line)
    for a line that does not have the ten fields, a repeated number, an unknown "taken by" or status, or a
    status that does not follow the rule (EVE is DECIDED, AGENT is PROVISIONAL, NOT STATED is NOT-STATED).
    """
    entries = {}
    for lineno, line in enumerate(Path(path).read_text(encoding="utf-8").split("\n"), start=1):
        if not LINE.match(line):
            continue
        parts = line.split(" | ")
        if len(parts) != len(FIELDS):
            raise ValueError(f"{path}:{lineno}: {len(parts)} fields, expected {len(FIELDS)}: {line[:80]}")
        entry = dict(zip(FIELDS, (p.strip() for p in parts)))
        if entry["number"] in entries:
            raise ValueError(f"{path}:{lineno}: number {entry['number']} appears twice")
        if entry["taken_by"] not in TAKEN_BY:
            raise ValueError(f"{path}:{lineno}: taken by '{entry['taken_by']}' is not one of {sorted(TAKEN_BY)}")
        if entry["status"] not in STATUS:
            raise ValueError(f"{path}:{lineno}: status '{entry['status']}' is not one of {sorted(STATUS)}")
        expected = STATUS_OF_TAKEN_BY[entry["taken_by"]]
        if entry["status"] != expected:
            raise ValueError(f"{path}:{lineno}: taken by {entry['taken_by']} must have status {expected}, found {entry['status']}")
        entries[entry["number"]] = entry
    return entries


def _missing(numbers, entries: dict) -> list:
    return [n for n in numbers if not NUMBER.fullmatch(n) or n not in entries]


def not_decided(numbers, entries: dict) -> list:
    """Return (number, status) for each cited number that exists but is not taken by EVE and DECIDED (Eve, 2026-11-16, D-0159)."""
    return [(n, entries[n]["status"]) for n in numbers
            if n in entries and not (entries[n]["taken_by"] == "EVE" and entries[n]["status"] == "DECIDED")]


def missing_numbers(numbers, path: Path) -> list:
    """Return the cited numbers that are not in the ledger (a malformed number counts as missing), in the order given."""
    return _missing(numbers, read_ledger(path))


def _counts(entries: dict) -> tuple:
    by = lambda k: sum(1 for e in entries.values() if e["taken_by"] == k)
    return (len(entries), by("EVE"), by("AGENT"), by("NOT STATED"), by("REVIEW SESSION"))


def build_added_text(text: str, fields: dict, today: str = None) -> tuple:
    """Return (new ledger text, the new line, the new counts) for one added decision.

    `fields` holds area, decision, source, taken_by, evidence and, optionally, date, status, relation, old_key. Raises
    ValueError (plain words) for a refused field; the caller writes nothing then."""
    entries = {}
    lines = text.split("\n")
    last = None
    for index, line in enumerate(lines):
        if LINE.match(line):
            last = index
            entries[line.split(" | ", 1)[0]] = {"taken_by": line.split(" | ")[5].strip()}
    if last is None:
        raise ValueError("the ledger has no decision line to follow")
    number = "D-%04d" % (max(int(n[2:]) for n in entries) + 1)
    values = {"date": today or datetime.date.today().isoformat(), "relation": "-", "old_key": "-"}
    values.update({k: v for k, v in fields.items() if v is not None})
    taken_by = values.get("taken_by")
    if taken_by not in TAKEN_BY:
        raise ValueError(f"taken by '{taken_by}' is not one of {sorted(TAKEN_BY)}")
    values.setdefault("status", STATUS_OF_TAKEN_BY[taken_by])
    if values["status"] not in STATUS:
        raise ValueError(f"status '{values['status']}' is not one of {sorted(STATUS)}")
    if values["status"] != STATUS_OF_TAKEN_BY[taken_by]:
        raise ValueError(f"taken by {taken_by} must have status {STATUS_OF_TAKEN_BY[taken_by]}, found {values['status']}")
    for key in FIELDS[1:]:
        value = values.get(key)
        if value is None or not str(value).strip():
            raise ValueError(f"the field '{key}' is empty")
        if " | " in value or value.strip().startswith("|") or value.strip().endswith("|") or "\n" in value or "\r" in value:
            raise ValueError(f"the field '{key}' holds the separator ' | ', a '|' at its start or end, or a line break")
        values[key] = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", values["date"]):
        raise ValueError(f"the date '{values['date']}' is not written YYYY-MM-DD")
    new_line = " | ".join([number] + [values[k] for k in FIELDS[1:]])
    entries[number] = {"taken_by": taken_by}
    counts = _counts(entries)
    lines.insert(last + 1, new_line)
    new_text = "\n".join(lines)
    if not TOTAL.search(new_text):
        raise ValueError("the header has no '**Total N: EVE a, AGENT b, NOT STATED c, REVIEW SESSION d.**' sentence")
    new_text = TOTAL.sub("**Total %d: EVE %d, AGENT %d, NOT STATED %d, REVIEW SESSION %d.**" % counts, new_text, count=1)
    return new_text, new_line, counts


def lock_file_of(path: Path) -> Path:
    """The lock file of one ledger: named from its real path, in the temporary folder."""
    digest = hashlib.sha256(os.path.realpath(str(path)).encode("utf-8")).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"sparmvet_viz_decision_ledger_{digest}.lock"


@contextlib.contextmanager
def ledger_lock(path: Path, wait_seconds: float = None):
    """Hold the exclusive lock of the ledger; ValueError (plain words) when it is not free in time. No lock without fcntl."""
    if fcntl is None:
        yield
        return
    wait = LOCK_WAIT_SECONDS if wait_seconds is None else wait_seconds
    lock_path = lock_file_of(path)
    handle = open(lock_path, "a+", encoding="utf-8")
    try:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise ValueError(f"another add holds the lock {lock_path}; waited {wait:g} s, try again")
                time.sleep(0.05)
        yield
    finally:
        handle.close()  # closing releases the flock


def write_added_line(path: Path, fields: dict, dry_run: bool = False, today: str = None) -> tuple:
    """Add one line to the ledger at `path` (see the module text); returns (the new line, the new counts)."""
    path = Path(path)
    if dry_run:
        new_text, new_line, counts = build_added_text(path.read_text(encoding="utf-8"), fields, today)
        return new_line, counts
    with ledger_lock(path):
        return _write_locked(path, fields, today)


def _write_locked(path: Path, fields: dict, today: str = None) -> tuple:
    new_text, new_line, counts = build_added_text(path.read_text(encoding="utf-8"), fields, today)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as out:
            out.write(new_text)
        read_ledger(Path(temp))            # the new text must read back without error
        os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise
    return new_line, counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ledger", "--file", type=Path, default=DEFAULT_LEDGER, help="ledger file (default: .claude/knowledge/decision_ledger.md)")
    sub = ap.add_subparsers(dest="mode", required=True)
    lst = sub.add_parser("list", help="print one line per decision: number, status, taken by, date, area, start of the decision")
    lst.add_argument("--status", choices=sorted(STATUS), help="only decisions with this status")
    chk = sub.add_parser("check", help="exit 0 when every number exists in the ledger, else exit 1 and name the missing ones")
    chk.add_argument("numbers", nargs="+", help="numbers such as D-0001")
    chk.add_argument("--decided", action="store_true",
                     help="also refuse a number whose line is not DECIDED and taken by EVE (the rule of the hook)")
    add = sub.add_parser("add", help="add one decision line at the end of the decisions (next free number, totals updated)")
    add.add_argument("--area", required=True, help="the area of the decision")
    add.add_argument("--decision", required=True, help="the decision text")
    add.add_argument("--source", required=True, help="where it comes from (a channel block, a commit)")
    add.add_argument("--taken-by", required=True, choices=sorted(TAKEN_BY), help="who took the decision")
    add.add_argument("--evidence", required=True, help="her words and evidence")
    add.add_argument("--date", help="YYYY-MM-DD (default: today)")
    add.add_argument("--status", choices=sorted(STATUS), help="default: the status that follows from --taken-by; a different one is refused")
    add.add_argument("--relation", help="default: -")
    add.add_argument("--old-key", help="default: -")
    add.add_argument("--dry-run", action="store_true", help="print the line and the new counts, write nothing")
    args = ap.parse_args(argv)
    if args.mode == "add":
        fields = dict(date=args.date, area=args.area, decision=args.decision, source=args.source, taken_by=args.taken_by,
                      status=args.status, relation=args.relation, evidence=args.evidence, old_key=args.old_key)
        try:
            line, counts = write_added_line(args.ledger, fields, dry_run=args.dry_run)
        except (OSError, ValueError) as exc:
            print(f"ERROR: nothing written: {exc}", file=sys.stderr)
            return 2
        print(("DRY RUN, nothing written. " if args.dry_run else "Added. ") + line)
        print("New counts: Total %d: EVE %d, AGENT %d, NOT STATED %d, REVIEW SESSION %d." % counts)
        return 0
    try:
        entries = read_ledger(args.ledger)
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read the ledger: {exc}", file=sys.stderr)
        return 2
    if args.mode == "list":
        for number, e in entries.items():
            if args.status and e["status"] != args.status:
                continue
            print(f"{number} {e['status']} {e['taken_by']} {e['date']} {e['area']}: {e['decision'][:100]}")
        return 0
    missing = _missing(args.numbers, entries)
    if missing:
        print("MISSING from the ledger " + str(args.ledger) + ": " + ", ".join(missing), file=sys.stderr)
        return 1
    if args.decided:
        undecided = not_decided(args.numbers, entries)
        if undecided:
            print("NOT DECIDED by Eve in " + str(args.ledger) + ": " + ", ".join(f"{n} ({s})" for n, s in undecided), file=sys.stderr)
            return 1
    print("OK: " + ", ".join(args.numbers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
