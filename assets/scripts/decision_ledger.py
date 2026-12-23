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
  ./.venv/bin/python assets/scripts/decision_ledger.py check D-0002 D-9999
  ./.venv/bin/python assets/scripts/decision_ledger.py check --decided D-0002 D-0108   (the hook's rule: only lines she decided)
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

The live ledger holds only decisions in force (Eve, D-1651, D-1653). A decision that is replaced in full, or a record of finished
work, leaves the ledger through the command `remove`, never by an edit by hand: its line is cut out of the ledger (git keeps it),
and ONE short line is appended to the retired list `.claude/knowledge/decision_ledger_retired.md`, beside the ledger:

  D-0172 | D-0792, D-1643 | 2026-12-20        (number | replaced by, or the word done | date [| note]; no decision text)

A retired number is never used again (`add` takes the next number above the highest of both files). `check` accepts a retired number
and names its replacement; `check --decided` refuses it (it is not in force); a number that is neither in the ledger nor retired is
MISSING. A decision that was replaced in full is found again with `git log -S "D-0172 |" -- .claude/knowledge/decision_ledger.md`
(the commit message of the removal also lists it). `remove` holds the same lock as `add`, recomputes the counts, writes the retired file
first and the ledger second, and each read back without error before it replaces the file.

`remove` refuses, with one plain line that names the numbers, and writes nothing (a later agent uses it without the author):
  - a replacer whose chain does not end at a line that is in the ledger, DECIDED and taken by EVE (a replacer that is itself
    retired as done, a cycle, a number that is nowhere, a line that is only PROVISIONAL or RELAYED), also when removing this line
    would break the chain of another retired number;
  - `--done` on a line that other lines of the ledger file cite, unless `--citations-read REASON` says that those citations were read
    and why they do not need the line; the retired entry then records who cites it and the reason (the optional fourth field);
  - a date that is not a real date, or lies in the future.
`retired_problems` applies the same rules to the whole retired list (the test of the ledger calls it).

  ./.venv/bin/python assets/scripts/decision_ledger.py remove D-0172 --replaced-by D-0792 D-1643 [--date YYYY-MM-DD] [--dry-run]
  ./.venv/bin/python assets/scripts/decision_ledger.py remove D-0110 --done [--citations-read "history only: ..."]
  ./.venv/bin/python assets/scripts/decision_ledger.py retired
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
RETIRED_NAME = "decision_ledger_retired.md"
RETIRED_LINE = re.compile(r"^D-\d{4} \| ")
RETIRED_HEADER = """# Retired decision numbers (D-1651, D-1653)

One line per number that left the live ledger `decision_ledger.md`: `number | replaced by (D-numbers, or the word done) | date`, and a fourth field `note` when other lines cite the number and the person who removed it read them (who cites it, and why it is history only).
No decision text is kept here: the text is in git history (`git log -S "D-0172 |" -- .claude/knowledge/decision_ledger.md`).
A retired number is never used again. The lines are written by `assets/scripts/decision_ledger.py remove`, never by hand.

"""
DONE = "done"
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


def retired_path_of(ledger_path: Path) -> Path:
    """The retired list that belongs to a ledger: the file `decision_ledger_retired.md` in the same folder."""
    return Path(ledger_path).with_name(RETIRED_NAME)


def read_retired(path: Path) -> dict:
    """Return {number: {"number", "replaced_by", "replacers", "date"}} for every line of the retired list; {} when the file does not exist.

    `replaced_by` is the text of the second field: the word `done` or a comma list of numbers (`replacers` holds them, empty for
    done), `note` the optional fourth field ("" when there is none). Raises ValueError (naming the line) for a line that does not have three or four fields, a repeated number, a field that is
    neither `done` nor a list of numbers, a replacer that is the number itself, a date that is not a real date written YYYY-MM-DD, or an empty note."""
    path = Path(path)
    if not path.exists():
        return {}
    entries = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not RETIRED_LINE.match(line):
            continue
        parts = [p.strip() for p in line.split(" | ")]
        if len(parts) not in (3, 4):
            raise ValueError(f"{path}:{lineno}: {len(parts)} fields, expected 3 or 4 (number | replaced by | date [| note]): {line[:80]}")
        number, replaced_by, date = parts[:3]
        note = parts[3] if len(parts) == 4 else ""
        if len(parts) == 4 and not note:
            raise ValueError(f"{path}:{lineno}: the note of {number} is empty")
        if number in entries:
            raise ValueError(f"{path}:{lineno}: number {number} appears twice")
        if replaced_by == DONE:
            replacers = []
        else:
            replacers = [r.strip() for r in replaced_by.split(",")]
            if not replacers or not all(NUMBER.fullmatch(r) for r in replacers):
                raise ValueError(f"{path}:{lineno}: 'replaced by' must be the word {DONE} or numbers such as D-0001, found '{replaced_by}'")
            if number in replacers:
                raise ValueError(f"{path}:{lineno}: {number} is replaced by itself")
        problem = date_problem(date)
        if problem:
            raise ValueError(f"{path}:{lineno}: {problem}")
        entries[number] = {"number": number, "replaced_by": replaced_by, "replacers": replacers, "date": date, "note": note}
    return entries


def date_problem(date: str, today: str = None) -> str:
    """"" when `date` is a real date written YYYY-MM-DD and (when `today` is given) not later than `today`; else one plain sentence."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return f"the date '{date}' is not written YYYY-MM-DD"
    try:
        real = datetime.date.fromisoformat(date)
    except ValueError:
        return f"the date '{date}' is not a real date"
    if today is not None and real > datetime.date.fromisoformat(today):
        return f"the date '{date}' lies in the future (today is {today})"
    return ""


def _by_eve_decided(entry: dict) -> bool:
    return entry["taken_by"] == "EVE" and entry["status"] == "DECIDED"


def chain_problem(replacer: str, entries: dict, retired: dict, gone=(), path=()) -> str:
    """"" when the chain of `replacer` ends at lines that are in the ledger, DECIDED and taken by EVE; else one plain sentence.

    A replacer in the ledger must itself be DECIDED by EVE. A retired replacer is followed to ITS replacers (all of them must
    end well); a retired replacer that is `done` ends nowhere, a cycle ends nowhere, a number in neither file does not exist,
    and a number in `gone` is the line that is being removed."""
    if replacer in gone:
        return f"{replacer} is the line that is being removed"
    if replacer in entries:
        e = entries[replacer]
        if not _by_eve_decided(e):
            return f"{replacer} is in the ledger but is {e['status']}, taken by {e['taken_by']}, not DECIDED by EVE"
        return ""
    if replacer in retired:
        if replacer in path:
            return "a cycle: " + " -> ".join(path + (replacer,))
        if not retired[replacer]["replacers"]:
            return f"{replacer} is retired as done: nothing replaces it"
        for nxt in retired[replacer]["replacers"]:
            problem = chain_problem(nxt, entries, retired, gone, path + (replacer,))
            if problem:
                return f"{replacer} is retired and its replacement fails: {problem}"
        return ""
    return f"{replacer} is in neither the ledger nor the retired list"


def citers_in(entries: dict, number: str) -> list:
    """The numbers of the decision lines (other than `number` itself) that name `number` in any field."""
    pat = re.compile(re.escape(number) + r"(?!\d)")
    return [n for n, e in entries.items() if n != number and any(pat.search(v) for k, v in e.items() if k != "number")]


def retired_problems(entries: dict, retired: dict, today: str = None, gone=()) -> list:
    """One plain sentence per fault of the retired list as a whole; [] when it is sound.

    Faults: a replacer whose chain does not end at a line in force (`chain_problem`), a date that is not real or lies in the future
    (when `today` is given), and a `done` record that a line of the ledger cites although its note does not name that line."""
    problems = []
    for number, r in sorted(retired.items()):
        for replacer in r["replacers"]:
            problem = chain_problem(replacer, entries, retired, gone, (number,))
            if problem:
                problems.append(f"{number} replaced by {replacer}: {problem}")
        if today is not None:
            problem = date_problem(r["date"], today)
            if problem:
                problems.append(f"{number}: {problem}")
        if not r["replacers"]:
            unread = [c for c in citers_in(entries, number) if c not in r.get("note", "")]
            if unread:
                problems.append(f"{number} is retired as done but {', '.join(unread)} cite it and its note does not name them "
                                "(remove it again with --citations-read, or reword the citing line)")
    return problems


def cross_check(entries: dict, retired: dict) -> None:
    """Raise ValueError when a number is both in the ledger and retired, or a retired line names a replacer that exists in neither."""
    both = sorted(set(entries) & set(retired))
    if both:
        raise ValueError("in the ledger AND in the retired list: " + ", ".join(both))
    for number, r in retired.items():
        for replacer in r["replacers"]:
            if replacer not in entries and replacer not in retired:
                raise ValueError(f"{number} is retired, replaced by {replacer}, which is in neither the ledger nor the retired list")


def read_all(path: Path, retired_path: Path = None) -> tuple:
    """Return (ledger entries, retired entries), cross-checked; the retired list defaults to the file beside the ledger."""
    entries = read_ledger(path)
    retired = read_retired(retired_path or retired_path_of(path))
    cross_check(entries, retired)
    return entries, retired


def _missing(numbers, entries: dict, retired: dict = None) -> list:
    known = entries if retired is None else {**entries, **retired}
    return [n for n in numbers if not NUMBER.fullmatch(n) or n not in known]


def not_decided(numbers, entries: dict) -> list:
    """Return (number, status) for each cited number that exists but is not taken by EVE and DECIDED (Eve, 2026-11-16, D-0159)."""
    return [(n, entries[n]["status"]) for n in numbers
            if n in entries and not (entries[n]["taken_by"] == "EVE" and entries[n]["status"] == "DECIDED")]


def missing_numbers(numbers, path: Path) -> list:
    """Return the cited numbers that are neither in the ledger nor retired (a malformed number counts as missing), in the order given."""
    entries, retired = read_all(path)
    return _missing(numbers, entries, retired)


def _counts(entries: dict) -> tuple:
    by = lambda k: sum(1 for e in entries.values() if e["taken_by"] == k)
    return (len(entries), by("EVE"), by("AGENT"), by("NOT STATED"), by("REVIEW SESSION"))


def build_added_text(text: str, fields: dict, today: str = None, retired_numbers=()) -> tuple:
    """Return (new ledger text, the new line, the new counts) for one added decision.

    `fields` holds area, decision, source, taken_by, evidence and, optionally, date, status, relation, old_key. Raises
    ValueError (plain words) for a refused field; the caller writes nothing then. The number is the next above the highest of the
    ledger and of `retired_numbers`, so a retired number is never used again."""
    entries = {}
    lines = text.split("\n")
    last = None
    for index, line in enumerate(lines):
        if LINE.match(line):
            last = index
            entries[line.split(" | ", 1)[0]] = {"taken_by": line.split(" | ")[5].strip()}
    if last is None:
        raise ValueError("the ledger has no decision line to follow")
    number = "D-%04d" % (max(int(n[2:]) for n in list(entries) + list(retired_numbers)) + 1)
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


def write_added_line(path: Path, fields: dict, dry_run: bool = False, today: str = None, retired_path: Path = None) -> tuple:
    """Add one line to the ledger at `path` (see the module text); returns (the new line, the new counts)."""
    path = Path(path)
    retired_path = Path(retired_path) if retired_path else retired_path_of(path)
    if dry_run:
        new_text, new_line, counts = build_added_text(path.read_text(encoding="utf-8"), fields, today, read_retired(retired_path))
        return new_line, counts
    with ledger_lock(path):
        return _write_locked(path, fields, today, retired_path)


def _replace_file(path: Path, text: str, check) -> None:
    """Write `text` to a temporary file beside `path`, run `check(temp path)` on it, then replace `path` atomically."""
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as out:
            out.write(text)
        check(Path(temp))                  # the new text must read back without error
        if path.exists():
            os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def _write_locked(path: Path, fields: dict, today: str = None, retired_path: Path = None) -> tuple:
    retired_path = retired_path or retired_path_of(path)
    new_text, new_line, counts = build_added_text(path.read_text(encoding="utf-8"), fields, today, read_retired(retired_path))
    _replace_file(path, new_text, read_ledger)
    return new_line, counts


def build_removed_text(text: str, number: str, retired: dict, replacers=(), done: bool = False, date: str = None,
                       citations_read: str = None, today: str = None) -> tuple:
    """Return (new ledger text, the retired line, the new counts) for one decision that leaves the ledger.

    Raises ValueError (plain words) when the number is malformed, is not a decision line of the ledger, is already retired, when
    neither or both of `replacers` and `done` are given, when a replacer is malformed, is the number itself, or is in neither the
    ledger nor the retired list, when a replacer's chain does not end at a line that is in the ledger and DECIDED by EVE (or removing
    this line would break the chain of another retired number), when `done` is asked for a line that other lines cite and
    `citations_read` (the reason why they do not need it) is missing, and for a date that is not real or lies in the future;
    the caller writes nothing then. `citations_read` is recorded in the fourth field with the lines that cite the number."""
    if not NUMBER.fullmatch(number):
        raise ValueError(f"'{number}' is not a decision number such as D-0001")
    if bool(replacers) == bool(done):
        raise ValueError("say what replaced it (--replaced-by D-... ) or that it is done (--done), exactly one of the two")
    lines = text.split("\n")
    entries = {}
    index = None
    for i, line in enumerate(lines):
        if LINE.match(line):
            parts = line.split(" | ")
            if len(parts) != len(FIELDS):
                raise ValueError(f"line {i + 1}: {len(parts)} fields, expected {len(FIELDS)}: {line[:80]}")
            entries[parts[0]] = dict(zip(FIELDS, (p.strip() for p in parts)))
            if parts[0] == number:
                index = i
    if number in retired:
        raise ValueError(f"{number} is already retired")
    if index is None:
        raise ValueError(f"{number} is not a decision line of the ledger")
    for replacer in replacers:
        if not NUMBER.fullmatch(replacer):
            raise ValueError(f"'{replacer}' is not a decision number such as D-0001")
        if replacer == number:
            raise ValueError(f"{number} cannot be replaced by itself")
        if replacer not in entries and replacer not in retired:
            raise ValueError(f"{replacer} is in neither the ledger nor the retired list")
    today = today or datetime.date.today().isoformat()
    date = date or today
    problem = date_problem(date, today)
    if problem:
        raise ValueError(problem)
    if citations_read is not None and (not citations_read.strip() or " | " in citations_read or "\n" in citations_read):
        raise ValueError("--citations-read needs a reason in plain words (not empty, no ' | ', one line)")
    others = [l for i, l in enumerate(lines) if i != index and re.search(re.escape(number) + r"(?!\d)", l)]
    cited_by = citers_in(entries, number)
    n_text = len(others) - len(cited_by)
    cite_text = ", ".join(cited_by) + (f"{' and ' if cited_by else ''}{n_text} other line{'s' if n_text != 1 else ''} of the ledger file" if n_text else "")
    if done and others and citations_read is None:
        raise ValueError(f"{number} is cited by {cite_text}: a record of finished work that others cite may not just leave. "
                         "Read those lines, then say with --citations-read REASON why they do not need it (it is recorded)")
    note = f"cited by {cite_text}; read: {citations_read.strip()}" if citations_read is not None and others else \
           (f"read: {citations_read.strip()}" if citations_read is not None else "")
    del lines[index]
    del entries[number]
    new_retired = {**retired, number: {"number": number, "replaced_by": DONE if done else ", ".join(replacers), "replacers": list(replacers),
                                       "date": date, "note": note}}
    problems = retired_problems(entries, new_retired, today)
    if problems:
        raise ValueError("the retired list would not be sound: " + "; ".join(problems))
    new_text = "\n".join(lines)
    if not TOTAL.search(new_text):
        raise ValueError("the header has no '**Total N: EVE a, AGENT b, NOT STATED c, REVIEW SESSION d.**' sentence")
    counts = _counts(entries)
    new_text = TOTAL.sub("**Total %d: EVE %d, AGENT %d, NOT STATED %d, REVIEW SESSION %d.**" % counts, new_text, count=1)
    return new_text, " | ".join([number, DONE if done else ", ".join(replacers), date] + ([note] if note else [])), counts


def _retired_text(old_text: str, retired_line: str) -> str:
    """The retired file with one line added, the lines in the order of their numbers; a missing file starts with the header."""
    text = old_text if old_text.strip() else RETIRED_HEADER
    lines = text.rstrip("\n").split("\n")
    first = next((i for i, l in enumerate(lines) if RETIRED_LINE.match(l)), len(lines))
    head, body = lines[:first], [l for l in lines[first:] if l.strip()]
    body.append(retired_line)
    body.sort(key=lambda l: l.split(" | ", 1)[0])
    while head and not head[-1].strip():
        head.pop()
    return "\n".join(head + [""] + body) + "\n"


def remove_line(path: Path, number: str, replacers=(), done: bool = False, dry_run: bool = False, date: str = None,
                retired_path: Path = None, citations_read: str = None) -> tuple:
    """Take one decision out of the ledger at `path` and write it on the retired list; returns (the retired line, the new counts).

    The retired file is written first and the ledger second, each read back without error; a stop between the two leaves the
    number in both files, which `cross_check` refuses loudly, never a number in neither."""
    path = Path(path)
    retired_path = Path(retired_path) if retired_path else retired_path_of(path)
    with (contextlib.nullcontext() if dry_run else ledger_lock(path)):
        retired = read_retired(retired_path)
        new_text, retired_line, counts = build_removed_text(path.read_text(encoding="utf-8"), number, retired, replacers, done, date, citations_read)
        old_retired = retired_path.read_text(encoding="utf-8") if retired_path.exists() else ""
        new_retired = _retired_text(old_retired, retired_line)
        if dry_run:
            return retired_line, counts

        def check_retired(temp):
            cross_check({k: v for k, v in read_ledger(path).items() if k != number}, read_retired(temp))

        _replace_file(retired_path, new_retired, check_retired)
        try:
            _replace_file(path, new_text, lambda temp: cross_check(read_ledger(temp), read_retired(retired_path)))
        except BaseException:
            if old_retired:
                _replace_file(retired_path, old_retired, lambda temp: None)
            else:
                retired_path.unlink()
            raise
    return retired_line, counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ledger", "--file", type=Path, default=DEFAULT_LEDGER, help="ledger file (default: .claude/knowledge/decision_ledger.md)")
    ap.add_argument("--retired-file", type=Path, default=None,
                    help="retired list (default: decision_ledger_retired.md in the folder of the ledger)")
    sub = ap.add_subparsers(dest="mode", required=True)
    lst = sub.add_parser("list", help="print one line per decision: number, status, taken by, date, area, start of the decision")
    lst.add_argument("--status", choices=sorted(STATUS), help="only decisions with this status")
    sub.add_parser("retired", help="print one line per retired number: number, replaced by, date")
    rem = sub.add_parser("remove", help="take one decision out of the ledger (replaced in full, or finished work) and write it on the retired list")
    rem.add_argument("number", help="the number to retire, such as D-0172")
    which = rem.add_mutually_exclusive_group(required=True)
    which.add_argument("--replaced-by", nargs="+", metavar="D-NNNN", help="the decisions that replace it in full")
    which.add_argument("--done", action="store_true", help="a record of finished work: nothing replaces it")
    rem.add_argument("--date", help="YYYY-MM-DD, a real date, not in the future (default: today)")
    rem.add_argument("--citations-read", metavar="REASON",
                     help="the lines that cite the number were read; REASON says why they do not need it (required with --done when others cite it; recorded)")
    rem.add_argument("--dry-run", action="store_true", help="print the retired line and the new counts, write nothing")
    chk = sub.add_parser("check", help="exit 0 when every number is in the ledger or retired, else exit 1 and name the missing ones")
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
            line, counts = write_added_line(args.ledger, fields, dry_run=args.dry_run, retired_path=args.retired_file)
        except (OSError, ValueError) as exc:
            print(f"ERROR: nothing written: {exc}", file=sys.stderr)
            return 2
        print(("DRY RUN, nothing written. " if args.dry_run else "Added. ") + line)
        print("New counts: Total %d: EVE %d, AGENT %d, NOT STATED %d, REVIEW SESSION %d." % counts)
        return 0
    if args.mode == "remove":
        try:
            line, counts = remove_line(args.ledger, args.number, args.replaced_by or (), args.done, args.dry_run, args.date, args.retired_file, args.citations_read)
        except (OSError, ValueError) as exc:
            print(f"ERROR: nothing written: {exc}", file=sys.stderr)
            return 2
        print(("DRY RUN, nothing written. " if args.dry_run else "Removed. ") + line)
        print("New counts: Total %d: EVE %d, AGENT %d, NOT STATED %d, REVIEW SESSION %d." % counts)
        return 0
    try:
        entries, retired = read_all(args.ledger, args.retired_file)
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read the ledger: {exc}", file=sys.stderr)
        return 2
    if args.mode == "retired":
        for r in retired.values():
            print(f"{r['number']} replaced by {r['replaced_by']} ({r['date']})")
        return 0
    if args.mode == "list":
        for number, e in entries.items():
            if args.status and e["status"] != args.status:
                continue
            print(f"{number} {e['status']} {e['taken_by']} {e['date']} {e['area']}: {e['decision'][:100]}")
        return 0
    missing = _missing(args.numbers, entries, retired)
    if missing:
        print("MISSING from the ledger " + str(args.ledger) + " and from its retired list: " + ", ".join(missing), file=sys.stderr)
        return 1
    gone = [n for n in args.numbers if n in retired]
    if gone and args.decided:
        print("RETIRED, not in force: " + ", ".join(f"{n} (replaced by {retired[n]['replaced_by']})" for n in gone), file=sys.stderr)
        return 1
    if args.decided:
        undecided = not_decided(args.numbers, entries)
        if undecided:
            print("NOT DECIDED by Eve in " + str(args.ledger) + ": " + ", ".join(f"{n} ({s})" for n, s in undecided), file=sys.stderr)
            return 1
    live = [n for n in args.numbers if n not in retired]
    if live:
        print("OK (in force): " + ", ".join(live))
    for n in gone:
        print(f"RETIRED (not in force): {n} replaced by {retired[n]['replaced_by']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
