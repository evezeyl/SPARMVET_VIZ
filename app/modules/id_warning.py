"""The warning of the ids in HOME and in the export: the words, the read state and the click "I have read this" (D-0582, D-0585, D-0613). Headless, no Shiny.

What she decided (D-0582): the person who uses the results MUST read the log of the ids, and the app lets the user upload if he wants to: where there is a panel,
a red warning and a button "I have read this" that blocks nothing; the completion is applied anyway; the click is recorded in the log; with no user the log says
"automatic, no user" and the log travels with the export. Only a person who reads the logs of a static deployment can act on it (D-0585).

PROVISIONAL (an agent's choices, D-0613: the small open points are built the simplest way and listed): which findings raise the warning; the words of every line;
that the click is recorded with the date and the word "read in the app" and nothing that identifies a person (the app has no user identity); that the read state
is kept per recipe and data batch (the same fingerprints read before: the quiet line at once; a changed recipe or new data: the red warning again), and is
kept in the log file itself, so a new session on the same data finds it; that a click that could not be written is said in the warning, never hidden.

# @deps
# provides: class:Remedies, function:remedies_of, function:advice_line, function:warning_count, function:equal_in, function:not_compared_lines, function:content_fingerprint, function:pointer, constant:POINTER_TEST_LAB, constant:POINTER_SOURCE, function:warning_lines, function:marker_lines, function:difference_lines, function:ids_differ, function:has_warning, function:read_status, function:mark_read, function:export_sentences, function:quiet_line, function:log_place_text, constant:READ_IN_APP, class:ReadStatus
# consumes: app/modules/id_check_run.py (IdCheckRun), libs/utils/src/utils/id_completion.py (added_line_words, lookalike_lines, not_in_metadata_line), libs/utils/src/utils/id_log.py (read_log, record_read, log_path), app/modules/session_manager.py (deleted_in)
# consumed_by: app/handlers/id_warning_handlers.py, app/handlers/export_handlers.py, app/tests/test_id_warning.py
# doc: .claude/knowledge/decision_ledger.md (D-0582, D-0585, D-0613), .claude/design/export_specification.md
# @end_deps
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

import yaml

from app.modules.session_manager import away_in, deleted_in
from app.modules.app_root import APP_ROOT_NAME, FOLDERS, app_folder
from app.modules.id_check_run import IdCheckRun, id_log_folder
from utils import value_variants as vv
from utils.id_completion import added_line_words, lookalike_lines, marker_line, not_in_metadata_line
from utils.id_log import AUTOMATIC, READ, LogOutcome, log_path, lookalike_fingerprint, read_log, record_read

READ_IN_APP = "read in the app"
# said once, when a likely typing error in the numbers of two ids is among the guesses (PROVISIONAL words)
NUMBERS_LIMIT = "A wrong number that is another real id cannot be found by the app: checking your ids stays your task."

# What each line about look-alike ids ends with (D-1287, D-1190; PROVISIONAL words): HOME changes no id, and the way to the fix. TEST_LAB is named only where the deployment offers it.
POINTER_TEST_LAB = "HOME changes no id. Test Lab's set check lists these and writes corrected copies."
POINTER_SOURCE = "HOME changes no id. Correct them at the source."


@dataclass(frozen=True)
class ReadStatus:
    """Whether a person said "I have read this" for this recipe and these data. `when` is the date of the last such click."""
    read: bool
    when: Optional[str] = None
    who: Optional[str] = None


@dataclass(frozen=True)
class Remedies:
    """Which of the two remedies for an id that is not in the metadata this setup offers (D-0568, D-0569): upload the complete metadata again; remove the id with audit
    steps. Neither: the person who runs the app is the one who can."""
    uploads: bool = False
    audit: bool = False


def remedies_of(is_enabled: Callable[[str], bool]) -> Remedies:
    """The remedies of a setup, from its flags: the metadata upload of Data Import; Audit mode (which needs the interactive strip)."""
    return Remedies(uploads=bool(is_enabled("metadata_ingestion_enabled")),
                    audit=bool(is_enabled("t3_sandbox_enabled") and is_enabled("interactivity_enabled")))


def _not_in_metadata(run: Optional[IdCheckRun]) -> list:
    """The tables that hold ids the metadata lacks."""
    if run is None or run.report is None:
        return []
    return [t for t in run.report.tables if t.not_in_metadata]


def advice_line(run: Optional[IdCheckRun], remedies: Remedies = Remedies()) -> Optional[str]:
    """What the ids that are not in the metadata do to the figures and what to do about them, or None when there are none. One line for all the tables; it is not a finding
    of its own (`warning_count`). PROVISIONAL words."""
    tables = _not_in_metadata(run)
    if not tables:
        return None
    one = len({i for t in tables for i in t.not_in_metadata}) == 1
    words = run.words
    effect = (f"The {words.noun} that is not in the metadata gets no value from it, so a figure or table that uses a metadata column shows it as missing or leaves it out." if one else
              f"The {words.plural} that are not in the metadata get no value from it, so a figure or table that uses a metadata column shows them as missing or leaves them out.")
    these = f"this {words.noun}" if one else f"these {words.plural}"
    it = "it" if one else "them"
    ways = (["upload the complete metadata again in Data Import"] if remedies.uploads else []) + (
        # every table: the completion adds a line for the entity to the other tables, and the line above names it only at the table that had it
        [f"remove {these} with audit steps at every table that holds {it}, also where the app added a line for {it}"] if remedies.audit else [])
    todo = f"To fix it, {', or '.join(ways)}." if ways else f"To fix it, ask the person who runs the app to add {these} to the metadata."
    # the check compares the files as they are read: an audit step does not take the ids out of them
    stays = " This warning is about the files, so it stays after audit steps." if remedies.audit else ""
    return f"{effect} {todo}{stays}"


def warning_count(run: Optional[IdCheckRun], lines: List[str], remedies: Remedies = Remedies()) -> int:
    """How many warnings `lines` holds (the line of the Export panel): the advice belongs to the lines about the ids."""
    return len(lines) - (advice_line(run, remedies) is not None)


def pointer(test_lab_offered: bool) -> str:
    """The end of a look-alike line: the pointer to TEST_LAB where the deployment offers it (`test_lab_enabled`, D-1190), else "Correct them at the source"."""
    return POINTER_TEST_LAB if test_lab_offered else POINTER_SOURCE


def warning_lines(run: Optional[IdCheckRun], test_lab_offered: bool = False, remedies: Remedies = Remedies()) -> List[str]:
    """What the user must know, one plain line per finding; empty when the ids are equal everywhere (then there is no warning).

    A line per table for: lines added ("missing in original table", with the sentence of the recipe maker), the ids of a table that are not in the metadata (named, and
    after them one line on what that does and what to do, `advice_line`, by the `remedies` of the setup), lines with
    no usable id and a difference after the completion (a bug of the app), then one line per kind of look-alike ids (D-1287) with the pointer to TEST_LAB where it is
    offered (`test_lab_offered`). Then the lines of the data files that are there more than once (D-0747), then the faults of the checks and of the log itself."""
    if run is None:
        return []
    lines: List[str] = difference_lines(run, test_lab_offered, remedies) + marker_lines(run) + list(run.repeated)
    if run.error:
        lines.append(f"The checks of the ids could not be made: {run.error}")
    if run.log_warning:
        lines.append(run.log_warning)
    return lines


def marker_lines(run: Optional[IdCheckRun]) -> List[str]:
    """One line for each table whose marker column has another name than the recipe writes (D-1347). Not a difference of the ids."""
    if run is None or run.report is None:
        return []
    return [marker_line(t) for t in run.report.tables if t.marker_reason]


def difference_lines(run: Optional[IdCheckRun], test_lab_offered: bool = False, remedies: Remedies = Remedies()) -> List[str]:
    """The lines about ids that really differ (added lines, ids not in the metadata, lines with no usable id, a difference after the completion, ids that look alike);
    no line for a fault of the checks or of the log."""
    if run is None:
        return []
    lines: List[str] = []
    if run.report is not None:
        words = added_line_words()
        for t in run.report.tables:
            if t.added:
                lines.append(f"{t.table}: {run.words.counted(len(t.added))} {words}. The recipe says: {t.meaning.strip()}")
            if t.not_in_metadata:
                lines.append(not_in_metadata_line(t.table, t.not_in_metadata, run.words))
            if t.no_id_lines:
                lines.append(f"{t.table}: {t.no_id_lines} line(s) have no usable id; they stay as they are and are not completed.")
            if t.after_difference:
                lines.append(f"{t.table}: after the completion this table does not hold the same ids as the others. This is a fault of the app: report it.")
        advice = advice_line(run, remedies)
        if advice:      # right after the last line that names ids
            at = max(i for i, line in enumerate(lines) if " not in the metadata: " in line)
            lines.insert(at + 1, advice)
        lines += lookalike_lines(run.report, pointer(test_lab_offered))
        if any(g.kind == vv.SIMILAR and vv.differ_only_in_numbers(g.members[0].value, g.members[1].value) for g in run.report.lookalikes):
            lines.append(NUMBERS_LIMIT)
    return lines


def ids_differ(run: Optional[IdCheckRun]) -> bool:
    """True only when the ids of the tables really differ (a finding about the ids). A check that could not be made, or a log that could not be written, is not "the ids differ"."""
    return bool(difference_lines(run))


def has_warning(run: Optional[IdCheckRun]) -> bool:
    return bool(warning_lines(run))


def log_place_text(run: Optional[IdCheckRun]) -> str:
    """Where the full list is: the file of the log (when it was written), named from the app's own folder on (nothing of this computer before it), and that it travels with every export."""
    where = "/".join((APP_ROOT_NAME, FOLDERS["id_logs"], Path(run.outcome.path).name)) if run is not None and run.outcome is not None and run.outcome.written and run.outcome.path else None
    if run is not None and run.outcome is None:
        place = "The log of the ids is written into the log of this session as soon as the session of this recipe and data is open; its text is shown here and is in the export."
    else:
        place = f"The full list is in the log of the ids: {where}." if where else "The log of the ids could not be written; its text is shown here and is in the export."
    return f"{place} Every export holds it (id_log.yaml)."


def content_fingerprint(run: Optional[IdCheckRun]) -> str:
    """What the user is asked to have read, besides the recipe and the data: the look-alike lines ("" when there are none). A click is valid only for the content it saw."""
    if run is None:
        return ""
    seen = lookalike_fingerprint(run.report.as_dict()) if run.report is not None else ""
    # D-0747: a click made before repeated lines were named does not count for a warning that names them (the data and the recipe are in the click already)
    if run.repeated:
        seen += "+repeated_lines"
    # the same rule for the ids that are not in the metadata: a click made when the warning gave only their number does not count for the one that names them
    return f"{seen}+ids_named" if _not_in_metadata(run) else seen


def read_status(folder: Path, session_id: Optional[str], recipe_sha256: str, data_batch_hash: str, content: str = "") -> ReadStatus:
    """The last click "I have read this" of this session on these data AND on this content (`content`, `content_fingerprint`), found in the log file of the session. A click made
    before the look-alike lines existed has no fingerprint and counts for a warning without them only: HOME never hides a warning the user has not seen (PROVISIONAL, D-0613).
    A log that is missing or cannot be read, or no session yet, says "not read"."""
    if not session_id:
        return ReadStatus(False)
    try:
        log = read_log(log_path(folder, session_id))
    except (OSError, ValueError, yaml.YAMLError):
        return ReadStatus(False)
    mine = [e for e in log["entries"] if isinstance(e, dict) and e.get("kind") == READ
            and e.get("recipe_sha256") == recipe_sha256 and e.get("data_batch_hash") == data_batch_hash
            and e.get("lookalike_fingerprint", "") == content]
    if not mine:
        return ReadStatus(False)
    return ReadStatus(True, str(mine[-1].get("when")), str(mine[-1].get("who")))


def mark_read(user_data: Path, session_id: str, recipe_id: str, recipe_sha256: str, data_batch_hash: str, when: Optional[str] = None, content: str = "") -> LogOutcome:
    """The click "I have read this": one entry of kind `read` in the log. It never blocks anything; when the folder cannot be written, or the session was deleted, the outcome says so."""
    away = away_in(user_data)
    if away:
        return LogOutcome(False, False, None, "", away)
    if deleted_in(user_data, session_id):      # D-0982: the log of the ids goes with its session and is not made again
        return LogOutcome(False, False, None, "", "the session was deleted")
    return record_read(id_log_folder(user_data), session_id, recipe_id, recipe_sha256, data_batch_hash, READ_IN_APP, when, content)


def date_of(when: Optional[str]) -> str:
    """The day of an ISO date and time (the quiet line shows the day)."""
    return (when or "").split("T")[0]


def quiet_line(status: ReadStatus) -> str:
    return f"Id warnings read on {date_of(status.when)}."


def equal_in(run: IdCheckRun) -> str:
    """Of which tables the ids are said to be equal: every table of the recipe only when each of them was compared (PROVISIONAL words)."""
    if not run.not_compared:
        return "every table of the recipe"
    return "every table that was compared (" + ", ".join(f"'{t.table}'" for t in run.report.tables) + ")"


def not_compared_lines(run: IdCheckRun) -> List[str]:
    """The line that names the tables that take no part in the check of the ids; none when every table was compared (PROVISIONAL words)."""
    if not run.not_compared:
        return []
    return ["Not compared, because they take no part in the check of the ids: " + ", ".join(f"'{t}'" for t in run.not_compared) + "."]


def export_sentences(run: Optional[IdCheckRun], status: ReadStatus, test_lab_offered: bool = False, remedies: Remedies = Remedies()) -> List[str]:
    """The sentences of README.txt and report.qmd about the ids: what was found (the app's words and the recipe maker's sentence per table) and whether the
    warning was read in the app or the log is "automatic, no user". Empty when no table of the recipe takes part. Never refuses the export."""
    if run is None or (run.report is None and not run.error and not run.repeated):
        return []
    out: List[str] = []
    findings = warning_lines(run, test_lab_offered, remedies)
    if findings:
        if run.repeated and not (ids_differ(run) or run.error):
            out.append("Some lines of the data files are there more than once, the same in every column; the log of the ids (id_log.yaml) lists them:")
        elif ids_differ(run):
            out.append("The ids of the tables were not equal; the log of the ids (id_log.yaml) lists them:")
        elif run.error:
            out.append("The checks of the ids could not be made, so it is not known whether the ids of the tables are equal:")
        elif run.log_warning:
            out.append(f"The ids of the tables are equal in {equal_in(run)}, but the log of the ids (id_log.yaml) could not be written:")
        else:
            out.append(f"The ids of the tables are equal in {equal_in(run)}; the log of the ids (id_log.yaml) has this note:")
        out += [f"- {line}" for line in findings]
        if not (run.repeated or ids_differ(run) or run.error):      # only where the sentence above says the ids are equal
            out += not_compared_lines(run)
    else:
        out.append(f"The ids are equal in {equal_in(run)}; the log of the ids (id_log.yaml) says so.")
        out += not_compared_lines(run)
        return out
    if status.read:
        out.append(f"The warning of the ids was read in the app on {date_of(status.when)} ({status.who}).")
    elif run.log_warning:
        out.append("No person has said in the app that the warning of the ids was read; the log could not be written, so this text is the only record. "
                   "The person who uses these results must read it.")
    else:
        out.append(f"No person has said in the app that the log of the ids was read: it was written automatically ({AUTOMATIC}). "
                   "The person who uses these results must read it.")
    return out
