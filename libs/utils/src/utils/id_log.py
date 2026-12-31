"""The log of the ids: what the checks of the ids found, written automatically, kept apart from the audit log (D-0575, D-0576, D-0581, D-0582, D-0592).

Her words: the log is "separate" (D-0576), "written automatically, in a specific directory" (D-0581), "as simple as: the ids are written differently in the different
output of a pipeline" (D-0592), and "the user / person utilizing the results MUST read that log" (D-0582). In a static deployment only a person who reads the
logs can act on it (D-0585).

One file per SESSION in one folder, `<folder>/<session id>.id_log.yaml`, beside the audit log's folder (S9, decision 11; the session id is the stable id of the register, `session_register.md`):
`format: 1` and a list `entries`. Every entry names the session (`session`) and the recipe (`recipe`); a session is one recipe on one main dataset, so the file never mixes recipes. An entry of kind `checks` holds the report of the
checks (the numbers per table and the unmatched ids, the lines with no usable id; `ids` is empty (null) when no table takes part), the warnings about lines that are
there more than once in a data file (`repeated_lines`, D-0747), the date, the fingerprints of the recipe and of the data, and who wrote it
(`automatic, no user`). An entry of kind `read` records that a person said "I have read this" (the button is in HOME, `app/modules/id_warning.py` calls `record_read`). An entry of kind `checks` is added when the recipe or the data fingerprint differs from the last `checks` entry of the file: opening the same recipe
on the same data again adds nothing (the log is a record of states, not of visits). PROVISIONAL (an agent's choices, D-0613): the folder, the file name, the keys
and the rule of one entry per state.

When the folder cannot be written (nothing is written, nothing stops), the text of the entry is printed to the console and returned, so that the export and a
warning can show it (the pattern of `SessionManager._probe_writable`, D-0581).

Pure Python (YAML only), no Shiny, no Polars.

# @deps
# provides: function:build_entry, function:write_entry, function:record_read, function:read_log, function:entry_text, function:log_path, function:lookalike_fingerprint, class:LogOutcome
# consumes: libs/utils/src/utils/id_completion.py (IdReport)
# consumed_by: app/modules/id_check_run.py, app/modules/id_warning.py, app/handlers/export_handlers.py
# doc: .claude/knowledge/decision_ledger.md (D-0575, D-0576, D-0581, D-0582, D-0592), .claude/design/studies/whole_picture_2026-11/CAUSE_AND_SOLUTIONS_ZEROS.md
# @end_deps
"""
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from utils.strict_yaml import dump_plain, load_no_shortcuts
from utils.timestamps import now_iso
from utils.entity_words import EntityWords
from utils.id_completion import IdReport, added_line_words, not_in_metadata_line

FORMAT = 1
AUTOMATIC = "automatic, no user"
CHECKS = "checks"
READ = "read"
FILE_SUFFIX = ".id_log.yaml"


@dataclass(frozen=True)
class LogOutcome:
    """What `write_entry` did. `written`: the entry is in the file (or was already there, `new` False). `text`: the entry in plain words, always, so that the
    export and a warning can show it when the file could not be written. `problem`: why the file could not be written, or None."""
    written: bool
    new: bool
    path: Optional[Path]
    text: str
    problem: Optional[str] = None


def log_path(folder: Path, session_id: str) -> Path:
    """The file of one session: `<folder>/<session id>.id_log.yaml`. A session id has only letters, digits and underscore (S1); anything else is refused, so a name cannot leave the folder."""
    if not session_id or Path(session_id).name != session_id or session_id in (".", ".."):
        raise ValueError(f"'{session_id}' is not a session id: the log of the ids is kept by the id of a session.")
    return Path(folder) / f"{session_id}{FILE_SUFFIX}"


def build_entry(report: Optional[IdReport], recipe_id: str, recipe_sha256: str, data_batch_hash: str, when: Optional[str] = None, who: str = AUTOMATIC, session_id: str = "",
                repeated: tuple = ()) -> Dict[str, Any]:
    """The entry of kind `checks`: the date, who wrote it, the session, the fingerprints of the recipe and of the data (the data fingerprint holds the metadata file too), the report
    (None: no table takes part) and, when there are any, the warnings about repeated lines (`repeated`, D-0747)."""
    entry = {"kind": CHECKS, "when": when or now_iso(), "who": who, "session": session_id, "recipe": recipe_id, "recipe_sha256": recipe_sha256, "data_batch_hash": data_batch_hash,
             "ids": report.as_dict() if report is not None else None}
    if repeated:
        entry["repeated_lines"] = list(repeated)
    return entry


def entry_text(entry: Dict[str, Any], words: EntityWords = EntityWords()) -> str:
    """One entry in plain words (for the console, the export and a warning). `words`: the recipe's word for what is counted. PROVISIONAL wording (the owner reads it)."""
    if entry["kind"] == READ:
        return f"{entry['when']}: {entry['who']} has read the log of the ids of '{entry['recipe']}' (recipe {entry['recipe_sha256'][:12]}, data {entry['data_batch_hash'][:12]})."
    ids = entry["ids"]
    repeated = [f"  Repeated lines: {line}" for line in entry.get("repeated_lines", [])]
    title = f"Log of the ids of '{entry['recipe']}' (session {entry.get('session') or 'none'}), {entry['when']}, written by: {entry['who']}."
    fingerprints = f"Recipe {entry['recipe_sha256'][:12]}, data {entry['data_batch_hash'][:12]}."
    if ids is None:
        return "\n".join([title, f"{fingerprints} No table of this recipe takes part in the completion of the ids.", *repeated])
    head = [title,
            f"{fingerprints} Ids in the union of all the tables: {ids['ids_in_the_union']}. "
            f"Metadata: {'yes' if ids['has_metadata'] else 'none'}. Check of the equal sets after the completion: {ids['check_3']}."]
    for t in ids["tables"]:
        parts = [f"{t['table']} ({t['kind']}): {t['rows']} line(s), {t['distinct_ids']} distinct id(s)"]
        if t.get("marker_not_as_written"):
            parts.append(t["marker_not_as_written"].rstrip("."))
        if t["lines_with_no_usable_id"]:
            parts.append(f"{t['lines_with_no_usable_id']} line(s) with no usable id (numbers: {', '.join(str(n) for n in t.get('lines_with_no_usable_id_numbers', []))})")
        if t["ids_added"]["count"]:
            parts.append(f"{t['ids_added']['count']} line(s) added, marked \"{t.get('added_line_words', added_line_words())}\" in {t['marker']}: {', '.join(t['ids_added']['ids'])}. "
                         f"What an added line means for {t['table']}, in the words of the recipe maker: {t['meaning'].strip().rstrip('.')}")
        c1, c2 = t.get("check_1_ids_not_in_the_metadata"), t.get("check_2_metadata_ids_not_in_this_table")
        if c2 and c2["count"]:
            parts.append(f"{c2['count']} id(s) of the metadata not in this table")
        c3 = t.get("check_3_difference_after_the_completion")
        if c3 and c3["count"]:
            parts.append(f"BUG OF THE APP: {c3['count']} id(s) differ after the completion: {', '.join(c3['ids'])}")
        head.append("  " + "; ".join(parts) + ".")
        if c1 and c1["count"]:
            head.append("  " + not_in_metadata_line(t["table"], c1["ids"], words, limit=None))      # the one line of the warning, with every id
    for kind in ids.get("lookalike_ids", []):
        head.append(f"  Look-alike ids, {kind['section']}: {kind['words']}")
    if ids.get("lookalike_ids_not_looked_for"):
        head.append(f"  Look-alike ids, similar spelling: {ids['lookalike_ids_not_looked_for']}")
    return "\n".join(head + repeated)


def read_log(path: Path) -> Dict[str, Any]:
    """The log file as data; an empty log when the file does not exist. A file with another format number, or that is not a log, is refused with a plain error
    (never read as if it were this format)."""
    path = Path(path)
    if not path.exists():
        return {"format": FORMAT, "entries": []}
    data = load_no_shortcuts(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("entries"), list):
        raise ValueError(f"The log of the ids {path} is not a log of format {FORMAT}: it is left as it is and nothing is added to it.")
    return data


def _write_atomic(path: Path, data: Dict[str, Any]) -> None:
    """Write the file whole or not at all (a partial log could be read as an empty one)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".id_log_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            dump_plain(data, stream=handle, sort_keys=False, allow_unicode=True)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def lookalike_fingerprint(ids: Dict[str, Any]) -> str:
    """A short fingerprint of what the log says about look-alike ids (the `ids` part of an entry, or `IdReport.as_dict()`); "" when it says nothing. A click "I have read
    this" records it, so that a warning with other look-alike lines is shown again until it is read again (D-0582, PROVISIONAL, D-0613). It hashes only what the user saw
    flagged: the kinds and their member ids (each with the tables that hold it), sorted so that the order of the tables does not matter, and whether similar spellings
    were not looked for. The words of a line are not in it: a change of wording must not turn an earlier click back to unread."""
    groups, skipped = ids.get("lookalike_ids"), ids.get("lookalike_ids_not_looked_for")
    if not groups and not skipped:
        return ""
    kinds = sorted(
        (str(entry.get("kind")), sorted(sorted((str(m.get("id")), sorted(str(t) for t in m.get("tables") or [])) for m in group) for group in entry.get("members") or []))
        for entry in groups or []
    )
    return hashlib.sha256(json.dumps([kinds, bool(skipped)], ensure_ascii=True).encode("ascii")).hexdigest()[:16]


def _lookalikes(entry: Dict[str, Any]) -> Any:
    """What the entry says about ids that look alike (D-1287): the groups and the sentence that they were not looked for; None when it says nothing (an old entry, or none found)."""
    ids = entry.get("ids") or {}
    return ids.get("lookalike_ids"), ids.get("lookalike_ids_not_looked_for")


def _same_state(entry: Dict[str, Any], last: Optional[Dict[str, Any]]) -> bool:
    """Same recipe, same data AND the same look-alike result: the log records what HOME warns, so an entry made before the look-alike lines existed (or under other rules) gets a new entry."""
    return (bool(last) and last.get("recipe_sha256") == entry["recipe_sha256"] and last.get("data_batch_hash") == entry["data_batch_hash"]
            and _lookalikes(last) == _lookalikes(entry) and last.get("repeated_lines") == entry.get("repeated_lines"))


def write_entry(folder: Path, entry: Dict[str, Any], words: EntityWords = EntityWords()) -> LogOutcome:
    """Add the entry of kind `checks` to the log of its recipe, unless the last `checks` entry says the same state (same recipe, same data): then nothing is
    added (`new` False, `written` True). When the folder cannot be written: the text is printed to the console and returned, `written` False, nothing raised."""
    text = entry_text(entry, words)
    try:
        path = log_path(folder, entry.get("session") or "")
    except ValueError as exc:
        problem = f"The log of the ids could not be written: {exc}"
        print(f"[ids] {problem}\n{text}")
        return LogOutcome(False, False, None, text, problem)
    try:
        log = read_log(path)
        checks = [e for e in log["entries"] if isinstance(e, dict) and e.get("kind") == CHECKS]
        if _same_state(entry, checks[-1] if checks else None):
            return LogOutcome(True, False, path, text)
        log["entries"].append(entry)
        _write_atomic(path, log)
        return LogOutcome(True, True, path, text)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        problem = f"The log of the ids could not be written to {path}: {exc}"
        print(f"[ids] {problem}\n{text}")
        return LogOutcome(False, False, None, text, problem)


def record_read(folder: Path, session_id: str, recipe_id: str, recipe_sha256: str, data_batch_hash: str, who: str, when: Optional[str] = None,
                lookalikes: str = "") -> LogOutcome:
    """Record that a person has read the log of the ids of this session (its recipe and data) ("I have read this"). The button in HOME calls it. `who`
    is what the person gave (initials or a name); it must not be empty or be the word of the automatic entries. `lookalikes` is the fingerprint of the look-alike lines the
    person saw (`lookalike_fingerprint`); it is written only when there were some, so a read of a warning without them looks as it always did."""
    if not who or not who.strip() or who.strip() == AUTOMATIC:
        raise ValueError("A record that the log was read needs the name or the initials of the person who read it.")
    entry = {"kind": READ, "when": when or now_iso(), "who": who.strip(), "session": session_id, "recipe": recipe_id, "recipe_sha256": recipe_sha256, "data_batch_hash": data_batch_hash}
    if lookalikes:
        entry["lookalike_fingerprint"] = lookalikes
    text = entry_text(entry)
    try:
        path = log_path(folder, session_id)
        log = read_log(path)
        log["entries"].append(entry)
        _write_atomic(path, log)
        return LogOutcome(True, True, path, text)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        problem = f"The record that the log was read could not be written: {exc}"
        print(f"[ids] {problem}")
        return LogOutcome(False, False, None, text, problem)

